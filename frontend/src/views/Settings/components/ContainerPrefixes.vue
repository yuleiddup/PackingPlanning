<template>
  <div class="container-prefixes">
    <div class="section-header">
      <h3>箱件模块代码管理</h3>
      <p class="section-description">
        管理箱件编号模块代码（如 ZJ、YMJ、WJ 等），支持拖拽调整显示顺序
      </p>
      <div class="header-actions">
        <el-button type="primary" @click="showCreateDialog = true">
          <el-icon><Plus /></el-icon>
          添加模块代码
        </el-button>
        <el-button @click="syncSortRule" :loading="syncing">
          <el-icon><Refresh /></el-icon>
          同步排序规则
        </el-button>
      </div>
    </div>

    <!-- 模块代码列表 -->
    <div class="prefixes-container">
      <div v-if="loading" class="loading-state" v-loading="loading">
        加载中...
      </div>
      
      <div v-else-if="prefixes.length === 0" class="empty-state">
        <el-empty description="暂无箱件模块代码">
          <el-button type="primary" @click="showCreateDialog = true">添加模块代码</el-button>
        </el-empty>
      </div>
      
      <div v-else class="prefixes-table">
        <div class="table-header">
          <span class="order-col">#</span>
          <span class="prefix-col">模块代码</span>
          <span class="name-col">名称</span>
          <span class="description-col">描述</span>
          <span class="action-col">操作</span>
        </div>
        
        <Draggable 
          v-model="prefixes" 
          @change="handleDragEnd"
          item-key="id"
          class="table-body"
          :animation="200"
          ghost-class="ghost-row"
          chosen-class="chosen-row"
        >
          <template #item="{ element: prefix, index }">
            <div class="table-row">
              <span class="order-col">{{ index + 1 }}</span>
              <span class="prefix-col">
                <el-tag type="primary" size="small">{{ prefix.prefix }}</el-tag>
              </span>
              <span class="name-col">{{ prefix.name }}</span>
              <span class="description-col">{{ prefix.description || '无描述' }}</span>
              <span class="action-col">
                <el-button size="small" @click="editPrefix(prefix)">
                  <el-icon><Edit /></el-icon>
                </el-button>
                <el-button 
                  size="small" 
                  type="danger" 
                  @click="deletePrefix(prefix)"
                >
                  <el-icon><Delete /></el-icon>
                </el-button>
                <el-icon class="drag-handle"><Rank /></el-icon>
              </span>
            </div>
          </template>
        </Draggable>
      </div>
    </div>

    <!-- 创建/编辑对话框 -->
    <el-dialog
      v-model="showCreateDialog"
      :title="dialogTitle"
      width="500px"
      @close="resetForm"
    >
      <el-form
        ref="formRef"
        :model="form"
        :rules="formRules"
        label-width="100px"
      >
        <el-form-item label="模块代码" prop="prefix">
          <el-input
            v-model="form.prefix"
            placeholder="如：ZJ、YMJ、WJ"
            :disabled="isEditing"
            style="text-transform: uppercase"
          />
          <div class="form-tip">
            模块代码将自动转为大写，建议使用2-4个字母
          </div>
        </el-form-item>

        <el-form-item label="名称" prop="name">
          <el-input
            v-model="form.name"
            placeholder="如：主机、油门机、外协件"
          />
        </el-form-item>
        
        <el-form-item label="描述" prop="description">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="3"
            placeholder="详细描述这个模块代码的用途和含义"
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="submitForm" :loading="submitting">
          {{ submitButtonText }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Edit, Delete, Refresh, Rank } from '@element-plus/icons-vue'
import Draggable from 'vuedraggable'
import { containerPrefixApi } from '@/api/container-prefixes'

// 响应式数据
const prefixes = ref([])
const loading = ref(false)
const syncing = ref(false)
const showCreateDialog = ref(false)
const isEditing = ref(false)
const submitting = ref(false)
const isDragging = ref(false)
const formRef = ref()

// 定义事件发射器
const emit = defineEmits(['rules-updated'])

// 表单数据
const form = reactive({
  prefix: '',
  name: '',
  description: ''
})

// 编辑中的模块代码ID
const editingId = ref(null)

// 计算属性
const dialogTitle = computed(() => {
  return isEditing.value ? '编辑箱件模块代码' : '添加箱件模块代码'
})

const submitButtonText = computed(() => {
  return isEditing.value ? '更新' : '创建'
})

// 表单验证规则
const formRules = {
  prefix: [
    { required: true, message: '请输入模块代码', trigger: 'blur' },
    { min: 1, max: 10, message: '模块代码长度应在1-10个字符之间', trigger: 'blur' },
    { pattern: /^[A-Za-z]+$/, message: '模块代码只能包含字母', trigger: 'blur' }
  ],
  name: [
    { required: true, message: '请输入名称', trigger: 'blur' },
    { min: 1, max: 100, message: '名称长度应在1-100个字符之间', trigger: 'blur' }
  ]
}

// 方法
const loadPrefixes = async () => {
  loading.value = true
  try {
    const response = await containerPrefixApi.getContainerPrefixes()
    prefixes.value = response.data || []
  } catch (error) {
    console.error('加载箱件模块代码失败:', error)
    let errorMessage = '未知错误'
    if (error.response?.data?.detail) {
      errorMessage = error.response.data.detail
    } else if (error.message) {
      errorMessage = error.message
    } else if (typeof error === 'string') {
      errorMessage = error
    } else {
      errorMessage = '网络请求失败'
    }
    ElMessage.error('加载箱件模块代码失败: ' + errorMessage)
  } finally {
    loading.value = false
  }
}

const editPrefix = (prefix) => {
  isEditing.value = true
  editingId.value = prefix.id
  form.prefix = prefix.prefix
  form.name = prefix.name
  form.description = prefix.description || ''
  showCreateDialog.value = true
}

const deletePrefix = async (prefix) => {
  try {
    const message = `确定要删除模块代码 ${prefix.prefix} - ${prefix.name} 吗？

删除后相关的箱件编码规则可能受到影响。`
    
    await ElMessageBox.confirm(
      message,
      '确认删除',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await containerPrefixApi.deleteContainerPrefix(prefix.id)
    ElMessage.success('删除成功')
    await loadPrefixes()
    
    // 通知其他组件更新
    emit('rules-updated', 'container-prefixes')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除箱件模块代码失败:', error)
      ElMessage.error('删除失败: ' + (error.response?.data?.detail || error.message))
    }
  }
}

const submitForm = async () => {
  if (!formRef.value) return
  
  try {
    await formRef.value.validate()
    submitting.value = true
    
    const formData = {
      prefix: form.prefix.toUpperCase(),
      name: form.name,
      description: form.description || undefined
    }
    
    if (isEditing.value) {
      await containerPrefixApi.updateContainerPrefix(editingId.value, formData)
      ElMessage.success('更新成功')
    } else {
      await containerPrefixApi.createContainerPrefix(formData)
      ElMessage.success('创建成功')
    }
    
    showCreateDialog.value = false
    await loadPrefixes()
    
    // 通知其他组件更新
    emit('rules-updated', 'container-prefixes')
  } catch (error) {
    console.error('提交表单失败:', error)
    ElMessage.error('操作失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    submitting.value = false
  }
}

const resetForm = () => {
  form.prefix = ''
  form.name = ''
  form.description = ''
  isEditing.value = false
  editingId.value = null
  if (formRef.value) {
    formRef.value.resetFields()
  }
}

const handleDragEnd = async () => {
  isDragging.value = false
  
  try {
    console.log('开始更新排序，当前模块代码数据:', prefixes.value)

    // 更新所有模块代码的排序
    const sortData = {
      prefixes: prefixes.value.map((prefix, index) => ({
        id: prefix.id,
        sort_order: index
      }))
    }
    
    console.log('发送排序数据:', sortData)
    console.log('模块代码数量:', prefixes.value.length)

    // 验证数据
    if (!sortData.prefixes || sortData.prefixes.length === 0) {
      throw new Error('没有可排序的模块代码数据')
    }

    // 验证每个模块代码都有有效的id
    for (let i = 0; i < sortData.prefixes.length; i++) {
      const prefix = sortData.prefixes[i]
      if (!prefix.id || typeof prefix.sort_order !== 'number') {
        console.error(`模块代码数据无效[${i}]:`, prefix)
        throw new Error(`模块代码数据无效[${i}]: id=${prefix.id}, sort_order=${prefix.sort_order} (类型: ${typeof prefix.sort_order})`)
      }
      if (prefix.id <= 0) {
        console.error(`模块代码ID无效[${i}]:`, prefix)
        throw new Error(`模块代码ID无效[${i}]: ${prefix.id}`)
      }
      if (prefix.sort_order < 0) {
        console.error(`排序值无效[${i}]:`, prefix)
        throw new Error(`排序值无效[${i}]: ${prefix.sort_order}`)
      }
    }
    
    console.log('开始调用API更新排序...')
    const response = await containerPrefixApi.updateContainerPrefixSort(sortData)
    console.log('排序API响应:', response)
    
    ElMessage.success('排序更新成功')
    
    // 自动同步排序规则
    console.log('开始同步排序规则...')
    await syncSortRule()
    
    // 通知其他组件更新
    emit('rules-updated', 'container-prefixes')
  } catch (error) {
    console.error('更新排序失败:', error)
    console.error('错误详情:', {
      response: error.response,
      responseData: error.response?.data,
      responseStatus: error.response?.status,
      responseStatusText: error.response?.statusText,
      responseHeaders: error.response?.headers,
      message: error.message,
      stack: error.stack
    })
    
    let errorMessage = '未知错误'
    if (error.response?.data?.detail) {
      errorMessage = error.response.data.detail
      // 如果是验证错误，尝试解析更详细的信息
      if (Array.isArray(error.response.data.detail)) {
        errorMessage = error.response.data.detail.map(err => 
          `${err.loc?.join('.')}${err.loc ? ': ' : ''}${err.msg}`
        ).join('; ')
      }
    } else if (error.response?.data?.message) {
      errorMessage = error.response.data.message
    } else if (error.response?.data) {
      // 尝试获取更多错误信息
      console.log('完整错误响应数据:', error.response.data)
      errorMessage = JSON.stringify(error.response.data)
    } else if (error.message) {
      errorMessage = error.message
    } else if (typeof error === 'string') {
      errorMessage = error
    } else if (error.response?.status) {
      errorMessage = `HTTP ${error.response.status}: ${error.response.statusText || '请求失败'}`
    } else {
      // 避免显示 [object Object]
      errorMessage = `网络请求失败 (${error.toString()})`
    }
    
    ElMessage.error('更新排序失败: ' + errorMessage)
    // 重新加载以恢复原状态
    await loadPrefixes()
  }
}

const syncSortRule = async () => {
  syncing.value = true
  try {
    const response = await containerPrefixApi.syncContainerSortRule()
    ElMessage.success(`排序规则同步成功！当前模式: ${response.data.pattern}`)
  } catch (error) {
    console.error('同步排序规则失败:', error)
    let errorMessage = '未知错误'
    if (error.response?.data?.detail) {
      errorMessage = error.response.data.detail
    } else if (error.message) {
      errorMessage = error.message
    } else if (typeof error === 'string') {
      errorMessage = error
    } else {
      errorMessage = '网络请求失败'
    }
    ElMessage.error('同步失败: ' + errorMessage)
  } finally {
    syncing.value = false
  }
}

// 暴露给父组件的方法
const refreshData = async () => {
  console.log('ContainerPrefixes: 刷新数据')
  await loadPrefixes()
}

// 暴露方法给父组件使用
defineExpose({
  refreshData
})

// 生命周期
onMounted(() => {
  loadPrefixes()
})
</script>

<style scoped>
.container-prefixes {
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

.header-actions {
  display: flex;
  gap: 12px;
}

.prefixes-container {
  background: white;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  overflow: hidden;
}

.loading-state,
.empty-state {
  padding: 40px;
  text-align: center;
}

.prefixes-table {
  width: 100%;
}

.table-header {
  display: grid;
  grid-template-columns: 50px 100px 150px 1fr 200px;
  gap: 16px;
  padding: 12px 16px;
  background: #f5f7fa;
  border-bottom: 1px solid #e4e7ed;
  font-weight: 600;
  color: #303133;
  font-size: 14px;
}

.table-body {
  min-height: 200px;
}

.table-row {
  display: grid;
  grid-template-columns: 50px 100px 150px 1fr 200px;
  gap: 16px;
  padding: 12px 16px;
  border-bottom: 1px solid #f0f0f0;
  align-items: center;
  cursor: move;
  transition: all 0.3s ease;
}

.table-row:hover {
  background: #f8f9fc;
}

.table-row:last-child {
  border-bottom: none;
}

.order-col {
  font-weight: 600;
  color: #909399;
}

.prefix-col {
  display: flex;
  align-items: center;
}

.name-col {
  font-weight: 500;
  color: #303133;
}

.description-col {
  color: #606266;
  font-size: 13px;
}

.action-col {
  display: flex;
  align-items: center;
  gap: 8px;
}

.drag-handle {
  color: #c0c4cc;
  cursor: grab;
  font-size: 18px;
  margin-left: 8px;
}

.drag-handle:hover {
  color: #409eff;
}

.drag-handle:active {
  cursor: grabbing;
}

.ghost-row {
  opacity: 0.5;
  background: #f0f9ff;
}

.chosen-row {
  background: #e6f7ff;
  transform: rotate(1deg);
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}
</style>