<template>
  <div class="materials-panel">
    <!-- Panel Header -->
    <div class="panel-header">
      <h3>物料清单 (BOM)</h3>
      <div class="panel-actions">
        <!-- Multi-select Mode Toggle -->
        <el-button
          v-if="!isReadonly"
          size="small"
          :type="isMultiSelectMode ? 'primary' : 'default'"
          @click="toggleMultiSelectMode"
          :icon="Check"
        >
          {{ isMultiSelectMode ? '退出多选' : '多选模式' }}
        </el-button>

        <!-- Search Input with Debouncing -->
        <el-input
          v-model="searchQuery"
          placeholder="搜索物料号/物料描述/组件图号..."
          clearable
          size="small"
          class="search-input"
          :prefix-icon="Search"
          :loading="isSearching"
          @clear="handleClearSearch"
        />

        <!-- Filter Dropdown -->
        <el-dropdown trigger="click" size="small" @visible-change="handleDropdownVisibleChange">
          <el-button size="small" :icon="Filter">
            筛选 {{ filterStatusText }}
            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <div class="filter-dropdown-content">
                <div class="filter-section">
                  <div class="filter-section-title">分配状态</div>
                  <el-checkbox-group v-model="selectedFilters" @change="handleFilterChange">
                    <el-checkbox value="all">全部物料</el-checkbox>
                    <el-checkbox value="fully-assigned">
                      <span class="filter-option-label filter-complete">完全分配</span>
                    </el-checkbox>
                    <el-checkbox value="partially-assigned">
                      <span class="filter-option-label filter-partial">部分分配</span>
                    </el-checkbox>
                    <el-checkbox value="unassigned">
                      <span class="filter-option-label filter-unassigned">未分配</span>
                    </el-checkbox>
                  </el-checkbox-group>
                </div>
                <el-divider style="margin: 8px 0" />
                <div class="filter-section" v-if="categories.length > 0">
                  <div class="filter-section-title">按类别筛选</div>
                  <el-select
                    v-model="selectedCategory"
                    placeholder="选择类别"
                    clearable
                    size="small"
                    style="width: 100%"
                  >
                    <el-option
                      v-for="category in categories"
                      :key="category"
                      :label="category"
                      :value="category"
                    />
                  </el-select>
                </div>
              </div>
            </el-dropdown-menu>
          </template>
        </el-dropdown>

        <!-- Reset Filter Button -->
        <el-button
          size="small"
          @click="handleResetFilters"
          title="重置筛选"
        >
          重置
        </el-button>
      </div>
    </div>

    <!-- Statistics Bar -->
    <div class="statistics-bar">
      <div class="stat-item">
        <span class="stat-label">总计:</span>
        <span class="stat-value">{{ totalMaterials }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">完全分配:</span>
        <span class="stat-value success">{{ fullyAssignedMaterials }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">部分分配:</span>
        <span class="stat-value warning">{{ partiallyAssignedMaterials }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">未分配:</span>
        <span class="stat-value info">{{ unassignedMaterials }}</span>
      </div>
    </div>

    <!-- Batch Operations Toolbar (Multi-select Mode) -->
    <transition name="slide-down">
      <div v-if="isMultiSelectMode" class="batch-operations-bar">
        <div class="batch-info">
          <span v-if="selectedMaterialIds.size > 0" class="selected-count">
            已选中 {{ selectedMaterialIds.size }} 个物料
          </span>
          <span v-else class="selected-count" style="color: #909399;">
            请勾选物料后进行批量操作
          </span>
        </div>
        <div class="batch-actions">
          <el-button
            size="small"
            @click="selectAll"
            :icon="Check"
            :title="`全选当前筛选结果中的 ${assignableMaterials} 个可分配物料（跳过已完全分配的物料）`"
            :disabled="assignableMaterials === 0"
          >
            全选可分配 ({{ assignableMaterials }})
          </el-button>
          <el-button
            type="primary"
            size="small"
            @click="openBatchAssignDialog"
            :disabled="selectedMaterialIds.size === 0"
          >
            批量分配到容器
          </el-button>
          <el-button
            type="danger"
            size="small"
            @click="handleBatchDeleteMaterials"
            :icon="Delete"
            :disabled="selectedMaterialIds.size === 0"
          >
            删除物料
          </el-button>
          <el-button
            size="small"
            @click="clearSelection"
            :icon="Close"
          >
            清空选择
          </el-button>
          <el-button
            size="small"
            @click="handleRefreshMaterials"
            :icon="Refresh"
            title="刷新物料列表（保留筛选条件）"
          >
            刷新
          </el-button>
        </div>
      </div>
    </transition>

    <!-- Materials List -->
    <div class="materials-content">
      <MaterialsList
        ref="materialsListRef"
        :materials="filteredMaterials"
        :is-readonly="isReadonly"
        :highlighted-material-in-list-id="highlightedMaterialInListId"
        :is-selectable="isMultiSelectMode"
        :selected-material-ids="selectedMaterialIds"
        @drag-start="handleDragStart"
        @material-click="handleMaterialClick"
        @locate-container="handleLocateContainer"
        @quick-assign="handleQuickAssign"
        @selection-change="handleSelectionChange"
      />
    </div>

    <!-- Material Detail Drawer -->
    <el-drawer
      v-model="showDetailDrawer"
      title="物料详情"
      direction="rtl"
      size="480px"
    >
      <div v-if="selectedMaterial" class="material-detail">
        <!-- 基本信息 -->
        <div class="detail-section">
          <h4 class="section-title">基本信息</h4>
          <div class="detail-item">
            <span class="label">物料号:</span>
            <span class="value">{{ selectedMaterial.part_drawing || '-' }}</span>
          </div>
          <div class="detail-item">
            <span class="label">物料描述:</span>
            <span class="value">{{ selectedMaterial.description }}</span>
          </div>
          <div v-if="selectedMaterial.component_drawing" class="detail-item">
            <span class="label">组件图号:</span>
            <span class="value">{{ selectedMaterial.component_drawing }}</span>
          </div>
          <div class="detail-item">
            <span class="label">总数量:</span>
            <span class="value">{{ selectedMaterial.quantity || selectedMaterial.total_quantity }} {{ selectedMaterial.unit || '' }}</span>
          </div>
          <div class="detail-item">
            <span class="label">已分配:</span>
            <span class="value" :class="getDrawerQuantityStatusClass()">
              {{ selectedMaterialAssignedQuantity }} {{ selectedMaterial.unit || '' }}
            </span>
          </div>
          <div class="detail-item">
            <span class="label">剩余:</span>
            <span class="value">{{ getDrawerUnassignedQuantity() }} {{ selectedMaterial.unit || '' }}</span>
          </div>
          <div v-if="selectedMaterial.notes" class="detail-item">
            <span class="label">备注:</span>
            <span class="value notes-value">{{ selectedMaterial.notes }}</span>
          </div>
        </div>

        <!-- 快速分配 -->
        <div v-if="!isReadonly && getDrawerUnassignedQuantity() > 0" class="detail-section">
          <el-button
            type="primary"
            size="default"
            @click="handleQuickAssignFromDrawer"
            style="width: 100%"
          >
            快速分配 (剩余 {{ getDrawerUnassignedQuantity() }} 件)
          </el-button>
        </div>

        <!-- 分配详情 -->
        <div v-if="selectedMaterialAssignedContainers.length > 0" class="detail-section">
          <h4 class="section-title">分配详情</h4>
          <div class="assigned-list">
            <div
              v-for="item in selectedMaterialAssignedContainers"
              :key="item.id"
              class="assigned-item"
            >
              <div class="assigned-item-content" @click="handleLocateContainerFromDrawer(item.container_id)">
                <div class="assigned-item-header">
                  <span class="container-code">{{ item.container_code }}</span>
                  <span class="container-quantity">{{ item.packed_quantity }} 件</span>
                </div>
                <div v-if="item.container_name" class="container-name">
                  {{ item.container_name }}
                </div>
              </div>
              <el-button
                v-if="!isReadonly"
                type="danger"
                size="small"
                :icon="Delete"
                circle
                class="delete-button"
                @click.stop="handleDeleteAssignmentFromDrawer(item)"
                title="删除此分配"
              />
            </div>
          </div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, computed, watch, inject } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Filter, ArrowDown, Check, Close, Delete, Refresh } from '@element-plus/icons-vue'
import { useDebouncedSearch } from '@/composables/useDebouncedSearch'
import MaterialsList from './MaterialsList.vue'

// 注入containers和allMaterialAssignments
const containers = inject('containers', ref([]))
const allMaterialAssignments = inject('allMaterialAssignments', ref([]))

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
  projectId: {
    type: Number,
    default: null
  },
  planId: {
    type: Number,
    default: null
  }
})

const emit = defineEmits([
  'drag-start',
  'material-click',
  'search',
  'locate-container',
  'quick-assign',
  'batch-assign',
  'delete-assignment',
  'batch-delete-materials',
  'multi-select-mode-change',  // 多选模式变化事件
  'refresh-materials'  // 刷新物料列表事件
])

// Multi-select state
const isMultiSelectMode = ref(false)
const selectedMaterialIds = ref(new Set())
const showBatchAssignDialog = ref(false)

// Material Detail Drawer state
const showDetailDrawer = ref(false)
const selectedMaterial = ref(null)

// Computed properties for drawer data (ensure reactivity when allMaterialAssignments changes)
const selectedMaterialAssignedQuantity = computed(() => {
  if (!selectedMaterial.value) return 0

  // Read from allMaterialAssignments.value to establish reactive dependency
  const materialId = selectedMaterial.value.id
  const assignments = allMaterialAssignments.value.filter(
    a => a.material_id === materialId && a.container_id != null
  )

  // 只计算存在的容器的分配数量，跳过已删除容器的分配
  let totalQuantity = 0
  assignments.forEach(a => {
    const containerExists = containers.value.some(c => c.id === a.container_id)
    if (containerExists) {
      totalQuantity += (a.packed_quantity || 0)
    } else {
      console.log(`[Drawer数量] 跳过不存在容器的分配: container_id=${a.container_id}, qty=${a.packed_quantity}`)
    }
  })
  return totalQuantity
})

const selectedMaterialAssignedContainers = computed(() => {
  if (!selectedMaterial.value) return []

  // Read from allMaterialAssignments.value to establish reactive dependency
  const materialId = selectedMaterial.value.id
  const assignments = allMaterialAssignments.value.filter(
    a => a.material_id === materialId && a.container_id != null
  )

  console.log(`[Drawer容器] 物料 ${selectedMaterial.value.material_code} 的分配记录:`,
    assignments.map(a => ({ assignment_id: a.id, container_id: a.container_id, qty: a.packed_quantity }))
  )

  // 过滤掉不存在的容器（已删除但尚未保存的情况）
  const result = []
  assignments.forEach(assignment => {
    const container = containers.value.find(c => c.id === assignment.container_id)
    if (!container) {
      console.log(`[Drawer容器] 跳过不存在的容器分配: container_id=${assignment.container_id}, qty=${assignment.packed_quantity}`)
      return // 跳过这个分配
    }
    result.push({
      id: assignment.id || assignment.assignment_id,
      assignment_id: assignment.assignment_id || assignment.id,
      container_id: assignment.container_id,
      container_code: container.container_code,
      container_name: container.container_name || '',
      packed_quantity: assignment.packed_quantity
    })
  })

  console.log(`[Drawer容器] 过滤后的有效分配:`, result)
  return result
})

// Search functionality
const { searchQuery, isSearching } = useDebouncedSearch(
  async (query) => {
    emit('search', query)
    return props.materials.filter(m =>
      m.material_code?.toLowerCase().includes(query.toLowerCase()) ||
      m.description?.toLowerCase().includes(query.toLowerCase()) ||
      m.component_drawing?.toLowerCase().includes(query.toLowerCase())
    )
  },
  { delay: 300, minLength: 0 }
)

// Filter state
const selectedFilters = ref(['all']) // 多选筛选器，默认选中"全部"
const selectedCategory = ref(null)

// Component refs
const materialsListRef = ref(null)

// 筛选状态文本
const filterStatusText = computed(() => {
  if (selectedFilters.value.includes('all')) {
    return ''
  }
  const count = selectedFilters.value.length
  return count > 0 ? `(${count})` : ''
})

// Computed
const categories = computed(() => {
  const cats = new Set()
  props.materials.forEach(m => {
    if (m.category) cats.add(m.category)
  })
  return Array.from(cats).sort()
})

const filteredMaterials = computed(() => {
  let result = props.materials

  // Apply search filter
  if (searchQuery.value) {
    const query = searchQuery.value.toLowerCase()
    result = result.filter(m =>
      m.material_code?.toLowerCase().includes(query) ||
      m.description?.toLowerCase().includes(query) ||
      m.component_drawing?.toLowerCase().includes(query)
    )
  }

  // Apply status filter (多选逻辑)
  if (!selectedFilters.value.includes('all') && selectedFilters.value.length > 0) {
    result = result.filter(m => {
      const totalQty = m.quantity || m.total_quantity || 0
      const assignedQty = m.assigned_quantity || 0

      // 判断物料状态
      const isFullyAssigned = assignedQty > 0 && assignedQty >= totalQty
      const isPartiallyAssigned = assignedQty > 0 && assignedQty < totalQty
      const isUnassigned = assignedQty === 0

      // 检查是否符合任一选中的筛选条件
      return (
        (selectedFilters.value.includes('fully-assigned') && isFullyAssigned) ||
        (selectedFilters.value.includes('partially-assigned') && isPartiallyAssigned) ||
        (selectedFilters.value.includes('unassigned') && isUnassigned)
      )
    })
  }

  // Apply category filter
  if (selectedCategory.value) {
    result = result.filter(m => m.category === selectedCategory.value)
  }

  return result
})

const totalMaterials = computed(() => props.materials.length)

const fullyAssignedMaterials = computed(() =>
  props.materials.filter(m => {
    const totalQty = m.quantity || m.total_quantity || 0
    const assignedQty = m.assigned_quantity || 0
    return assignedQty > 0 && assignedQty >= totalQty
  }).length
)

const partiallyAssignedMaterials = computed(() =>
  props.materials.filter(m => {
    const totalQty = m.quantity || m.total_quantity || 0
    const assignedQty = m.assigned_quantity || 0
    return assignedQty > 0 && assignedQty < totalQty
  }).length
)

const unassignedMaterials = computed(() =>
  props.materials.filter(m => !m.assigned_quantity || m.assigned_quantity === 0).length
)

// 可分配的物料数量（未完全分配的物料）- 用于全选按钮显示
const assignableMaterials = computed(() =>
  filteredMaterials.value.filter(m => {
    const totalQty = m.quantity || m.total_quantity || 0
    const assignedQty = m.assigned_quantity || 0
    return assignedQty < totalQty
  }).length
)

// Event handlers
const handleDragStart = (material) => {
  emit('drag-start', material)
}

const handleMaterialClick = (material) => {
  // 打开详情抽屉
  selectedMaterial.value = material
  showDetailDrawer.value = true
  // 同时触发原有的 material-click 事件
  emit('material-click', material)
}

const handleLocateContainer = (containerId, material) => {
  emit('locate-container', containerId, material)
}

const handleQuickAssign = (material) => {
  emit('quick-assign', material)
}

const handleClearSearch = () => {
  searchQuery.value = ''
  emit('search', '') // 显式触发搜索事件以重置过滤结果
}

/**
 * 处理筛选条件变化
 */
const handleFilterChange = (value) => {
  console.log('🔍 [筛选] 筛选条件变化:', value)

  // 逻辑1: 如果选中"全部物料"，清除其他选项
  if (value.includes('all') && value.length > 1) {
    // 找出除了"all"之外的最新选中项
    const lastSelected = value[value.length - 1]
    if (lastSelected === 'all') {
      // 如果最新选中的是"全部"，只保留"全部"
      selectedFilters.value = ['all']
      console.log('🔍 [筛选] 选中"全部物料"，清除其他选项')
    } else {
      // 如果最新选中的不是"全部"，移除"全部"
      selectedFilters.value = value.filter(v => v !== 'all')
      console.log('🔍 [筛选] 取消"全部物料"')
    }
    return
  }

  // 逻辑2: 如果同时选中了"完全分配"、"部分分配"、"未分配"，自动切换为"全部物料"
  const allStatusSelected =
    value.includes('fully-assigned') &&
    value.includes('partially-assigned') &&
    value.includes('unassigned')

  if (allStatusSelected) {
    selectedFilters.value = ['all']
    console.log('🔍 [筛选] 所有状态都选中，自动切换为"全部物料"')
    return
  }

  // 逻辑3: 如果没有选中任何选项，默认为"全部物料"
  if (value.length === 0) {
    selectedFilters.value = ['all']
    console.log('🔍 [筛选] 没有选中任何选项，默认为"全部物料"')
    return
  }
}

/**
 * 重置所有筛选
 */
const handleResetFilters = () => {
  selectedFilters.value = ['all']
  selectedCategory.value = null
  searchQuery.value = ''
  emit('search', '')
  console.log('🔄 [筛选] 重置所有筛选条件')
}

/**
 * 下拉菜单显示/隐藏事件
 */
const handleDropdownVisibleChange = (visible) => {
  // 当下拉菜单关闭时，可以执行一些清理操作
  if (!visible) {
    // console.log('🔍 [筛选] 下拉菜单关闭')
  }
}

/**
 * 切换多选模式
 */
const toggleMultiSelectMode = () => {
  isMultiSelectMode.value = !isMultiSelectMode.value
  if (!isMultiSelectMode.value) {
    // 退出多选模式时清空选择
    selectedMaterialIds.value.clear()
  }
  console.log('[多选] 多选模式:', isMultiSelectMode.value ? '开启' : '关闭')
  // 通知父组件多选模式变化
  emit('multi-select-mode-change', isMultiSelectMode.value)
}

/**
 * 退出多选模式（用于外部调用）
 */
const exitMultiSelectMode = () => {
  if (isMultiSelectMode.value) {
    isMultiSelectMode.value = false
    selectedMaterialIds.value.clear()
    console.log('[多选] 退出多选模式')
    // 通知父组件多选模式变化
    emit('multi-select-mode-change', false)
  }
}

/**
 * 处理物料选择状态变化
 */
const handleSelectionChange = (material, value) => {
  console.log('☑️ [多选] 物料选择变化:', material.material_code, value)

  if (value) {
    selectedMaterialIds.value.add(material.id)
  } else {
    selectedMaterialIds.value.delete(material.id)
  }

  // 触发响应式更新
  selectedMaterialIds.value = new Set(selectedMaterialIds.value)
}

/**
 * 清空选择
 */
const clearSelection = () => {
  selectedMaterialIds.value.clear()
  console.log('[Multi-select] Cleared all selections')
}

/**
 * 刷新物料列表（不清空筛选条件）
 */
const handleRefreshMaterials = () => {
  console.log('[MaterialsPanel] Refreshing materials list (keeping filters)')
  emit('refresh-materials')
}

/**
 * 全选当前筛选结果（包括虚拟滚动不可见的物料）
 * 注意：只选择有剩余数量的物料，已完全分配的物料不会被选中
 */
const selectAll = () => {
  // Select all materials that are NOT fully assigned (have remaining quantity > 0)
  // filteredMaterials contains ALL filtered materials, not just rendered ones
  const selectableMaterials = filteredMaterials.value.filter(material => {
    const totalQty = material.quantity || material.total_quantity || 0
    const assignedQty = material.assigned_quantity || 0
    // Only select materials that have remaining quantity (not fully assigned)
    return assignedQty < totalQty
  })

  if (selectableMaterials.length === 0) {
    ElMessage.info('当前筛选结果中没有可分配的物料（全部已完全分配）')
    return
  }

  selectableMaterials.forEach(material => {
    selectedMaterialIds.value.add(material.id)
  })

  // Trigger reactivity
  selectedMaterialIds.value = new Set(selectedMaterialIds.value)

  const skippedCount = filteredMaterials.value.length - selectableMaterials.length

  console.log('[Select All] Selected assignable materials:', {
    filteredCount: filteredMaterials.value.length,
    selectableCount: selectableMaterials.length,
    skippedFullyAssigned: skippedCount,
    selectedCount: selectedMaterialIds.value.size
  })

  if (skippedCount > 0) {
    ElMessage.success(`已选中 ${selectableMaterials.length} 个可分配物料（跳过 ${skippedCount} 个已完全分配的物料）`)
  } else {
    ElMessage.success(`已选中全部 ${selectedMaterialIds.value.size} 个筛选结果`)
  }
}

/**
 * 批量删除物料 - 直接传递给父组件处理
 * 父组件会显示删除选项对话框（仅从方案删除/彻底删除）
 */
const handleBatchDeleteMaterials = () => {
  const selectedCount = selectedMaterialIds.value.size

  if (selectedCount === 0) {
    ElMessage.warning('请先选择要删除的物料')
    return
  }

  const selectedMaterials = props.materials.filter(m => selectedMaterialIds.value.has(m.id))
  console.log('[Batch Delete] 传递给父组件处理:', selectedMaterials.map(m => m.material_code))

  // 传递给父组件处理，父组件会显示删除选项对话框
  emit('batch-delete-materials', selectedMaterials)

  // 清空选择状态
  selectedMaterialIds.value.clear()
}

/**
 * 打开批量分配对话框
 */
const openBatchAssignDialog = () => {
  const selectedMaterials = props.materials.filter(m => selectedMaterialIds.value.has(m.id))
  console.log('📦 [批量分配] 打开对话框，选中物料数量:', selectedMaterials.length)

  // 过滤掉已分配完成的物料（剩余数量为0）
  const availableMaterials = selectedMaterials.filter(m => {
    const total = m.quantity || m.total_quantity || 0
    const assigned = m.assigned_quantity || 0
    const remaining = Math.max(0, total - assigned)
    return remaining > 0
  })

  // 统计被过滤的物料数量
  const filteredCount = selectedMaterials.length - availableMaterials.length

  if (filteredCount > 0) {
    ElMessage.warning({
      message: `已过滤 ${filteredCount} 个已分配完成的物料`,
      duration: 3000
    })
  }

  if (availableMaterials.length === 0) {
    ElMessage.warning({
      message: '所选物料均已分配完成，无法进行批量分配',
      duration: 3000
    })
    return
  }

  emit('batch-assign', availableMaterials)
}

/**
 * 滚动到指定物料ID
 * @param {number} materialId - 物料ID
 */
const scrollToMaterialId = async (materialId) => {
  if (materialsListRef.value) {
    return await materialsListRef.value.scrollToMaterialId(materialId)
  }
  return -1
}

/**
 * 实时计算物料的已分配数量
 * 从 allMaterialAssignments 中统计，而不是使用 material.assigned_quantity
 */
const getRealTimeAssignedQuantity = (material) => {
  if (!material) return 0

  // 从 allMaterialAssignments 中筛选出该物料的所有有效分配记录
  const materialAssignments = allMaterialAssignments.value.filter(
    assignment => assignment.material_id === material.id && assignment.container_id != null
  )

  // 累加所有分配数量
  return materialAssignments.reduce((sum, assignment) => {
    return sum + (assignment.packed_quantity || 0)
  }, 0)
}

/**
 * 获取未分配数量（实时计算）
 */
const getUnassignedQuantity = (material) => {
  const totalQty = material.quantity || material.total_quantity || 0
  const assignedQty = getRealTimeAssignedQuantity(material)
  return Math.max(0, totalQty - assignedQty)
}

/**
 * 获取物料已分配到的箱件列表
 */
const getAssignedContainers = (material) => {
  if (!material) return []

  // 从 allMaterialAssignments 中筛选出该物料的所有分配记录
  // 过滤掉 container_id 为 null 的记录（未分配状态）
  const materialAssignments = allMaterialAssignments.value.filter(
    assignment => assignment.material_id === material.id && assignment.container_id != null
  )

  // 将分配记录与箱件信息合并
  return materialAssignments.map(assignment => {
    const container = containers.value.find(c => c.id === assignment.container_id)
    return {
      id: assignment.id,
      container_id: assignment.container_id,
      container_code: container?.container_code || '未知',
      container_name: container?.container_name || '',
      packed_quantity: assignment.packed_quantity
    }
  })
}

/**
 * 获取数量状态样式类（使用实时计算的已分配数量）
 */
const getQuantityStatusClass = (material) => {
  const totalQty = material.quantity || material.total_quantity || 0
  const assignedQty = getRealTimeAssignedQuantity(material)

  if (assignedQty === 0) return 'unassigned'
  if (assignedQty >= totalQty) return 'complete'
  return 'partial'
}

/**
 * Drawer-specific: Get quantity status class using computed property
 * Uses selectedMaterialAssignedQuantity for reactivity
 */
const getDrawerQuantityStatusClass = () => {
  if (!selectedMaterial.value) return 'unassigned'
  const totalQty = selectedMaterial.value.quantity || selectedMaterial.value.total_quantity || 0
  const assignedQty = selectedMaterialAssignedQuantity.value

  if (assignedQty === 0) return 'unassigned'
  if (assignedQty >= totalQty) return 'complete'
  return 'partial'
}

/**
 * Drawer-specific: Get unassigned quantity using computed property
 * Uses selectedMaterialAssignedQuantity for reactivity
 */
const getDrawerUnassignedQuantity = () => {
  if (!selectedMaterial.value) return 0
  const totalQty = selectedMaterial.value.quantity || selectedMaterial.value.total_quantity || 0
  const assignedQty = selectedMaterialAssignedQuantity.value
  return Math.max(0, totalQty - assignedQty)
}

/**
 * 从详情抽屉快速分配
 */
const handleQuickAssignFromDrawer = () => {
  if (selectedMaterial.value) {
    handleQuickAssign(selectedMaterial.value)
  }
}

// 定位超时ID，用于取消之前的定位操作
let locateTimeoutId = null

/**
 * 从详情抽屉定位箱件
 * 先关闭抽屉，再执行定位，避免被遮挡
 */
const handleLocateContainerFromDrawer = (containerId) => {
  console.log('🔍 [Drawer定位] 准备定位箱件:', containerId)

  if (!selectedMaterial.value) {
    console.warn('⚠️ [Drawer定位] selectedMaterial为空，取消定位')
    return
  }

  // 保存material到局部变量，避免Drawer关闭后丢失
  const material = selectedMaterial.value
  console.log('📦 [Drawer定位] 保存物料信息:', {
    material_id: material.id,
    material_code: material.material_code,
    target_container_id: containerId
  })

  // 取消之前的定位操作
  if (locateTimeoutId) {
    console.log('⏸️ [Drawer定位] 取消之前的定位操作')
    clearTimeout(locateTimeoutId)
  }

  // 先关闭 Drawer
  showDetailDrawer.value = false
  console.log('🚪 [Drawer定位] 关闭Drawer')

  // 等待 Drawer 关闭动画完成后再定位（el-drawer 默认动画时长约 300ms）
  locateTimeoutId = setTimeout(() => {
    console.log('🎯 [Drawer定位] 开始执行定位:', {
      containerId,
      material_code: material.material_code
    })
    handleLocateContainer(containerId, material)
    locateTimeoutId = null
  }, 350)
}

/**
 * 从详情抽屉删除物料分配
 * 显示数量输入对话框，允许用户指定删除数量
 */
const handleDeleteAssignmentFromDrawer = async (assignmentItem) => {
  console.log('🗑️ [Drawer删除] 准备删除分配:', assignmentItem)

  if (!selectedMaterial.value) {
    console.warn('⚠️ [Drawer删除] selectedMaterial为空，取消删除')
    return
  }

  const maxQuantity = assignmentItem.packed_quantity || 0

  if (maxQuantity <= 0) {
    ElMessage.warning('该分配没有数量，无法删除')
    return
  }

  try {
    // 显示数量输入对话框
    const { value: inputQuantity } = await ElMessageBox.prompt(
      `从箱件 "${assignmentItem.container_code}" 中移除物料 "${selectedMaterial.value.material_code}"，请输入要删除的数量（最大 ${maxQuantity} 件）：`,
      '删除分配',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        inputType: 'number',
        inputValue: maxQuantity.toString(),
        inputPattern: /^[1-9]\d*$/,
        inputErrorMessage: '请输入有效的正整数',
        inputValidator: (value) => {
          const num = parseInt(value)
          if (isNaN(num) || num < 1) {
            return '数量必须大于0'
          }
          if (num > maxQuantity) {
            return `数量不能超过 ${maxQuantity}`
          }
          return true
        }
      }
    )

    const deleteQuantity = parseInt(inputQuantity)
    console.log(`✅ [Drawer删除] 用户确认删除 ${deleteQuantity} 件（总共 ${maxQuantity} 件）`)

    // 触发删除事件，由父组件处理实际的删除操作
    emit('delete-assignment', {
      assignmentId: assignmentItem.id,
      materialId: selectedMaterial.value.id,
      containerId: assignmentItem.container_id,
      material: selectedMaterial.value,
      assignmentItem: assignmentItem,
      deleteQuantity: deleteQuantity,  // 传递用户指定的删除数量
      originalQuantity: maxQuantity     // 传递原始数量用于参考
    })

    console.log('📤 [Drawer删除] 已触发delete-assignment事件，删除数量:', deleteQuantity)

    // After delete event is emitted, wait for parent to refresh materials, then update selectedMaterial
    // This ensures quick assign shows updated quantities
    setTimeout(() => {
      const refreshedMaterial = props.materials.find(m => m.id === selectedMaterial.value.id)
      if (refreshedMaterial) {
        selectedMaterial.value = refreshedMaterial
        console.log('🔄 [Drawer删除] 已刷新物料数据:', {
          material_code: refreshedMaterial.material_code,
          assigned_quantity: refreshedMaterial.assigned_quantity,
          remaining_quantity: refreshedMaterial.remaining_quantity
        })
      }
    }, 600)
  } catch (error) {
    // 用户取消删除
    if (error === 'cancel') {
      console.log('❌ [Drawer删除] 用户取消删除')
    } else {
      console.error('⚠️ [Drawer删除] 删除失败:', error)
    }
  }
}

// Expose methods for parent component
defineExpose({
  scrollToMaterialId,
  isMultiSelectMode,
  exitMultiSelectMode
})
</script>

<style scoped>
.materials-panel {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  overflow: hidden;
}

.panel-header {
  padding: 16px 20px;
  border-bottom: 1px solid #ebeef5;
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #fafafa;
  flex-shrink: 0;
}

.panel-header h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.panel-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.search-input {
  width: 240px;
}

.statistics-bar {
  padding: 12px 20px;
  background: #f9fafc;
  border-bottom: 1px solid #ebeef5;
  display: flex;
  gap: 24px;
  flex-shrink: 0;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 6px;
}

.stat-label {
  font-size: 12px;
  color: #909399;
}

.stat-value {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.stat-value.success {
  color: #67c23a;
}

.stat-value.warning {
  color: #e6a23c;
}

.stat-value.info {
  color: #909399;
}

.materials-content {
  flex: 1;
  overflow: hidden;
}

/* Filter Dropdown Custom Styles */
.filter-dropdown-content {
  padding: 12px;
  min-width: 240px;
}

.filter-section {
  margin-bottom: 12px;
}

.filter-section:last-child {
  margin-bottom: 0;
}

.filter-section-title {
  font-size: 12px;
  font-weight: 600;
  color: #606266;
  margin-bottom: 8px;
}

.filter-section .el-checkbox-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.filter-section .el-checkbox {
  margin-right: 0;
}

/* 筛选选项标签着色 */
.filter-option-label {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
  display: inline-block;
}

.filter-option-label.filter-complete {
  background: #f0f9ff;
  color: #67c23a;
}

.filter-option-label.filter-partial {
  background: #fdf6ec;
  color: #e6a23c;
}

.filter-option-label.filter-unassigned {
  background: #f4f4f5;
  color: #909399;
}

/* Batch Operations Toolbar */
.batch-operations-bar {
  padding: 12px 20px;
  background: #ecf5ff;
  border-bottom: 1px solid #d9ecff;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-shrink: 0;
}

.batch-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.selected-count {
  font-size: 14px;
  font-weight: 600;
  color: #409eff;
}

.batch-actions {
  display: flex;
  gap: 8px;
}

/* Slide down transition */
.slide-down-enter-active,
.slide-down-leave-active {
  transition: all 0.2s ease;
  max-height: 60px;
  overflow: hidden;
}

.slide-down-enter-from,
.slide-down-leave-to {
  max-height: 0;
  opacity: 0;
}
/* Material Detail Drawer */
.material-detail {
  padding: 16px;
}

.detail-section {
  margin-bottom: 24px;
}

.detail-section:last-child {
  margin-bottom: 0;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid #ebeef5;
}

.detail-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  font-size: 13px;
  border-bottom: 1px solid #f5f7fa;
}

.detail-item:last-child {
  border-bottom: none;
}

.detail-item .label {
  color: #909399;
  font-weight: 500;
  flex-shrink: 0;
  min-width: 80px;
}

.detail-item .value {
  color: #303133;
  text-align: right;
  flex: 1;
}

.detail-item .value.unassigned {
  color: #909399;
}

.detail-item .value.partial {
  color: #e6a23c;
  font-weight: 600;
}

.detail-item .value.complete {
  color: #67c23a;
  font-weight: 600;
}

.assigned-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.assigned-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 6px;
  border: 1px solid #e4e7ed;
  transition: all 0.2s;
}

.assigned-item:hover {
  background: #ecf5ff;
  border-color: #409eff;
}

.assigned-item-content {
  flex: 1;
  cursor: pointer;
  min-width: 0; /* 允许内容压缩 */
}

.assigned-item-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.assigned-item .container-code {
  font-weight: 600;
  color: #409eff;
  font-size: 14px;
}

.assigned-item .container-quantity {
  color: #67c23a;
  font-weight: 600;
  font-size: 13px;
}

.assigned-item .container-name {
  color: #606266;
  font-size: 12px;
}

.assigned-item .delete-button {
  flex-shrink: 0;
}
</style>
