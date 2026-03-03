<template>
  <div class="box-codes-simple">
    <div class="page-header">
      <h1>箱号编码管理</h1>
      <div class="header-actions">
        <el-button type="primary" @click="showCreateRuleDialog = true">
          <el-icon><Plus /></el-icon>
          新建编码规则
        </el-button>
        <el-button type="success" @click="initializeDefaultRules" :loading="initializing">
          <el-icon><Setting /></el-icon>
          初始化默认规则
        </el-button>
      </div>
    </div>
    
    <el-card class="generator-card" header="箱号生成器">
      <BoxCodeSelector
        v-model="generatedCode"
        :show-batch-generation="false"
        @prefix-changed="onPrefixChanged"
      />
    </el-card>

    <!-- 编码规则列表 -->
    <el-card class="rules-card" header="编码规则列表">
      <el-table :data="codeRules" stripe>
        <el-table-column prop="prefix_code" label="前缀代码" width="100" />
        <el-table-column prop="rule_name" label="规则名称" width="150" />
        <el-table-column prop="description" label="描述" />
        <el-table-column prop="pattern" label="编码模式" width="200">
          <template #default="{ row }">
            <el-tag type="info" size="small">{{ row.pattern }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="is_active" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">
              {{ row.is_active ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160">
          <template #default="{ row }">
            <el-button type="text" size="small" @click="editRule(row)">
              编辑
            </el-button>
            <el-button type="text" size="small" @click="toggleRuleStatus(row)">
              {{ row.is_active ? '禁用' : '启用' }}
            </el-button>
            <el-button type="text" size="small" danger @click="deleteRule(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 创建/编辑规则对话框 -->
    <el-dialog
      v-model="showCreateRuleDialog"
      :title="editingRule ? '编辑编码规则' : '创建编码规则'"
      width="600px"
    >
      <el-form
        ref="ruleFormRef"
        :model="ruleForm"
        :rules="ruleFormRules"
        label-width="120px"
      >
        <el-form-item label="规则名称" prop="rule_name">
          <el-input v-model="ruleForm.rule_name" placeholder="请输入规则名称" />
        </el-form-item>
        <el-form-item label="前缀代码" prop="prefix_code">
          <el-input 
            v-model="ruleForm.prefix_code" 
            placeholder="请输入前缀代码（如YMJ、ZJ等）"
            :disabled="editingRule"
          />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input 
            v-model="ruleForm.description" 
            type="textarea"
            :rows="3"
            placeholder="请输入规则描述"
          />
        </el-form-item>
        <el-form-item label="编码模式" prop="pattern">
          <el-input 
            v-model="ruleForm.pattern" 
            placeholder="如：{prefix}-{sequence:02d}/{total:02d}-{count}"
          />
          <div class="pattern-help">
            <el-text type="info" size="small">
              可用变量：{prefix}、{sequence}、{total}、{batch}、{count}
            </el-text>
          </div>
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="ruleForm.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateRuleDialog = false">取消</el-button>
        <el-button type="primary" @click="saveRule" :loading="saving">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Setting } from '@element-plus/icons-vue'
import BoxCodeSelector from '@/components/BoxCodeSelector.vue'
import { boxCodeApi } from '@/services/box-codes'

console.log('BoxCodes组件已加载')

// 响应式数据
const generatedCode = ref('')
const codeRules = ref([])
const initializing = ref(false)
const saving = ref(false)

// 对话框状态
const showCreateRuleDialog = ref(false)
const editingRule = ref(null)

// 表单数据
const ruleForm = ref({
  rule_name: '',
  prefix_code: '',
  description: '',
  pattern: '',
  is_active: true
})

const ruleFormRules = {
  rule_name: [
    { required: true, message: '请输入规则名称', trigger: 'blur' }
  ],
  prefix_code: [
    { required: true, message: '请输入前缀代码', trigger: 'blur' },
    { pattern: /^[A-Z]+$/, message: '前缀代码只能包含大写字母', trigger: 'blur' }
  ],
  pattern: [
    { required: true, message: '请输入编码模式', trigger: 'blur' }
  ]
}

const ruleFormRef = ref()

// 方法
const loadCodeRules = async () => {
  try {
    const response = await boxCodeApi.getAvailablePrefixes()
    codeRules.value = response.data || []
  } catch (error) {
    console.error('加载编码规则失败:', error)
    ElMessage.error('加载编码规则失败')
  }
}

const onPrefixChanged = (prefix) => {
  console.log('当前选择的前缀:', prefix)
}

const initializeDefaultRules = async () => {
  try {
    await ElMessageBox.confirm('这将初始化默认的箱号编码规则，确定继续吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    initializing.value = true
    await boxCodeApi.initializeDefaultRules()
    await loadCodeRules()
    ElMessage.success('默认规则初始化成功')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('初始化默认规则失败:', error)
      ElMessage.error('初始化默认规则失败')
    }
  } finally {
    initializing.value = false
  }
}

const editRule = (rule) => {
  editingRule.value = rule
  ruleForm.value = { ...rule }
  showCreateRuleDialog.value = true
}

const saveRule = async () => {
  const valid = await ruleFormRef.value?.validate()
  if (!valid) return
  
  saving.value = true
  try {
    if (editingRule.value) {
      // 编辑规则
      await boxCodeApi.updateBoxCodeRule(editingRule.value.id, ruleForm.value)
      ElMessage.success('规则更新成功')
    } else {
      // 创建新规则
      await boxCodeApi.createBoxCodeRule(ruleForm.value)
      ElMessage.success('规则创建成功')
    }
    
    showCreateRuleDialog.value = false
    await loadCodeRules()
  } catch (error) {
    console.error('保存规则失败:', error)
    ElMessage.error('保存规则失败')
  } finally {
    saving.value = false
    editingRule.value = null
    ruleForm.value = {
      rule_name: '',
      prefix_code: '',
      description: '',
      pattern: '',
      is_active: true
    }
  }
}

const toggleRuleStatus = async (rule) => {
  try {
    await boxCodeApi.updateBoxCodeRule(rule.id, {
      is_active: !rule.is_active
    })
    ElMessage.success(`规则已${rule.is_active ? '禁用' : '启用'}`)
    await loadCodeRules()
  } catch (error) {
    console.error('切换规则状态失败:', error)
    ElMessage.error('切换规则状态失败')
  }
}

const deleteRule = async (rule) => {
  try {
    await ElMessageBox.confirm(`确定要删除规则 "${rule.rule_name}" 吗？`, '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await boxCodeApi.deleteBoxCodeRule(rule.id)
    ElMessage.success('规则删除成功')
    await loadCodeRules()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除规则失败:', error)
      ElMessage.error('删除规则失败')
    }
  }
}

// 生命周期
onMounted(() => {
  loadCodeRules()
})
</script>

<style scoped>
.box-codes-simple {
  padding: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-header h1 {
  margin: 0;
  color: #303133;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.generator-card {
  margin-bottom: 24px;
}

.rules-card {
  margin-bottom: 24px;
}

.pattern-help {
  margin-top: 8px;
}
</style>