<template>
  <div class="container-sort-rules">
    <div class="section-header">
      <h3>箱件排序规则</h3>
      <p class="section-description">
        通过拖拽调整箱件模块代码的排序优先级，越靠前的模块代码在装箱方案中显示越靠前
      </p>
    </div>
    
    <!-- 排序规则列表 -->
    <div class="sort-rules-container">
      <div class="rules-header">
        <span class="order-col">#</span>
        <span class="prefix-col">模块代码</span>
        <span class="name-col">名称</span>
        <span class="description-col">描述</span>
        <span class="action-col">操作</span>
      </div>
      
      <div v-if="loading" class="loading-state" v-loading="loading">
        加载中...
      </div>
      
      <Draggable 
        v-else
        v-model="sortableRules" 
        @change="handleSortChange"
        item-key="id"
        class="rules-list"
        :animation="200"
        ghost-class="ghost-item"
        chosen-class="chosen-item"
      >
        <template #item="{ element: rule, index }">
          <div class="rule-row">
            <span class="order-col">{{ index + 1 }}</span>
            <span class="prefix-col">
              <el-tag type="primary" size="small">{{ rule.prefix }}</el-tag>
            </span>
            <span class="name-col">{{ rule.name }}</span>
            <span class="description-col">{{ rule.description || '无描述' }}</span>
            <span class="action-col">
              <el-icon class="drag-handle"><Rank /></el-icon>
            </span>
          </div>
        </template>
      </Draggable>
      
      <div v-if="!loading && sortableRules.length === 0" class="empty-state">
        <el-empty description="暂无排序规则">
          <el-button type="primary" @click="initializeRules">初始化默认规则</el-button>
        </el-empty>
      </div>
    </div>
    
    <!-- 操作按钮 -->
    <div class="action-buttons" v-if="sortableRules.length > 0">
      <el-button @click="resetToDefault">重置为默认顺序</el-button>
      <el-button type="primary" @click="saveChanges" :loading="saving">
        <el-icon><Check /></el-icon>
        保存排序
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Check, Rank } from '@element-plus/icons-vue'
import Draggable from 'vuedraggable'
import { containerPrefixApi } from '@/api/container-prefixes'

// 响应式数据
const sortableRules = ref([])
const loading = ref(false)
const saving = ref(false)

// 定义事件发射器
const emit = defineEmits(['rules-updated'])

// 计算属性
const hasChanges = computed(() => {
  // 检查是否有未保存的更改
  return sortableRules.value.some((rule, index) => rule.sort_order !== index)
})

// 方法
const loadSortRules = async () => {
  loading.value = true
  try {
    const response = await containerPrefixApi.getContainerPrefixes()
    sortableRules.value = (response.data || []).sort((a, b) => a.sort_order - b.sort_order)
    console.log('加载的排序规则:', sortableRules.value)
  } catch (error) {
    console.error('加载排序规则失败:', error)
    ElMessage.error('加载排序规则失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    loading.value = false
  }
}

const handleSortChange = () => {
  // 拖拽完成后更新排序
  sortableRules.value.forEach((rule, index) => {
    rule.sort_order = index
  })
}

const saveChanges = async () => {
  saving.value = true
  try {
    // 准备排序数据
    const sortData = {
      prefixes: sortableRules.value.map((rule, index) => ({
        id: rule.id,
        sort_order: index
      }))
    }
    
    // 更新排序
    console.log('发送排序数据:', sortData)
    console.log('排序数据JSON:', JSON.stringify(sortData, null, 2))
    console.log('前缀列表详情:', sortData.prefixes.map(p => ({ id: p.id, sort_order: p.sort_order, type_id: typeof p.id, type_order: typeof p.sort_order })))
    await containerPrefixApi.updateContainerPrefixSort(sortData)
    
    // 同步到全局排序规则
    await containerPrefixApi.syncContainerSortRule()
    
    ElMessage.success('排序规则保存成功')
    
    // 通知其他组件更新
    emit('rules-updated', 'sort-rules')
  } catch (error) {
    console.error('保存排序规则失败:', error)
    ElMessage.error('保存失败: ' + (error.response?.data?.detail || error.message))
    // 重新加载以恢复原状态
    await loadSortRules()
  } finally {
    saving.value = false
  }
}

const resetToDefault = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要重置为默认排序吗？这将按照前缀的字母顺序重新排列。',
      '重置排序',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    // 重新加载数据
    await loadSortRules()
    ElMessage.success('已重置为默认排序')
  } catch {
    // 用户取消
  }
}

const initializeRules = async () => {
  try {
    // 这里可以调用初始化API或重新加载
    await loadSortRules()
  } catch (error) {
    ElMessage.error('初始化失败')
  }
}

// 暴露给父组件的方法
const refreshData = async () => {
  console.log('ContainerSortRules: 刷新数据')
  await loadSortRules()
}

// 暴露方法给父组件使用
defineExpose({
  refreshData
})

// 生命周期
onMounted(() => {
  loadSortRules()
})
</script>

<style scoped>
.container-sort-rules {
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

.sort-rules-container {
  background: white;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  overflow: hidden;
}

.rules-header {
  display: grid;
  grid-template-columns: 50px 100px 150px 1fr 80px;
  gap: 16px;
  padding: 12px 16px;
  background: #f5f7fa;
  border-bottom: 1px solid #e4e7ed;
  font-weight: 600;
  color: #303133;
  font-size: 14px;
}

.rules-list {
  min-height: 200px;
}

.rule-row {
  display: grid;
  grid-template-columns: 50px 100px 150px 1fr 80px;
  gap: 16px;
  padding: 12px 16px;
  border-bottom: 1px solid #f0f0f0;
  align-items: center;
  cursor: move;
  transition: all 0.3s ease;
}

.rule-row:hover {
  background: #f8f9fc;
}

.rule-row:last-child {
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
  justify-content: center;
}

.drag-handle {
  color: #c0c4cc;
  cursor: grab;
  font-size: 18px;
}

.drag-handle:hover {
  color: #409eff;
}

.drag-handle:active {
  cursor: grabbing;
}

.ghost-item {
  opacity: 0.5;
  background: #f0f9ff;
}

.chosen-item {
  background: #e6f7ff;
  transform: rotate(2deg);
}

.loading-state {
  padding: 40px;
  text-align: center;
}

.empty-state {
  padding: 40px;
  text-align: center;
}

.action-buttons {
  margin-top: 20px;
  display: flex;
  gap: 12px;
  justify-content: flex-end;
}

@media (max-width: 768px) {
  .rules-header,
  .rule-row {
    grid-template-columns: 40px 80px 120px 1fr 60px;
    gap: 8px;
    padding: 8px 12px;
    font-size: 13px;
  }
}
</style>