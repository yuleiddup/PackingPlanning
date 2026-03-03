<template>
  <div class="containers-list">
    <!-- 直接渲染所有箱件，使用原生滚动 -->
    <div
      v-if="containers && containers.length > 0"
      ref="scrollContainer"
      class="scroll-container"
    >
      <ContainerNode
        v-for="(container, index) in containers"
        :key="container.id"
        :container="container"
        :data-container-index="index"
        :is-readonly="isReadonly"
        :multi-select-mode="multiSelectMode"
        :is-selected="selectedContainerIds.has(container.id)"
        :is-highlighted="container.id === highlightedContainerId"
        :highlighted-material-id="highlightedMaterialId"
        :force-expanded="expandedContainerId.has(container.id)"
        :is-active="container.id === activeContainerId"
        :material-multi-select-mode="materialMultiSelectMode"
        :is-frozen="frozenContainerIds.has(container.id)"
        @drop="handleDrop"
        @context-menu="handleContextMenu"
        @click="handleContainerClick"
        @toggle-select="emit('toggle-select', $event)"
        @toggle-expand="emit('toggle-expand', $event)"
        @remove-material="handleRemoveMaterial"
        @material-click="handleMaterialClick"
      />
    </div>

    <!-- Empty State -->
    <div v-if="!containers || containers.length === 0" class="empty-state">
      <el-empty description="暂无箱件数据">
        <el-button v-if="!isReadonly" type="primary" @click="handleCreateContainer">
          新建箱件
        </el-button>
      </el-empty>
    </div>

    <!-- Context Menu -->
    <Teleport to="body">
      <div
        v-if="contextMenuVisible"
        class="context-menu"
        :style="{ top: contextMenuY + 'px', left: contextMenuX + 'px' }"
        @contextmenu.prevent
      >
        <div class="context-menu-item" @click="handleEditContainer">
          <el-icon><Edit /></el-icon>
          <span>编辑箱件</span>
        </div>
        <div class="context-menu-item" @click="handleClearContainer">
          <el-icon><Delete /></el-icon>
          <span>清空箱件</span>
        </div>
        <div class="context-menu-divider"></div>
        <div class="context-menu-item danger" @click="handleDeleteContainer">
          <el-icon><Delete /></el-icon>
          <span>删除箱件</span>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { ref, nextTick, onMounted, onUnmounted } from 'vue'
import { Edit, Delete } from '@element-plus/icons-vue'
import ContainerNode from './ContainerNode.vue'

const props = defineProps({
  containers: {
    type: Array,
    default: () => []
  },
  isReadonly: {
    type: Boolean,
    default: false
  },
  multiSelectMode: {
    type: Boolean,
    default: false
  },
  selectedContainerIds: {
    type: Set,
    default: () => new Set()
  },
  highlightedContainerId: {
    type: Number,
    default: null
  },
  highlightedMaterialId: {
    type: Number,
    default: null
  },
  expandedContainerId: {
    type: Set,
    default: () => new Set()
  },
  activeContainerId: {
    type: Number,
    default: null
  },
  materialMultiSelectMode: {
    type: Boolean,
    default: false
  },
  frozenContainerIds: {
    type: Set,
    default: () => new Set()
  }
})

const emit = defineEmits([
  'drop',
  'context-menu',
  'container-click',
  'toggle-expand',
  'toggle-select',
  'create-container',
  'edit-container',
  'delete-container',
  'clear-container',
  'remove-material',
  'material-click'
])

// Scroll container ref
const scrollContainer = ref(null)

// Context menu state
const contextMenuVisible = ref(false)
const contextMenuX = ref(0)
const contextMenuY = ref(0)
const selectedContainer = ref(null)

// Event handlers
const handleDrop = (event, container, material) => {
  console.log('📤 [ContainersList] 转发drop事件:', { container, material })
  emit('drop', event, container, material)
}

const handleContextMenu = (event, container) => {
  event.preventDefault()
  event.stopPropagation()

  selectedContainer.value = container

  // Calculate context menu position with smart positioning
  const menuHeight = 150 // Approximate height of context menu (3 items + divider + padding)
  const menuWidth = 140 // Min width from CSS
  const padding = 10 // Safety padding from viewport edges

  let x = event.clientX
  let y = event.clientY

  // Check if menu would overflow viewport bottom - if so, position it upward
  if (y + menuHeight > window.innerHeight - padding) {
    y = event.clientY - menuHeight
    // Ensure menu doesn't go above viewport top
    if (y < padding) {
      y = padding
    }
  }

  // Check if menu would overflow viewport right - if so, shift it left
  if (x + menuWidth > window.innerWidth - padding) {
    x = window.innerWidth - menuWidth - padding
  }

  // Ensure menu doesn't go beyond viewport left
  if (x < padding) {
    x = padding
  }

  contextMenuX.value = x
  contextMenuY.value = y
  contextMenuVisible.value = true

  emit('context-menu', event, container)
}

const closeContextMenu = () => {
  contextMenuVisible.value = false
}

// Close context menu when clicking anywhere
const handleGlobalClick = (event) => {
  if (contextMenuVisible.value) {
    closeContextMenu()
  }
}

// Close context menu on escape key
const handleEscapeKey = (event) => {
  if (event.key === 'Escape' && contextMenuVisible.value) {
    closeContextMenu()
  }
}

// Add global event listeners
onMounted(() => {
  document.addEventListener('click', handleGlobalClick)
  document.addEventListener('contextmenu', handleGlobalClick)
  document.addEventListener('keydown', handleEscapeKey)
})

onUnmounted(() => {
  document.removeEventListener('click', handleGlobalClick)
  document.removeEventListener('contextmenu', handleGlobalClick)
  document.removeEventListener('keydown', handleEscapeKey)
})

const handleContainerClick = (container) => {
  emit('container-click', container)
}

const handleCreateContainer = () => {
  emit('create-container')
}

const handleEditContainer = () => {
  if (selectedContainer.value) {
    emit('edit-container', selectedContainer.value)
    closeContextMenu()
  }
}

const handleDeleteContainer = () => {
  if (selectedContainer.value) {
    emit('delete-container', selectedContainer.value)
    closeContextMenu()
  }
}

const handleClearContainer = () => {
  if (selectedContainer.value) {
    emit('clear-container', selectedContainer.value)
    closeContextMenu()
  }
}

const handleRemoveMaterial = (container, assignment) => {
  emit('remove-material', container, assignment)
}

const handleMaterialClick = (assignment, container) => {
  emit('material-click', assignment, container)
}

/**
 * 根据容器ID滚动到指定容器
 * @param {number} containerId - 容器ID
 * @returns {Promise<number>} - 返回容器索引，如果未找到返回-1
 */
const scrollToContainerId = async (containerId) => {
  const index = props.containers.findIndex(c => c.id === containerId)
  console.log('🔍 [原生滚动-容器] 查找容器索引:', { containerId, index, totalContainers: props.containers.length })

  if (index !== -1) {
    console.log('📜 [原生滚动-容器] 滚动到索引:', index)
    await scrollToIndex(index)
    return index
  } else {
    console.warn('⚠️ [原生滚动-容器] 未找到容器:', containerId)
    return -1
  }
}

/**
 * 滚动到指定索引的容器
 * 使用原生 scrollIntoView 方法，支持动态高度
 * @param {number} index - 容器索引
 */
const scrollToIndex = async (index) => {
  if (!scrollContainer.value) {
    console.warn('⚠️ [原生滚动-容器] scrollContainer ref 未初始化')
    return
  }

  // 等待 DOM 更新
  await nextTick()
  // 额外等待确保渲染完成
  await new Promise(resolve => setTimeout(resolve, 50))

  const container = props.containers[index]
  if (container) {
    console.log('📜 [原生滚动-容器] 滚动到索引:', index, '容器ID:', container.id)

    // 通过 data-container-index 查找对应的容器元素
    const containerElement = scrollContainer.value.querySelector(
      `[data-container-index="${index}"]`
    )

    if (containerElement) {
      // 使用原生 scrollIntoView，自动处理动态高度
      containerElement.scrollIntoView({
        behavior: 'auto',
        block: 'start',
        inline: 'nearest'
      })
      console.log('✅ [原生滚动-容器] 滚动完成')
    } else {
      console.warn('⚠️ [原生滚动-容器] 未找到容器元素，索引:', index)
    }
  } else {
    console.warn('⚠️ [原生滚动-容器] 索引超出范围:', index)
  }
}

// Expose methods for parent component
defineExpose({
  scrollToIndex,
  scrollToContainerId,
  scrollContainer
})
</script>

<style scoped>
.containers-list {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.scroll-container {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
}

/* Scrollbar styling */
.scroll-container::-webkit-scrollbar {
  width: 8px;
}

.scroll-container::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 4px;
}

.scroll-container::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 4px;
}

.scroll-container::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}

.empty-state {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px;
}

/* Context Menu Styles */
.context-menu {
  position: fixed;
  background: white;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
  padding: 4px 0;
  z-index: 3000;
  min-width: 140px;
}

.context-menu-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  cursor: pointer;
  transition: background-color 0.3s;
  color: #606266;
  font-size: 14px;
}

.context-menu-item:hover {
  background-color: #f5f7fa;
}

.context-menu-item.danger {
  color: #f56c6c;
}

.context-menu-item.danger:hover {
  background-color: #fef0f0;
}

.context-menu-divider {
  height: 1px;
  background-color: #e4e7ed;
  margin: 4px 0;
}

.context-menu-item .el-icon {
  font-size: 16px;
}
</style>
