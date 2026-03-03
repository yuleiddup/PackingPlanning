<template>
  <div
    class="container-node"
    :class="{
      'readonly': isReadonly,
      'has-materials': hasMaterials,
      'expanded': isExpanded,
      'drop-target': isDragOver,
      'highlighted': isHighlighted,
      'multi-select': multiSelectMode,
      'selected': isSelected,
      'active': isActive,
      'material-multi-select': materialMultiSelectMode && !multiSelectMode
    }"
    :data-container-id="container.id"
    @contextmenu="handleContextMenu"
  >
    <!-- Container Info (Clickable Header) -->
    <div
      class="container-info"
      @drop.prevent="handleDrop"
      @dragover.prevent="handleDragOver"
      @dragleave="handleDragLeave"
      @click="handleContainerClick"
    >
      <div class="container-primary">
        <!-- Container multi-select checkbox -->
        <el-checkbox
          v-if="multiSelectMode"
          :model-value="isSelected"
          @click.stop
          @change="handleCheckboxChange"
          class="select-checkbox"
        />

        <!-- Material multi-select radio (for batch assign target) -->
        <div
          v-if="materialMultiSelectMode && !multiSelectMode"
          class="batch-assign-selector"
          @click.stop="handleRadioClick"
          :title="isActive ? '点击取消选中' : '点击选中此箱件'"
        >
          <div class="selector-circle" :class="{ 'active': isActive }">
            <el-icon v-if="isActive" class="check-icon"><Check /></el-icon>
          </div>
        </div>

        <!-- 展开/折叠图标 - 在物料多选模式下点击此处可展开/折叠 -->
        <el-icon
          class="expand-icon"
          :class="{ 'rotated': isExpanded, 'clickable': materialMultiSelectMode && hasMaterials }"
          v-if="hasMaterials"
          @click.stop="handleExpandIconClick"
          :title="materialMultiSelectMode ? (isExpanded ? '点击折叠' : '点击展开') : ''"
        >
          <ArrowRight />
        </el-icon>
        <el-icon class="container-icon">
          <Box />
        </el-icon>
        <span class="container-code">{{ container.container_code || '未编号' }}</span>
        <el-tooltip
          v-if="isFrozen"
          content="箱号已冻结，重编号时不会变更"
          placement="top"
          :show-after="300"
        >
          <el-icon class="frozen-icon">
            <Lock />
          </el-icon>
        </el-tooltip>
        <span class="container-name" v-if="container.container_name" :title="container.container_name">
          {{ container.container_name }}
        </span>
      </div>

      <div class="container-meta">
        <el-tag
          v-if="materialCount > 0"
          size="small"
          type="success"
          class="material-count-tag"
        >
          {{ materialCount }} 项物料
        </el-tag>
        <span v-if="container.weight" class="weight-info">
          {{ container.weight }}kg
        </span>
      </div>
    </div>

    <!-- Materials List (Expanded View) -->
    <transition name="expand">
      <div v-if="isExpanded && hasMaterials" class="materials-list">
        <div
          v-for="assignment in container.material_assignments"
          :key="assignment.id || assignment.assignment_id"
          class="material-item"
          :class="{ 'material-highlighted': isMaterialHighlighted(assignment) }"
          :data-material-id="assignment.material_id || assignment.material?.id"
          @click.stop="handleMaterialClick(assignment)"
          @contextmenu.stop.prevent
        >
          <div class="material-item-info">
            <span class="material-code">{{ getMaterialCode(assignment) }}</span>
            <span class="material-name">{{ getMaterialName(assignment) }}</span>
            <span class="material-quantity">x{{ assignment.packed_quantity }}</span>
          </div>
          <div class="material-item-actions" v-if="!isReadonly">
            <el-button
              size="small"
              type="danger"
              text
              :icon="Delete"
              @click.stop="handleRemoveMaterial(assignment)"
              title="移除此物料"
            >
              移除
            </el-button>
          </div>
        </div>
      </div>
    </transition>

    <!-- Drop Indicator -->
    <div v-if="isDragOver && !isReadonly" class="drop-indicator">
      <el-icon><Plus /></el-icon>
      <span>放置物料到此箱件</span>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { Box, Plus, ArrowRight, Delete, Check, Lock } from '@element-plus/icons-vue'

const props = defineProps({
  container: {
    type: Object,
    required: true
  },
  isReadonly: {
    type: Boolean,
    default: false
  },
  multiSelectMode: {
    type: Boolean,
    default: false
  },
  isSelected: {
    type: Boolean,
    default: false
  },
  isHighlighted: {
    type: Boolean,
    default: false
  },
  highlightedMaterialId: {
    type: Number,
    default: null
  },
  forceExpanded: {
    type: Boolean,
    default: false
  },
  isActive: {
    type: Boolean,
    default: false
  },
  materialMultiSelectMode: {
    type: Boolean,
    default: false
  },
  isFrozen: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['drop', 'context-menu', 'click', 'toggle-expand', 'toggle-select', 'remove-material', 'material-click'])

// Debug: Watch for materialMultiSelectMode changes
watch(() => props.materialMultiSelectMode, (newVal) => {
  console.log('[ContainerNode] materialMultiSelectMode changed:', newVal, 'container:', props.container.container_code)
}, { immediate: true })

watch(() => props.multiSelectMode, (newVal) => {
  console.log('[ContainerNode] multiSelectMode changed:', newVal, 'container:', props.container.container_code)
}, { immediate: true })

// State
const isDragOver = ref(false)

// 计算展开状态：完全由父组件的 forceExpanded 控制
const isExpanded = computed(() => props.forceExpanded)

// Computed
const hasMaterials = computed(() => {
  return props.container.material_assignments &&
         props.container.material_assignments.length > 0
})

const materialCount = computed(() => {
  return props.container.material_assignments?.length || 0
})

// Helper methods
const getMaterialCode = (assignment) => {
  return assignment.material?.part_drawing || '-'
}

const getMaterialName = (assignment) => {
  return assignment.material?.description || '未知物料'
}

const isMaterialHighlighted = (assignment) => {
  if (!props.highlightedMaterialId) return false
  return assignment.material_id === props.highlightedMaterialId ||
         assignment.material?.id === props.highlightedMaterialId
}

// Event handlers
const handleContainerClick = (event) => {
  event.stopPropagation()

  if (props.multiSelectMode) {
    // In container multi-select mode, clicking toggles selection
    emit('toggle-select', props.container.id)
  } else if (props.materialMultiSelectMode) {
    // In material multi-select mode, clicking selects this container as batch assign target
    // regardless of whether container has materials
    emit('click', props.container)
    console.log(`[ContainerNode] 物料多选模式下选中容器: ${props.container.container_code}`)
  } else {
    // In normal mode, clicking toggles expansion
    toggleExpand(event)
  }
}

const handleCheckboxChange = (value) => {
  emit('toggle-select', props.container.id)
}

const handleRadioClick = () => {
  // Radio click toggles selection for batch assignment
  // If already active, deselect; otherwise select
  emit('click', props.container)
  console.log(`[Radio点击] 容器: ${props.container.container_code}, 当前状态: ${props.isActive ? '选中' : '未选中'}`)
}

// 展开图标点击 - 在物料多选模式下用于展开/折叠箱件
const handleExpandIconClick = (event) => {
  event.stopPropagation()
  if (hasMaterials.value) {
    emit('toggle-expand', props.container.id)
    console.log(`[展开图标点击] 切换展开状态: ${props.container.container_code}`)
  }
}

const toggleExpand = (event) => {
  if (hasMaterials.value) {
    // 发出 toggle-expand 事件，由父组件管理展开状态
    emit('toggle-expand', props.container.id)
    console.log(`📂 [ContainerNode] 切换展开状态: ${props.container.container_code}, id=${props.container.id}`)
  } else {
    // 如果没有物料，仍然触发 click 事件
    emit('click', props.container)
  }
}

const handleDrop = (event) => {
  isDragOver.value = false

  if (props.isReadonly) {
    return
  }

  console.log('📥 [ContainerNode] Drop事件:', {
    container_code: props.container.container_code,
    dataTransfer: event.dataTransfer,
    types: event.dataTransfer.types
  })

  try {
    const materialData = event.dataTransfer.getData('application/json')
    console.log('📥 [ContainerNode] 获取的数据:', materialData)

    if (materialData) {
      const material = JSON.parse(materialData)
      console.log('📥 [ContainerNode] 解析后的物料:', material)
      emit('drop', event, props.container, material)
    } else {
      console.warn('⚠️ [ContainerNode] materialData为空')
    }
  } catch (error) {
    console.error('❌ [ContainerNode] Failed to parse dropped material data:', error)
  }
}

const handleDragOver = (event) => {
  if (!props.isReadonly) {
    isDragOver.value = true
  }
}

const handleDragLeave = () => {
  isDragOver.value = false
}

const handleContextMenu = (event) => {
  emit('context-menu', event, props.container)
}

const handleRemoveMaterial = (assignment) => {
  emit('remove-material', props.container, assignment)
}

const handleMaterialClick = (assignment) => {
  console.log('🖱️ [箱件物料点击]:', {
    container: props.container.container_code,
    material_id: assignment.material_id,
    material_code: getMaterialCode(assignment)
  })
  emit('material-click', assignment, props.container)
}
</script>

<style scoped>
.container-node {
  min-height: 56px;
  border-bottom: 1px solid #ebeef5;
  cursor: pointer;
  transition: all 0.2s ease;
  background: white;
  position: relative;
}

.container-node:hover {
  background: #f5f7fa;
}

.container-node.expanded {
  background: #f9fafc;
}

.container-node.readonly {
  cursor: default;
}

.container-node.drop-target {
  background: #ecf5ff;
  border: 2px dashed #409eff;
}

.container-info {
  padding: 12px 16px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  position: sticky;
  top: 0;
  background: white;
  z-index: 10;
  transition: box-shadow 0.2s ease;
}

/* 展开状态下的吸顶效果阴影 */
.container-node.expanded .container-info {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.container-primary {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.expand-icon {
  font-size: 14px;
  color: #909399;
  transition: transform 0.2s ease, color 0.2s ease;
  flex-shrink: 0;
}

.expand-icon.rotated {
  transform: rotate(90deg);
}

/* 物料多选模式下的展开图标 - 只添加点击交互，保持与非多选模式完全一致的外观 */
.expand-icon.clickable {
  cursor: pointer;
}

.expand-icon.clickable:hover {
  color: #409eff;
}

.expand-icon.clickable.rotated {
  transform: rotate(90deg);
}

.container-icon {
  font-size: 18px;
  color: #409eff;
  flex-shrink: 0;
}

.container-code {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  flex-shrink: 0;
}

.frozen-icon {
  font-size: 14px;
  color: #e6a23c;
  flex-shrink: 0;
  margin-left: 4px;
  cursor: help;
}

.container-name {
  font-size: 12px;
  color: #606266;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex: 1;
}

.container-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}

.material-count-tag {
  font-size: 11px;
}

.weight-info {
  font-size: 11px;
  color: #909399;
}

/* Materials List */
.materials-list {
  padding: 0 16px 12px 16px;
  border-top: 1px solid #ebeef5;
  background: #fafbfc;
}

.material-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  margin: 8px 0;
  background: white;
  border-radius: 4px;
  border: 1px solid #e4e7ed;
  transition: all 0.2s;
  cursor: pointer;
}

.material-item:hover {
  border-color: #c0c4cc;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
  background: #f5f7fa;
}

.material-item-info {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.material-item .material-code {
  font-size: 12px;
  font-weight: 600;
  color: #303133;
  flex-shrink: 0;
}

.material-item .material-name {
  font-size: 12px;
  color: #606266;
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.material-item .material-quantity {
  font-size: 12px;
  color: #67c23a;
  font-weight: 600;
  flex-shrink: 0;
}

.material-item-actions {
  flex-shrink: 0;
  margin-left: 12px;
}

/* Expand transition */
.expand-enter-active,
.expand-leave-active {
  transition: all 0.3s ease;
  max-height: 500px;
  overflow: hidden;
}

.expand-enter-from,
.expand-leave-to {
  max-height: 0;
  opacity: 0;
}

.drop-indicator {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: rgba(64, 158, 255, 0.1);
  color: #409eff;
  font-size: 13px;
  font-weight: 500;
  pointer-events: none;
}

.drop-indicator .el-icon {
  font-size: 20px;
}

/* Has materials indicator */
.container-node.has-materials {
  border-left: 3px solid #67c23a;
}

/* Highlighted state (定位高亮) */
.container-node.highlighted {
  animation: highlight-pulse 1s ease-in-out 3;
  border: 2px solid #409eff;
  box-shadow: 0 0 12px rgba(64, 158, 255, 0.3);
}

/* Multi-select mode styles */
.container-node.multi-select {
  cursor: default;
}

.container-node.selected {
  background: #ecf5ff !important;
  border-left: 3px solid #409eff;
}

.container-node.selected:hover {
  background: #e1f0ff !important;
}

.select-checkbox {
  flex-shrink: 0;
  margin-right: 4px;
}

/* Batch assign selector (custom radio-like selector) */
.batch-assign-selector {
  flex-shrink: 0;
  margin-right: 4px;
  cursor: pointer;
  padding: 2px;
}

.batch-assign-selector:hover .selector-circle:not(.active) {
  border-color: #409eff;
  background: #ecf5ff;
}

.selector-circle {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: 2px solid #dcdfe6;
  background: white;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.15s ease;
  position: relative;
}

/* 选中状态 - 蓝色背景带勾 */
.selector-circle.active {
  border-color: #409eff;
  background: #409eff;
}

/* 选中状态悬停时保持蓝色，不被hover覆盖 */
.batch-assign-selector:hover .selector-circle.active {
  border-color: #409eff;
  background: #409eff;
  transform: scale(1.05);
}

.selector-circle .check-icon {
  font-size: 12px;
  color: white;
  font-weight: bold;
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

/* Material highlighted (物料高亮) */
.material-item.material-highlighted {
  border-color: #409eff;
  background: #ecf5ff;
  animation: material-highlight-pulse 1s ease-in-out 3;
}

@keyframes material-highlight-pulse {
  0%, 100% {
    border-color: #409eff;
    background: #ecf5ff;
  }
  50% {
    border-color: #66b1ff;
    background: #d9ecff;
  }
}

/* Active state (for batch assign selection) */
.container-node.active {
  background: #f0f9ff !important;
  border-left: 4px solid #409eff;
}

.container-node.active .container-info {
  background: #f0f9ff;
}

.container-node.active:hover {
  background: #e1f0ff !important;
}

.active-indicator {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #409eff;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  flex-shrink: 0;
  margin-right: 4px;
  animation: pulse-glow 1.5s ease-in-out infinite;
}

@keyframes pulse-glow {
  0%, 100% {
    box-shadow: 0 0 0 0 rgba(64, 158, 255, 0.4);
  }
  50% {
    box-shadow: 0 0 0 4px rgba(64, 158, 255, 0);
  }
}

/* Material multi-select mode - highlight containers as selectable */
.container-node.material-multi-select {
  cursor: pointer;
}

.container-node.material-multi-select:hover {
  background: #e8f4ff !important;
  border-left: 3px solid #79bbff;
}

.container-node.material-multi-select:hover .container-info {
  background: #e8f4ff;
}

.container-node.material-multi-select .container-info::after {
  content: "点击选中 | 箭头展开";
  position: absolute;
  right: 12px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 11px;
  color: #79bbff;
  opacity: 0;
  transition: opacity 0.2s;
}

.container-node.material-multi-select:hover .container-info::after {
  opacity: 1;
}

/* 选中状态 - 优先级高于hover */
.container-node.material-multi-select.active .container-info::after,
.container-node.material-multi-select.active:hover .container-info::after {
  content: "✓ 已选中";
  color: #409eff;
  font-weight: 600;
  opacity: 1;
}

/* 选中状态的背景色 */
.container-node.material-multi-select.active,
.container-node.material-multi-select.active:hover {
  background: #e1f3ff !important;
  border-left: 3px solid #409eff;
}

.container-node.material-multi-select.active .container-info,
.container-node.material-multi-select.active:hover .container-info {
  background: #e1f3ff;
}

</style>
