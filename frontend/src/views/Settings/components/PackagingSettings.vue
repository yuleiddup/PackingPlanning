<template>
  <div class="packaging-settings">
    <div class="section-header">
      <h3>包装设置</h3>
      <p class="section-description">
        管理包装方式和包装供方选项，用于箱件编辑时的下拉选择
      </p>

      <!-- API不可用警告 -->
      <div v-if="!apiAvailable" class="api-warning">
        <el-alert
          type="warning"
          :closable="false"
          title="包装设置服务不可用"
          description="当前无法连接到包装设置服务，已启用本地模拟数据。所有创建、编辑、删除功能已暂时禁用，但下拉框选项可正常使用。"
          show-icon
        />
      </div>

      <div class="header-actions">
        <el-button size="small" @click="initializeAllData" type="success">
          <el-icon><Plus /></el-icon>
          一键初始化数据
        </el-button>
        <el-button size="small" @click="refreshData">
          <el-icon><Refresh /></el-icon>
          刷新数据
        </el-button>
      </div>
    </div>
    
    <!-- 包装方式管理 -->
    <el-card class="settings-card">
      <template #header>
        <div class="card-header">
          <span>包装方式</span>
          <el-button type="primary" size="small" @click="showAddMethodDialog" :disabled="!apiAvailable">
            <el-icon><Plus /></el-icon>
            添加方式
          </el-button>
        </div>
      </template>
      
      <div class="settings-list">
        <div v-if="loadingMethods" class="loading-state" v-loading="loadingMethods">
          加载中...
        </div>
        
        <div v-else-if="packagingMethods.length === 0" class="empty-state">
          <el-empty description="暂无包装方式">
            <el-button type="primary" @click="showAddMethodDialog" :disabled="!apiAvailable">添加包装方式</el-button>
            <el-button @click="initializeDefaultMethods" style="margin-left: 8px;" :disabled="!apiAvailable">初始化默认方式</el-button>
          </el-empty>
        </div>
        
        <div v-else class="items-list">
          <div v-for="method in packagingMethods" :key="method.id" class="setting-item">
            <div class="item-content">
              <span class="item-value">{{ method.value }}</span>
              <span v-if="method.description" class="item-description">{{ method.description }}</span>
            </div>
            <div class="item-actions">
              <el-button size="small" @click="editMethod(method)" :disabled="!apiAvailable">
                <el-icon><Edit /></el-icon>
              </el-button>
              <el-button size="small" type="danger" @click="deleteMethod(method)" :disabled="!apiAvailable">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
        </div>
      </div>
    </el-card>
    
    <!-- 包装供方管理 -->
    <el-card class="settings-card">
      <template #header>
        <div class="card-header">
          <span>包装供方</span>
          <el-button type="primary" size="small" @click="showAddSupplierDialog" :disabled="!apiAvailable">
            <el-icon><Plus /></el-icon>
            添加供方
          </el-button>
        </div>
      </template>
      
      <div class="settings-list">
        <div v-if="loadingSuppliers" class="loading-state" v-loading="loadingSuppliers">
          加载中...
        </div>
        
        <div v-else-if="packagingSuppliers.length === 0" class="empty-state">
          <el-empty description="暂无包装供方">
            <el-button type="primary" @click="showAddSupplierDialog" :disabled="!apiAvailable">添加包装供方</el-button>
            <el-button @click="initializeDefaultSuppliers" style="margin-left: 8px;" :disabled="!apiAvailable">初始化默认供方</el-button>
          </el-empty>
        </div>
        
        <div v-else class="items-list">
          <div v-for="supplier in packagingSuppliers" :key="supplier.id" class="setting-item">
            <div class="item-content">
              <span class="item-value">{{ supplier.value }}</span>
              <span v-if="supplier.description" class="item-description">{{ supplier.description }}</span>
            </div>
            <div class="item-actions">
              <el-button size="small" @click="editSupplier(supplier)" :disabled="!apiAvailable">
                <el-icon><Edit /></el-icon>
              </el-button>
              <el-button size="small" type="danger" @click="deleteSupplier(supplier)" :disabled="!apiAvailable">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 添加/编辑包装方式对话框 -->
    <el-dialog
      v-model="methodDialogVisible"
      :title="methodDialogMode === 'create' ? '添加包装方式' : '编辑包装方式'"
      width="500px"
      @close="resetMethodForm"
    >
      <el-form
        ref="methodFormRef"
        :model="methodForm"
        :rules="methodFormRules"
        label-width="100px"
      >
        <el-form-item label="方式名称" prop="value">
          <el-input
            v-model="methodForm.value"
            placeholder="如：木箱、纸箱、托盘"
          />
        </el-form-item>
        
        <el-form-item label="描述" prop="description">
          <el-input
            v-model="methodForm.description"
            type="textarea"
            :rows="3"
            placeholder="详细描述这种包装方式的特点和适用场景"
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="methodDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitMethodForm" :loading="submitting" :disabled="!apiAvailable">
          {{ methodDialogMode === 'create' ? '创建' : '更新' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 添加/编辑包装供方对话框 -->
    <el-dialog
      v-model="supplierDialogVisible"
      :title="supplierDialogMode === 'create' ? '添加包装供方' : '编辑包装供方'"
      width="500px"
      @close="resetSupplierForm"
    >
      <el-form
        ref="supplierFormRef"
        :model="supplierForm"
        :rules="supplierFormRules"
        label-width="100px"
      >
        <el-form-item label="供方名称" prop="value">
          <el-input
            v-model="supplierForm.value"
            placeholder="如：上海包装公司、北京物流"
          />
        </el-form-item>
        
        <el-form-item label="描述" prop="description">
          <el-input
            v-model="supplierForm.description"
            type="textarea"
            :rows="3"
            placeholder="供方的详细信息，如联系方式、服务范围等"
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="supplierDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitSupplierForm" :loading="submitting" :disabled="!apiAvailable">
          {{ supplierDialogMode === 'create' ? '创建' : '更新' }}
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
const packagingMethods = ref([])
const packagingSuppliers = ref([])
const loadingMethods = ref(false)
const loadingSuppliers = ref(false)
const submitting = ref(false)
const apiAvailable = ref(false) // API服务可用状态

// 包装方式对话框状态
const methodDialogVisible = ref(false)
const methodDialogMode = ref('create')
const methodFormRef = ref()
const editingMethodId = ref(null)

// 包装供方对话框状态
const supplierDialogVisible = ref(false)
const supplierDialogMode = ref('create')
const supplierFormRef = ref()
const editingSupplier = ref(null)

// 表单数据
const methodForm = reactive({
  value: '',
  description: ''
})

const supplierForm = reactive({
  value: '',
  description: ''
})

// 表单验证规则
const methodFormRules = {
  value: [
    { required: true, message: '请输入包装方式名称', trigger: 'blur' },
    { min: 1, max: 50, message: '长度应在1-50个字符之间', trigger: 'blur' }
  ]
}

const supplierFormRules = {
  value: [
    { required: true, message: '请输入包装供方名称', trigger: 'blur' },
    { min: 1, max: 100, message: '长度应在1-100个字符之间', trigger: 'blur' }
  ]
}


// 方法
const loadPackagingMethods = async () => {
  loadingMethods.value = true
  try {
    const response = await settingsApi.getPackagingMethods()
    packagingMethods.value = response.data || []
    
    // 检查是否使用了fallback数据
    const isFallback = packagingMethods.value.some(item => String(item.id).startsWith('fallback_'))
    if (isFallback) {
      console.warn('使用包装方式fallback数据')
      apiAvailable.value = false
    } else {
      console.log('成功加载包装方式数据')
      apiAvailable.value = true
    }
  } catch (error) {
    console.error('加载包装方式失败:', error)
    apiAvailable.value = false
    packagingMethods.value = []
    ElMessage.error('加载包装方式失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    loadingMethods.value = false
  }
}

const loadPackagingSuppliers = async () => {
  loadingSuppliers.value = true
  try {
    const response = await settingsApi.getPackagingSuppliers()
    packagingSuppliers.value = response.data || []
    
    // 检查是否使用了fallback数据
    const isFallback = packagingSuppliers.value.some(item => String(item.id).startsWith('fallback_'))
    if (isFallback) {
      console.warn('使用包装供方fallback数据')
      apiAvailable.value = false
    } else {
      console.log('成功加载包装供方数据')
      // 如果Methods不可用但Suppliers可用，仍然标记为不可用（保持一致性）
      if (apiAvailable.value !== false) {
        apiAvailable.value = true
      }
    }
  } catch (error) {
    console.error('加载包装供方失败:', error)
    apiAvailable.value = false
    packagingSuppliers.value = []
    ElMessage.error('加载包装供方失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    loadingSuppliers.value = false
  }
}


// 包装方式管理
const showAddMethodDialog = () => {
  if (!apiAvailable.value) {
    ElMessage.warning('包装设置服务不可用，无法创建新的包装方式')
    return
  }
  methodDialogMode.value = 'create'
  editingMethodId.value = null
  resetMethodForm()
  methodDialogVisible.value = true
}

const editMethod = (method) => {
  if (!apiAvailable.value) {
    ElMessage.warning('包装设置服务不可用，无法编辑包装方式')
    return
  }
  methodDialogMode.value = 'edit'
  editingMethodId.value = method.id
  methodForm.value = method.value
  methodForm.description = method.description || ''
  methodDialogVisible.value = true
}

const deleteMethod = async (method) => {
  if (!apiAvailable.value) {
    ElMessage.warning('包装设置服务不可用，无法删除包装方式')
    return
  }
  try {
    await ElMessageBox.confirm(
      `确定要删除包装方式"${method.value}"吗？`,
      '确认删除',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await settingsApi.deleteSetting(method.id)
    ElMessage.success('删除成功')
    await loadPackagingMethods()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除包装方式失败:', error)
      ElMessage.error('删除失败: ' + (error.response?.data?.detail || error.message))
    }
  }
}

const submitMethodForm = async () => {
  if (!methodFormRef.value) return
  if (!apiAvailable.value) {
    ElMessage.warning('包装设置服务不可用，无法保存包装方式')
    return
  }
  
  try {
    await methodFormRef.value.validate()
    submitting.value = true
    
    const formData = {
      key: `packaging_method_${Date.now()}`,
      value: methodForm.value,
      description: methodForm.description || undefined,
      setting_type: 'packaging_method'
    }
    
    if (methodDialogMode.value === 'create') {
      await settingsApi.createSetting(formData)
      ElMessage.success('创建成功')
    } else {
      await settingsApi.updateSetting(editingMethodId.value, formData)
      ElMessage.success('更新成功')
    }
    
    methodDialogVisible.value = false
    await loadPackagingMethods()
  } catch (error) {
    console.error('提交包装方式失败:', error)
    ElMessage.error('操作失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    submitting.value = false
  }
}

const resetMethodForm = () => {
  methodForm.value = ''
  methodForm.description = ''
  editingMethodId.value = null
  if (methodFormRef.value) {
    methodFormRef.value.resetFields()
  }
}

// 包装供方管理
const showAddSupplierDialog = () => {
  if (!apiAvailable.value) {
    ElMessage.warning('包装设置服务不可用，无法创建新的包装供方')
    return
  }
  supplierDialogMode.value = 'create'
  editingSupplier.value = null
  resetSupplierForm()
  supplierDialogVisible.value = true
}

const editSupplier = (supplier) => {
  if (!apiAvailable.value) {
    ElMessage.warning('包装设置服务不可用，无法编辑包装供方')
    return
  }
  supplierDialogMode.value = 'edit'
  editingSupplier.value = supplier
  supplierForm.value = supplier.value
  supplierForm.description = supplier.description || ''
  supplierDialogVisible.value = true
}

const deleteSupplier = async (supplier) => {
  if (!apiAvailable.value) {
    ElMessage.warning('包装设置服务不可用，无法删除包装供方')
    return
  }
  try {
    await ElMessageBox.confirm(
      `确定要删除包装供方"${supplier.value}"吗？`,
      '确认删除',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await settingsApi.deleteSetting(supplier.id)
    ElMessage.success('删除成功')
    await loadPackagingSuppliers()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除包装供方失败:', error)
      ElMessage.error('删除失败: ' + (error.response?.data?.detail || error.message))
    }
  }
}

const submitSupplierForm = async () => {
  if (!supplierFormRef.value) return
  if (!apiAvailable.value) {
    ElMessage.warning('包装设置服务不可用，无法保存包装供方')
    return
  }
  
  try {
    await supplierFormRef.value.validate()
    submitting.value = true
    
    const formData = {
      key: `packaging_supplier_${Date.now()}`,
      value: supplierForm.value,
      description: supplierForm.description || undefined,
      setting_type: 'packaging_supplier'
    }
    
    if (supplierDialogMode.value === 'create') {
      await settingsApi.createSetting(formData)
      ElMessage.success('创建成功')
    } else {
      await settingsApi.updateSetting(editingSupplier.value.id, formData)
      ElMessage.success('更新成功')
    }
    
    supplierDialogVisible.value = false
    await loadPackagingSuppliers()
  } catch (error) {
    console.error('提交包装供方失败:', error)
    ElMessage.error('操作失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    submitting.value = false
  }
}

const resetSupplierForm = () => {
  supplierForm.value = ''
  supplierForm.description = ''
  editingSupplier.value = null
  if (supplierFormRef.value) {
    supplierFormRef.value.resetFields()
  }
}


// 初始化默认数据
const initializeDefaultMethods = async () => {
  if (!apiAvailable.value) {
    ElMessage.warning('包装设置服务不可用，无法初始化默认包装方式')
    return
  }
  const defaultMethods = [
    { value: '木箱', description: '传统木制包装箱，适用于重型设备' },
    { value: '铁木箱', description: '铁木混合材质包装箱，强度更高' },
    { value: '纸箱', description: '纸质包装箱，适用于轻型物品' },
    { value: '盖板', description: '用于包装顶部覆盖的盖板' }
  ]
  
  let successCount = 0
  let errorMessages = []
  
  for (const method of defaultMethods) {
    try {
      const formData = {
        key: `packaging_method_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
        value: method.value,
        description: method.description,
        setting_type: 'PACKAGING_METHOD'
      }
      
      console.log('尝试创建包装方式:', formData)
      await settingsApi.createSetting(formData)
      successCount++
      
    } catch (error) {
      console.error(`创建包装方式 "${method.value}" 失败:`, error)
      errorMessages.push(`${method.value}: ${error.response?.data?.detail || error.message}`)
    }
  }
  
  if (successCount > 0) {
    ElMessage.success(`成功创建 ${successCount} 个包装方式`)
    await loadPackagingMethods()
  }
  
  if (errorMessages.length > 0) {
    console.error('创建包装方式错误:', errorMessages)
    ElMessage.error(`部分创建失败: ${errorMessages.length} 个错误`)
  }
  
  if (successCount === 0) {
    ElMessage.error('初始化包装方式完全失败，请检查后端服务或手动添加')
  }
}

const initializeDefaultSuppliers = async () => {
  if (!apiAvailable.value) {
    ElMessage.warning('包装设置服务不可用，无法初始化默认包装供方')
    return
  }
  const defaultSuppliers = [
    { value: '厂内装箱', description: '工厂内部装箱服务' },
    { value: '封闭装箱', description: '密封式装箱服务' }
  ]
  
  let successCount = 0
  let errorMessages = []
  
  for (const supplier of defaultSuppliers) {
    try {
      const formData = {
        key: `packaging_supplier_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
        value: supplier.value,
        description: supplier.description,
        setting_type: 'PACKAGING_SUPPLIER'
      }
      
      console.log('尝试创建包装供方:', formData)
      await settingsApi.createSetting(formData)
      successCount++
      
    } catch (error) {
      console.error(`创建包装供方 "${supplier.value}" 失败:`, error)
      errorMessages.push(`${supplier.value}: ${error.response?.data?.detail || error.message}`)
    }
  }
  
  if (successCount > 0) {
    ElMessage.success(`成功创建 ${successCount} 个包装供方`)
    await loadPackagingSuppliers()
  }
  
  if (errorMessages.length > 0) {
    console.error('创建包装供方错误:', errorMessages)
    ElMessage.error(`部分创建失败: ${errorMessages.length} 个错误`)
  }
  
  if (successCount === 0) {
    ElMessage.error('初始化包装供方完全失败，请检查后端服务或手动添加')
  }
}


// 暴露给父组件的方法
const refreshData = async () => {
  console.log('PackagingSettings: 刷新数据')
  await Promise.all([
    loadPackagingMethods(),
    loadPackagingSuppliers()
  ])
}

// 一键初始化所有数据
const initializeAllData = async () => {
  ElMessage.info('开始初始化包装设置数据...')

  try {
    // 先初始化包装方式
    await initializeDefaultMethods()

    // 等待一秒，避免时间戳冲突
    await new Promise(resolve => setTimeout(resolve, 1000))

    // 再初始化包装供方
    await initializeDefaultSuppliers()

    // 刷新数据
    await refreshData()

    ElMessage.success('所有包装设置数据初始化完成！')

  } catch (error) {
    console.error('初始化数据失败:', error)
    ElMessage.error('初始化数据失败，请查看控制台错误信息')
  }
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
.packaging-settings {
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

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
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