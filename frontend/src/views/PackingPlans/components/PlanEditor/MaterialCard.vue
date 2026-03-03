<template>
  <div
    class="material-card"
    :class="{
      'expanded': isExpanded,
      'readonly': isReadonly,
      'assigned': material.assigned_quantity > 0,
      'highlighted': isHighlighted,
      'selected': isSelected,
      'disabled': isFullyAssigned
    }"
    :draggable="!isReadonly && !isSelected && !isFullyAssigned"
    @dragstart="handleDragStart"
    @click="handleClick"
  >
    <!-- Compact View (Always Visible) -->
    <div class="compact-view">
      <!-- Checkbox for multi-select -->
      <div v-if="isSelectable && !isReadonly" class="checkbox-wrapper" @click.stop>
        <el-tooltip
          v-if="isFullyAssigned"
          content="该物料已全部分配完成，无法再次分配"
          placement="top"
        >
          <el-checkbox
            :model-value="isSelected"
            :disabled="isFullyAssigned"
            size="large"
          />
        </el-tooltip>
        <el-checkbox
          v-else
          :model-value="isSelected"
          :disabled="isFullyAssigned"
          @change="handleSelectionChange"
          size="large"
        />
      </div>

      <div class="material-primary">
        <span class="material-code">{{ material.part_drawing || '-' }}</span>
        <span class="material-name" :title="material.description">
          {{ material.description }}
        </span>
      </div>

      <div class="material-secondary">
        <span v-if="material.component_drawing" class="drawing-label" title="组件图号">
          {{ material.component_drawing }}
        </span>
        <!-- 备注显示 -->
        <el-tooltip
          v-if="material.notes"
          :content="material.notes"
          placement="top"
          :show-after="300"
        >
          <span class="notes-badge" :title="material.notes">
            {{ truncatedNotes }}
          </span>
        </el-tooltip>
      </div>

      <div class="material-meta">
        <span class="quantity-badge" :class="getQuantityStatus()">
          {{ material.assigned_quantity || 0 }} / {{ material.quantity || material.total_quantity }}
        </span>
        <span v-if="material.unit" class="unit-badge">{{ material.unit }}</span>
        <!-- 详情图标提示 -->
        <el-tooltip v-if="hasDetails" content="点击查看详细信息" placement="top">
          <el-icon class="info-icon">
            <InfoFilled />
          </el-icon>
        </el-tooltip>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, inject } from 'vue'
import { InfoFilled, Plus } from '@element-plus/icons-vue'

const props = defineProps({
  material: {
    type: Object,
    required: true
  },
  isReadonly: {
    type: Boolean,
    default: false
  },
  isHighlighted: {
    type: Boolean,
    default: false
  },
  isExpanded: {
    type: Boolean,
    default: false
  },
  isSelectable: {
    type: Boolean,
    default: false
  },
  isSelected: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['drag-start', 'click', 'locate-container', 'quick-assign', 'selection-change'])

// 注入containers和allMaterialAssignments
const containers = inject('containers', ref([]))
const allMaterialAssignments = inject('allMaterialAssignments', ref([]))

// Computed
const hasDetails = computed(() => {
  return props.material.category ||
         props.material.specification ||
         props.material.notes ||
         assignedContainers.value.length > 0
})

// 计算该物料的所有分配
const materialAssignments = computed(() => {
  return allMaterialAssignments.value.filter(
    a => a.material_id === props.material.id
  )
})

// 关联的箱子信息（包含箱子对象和分配数量）
const assignedContainers = computed(() => {
  return materialAssignments.value.map(assignment => {
    const container = containers.value.find(c => c.id === assignment.container_id)
    return {
      id: assignment.container_id,
      container_code: container?.container_code || '未知箱号',
      container_name: container?.container_name || '',
      packed_quantity: assignment.packed_quantity || 0,
      assignment
    }
  }).filter(item => item.id) // 过滤掉无效的
})

// 未分配数量
const unassignedQuantity = computed(() => {
  const total = props.material.quantity || props.material.total_quantity || 0
  const assigned = props.material.assigned_quantity || 0
  return Math.max(0, total - assigned)
})

// 是否已全部分配完成
const isFullyAssigned = computed(() => {
  return unassignedQuantity.value === 0
})

// 截断的备注（最多显示10个字符）
const truncatedNotes = computed(() => {
  const notes = props.material.notes || ''
  if (notes.length <= 10) return notes
  return notes.substring(0, 10) + '...'
})

// Methods
const getQuantityStatus = () => {
  const assigned = props.material.assigned_quantity || 0
  const total = props.material.quantity || 0

  if (assigned === 0) return 'unassigned'
  if (assigned < total) return 'partial'
  return 'complete'
}

const handleDragStart = (event) => {
  if (props.isReadonly) {
    event.preventDefault()
    return
  }

  event.dataTransfer.effectAllowed = 'move'
  event.dataTransfer.setData('application/json', JSON.stringify(props.material))
  emit('drag-start', props.material)
}

const handleClick = () => {
  // 展开状态由父组件控制，这里只需要emit事件
  emit('click', props.material)
}

const handleLocateContainer = (containerId) => {
  emit('locate-container', containerId, props.material)
}

const handleQuickAssign = () => {
  console.log('🚀 [快速分配] 触发快速分配:', props.material)
  emit('quick-assign', props.material)
}

const handleSelectionChange = (value) => {
  console.log('☑️ [多选] 物料选择状态变化:', props.material.material_code, value)
  emit('selection-change', props.material, value)
}
</script>

<style scoped>
.material-card {
  height: 56px; /* 增加高度以容纳更多信息 */
  padding: 8px 12px;
  border-bottom: 1px solid #ebeef5;
  cursor: pointer;
  transition: all 0.2s ease;
  background: white;
}

.material-card:hover {
  background: #f5f7fa;
}

.material-card.expanded {
  height: auto;
  background: #f9fafc;
}

.material-card.readonly {
  cursor: default;
}

.material-card.selected {
  background: #ecf5ff;
  border-left: 3px solid #409eff;
}

.material-card.selected:hover {
  background: #e1f0ff;
}

/* 已完全分配的物料：仅禁用拖拽，保持可点击查看分配详情 */
.material-card.disabled {
  /* 移除 opacity 和 cursor: not-allowed，保持可点击性 */
  background: #f0f9ff; /* 使用蓝色背景表示已完成，但仍可交互 */
  border-left: 2px solid #67c23a; /* 绿色边框表示完成状态 */
}

.material-card.disabled:hover {
  background: #e6f4ff; /* 悬停时颜色略深，表示可点击 */
}

/* 禁用状态下的文字颜色正常显示，表示可读可点击 */
.material-card.disabled .material-code {
  color: #303133; /* 保持正常文字颜色 */
}

.material-card.disabled .material-name {
  color: #606266; /* 保持正常文字颜色 */
}

.material-card[draggable="true"] {
  cursor: move;
}

.compact-view {
  display: flex;
  justify-content: space-between;
  align-items: center;
  min-height: 40px;
  gap: 12px;
}

.checkbox-wrapper {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  padding-right: 8px;
}

.material-primary {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.material-code {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  flex-shrink: 0;
}

.material-name {
  font-size: 12px;
  color: #606266;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.material-secondary {
  flex: 0 0 auto;
  display: flex;
  align-items: center;
  gap: 8px;
}

.material-drawings {
  display: flex;
  gap: 8px;
}

.drawing-label {
  font-size: 11px;
  color: #909399;
  background: #f4f4f5;
  padding: 2px 6px;
  border-radius: 3px;
  white-space: nowrap;
}

.notes-badge {
  font-size: 11px;
  color: #409eff;
  background: #ecf5ff;
  padding: 2px 6px;
  border-radius: 3px;
  white-space: nowrap;
  max-width: 100px;
  overflow: hidden;
  text-overflow: ellipsis;
  cursor: help;
}

.unit-badge {
  font-size: 11px;
  color: #67c23a;
  background: #f0f9ff;
  padding: 2px 6px;
  border-radius: 3px;
  font-weight: 500;
}

.material-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.quantity-badge {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 500;
}

.quantity-badge.unassigned {
  background: #f4f4f5;
  color: #909399;
}

.quantity-badge.partial {
  background: #fdf6ec;
  color: #e6a23c;
}

.quantity-badge.complete {
  background: #f0f9ff;
  color: #67c23a;
}

.expand-icon {
  font-size: 14px;
  color: #909399;
  transition: transform 0.2s ease;
}

.expand-icon.rotated {
  transform: rotate(90deg);
}

.info-icon {
  font-size: 16px;
  color: #409eff;
  cursor: pointer;
  transition: color 0.2s ease;
}

.info-icon:hover {
  color: #66b1ff;
}

/* Expanded View */
.expanded-view {
  padding-top: 12px;
  margin-top: 8px;
  border-top: 1px solid #ebeef5;
}

/* 快速分配按钮区域 */
.quick-assign-section {
  margin-bottom: 12px;
  padding: 8px 12px;
  background: #f0f9ff;
  border-radius: 4px;
  border: 1px dashed #409eff;
}

.quick-assign-section .el-button {
  width: 100%;
}

.detail-row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 8px;
  font-size: 12px;
}

.detail-row:last-child {
  margin-bottom: 0;
}

.detail-row .label {
  color: #909399;
  font-weight: 500;
  flex-shrink: 0;
  min-width: 70px;
}

.detail-row .value {
  color: #606266;
  flex: 1;
}

/* 分配详情 Section */
.assignment-section {
  flex-direction: column;
  align-items: flex-start;
}

.assignment-section .label {
  margin-bottom: 8px;
}

.assignment-details {
  width: 100%;
}

.assigned-containers {
  display: flex;
  flex-direction: column;
}

.container-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  margin-bottom: 6px;
  background: white;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  transition: all 0.2s;
  cursor: pointer; /* 整个项可点击 */
}

.container-item:last-child {
  margin-bottom: 0;
}

.container-item:hover {
  background: #f5f7fa;
  border-color: #409eff;
  transform: translateX(2px); /* 悬停时轻微右移，增强可点击感 */
}

.container-item-info {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
}

.container-code {
  font-size: 13px;
  font-weight: 600;
  color: #303133;
}

.container-name {
  font-size: 12px;
  color: #606266;
}

.container-quantity {
  font-size: 12px;
  color: #409eff;
  background: #ecf5ff;
  padding: 2px 8px;
  border-radius: 3px;
  font-weight: 500;
}

/* Expand transition */
.expand-enter-active,
.expand-leave-active {
  transition: all 0.2s ease;
  max-height: 300px;
  overflow: hidden;
}

.expand-enter-from,
.expand-leave-to {
  max-height: 0;
  opacity: 0;
}

/* Highlighted state (反向定位高亮) */
.material-card.highlighted {
  animation: highlight-pulse 1s ease-in-out 3;
  border: 2px solid #409eff;
  box-shadow: 0 0 12px rgba(64, 158, 255, 0.3);
}

@keyframes highlight-pulse {
  0%, 100% {
    background: white;
    box-shadow: 0 0 0 rgba(64, 158, 255, 0);
  }
  50% {
    background: #ecf5ff;
    box-shadow: 0 0 12px rgba(64, 158, 255, 0.5);
  }
}
</style>
