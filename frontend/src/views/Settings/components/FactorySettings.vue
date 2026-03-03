<template>
  <div class="factory-settings">
    <div class="section-header">
      <h3>工厂设置</h3>
      <p class="section-description">
        管理工厂列表选项，用于项目创建时的下拉选择
      </p>

      <!-- API不可用警告 -->
      <div v-if="!apiAvailable" class="api-warning">
        <el-alert
          type="warning"
          :closable="false"
          title="工厂设置服务不可用"
          description="当前无法连接到工厂设置服务，已启用本地模拟数据。"
          show-icon
        />
      </div>

      <div class="header-actions">
        <el-button size="small" @click="initializeDefaultFactories" type="success" :disabled="!apiAvailable">
          <el-icon><Plus /></el-icon>
          初始化默认工厂
        </el-button>
        <el-button size="small" @click="refreshData">
          <el-icon><Refresh /></el-icon>
          刷新数据
        </el-button>
      </div>
    </div>

    <!-- 工厂列表 -->
    <el-card class="settings-card">
      <template #header>
        <div class="card-header">
          <span>工厂列表</span>
          <el-button type="primary" size="small" @click="showAddFactoryDialog" :disabled="!apiAvailable">
            <el-icon><Plus /></el-icon>
            添加工厂
          </el-button>
        </div>
      </template>

      <div class="settings-list">
        <div v-if="loading" class="loading-state" v-loading="loading">
          加载中...
        </div>

        <div v-else-if="factories.length === 0" class="empty-state">
          <el-empty description="暂无工厂">
            <el-button type="primary" @click="showAddFactoryDialog" :disabled="!apiAvailable">添加工厂</el-button>
            <el-button @click="initializeDefaultFactories" style="margin-left: 8px;" :disabled="!apiAvailable">初始化默认工厂</el-button>
          </el-empty>
        </div>

        <div v-else class="items-list">
          <div v-for="factory in factories" :key="factory.id" class="setting-item">
            <div class="item-content">
              <span class="item-value">{{ factory.value }}</span>
              <span v-if="factory.description" class="item-description">{{ factory.description }}</span>
            </div>
            <div class="item-actions">
              <el-button size="small" @click="editFactory(factory)" :disabled="!apiAvailable">
                <el-icon><Edit /></el-icon>
              </el-button>
              <el-button size="small" type="danger" @click="deleteFactory(factory)" :disabled="!apiAvailable">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 添加/编辑工厂对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogMode === 'create' ? '添加工厂' : '编辑工厂'"
      width="500px"
      @close="resetForm"
    >
      <el-form
        ref="formRef"
        :model="form"
        :rules="formRules"
        label-width="100px"
      >
        <el-form-item label="工厂编号" prop="value">
          <el-input
            v-model="form.value"
            placeholder="如：1307、1308"
          />
        </el-form-item>

        <el-form-item label="描述" prop="description">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="3"
            placeholder="工厂的详细信息"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm" :loading="submitting" :disabled="!apiAvailable">
          {{ dialogMode === 'create' ? '创建' : '更新' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Edit, Delete, Refresh } from '@element-plus/icons-vue'
import { settingsApi } from '@/api/settings'

// 响应式数据
const factories = ref([])
const loading = ref(false)
const submitting = ref(false)
const apiAvailable = ref(true)

// 对话框状态
const dialogVisible = ref(false)
const dialogMode = ref('create')
const formRef = ref()
const editingFactory = ref(null)

// 表单数据
const form = reactive({
  value: '',
  description: ''
})

// 表单验证规则
const formRules = {
  value: [
    { required: true, message: '请输入工厂编号', trigger: 'blur' },
    { min: 1, max: 50, message: '长度应在1-50个字符之间', trigger: 'blur' }
  ]
}

// 加载工厂列表
const loadFactories = async () => {
  loading.value = true
  try {
    const response = await settingsApi.getFactories()
    factories.value = response.data || []

    // 检查是否使用了fallback数据
    const isFallback = factories.value.some(item => String(item.id).startsWith('fallback_'))
    if (isFallback) {
      console.warn('使用工厂fallback数据')
      apiAvailable.value = false
    } else {
      console.log('成功加载工厂数据')
      apiAvailable.value = true
    }
  } catch (error) {
    console.error('加载工厂失败:', error)
    apiAvailable.value = false
    factories.value = []
    ElMessage.error('加载工厂失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    loading.value = false
  }
}

// 显示添加对话框
const showAddFactoryDialog = () => {
  if (!apiAvailable.value) {
    ElMessage.warning('工厂设置服务不可用，无法创建新的工厂')
    return
  }
  dialogMode.value = 'create'
  editingFactory.value = null
  resetForm()
  dialogVisible.value = true
}

// 编辑工厂
const editFactory = (factory) => {
  if (!apiAvailable.value) {
    ElMessage.warning('工厂设置服务不可用，无法编辑工厂')
    return
  }
  dialogMode.value = 'edit'
  editingFactory.value = factory
  form.value = factory.value
  form.description = factory.description || ''
  dialogVisible.value = true
}

// 删除工厂
const deleteFactory = async (factory) => {
  if (!apiAvailable.value) {
    ElMessage.warning('工厂设置服务不可用，无法删除工厂')
    return
  }
  try {
    await ElMessageBox.confirm(
      `确定要删除工厂"${factory.value}"吗？`,
      '确认删除',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    await settingsApi.deleteSetting(factory.id)
    ElMessage.success('删除成功')
    await loadFactories()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除工厂失败:', error)
      ElMessage.error('删除失败: ' + (error.response?.data?.detail || error.message))
    }
  }
}

// 提交表单
const submitForm = async () => {
  if (!formRef.value) return
  if (!apiAvailable.value) {
    ElMessage.warning('工厂设置服务不可用，无法保存工厂')
    return
  }

  try {
    await formRef.value.validate()
    submitting.value = true

    const formData = {
      key: `factory_${Date.now()}`,
      value: form.value,
      description: form.description || undefined,
      setting_type: 'factory'  // 使用小写
    }

    if (dialogMode.value === 'create') {
      await settingsApi.createSetting(formData)
      ElMessage.success('创建成功')
    } else {
      await settingsApi.updateSetting(editingFactory.value.id, formData)
      ElMessage.success('更新成功')
    }

    dialogVisible.value = false
    await loadFactories()
  } catch (error) {
    console.error('提交工厂失败:', error)
    ElMessage.error('操作失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    submitting.value = false
  }
}

// 重置表单
const resetForm = () => {
  form.value = ''
  form.description = ''
  editingFactory.value = null
  if (formRef.value) {
    formRef.value.resetFields()
  }
}

// 初始化默认工厂
const initializeDefaultFactories = async () => {
  if (!apiAvailable.value) {
    ElMessage.warning('工厂设置服务不可用，无法初始化默认工厂')
    return
  }
  const defaultFactories = [
    { value: '1307', description: '1307工厂' },
    { value: '1308', description: '1308工厂' },
    { value: '1309', description: '1309工厂' },
    { value: '1310', description: '1310工厂' }
  ]

  let successCount = 0
  let errorMessages = []

  for (const factory of defaultFactories) {
    try {
      const formData = {
        key: `factory_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
        value: factory.value,
        description: factory.description,
        setting_type: 'factory'  // 使用小写
      }

      console.log('尝试创建工厂:', formData)
      await settingsApi.createSetting(formData)
      successCount++

    } catch (error) {
      console.error(`创建工厂 "${factory.value}" 失败:`, error)
      errorMessages.push(`${factory.value}: ${error.response?.data?.detail || error.message}`)
    }
  }

  if (successCount > 0) {
    ElMessage.success(`成功创建 ${successCount} 个工厂`)
    await loadFactories()
  }

  if (errorMessages.length > 0) {
    console.error('创建工厂错误:', errorMessages)
    ElMessage.error(`部分创建失败: ${errorMessages.length} 个错误`)
  }

  if (successCount === 0) {
    ElMessage.error('初始化工厂完全失败，请检查后端服务或手动添加')
  }
}

// 刷新数据
const refreshData = async () => {
  console.log('FactorySettings: 刷新数据')
  await loadFactories()
}

// 暴露方法给父组件使用
defineExpose({
  refreshData
})

// 生命周期
onMounted(() => {
  refreshData()
})
</script>

<style scoped>
.factory-settings {
  padding: 20px;
}

.section-header {
  margin-bottom: 24px;
}

.section-header h3 {
  font-size: 18px;
  font-weight: 600;
  margin: 0 0 8px 0;
  color: #303133;
}

.section-description {
  margin: 0 0 16px 0;
  color: #606266;
  font-size: 14px;
  line-height: 1.5;
}

.settings-card {
  margin-bottom: 24px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.settings-list {
  min-height: 200px;
}

.loading-state,
.empty-state {
  padding: 40px;
  text-align: center;
}

.items-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.setting-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  background: #f9f9f9;
  transition: all 0.3s ease;
}

.setting-item:hover {
  background: #f0f9ff;
  border-color: #409eff;
}

.item-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.item-value {
  font-weight: 500;
  color: #303133;
  font-size: 14px;
}

.item-description {
  color: #606266;
  font-size: 12px;
  line-height: 1.4;
}

.item-actions {
  display: flex;
  gap: 8px;
}

.api-warning {
  margin: 16px 0;
}

.header-actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}
</style>
