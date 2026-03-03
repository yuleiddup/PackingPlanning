<template>
  <div class="containers-panel">
    <!-- Panel Header -->
    <div class="panel-header">
      <h3>箱件管理</h3>
      <div class="panel-actions" v-if="!isReadonly">
        <!-- 普通模式按钮 -->
        <template v-if="!multiSelectMode">
          <el-button size="small" type="primary" :icon="Plus" @click="handleCreateContainer">
            新建箱件
          </el-button>
          <el-button size="small" :icon="Select" @click="enterMultiSelectMode">
            多选模式
          </el-button>
          <el-button size="small" :icon="Expand" @click="handleExpandAll">
            全部展开
          </el-button>
          <el-button size="small" :icon="Fold" @click="handleCollapseAll">
            全部折叠
          </el-button>
          <el-dropdown trigger="click" size="small" @command="handleDropdownCommand">
            <el-button size="small" :icon="MoreFilled">
              更多操作
              <el-icon class="el-icon--right"><ArrowDown /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item :icon="Sort" command="renumber">
                  重新排号
                </el-dropdown-item>
                <el-dropdown-item :icon="Refresh" command="refresh">
                  刷新列表
                </el-dropdown-item>
                <el-dropdown-item divided :icon="Delete" command="deleteAll">
                  <span style="color: #f56c6c;">删除所有箱件</span>
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </template>

        <!-- 多选模式按钮 -->
        <template v-else>
          <el-button size="small" @click="exitMultiSelectMode">
            退出多选
          </el-button>
          <el-button
            size="small"
            @click="toggleSelectAll"
            :type="selectedContainerIds.size === filteredContainers.length ? 'primary' : ''"
          >
            {{ selectedContainerIds.size === filteredContainers.length ? '取消全选' : '全选' }}
          </el-button>
          <el-button
            size="small"
            type="warning"
            :icon="Edit"
            :disabled="selectedContainerIds.size === 0"
            @click="handleBatchEdit"
          >
            批量编辑 ({{ selectedContainerIds.size }})
          </el-button>
          <el-button
            size="small"
            type="danger"
            :icon="Delete"
            :disabled="selectedContainerIds.size === 0"
            @click="handleBatchDelete"
          >
            批量删除 ({{ selectedContainerIds.size }})
          </el-button>
        </template>
      </div>
    </div>

    <!-- Statistics Bar -->
    <div class="statistics-bar">
      <div class="stat-item">
        <span class="stat-label">箱件总数:</span>
        <span class="stat-value">{{ totalContainers }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">已装箱:</span>
        <span class="stat-value success">{{ containersWithMaterials }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">空箱:</span>
        <span class="stat-value info">{{ emptyContainers }}</span>
      </div>
      <div class="stat-item" v-if="expandedContainerId && expandedContainerId.size > 0">
        <span class="stat-label">已展开:</span>
        <span class="stat-value warning">{{ expandedContainerId.size }}/20</span>
      </div>
      <div class="stat-item" v-if="totalWeight > 0">
        <span class="stat-label">总重量:</span>
        <span class="stat-value">{{ totalWeight.toFixed(2) }} kg</span>
      </div>
      <!-- Freeze Container Codes Toggle -->
      <div class="stat-item freeze-toggle" v-if="!isReadonly">
        <div class="freeze-control">
          <el-tooltip
            :content="getFreezeTooltip()"
            placement="top"
          >
            <span class="stat-label">冻结箱号:</span>
          </el-tooltip>
          <el-switch
            :model-value="freezeContainerCodes"
            @change="handleFreezeChange"
            size="small"
            :style="{ marginLeft: '4px' }"
          />
          <span v-if="freezeContainerCodes === null" class="inherit-indicator">(继承)</span>
        </div>
      </div>
      <div class="stat-item freeze-status" v-else-if="planStatus === 'published'">
        <el-tag type="warning" size="small">
          <el-icon style="vertical-align: middle;"><Lock /></el-icon>
          箱号已冻结
        </el-tag>
      </div>
    </div>

    <!-- Search and Filter -->
    <div class="filter-bar">
      <el-select
        v-model="selectedPrefix"
        placeholder="选择前缀"
        clearable
        size="small"
        class="prefix-select"
        @change="handlePrefixChange"
      >
        <el-option
          v-for="prefix in containerPrefixes"
          :key="prefix.prefix"
          :label="`${prefix.prefix} - ${prefix.name}`"
          :value="prefix.prefix"
        />
      </el-select>
      <el-input
        v-model="searchQuery"
        placeholder="搜索箱号或名称..."
        clearable
        size="small"
        class="search-input"
        :prefix-icon="Search"
        @clear="handleClearSearch"
      />
      <el-radio-group v-model="filterMode" size="small">
        <el-radio-button value="all">全部</el-radio-button>
        <el-radio-button value="filled">已装箱</el-radio-button>
        <el-radio-button value="empty">空箱</el-radio-button>
      </el-radio-group>
    </div>

    <!-- Containers List -->
    <div class="containers-content">
      <ContainersList
        ref="containersListRef"
        :containers="filteredContainers"
        :is-readonly="isReadonly"
        :multi-select-mode="multiSelectMode"
        :selected-container-ids="selectedContainerIds"
        :highlighted-container-id="highlightedContainerId"
        :highlighted-material-id="highlightedMaterialId"
        :expanded-container-id="expandedContainerId"
        :active-container-id="activeContainerId"
        :material-multi-select-mode="materialMultiSelectMode"
        :frozen-container-ids="frozenContainerIds"
        @drop="handleDrop"
        @context-menu="handleContextMenu"
        @container-click="handleContainerClick"
        @toggle-select="handleToggleSelect"
        @toggle-expand="emit('toggle-expand', $event)"
        @create-container="handleCreateContainer"
        @edit-container="handleEditContainer"
        @delete-container="handleDeleteContainer"
        @clear-container="emit('clear-container', $event)"
        @view-materials="handleViewMaterials"
        @remove-material="handleRemoveMaterial"
        @material-click="handleMaterialClick"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, inject, watch, nextTick } from 'vue'
import {
  Plus,
  MoreFilled,
  ArrowDown,
  Sort,
  Refresh,
  Delete,
  Search,
  Expand,
  Fold,
  Select,
  Edit,
  Lock
} from '@element-plus/icons-vue'
import { ElMessageBox, ElMessage } from 'element-plus'
import ContainersList from './ContainersList.vue'

const props = defineProps({
  containers: {
    type: Array,
    default: () => []
  },
  isReadonly: {
    type: Boolean,
    default: false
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
  freezeContainerCodes: {
    type: Boolean,
    default: null
  },
  planStatus: {
    type: String,
    default: 'draft'
  },
  publishedAt: {
    type: String,
    default: null
  }
})

const emit = defineEmits([
  'drop',
  'context-menu',
  'container-click',
  'toggle-expand',
  'expand-all',
  'collapse-all',
  'create-container',
  'edit-container',
  'delete-container',
  'clear-container',
  'view-materials',
  'renumber-containers',
  'refresh-containers',
  'delete-all-containers',
  'remove-material',
  'material-click',
  'batch-edit',
  'batch-delete',
  'update-freeze-setting'
])

// Inject container prefixes from parent
const containerPrefixes = inject('containerPrefixes', ref([]))

// State
const searchQuery = ref('')
const filterMode = ref('all')
const selectedPrefix = ref('')

// Multi-select mode state
const multiSelectMode = ref(false)
const selectedContainerIds = ref(new Set())

// Computed
const filteredContainers = computed(() => {
  let result = props.containers

  // Apply prefix filter
  if (selectedPrefix.value) {
    result = result.filter(c => {
      const containerCode = c.container_code || ''
      return containerCode.startsWith(selectedPrefix.value)
    })
  }

  // Apply search filter
  if (searchQuery.value) {
    const query = searchQuery.value.toLowerCase()
    result = result.filter(c =>
      c.container_code?.toLowerCase().includes(query) ||
      c.container_name?.toLowerCase().includes(query)
    )
  }

  // Apply status filter
  if (filterMode.value === 'filled') {
    result = result.filter(c =>
      c.material_assignments && c.material_assignments.length > 0
    )
  } else if (filterMode.value === 'empty') {
    result = result.filter(c =>
      !c.material_assignments || c.material_assignments.length === 0
    )
  }

  return result
})

const totalContainers = computed(() => props.containers.length)

const containersWithMaterials = computed(() =>
  props.containers.filter(c => c.material_assignments && c.material_assignments.length > 0).length
)

const emptyContainers = computed(() =>
  props.containers.filter(c => !c.material_assignments || c.material_assignments.length === 0).length
)

const totalWeight = computed(() => {
  return props.containers.reduce((sum, c) => {
    const weight = parseFloat(c.weight) || 0
    return sum + weight
  }, 0)
})

/**
 * 计算被冻结的容器ID集合
 * 冻结条件：
 * 1. 启用了冻结设置 (freezeContainerCodes === true)
 * 2. 方案已发布过 (publishedAt 存在)
 * 3. 容器创建时间 <= 发布时间
 */
const frozenContainerIds = computed(() => {
  const frozenIds = new Set()

  // 如果未启用冻结或未发布，返回空集合
  if (props.freezeContainerCodes !== true || !props.publishedAt) {
    return frozenIds
  }

  const publishedAt = new Date(props.publishedAt)

  props.containers.forEach(container => {
    if (container.created_at) {
      const createdAt = new Date(container.created_at)
      if (createdAt <= publishedAt) {
        frozenIds.add(container.id)
      }
    }
  })

  return frozenIds
})

// Event handlers
const handleDrop = (event, container, material) => {
  emit('drop', event, container, material)
}

const handleContextMenu = (event, container) => {
  emit('context-menu', event, container)
}

const handleContainerClick = (container) => {
  emit('container-click', container)
}

const handleCreateContainer = () => {
  emit('create-container')
}

const handleEditContainer = (container) => {
  emit('edit-container', container)
}

const handleDeleteContainer = (container) => {
  ElMessageBox.confirm(
    `确定要删除箱件 "${container.container_code}" 吗？`,
    '删除确认',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(() => {
    emit('delete-container', container)
  }).catch(() => {
    // User cancelled
  })
}

const handleViewMaterials = (container) => {
  emit('view-materials', container)
}

const handleRemoveMaterial = (container, assignment) => {
  emit('remove-material', container, assignment)
}

const handleMaterialClick = (assignment, container) => {
  console.log('📤 [ContainersPanel] 转发 material-click 事件:', { assignment, container })
  emit('material-click', assignment, container)
}

// 下拉菜单命令处理
const handleDropdownCommand = (command) => {
  switch (command) {
    case 'renumber':
      handleRenumberContainers()
      break
    case 'refresh':
      handleRefreshContainers()
      break
    case 'deleteAll':
      handleDeleteAllContainers()
      break
  }
}

const handleRenumberContainers = () => {
  ElMessageBox.confirm(
    '确定要重新对所有箱件进行编号吗？',
    '重新排号确认',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(() => {
    emit('renumber-containers')
  }).catch(() => {
    // User cancelled
  })
}

const handleRefreshContainers = () => {
  emit('refresh-containers')
  ElMessage.success('刷新成功')
}

const handleDeleteAllContainers = () => {
  ElMessageBox.confirm(
    `确定要删除所有 ${totalContainers.value} 个箱件吗？此操作不可恢复！`,
    '删除所有箱件',
    {
      confirmButtonText: '确定删除',
      cancelButtonText: '取消',
      type: 'error',
      confirmButtonClass: 'el-button--danger'
    }
  ).then(() => {
    emit('delete-all-containers')
  }).catch(() => {
    // User cancelled
  })
}

const handleExpandAll = () => {
  // 获取所有有物料的箱件ID
  const containerIdsWithMaterials = props.containers
    .filter(c => c.material_assignments && c.material_assignments.length > 0)
    .map(c => c.id)

  if (containerIdsWithMaterials.length === 0) {
    ElMessage.info('没有可展开的箱件（所有箱件均为空箱）')
    return
  }

  emit('expand-all', containerIdsWithMaterials)
  ElMessage.success(`已展开 ${containerIdsWithMaterials.length} 个箱件`)
}

const handleCollapseAll = () => {
  emit('collapse-all')
  ElMessage.success('已折叠所有箱件')
}

const handleClearSearch = () => {
  searchQuery.value = ''
}

const handlePrefixChange = () => {
  // 前缀改变时，清空搜索文本以避免混淆
  // 用户可以在选择前缀后继续输入搜索关键词
  console.log('前缀筛选:', selectedPrefix.value)
}

// Multi-select mode handlers
const enterMultiSelectMode = () => {
  multiSelectMode.value = true
  selectedContainerIds.value = new Set()
  ElMessage.info('已进入多选模式')
}

const exitMultiSelectMode = () => {
  multiSelectMode.value = false
  selectedContainerIds.value = new Set()
}

const handleToggleSelect = (containerId) => {
  const newSet = new Set(selectedContainerIds.value)
  if (newSet.has(containerId)) {
    newSet.delete(containerId)
  } else {
    newSet.add(containerId)
  }
  selectedContainerIds.value = newSet
}

const toggleSelectAll = () => {
  if (selectedContainerIds.value.size === filteredContainers.value.length) {
    // 取消全选
    selectedContainerIds.value = new Set()
  } else {
    // 全选
    selectedContainerIds.value = new Set(filteredContainers.value.map(c => c.id))
  }
}

const handleBatchEdit = () => {
  if (selectedContainerIds.value.size === 0) {
    ElMessage.warning('请先选择要编辑的箱件')
    return
  }

  const selectedContainers = props.containers.filter(c =>
    selectedContainerIds.value.has(c.id)
  )

  emit('batch-edit', selectedContainers)
}

const handleBatchDelete = () => {
  if (selectedContainerIds.value.size === 0) {
    ElMessage.warning('请先选择要删除的箱件')
    return
  }

  const count = selectedContainerIds.value.size
  ElMessageBox.confirm(
    `确定要删除选中的 ${count} 个箱件吗？`,
    '批量删除确认',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(() => {
    const selectedContainers = props.containers.filter(c =>
      selectedContainerIds.value.has(c.id)
    )
    emit('batch-delete', selectedContainers)
    // 清空选中
    selectedContainerIds.value = new Set()
    // 退出多选模式
    exitMultiSelectMode()
  }).catch(() => {
    // User cancelled
  })
}

// Ref to ContainersList
const containersListRef = ref(null)

// Freeze setting handlers
// 跟踪组件是否已完全挂载，避免初始化时触发change事件
const componentMounted = ref(false)
const freezeInitialized = ref(false)
const lastFreezeValue = ref(undefined)

// 组件挂载后标记为已初始化
onMounted(() => {
  // 使用 nextTick 确保所有初始渲染完成
  nextTick(() => {
    // 再延迟一帧，确保 el-switch 的初始 change 事件已经处理完
    setTimeout(() => {
      componentMounted.value = true
      freezeInitialized.value = true
      lastFreezeValue.value = props.freezeContainerCodes
      console.log('[ContainersPanel] Component fully mounted, freeze initialized with:', props.freezeContainerCodes)
    }, 100)
  })
})

const handleFreezeChange = (value) => {
  console.log('[ContainersPanel] handleFreezeChange called with:', value)
  console.log('[ContainersPanel] componentMounted:', componentMounted.value, 'freezeInitialized:', freezeInitialized.value)
  console.log('[ContainersPanel] Current prop:', props.freezeContainerCodes, 'lastFreezeValue:', lastFreezeValue.value)

  // 如果组件尚未完全挂载，忽略所有 change 事件
  if (!componentMounted.value || !freezeInitialized.value) {
    console.log('[ContainersPanel] Ignoring change - component not fully mounted')
    return
  }

  // 如果值没有真正变化，忽略
  if (value === lastFreezeValue.value) {
    console.log('[ContainersPanel] Ignoring change - value unchanged')
    return
  }

  lastFreezeValue.value = value
  emit('update-freeze-setting', value)
}

const getFreezeTooltip = () => {
  if (props.freezeContainerCodes === null) {
    return '当前继承全局设置。启用后，重新编号时已有箱号不会被更新。'
  } else if (props.freezeContainerCodes === true) {
    return '已启用冻结：重新编号时已有箱号不会被更新，只有新建的箱件会获得新编号。'
  } else {
    return '未启用冻结：重新编号时所有箱件都会被重新编号。'
  }
}

/**
 * 滚动到指定容器ID
 * @param {number} containerId - 容器ID
 */
const scrollToContainerId = async (containerId) => {
  if (containersListRef.value) {
    return await containersListRef.value.scrollToContainerId(containerId)
  }
  return -1
}

// Expose methods for parent component
defineExpose({
  scrollToContainerId
})
</script>

<style scoped>
.containers-panel {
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

.stat-value.info {
  color: #909399;
}

.stat-value.warning {
  color: #e6a23c;
  font-weight: 700;
}

.freeze-toggle {
  margin-left: auto;
}

.freeze-control {
  display: flex;
  align-items: center;
  gap: 4px;
}

.inherit-indicator {
  font-size: 11px;
  color: #909399;
  margin-left: 4px;
}

.freeze-status {
  margin-left: auto;
}

.filter-bar {
  padding: 12px 20px;
  border-bottom: 1px solid #ebeef5;
  display: flex;
  gap: 12px;
  align-items: center;
  flex-shrink: 0;
}

.prefix-select {
  width: 180px;
}

.search-input {
  flex: 1;
  max-width: 300px;
}

.containers-content {
  flex: 1;
  overflow: hidden;
}
</style>
