<template>
  <div class="box-codes-page">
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
        <el-button type="info" @click="refreshRules" :loading="loading">
          <el-icon><Refresh /></el-icon>
          刷新规则
        </el-button>
      </div>
    </div>

    <div class="content-container">
      <!-- 箱号生成器 -->
      <el-card class="generator-card" header="箱号生成器">
        <BoxCodeSelector
          v-model="generatedCode"
          :show-batch-generation="true"
          @batch-generated="onBatchGenerated"
          @prefix-changed="onPrefixChanged"
        />
        
        <div v-if="batchCodes.length > 0" class="batch-results">
          <h3>批量生成结果 ({{ batchCodes.length }}个)</h3>
          <div class="codes-grid">
            <div 
              v-for="(code, index) in batchCodes" 
              :key="index"
              class="code-item"
              @click="copyCode(code)"
            >
              <span>{{ code }}</span>
              <el-icon><DocumentCopy /></el-icon>
            </div>
          </div>
          <div class="batch-actions">
            <el-button @click="copyAllCodes">复制所有箱号</el-button>
            <el-button @click="exportToExcel">导出到Excel</el-button>
            <el-button @click="clearBatchResults">清空结果</el-button>
          </div>
        </div>
      </el-card>

      <!-- 编码规则管理 -->
      <el-card class="rules-card" header="编码规则管理">
        <el-table :data="codeRules" stripe>
          <el-table-column prop="prefix_code" label="模块代码" width="100" />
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

      <!-- 箱号验证器 -->
      <el-card class="validator-card" header="箱号验证器">
        <div class="validator-input">
          <el-input
            v-model="codeToValidate"
            placeholder="请输入要验证的箱号"
            @change="validateCode"
          >
            <template #append>
              <el-button @click="validateCode" :loading="validating">验证</el-button>
            </template>
          </el-input>
        </div>
        
        <div v-if="validationResult" class="validation-result">
          <el-alert
            :title="validationResult.message"
            :type="validationResult.valid ? 'success' : 'error'"
            :closable="false"
            show-icon
          >
            <template #default>
              <div v-if="validationResult.valid && validationResult.parsed_info">
                <p><strong>模块代码:</strong> {{ validationResult.parsed_info.prefix }}</p>
                <p v-if="validationResult.parsed_info.sequence">
                  <strong>序号:</strong> {{ validationResult.parsed_info.sequence }}
                </p>
                <p v-if="validationResult.parsed_info.total">
                  <strong>总数:</strong> {{ validationResult.parsed_info.total }}
                </p>
                <p v-if="validationResult.parsed_info.batch">
                  <strong>批次:</strong> {{ validationResult.parsed_info.batch }}
                </p>
                <p v-if="validationResult.parsed_info.count">
                  <strong>数量:</strong> {{ validationResult.parsed_info.count }}
                </p>
                <p><strong>规则存在:</strong> {{ validationResult.rule_exists ? '是' : '否' }}</p>
              </div>
            </template>
          </el-alert>
        </div>
      </el-card>
    </div>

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
        <el-form-item label="模块代码" prop="prefix_code">
          <el-input 
            v-model="ruleForm.prefix_code" 
            placeholder="请输入模块代码（如YMJ、ZJ等）"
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
        <!-- 编码模式使用统一配置，不允许用户修改 -->
        <el-form-item label="编码模式">
          <el-input 
            :value="'{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}'"
            disabled
            placeholder="统一编码模式"
          />
          <div class="pattern-help">
            <el-text type="info" size="small">
              新格式：模块-大箱序号/大箱总数-小箱序号/小箱总数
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
import { Plus, Setting, DocumentCopy, Refresh } from '@element-plus/icons-vue'
import BoxCodeSelector from '@/components/BoxCodeSelector.vue'
import { boxCodeApi } from '@/services/box-codes'
import boxCodeRulesData from '@/assets/box-code-rules.json'
// import * as XLSX from 'xlsx'  // 需要先安装: npm install xlsx

// 响应式数据
const generatedCode = ref('')
const batchCodes = ref([])
const codeRules = ref([])
const codeToValidate = ref('')
const validationResult = ref(null)
const validating = ref(false)
const initializing = ref(false)
const saving = ref(false)
const loading = ref(false)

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
    { required: true, message: '请输入模块代码', trigger: 'blur' },
    { pattern: /^[A-Z]+$/, message: '模块代码只能包含大写字母', trigger: 'blur' }
  ]
  // 移除pattern验证，因为使用统一配置
}

const ruleFormRef = ref()

// 方法
const loadCodeRules = async () => {
  try {
    console.log('开始加载编码规则...')
    
    // 首先尝试从JSON文件加载规则
    try {
      console.log('从JSON文件加载编码规则...')
      codeRules.value = boxCodeRulesData.rules || []
      console.log('从JSON文件加载的规则数据:', codeRules.value)
      
      if (codeRules.value.length > 0) {
        ElMessage.success(`成功加载 ${codeRules.value.length} 个编码规则`)
        return
      }
    } catch (jsonError) {
      console.error('从JSON文件加载规则失败:', jsonError)
    }
    
    // 如果JSON文件加载失败，尝试从API加载
    console.log('从API加载编码规则...')
    const response = await boxCodeApi.getAvailablePrefixes()
    console.log('API编码规则响应:', response)
    codeRules.value = response.data || []
    console.log('设置的编码规则数据:', codeRules.value)
    
    if (codeRules.value.length === 0) {
      ElMessage.warning('当前没有编码规则，请先初始化默认规则')
    } else {
      ElMessage.success(`成功加载 ${codeRules.value.length} 个编码规则`)
    }
  } catch (error) {
    console.error('加载编码规则失败:', error)
    ElMessage.error('加载编码规则失败，请检查网络连接或联系管理员')
  }
}

const onBatchGenerated = (codes) => {
  batchCodes.value = codes
  ElMessage.success(`成功生成 ${codes.length} 个箱号`)
}

const onPrefixChanged = (prefix) => {
  console.log('当前选择的模块代码:', prefix)
}

const copyCode = async (code) => {
  try {
    await navigator.clipboard.writeText(code)
    ElMessage.success('箱号已复制')
  } catch (error) {
    ElMessage.error('复制失败')
  }
}

const copyAllCodes = async () => {
  try {
    const allCodes = batchCodes.value.join('\n')
    await navigator.clipboard.writeText(allCodes)
    ElMessage.success('所有箱号已复制')
  } catch (error) {
    ElMessage.error('复制失败')
  }
}

const exportToExcel = () => {
  // TODO: 需要安装 XLSX 库: npm install xlsx
  ElMessage.info('Excel导出功能需要安装XLSX库，请先运行: npm install xlsx')
  
  // const ws = XLSX.utils.aoa_to_sheet([
  //   ['序号', '箱号'],
  //   ...batchCodes.value.map((code, index) => [index + 1, code])
  // ])
  // 
  // const wb = XLSX.utils.book_new()
  // XLSX.utils.book_append_sheet(wb, ws, '箱号清单')
  // 
  // const filename = `箱号清单_${new Date().toISOString().slice(0, 10)}.xlsx`
  // XLSX.writeFile(wb, filename)
  // 
  // ElMessage.success('Excel文件已下载')
}

const clearBatchResults = () => {
  batchCodes.value = []
}

const validateCode = async () => {
  if (!codeToValidate.value.trim()) {
    validationResult.value = null
    return
  }
  
  validating.value = true
  try {
    const response = await boxCodeApi.validateBoxCode({
      box_code: codeToValidate.value.trim()
    })
    validationResult.value = response.data
  } catch (error) {
    console.error('验证箱号失败:', error)
    ElMessage.error('验证箱号失败')
  } finally {
    validating.value = false
  }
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
    console.log('保存规则，编辑状态:', editingRule.value)
    console.log('规则数据:', ruleForm.value)
    
    if (editingRule.value) {
      // 编辑规则 - 更新JSON文件中的规则
      console.log('更新规则 ID:', editingRule.value.id)
      const ruleIndex = codeRules.value.findIndex(r => r.id === editingRule.value.id)
      if (ruleIndex !== -1) {
        codeRules.value[ruleIndex] = {
          ...codeRules.value[ruleIndex],
          ...ruleForm.value,
          updated_at: new Date().toISOString()
        }
        ElMessage.success('规则更新成功')
      } else {
        ElMessage.error('找不到要更新的规则')
      }
    } else {
      // 创建新规则 - 添加到JSON规则列表
      console.log('创建新规则')
      const newRule = {
        id: String(Date.now()),
        ...ruleForm.value,
        pattern: '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}', // 使用统一模式
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString()
      }
      codeRules.value.push(newRule)
      ElMessage.success('规则创建成功')
    }
    
    showCreateRuleDialog.value = false
    console.log('当前规则列表:', codeRules.value)
    
    // 可选：尝试同步到后端API
    try {
      if (editingRule.value) {
        await boxCodeApi.updateBoxCodeRule(editingRule.value.id, ruleForm.value)
      } else {
        await boxCodeApi.createBoxCodeRule(ruleForm.value)
      }
      console.log('规则已同步到服务器')
    } catch (apiError) {
      console.warn('规则同步到服务器失败，但本地保存成功:', apiError)
    }
    
  } catch (error) {
    console.error('保存规则失败:', error)
    let errorMessage = '保存规则失败'
    if (error.response?.data?.detail) {
      errorMessage = error.response.data.detail
    } else if (error.response?.data?.message) {
      errorMessage = error.response.data.message
    } else if (error.message) {
      errorMessage = error.message
    }
    ElMessage.error(errorMessage)
  } finally {
    saving.value = false
    editingRule.value = null
    ruleForm.value = {
      rule_name: '',
      prefix_code: '',
      description: '',
      pattern: '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}', // 默认统一模式
      is_active: true
    }
  }
}

const toggleRuleStatus = async (rule) => {
  try {
    // 更新本地规则状态
    const ruleIndex = codeRules.value.findIndex(r => r.id === rule.id)
    if (ruleIndex !== -1) {
      codeRules.value[ruleIndex].is_active = !rule.is_active
      codeRules.value[ruleIndex].updated_at = new Date().toISOString()
      ElMessage.success(`规则已${rule.is_active ? '禁用' : '启用'}`)
      console.log('规则状态更新:', codeRules.value[ruleIndex])
    } else {
      ElMessage.error('找不到要更新的规则')
    }
    
    // 可选：尝试同步到后端API
    try {
      await boxCodeApi.updateBoxCodeRule(rule.id, {
        is_active: !rule.is_active
      })
      console.log('规则状态已同步到服务器')
    } catch (apiError) {
      console.warn('服务器同步失败，但本地更新成功:', apiError)
    }
    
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
    
    console.log('删除规则 ID:', rule.id)
    
    // 从本地规则列表中删除
    const ruleIndex = codeRules.value.findIndex(r => r.id === rule.id)
    if (ruleIndex !== -1) {
      codeRules.value.splice(ruleIndex, 1)
      ElMessage.success('规则删除成功')
      console.log('当前规则列表:', codeRules.value)
    } else {
      ElMessage.error('找不到要删除的规则')
    }
    
    // 可选：尝试同步删除到后端API
    try {
      await boxCodeApi.deleteBoxCodeRule(rule.id)
      console.log('规则已从服务器删除')
    } catch (apiError) {
      console.warn('服务器删除失败，但本地删除成功:', apiError)
    }
    
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除规则失败:', error)
      let errorMessage = '删除规则失败'
      if (error.response?.data?.detail) {
        errorMessage = error.response.data.detail
      } else if (error.response?.data?.message) {
        errorMessage = error.response.data.message
      } else if (error.message) {
        errorMessage = error.message
      }
      ElMessage.error(errorMessage)
    }
  }
}

// 新增方法
const refreshRules = async () => {
  loading.value = true
  try {
    await loadCodeRules()
  } finally {
    loading.value = false
  }
}

// 生命周期
onMounted(() => {
  loadCodeRules()
})
</script>

<style scoped>
.box-codes-page {
  padding: 24px;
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

.content-container {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
  margin-bottom: 24px;
}

.generator-card {
  grid-column: 1 / -1;
}

.batch-results {
  margin-top: 24px;
  padding: 16px;
  background-color: #f8f9fa;
  border-radius: 8px;
}

.batch-results h3 {
  margin: 0 0 16px 0;
  color: #303133;
}

.codes-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 8px;
  margin-bottom: 16px;
}

.code-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background-color: white;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
}

.code-item:hover {
  border-color: #409eff;
  background-color: #f0f9ff;
}

.batch-actions {
  display: flex;
  gap: 12px;
}

.validator-input {
  margin-bottom: 16px;
}

.validation-result {
  margin-top: 16px;
}

.pattern-help {
  margin-top: 8px;
}

.rules-card,
.validator-card {
  margin-top: 24px;
}

.rules-card {
  grid-column: 1 / -1;
}

@media (max-width: 768px) {
  .content-container {
    grid-template-columns: 1fr;
  }
  
  .generator-card {
    grid-column: 1;
  }
}
</style>