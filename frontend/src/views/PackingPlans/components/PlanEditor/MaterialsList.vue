<template>
  <div class="materials-list">
    <!-- 使用 vue-virtual-scroller 实现虚拟滚动 -->
    <RecycleScroller
      v-if="materials && materials.length > 0"
      ref="scrollContainer"
      class="scroll-container"
      :items="materials"
      :item-size="56"
      :buffer="200"
      key-field="id"
      v-slot="{ item, index }"
    >
      <MaterialCard
        :material="item"
        :is-readonly="isReadonly"
        :is-highlighted="item.id === highlightedMaterialInListId"
        :is-expanded="expandedMaterialId === item.id"
        :is-selectable="isSelectable"
        :is-selected="selectedMaterialIds.has(item.id)"
        @drag-start="handleDragStart"
        @click="handleMaterialClick"
        @locate-container="handleLocateContainer"
        @quick-assign="handleQuickAssign"
        @selection-change="handleSelectionChange"
      />
    </RecycleScroller>

    <!-- Empty State -->
    <div v-if="!materials || materials.length === 0" class="empty-state">
      <el-empty description="暂无物料数据" />
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import { RecycleScroller } from 'vue-virtual-scroller'
import 'vue-virtual-scroller/dist/vue-virtual-scroller.css'
import MaterialCard from './MaterialCard.vue'

const props = defineProps({
  materials: {
    type: Array,
    default: () => []
  },
  isReadonly: {
    type: Boolean,
    default: false
  },
  highlightedMaterialInListId: {
    type: Number,
    default: null
  },
  isSelectable: {
    type: Boolean,
    default: false
  },
  selectedMaterialIds: {
    type: Set,
    default: () => new Set()
  }
})

const emit = defineEmits(['drag-start', 'material-click', 'locate-container', 'quick-assign', 'selection-change'])

// Scroll container ref
const scrollContainer = ref(null)

// 当前展开的物料ID（同时只能有一个展开）
const expandedMaterialId = ref(null)

// Event handlers
const handleDragStart = (material) => {
  emit('drag-start', material)
}

const handleMaterialClick = (material) => {
  // Toggle展开状态：如果点击的是当前展开的物料，则收起；否则展开新的物料
  if (expandedMaterialId.value === material.id) {
    expandedMaterialId.value = null
    console.log('📋 [物料列表] 收起物料:', material.material_code)
  } else {
    expandedMaterialId.value = material.id
    console.log('📋 [物料列表] 展开物料:', material.material_code)
  }

  emit('material-click', material)
}

const handleLocateContainer = (containerId, material) => {
  emit('locate-container', containerId, material)
}

const handleQuickAssign = (material) => {
  emit('quick-assign', material)
}

const handleSelectionChange = (material, value) => {
  console.log('☑️ [物料列表] 选择状态变化:', material.material_code, value)
  emit('selection-change', material, value)
}

/**
 * 根据物料ID滚动到指定物料
 * 使用 RecycleScroller 的 scrollToItem 方法
 * @param {number} materialId - 物料ID
 * @returns {Promise<number>} - 返回物料索引，如果未找到返回-1
 */
const scrollToMaterialId = async (materialId) => {
  const index = props.materials.findIndex(m => m.id === materialId)
  console.log('🔍 [虚拟滚动-物料] 查找物料索引:', { materialId, index, totalMaterials: props.materials.length })

  if (index !== -1) {
    console.log('📜 [虚拟滚动-物料] 滚动到索引:', index)
    await scrollToIndex(index)
    return index
  } else {
    console.warn('⚠️ [虚拟滚动-物料] 未找到物料:', materialId)
    return -1
  }
}

/**
 * 滚动到指定索引的物料
 * 使用 RecycleScroller 的 scrollToItem 方法
 * @param {number} index - 物料索引
 */
const scrollToIndex = async (index) => {
  if (!scrollContainer.value) {
    console.warn('⚠️ [虚拟滚动-物料] scrollContainer ref 未初始化')
    return
  }

  // 等待 nextTick 确保 RecycleScroller 已渲染
  await nextTick()

  const material = props.materials[index]
  if (material) {
    console.log('📜 [虚拟滚动-物料] 使用 scrollToItem 滚动到:', material.material_code)

    // RecycleScroller 的 scrollToItem 方法
    scrollContainer.value.scrollToItem(index)
  } else {
    console.warn('⚠️ [虚拟滚动-物料] 索引超出范围:', index)
  }
}

// Expose methods for parent component
defineExpose({
  scrollToIndex,
  scrollToMaterialId
})
</script>

<style scoped>
.materials-list {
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
</style>
