# Design: 选项C - 补全重构编辑器完整功能

## Architecture Overview

选项 C 采用**组件化 + Composables** 架构，将 6000+ 行单文件拆分为 22+ 个独立组件和 8+ 个 composables。

```
┌─────────────────────────────────────────────────────────────────┐
│              PlanEditorRefactored.vue (主协调器)                 │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  顶部操作栏                                                │  │
│  │  ├─ SaveIndicator (保存状态指示器)                         │  │
│  │  ├─ UpgradeButton (升版按钮)                              │  │
│  │  └─ ExportButton (导出按钮)                               │  │
│  └───────────────────────────────────────────────────────────┘  │
│  ┌──────────────────┬─ PanelSplitter ─┬─────────────────────┐  │
│  │  MaterialsPanel  │                 │  ContainersPanel    │  │
│  │  ┌────────────┐  │                 │  ┌───────────────┐ │  │
│  │  │ 搜索框(防抖)│  │                 │  │ 搜索框(防抖)   │ │  │
│  │  ├────────────┤  │                 │  ├───────────────┤ │  │
│  │  │ 统计栏     │  │                 │  │ 统计栏         │ │  │
│  │  ├────────────┤  │                 │  ├───────────────┤ │  │
│  │  │MaterialsList│  │    可拖拽       │  │ContainersList │ │  │
│  │  │ (虚拟滚动)  │  │                 │  │ (虚拟滚动)     │ │  │
│  │  │┌──────────┐│  │                 │  │┌─────────────┐│ │  │
│  │  ││Material  ││◀─┼─ 拖拽分配 ────▶│  ││Container    ││ │  │
│  │  ││Card      ││  │                 │  ││Node         ││ │  │
│  │  ││(右键菜单)││  │                 │  ││(右键菜单)    ││ │  │
│  │  │└──────────┘│  │                 │  │└─────────────┘│ │  │
│  │  └────────────┘  │                 │  └───────────────┘ │  │
│  └──────────────────┴─────────────────┴─────────────────────┘  │
│                                                                 │
│  对话框层 (Dialogs)                                             │
│  ├─ MaterialDetailDialog - 物料详情                            │
│  ├─ MaterialEditDialog - 物料编辑                              │
│  ├─ ContainerDetailDialog - 箱件详情                           │
│  ├─ ContainerEditDialog - 箱件编辑                             │
│  ├─ ContainerCreateDialog - 箱件新增 (BoxCodeSelector)        │
│  ├─ AssignmentDialog - 分配数量调整                            │
│  ├─ PartialRemoveDialog - 部分删除                             │
│  ├─ ImportDialog - Excel 导入                                 │
│  ├─ ExportDialog - Excel 导出                                 │
│  ├─ VersionHistoryDialog - 版本历史                            │
│  ├─ UpgradeDialog - 升版                                       │
│  └─ UnsavedWarning - 未保存警告                                │
│                                                                 │
│  Composables 层 (业务逻辑)                                      │
│  ├─ useMaterialManagement - 物料管理                           │
│  ├─ useContainerManagement - 箱件管理                          │
│  ├─ useAssignment - 物料分配                                   │
│  ├─ usePendingChanges - 暂存修改                               │
│  ├─ usePermissions - 权限控制                                  │
│  ├─ useDragDrop - 拖拽功能                                     │
│  ├─ useVersionControl - 版本控制                               │
│  └─ useImportExport - 导入导出                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Component Breakdown

### 核心组件架构

**MaterialsPanel.vue** (已完成，需增强)
```vue
<template>
  <div class="materials-panel">
    <div class="panel-header">
      <el-input v-model="searchQuery" placeholder="搜索物料..." clearable />
      <el-button @click="showImportDialog">导入</el-button>
    </div>

    <div class="panel-stats">
      <StatisticCard label="总物料" :value="totalMaterials" />
      <StatisticCard label="已分配" :value="assignedMaterials" />
      <StatisticCard label="未分配" :value="unassignedMaterials" />
    </div>

    <MaterialsList
      :materials="filteredMaterials"
      @contextmenu="showContextMenu"
      @dblclick="showDetailDialog"
      @drag-start="handleDragStart"
    />

    <!-- 对话框 -->
    <MaterialDetailDialog v-model="detailDialogVisible" :material="selectedMaterial" />
    <MaterialEditDialog v-model="editDialogVisible" :material="selectedMaterial" @saved="handleSaved" />
    <MaterialContextMenu v-model="contextMenuVisible" :material="selectedMaterial" />
  </div>
</template>

<script setup>
import { useMaterialManagement } from '@/composables/useMaterialManagement'
import { useDragDrop } from '@/composables/useDragDrop'

const {
  materials,
  searchQuery,
  filteredMaterials,
  totalMaterials,
  assignedMaterials,
  unassignedMaterials,
  loadMaterials,
  deleteMaterial,
  updateMaterial
} = useMaterialManagement()

const {
  handleDragStart,
  handleDragEnd
} = useDragDrop()

// ... 详情、编辑、右键菜单逻辑
</script>
```

**ContainersPanel.vue** (已完成，需增强)
```vue
<template>
  <div class="containers-panel">
    <div class="panel-header">
      <el-input v-model="searchQuery" placeholder="搜索箱件..." clearable />
      <el-button type="primary" @click="showCreateDialog">新增箱件</el-button>
      <el-button @click="batchRenumber">批量重编号</el-button>
    </div>

    <div class="panel-stats">
      <StatisticCard label="总箱件" :value="totalContainers" />
      <StatisticCard label="已装箱" :value="filledContainers" />
      <StatisticCard label="总重量" :value="totalWeight" unit="kg" />
    </div>

    <ContainersList
      :containers="filteredContainers"
      @contextmenu="showContextMenu"
      @dblclick="showDetailDialog"
      @drop="handleDrop"
    />

    <!-- 对话框 -->
    <ContainerDetailDialog v-model="detailDialogVisible" :container="selectedContainer" />
    <ContainerEditDialog v-model="editDialogVisible" :container="selectedContainer" @saved="handleSaved" />
    <ContainerCreateDialog v-model="createDialogVisible" @created="handleCreated" />
    <ContainerContextMenu v-model="contextMenuVisible" :container="selectedContainer" />
  </div>
</template>

<script setup>
import { useContainerManagement } from '@/composables/useContainerManagement'
import { useAssignment } from '@/composables/useAssignment'

const {
  containers,
  searchQuery,
  filteredContainers,
  totalContainers,
  filledContainers,
  totalWeight,
  loadContainers,
  createContainer,
  updateContainer,
  deleteContainer,
  batchRenumber
} = useContainerManagement()

const {
  handleDrop,
  assignMaterial
} = useAssignment()
</script>
```

## Composables Architecture

### useMaterialManagement.js

```javascript
/**
 * 物料管理 Composable
 * 提供物料的 CRUD、搜索、过滤、统计功能
 */
export function useMaterialManagement() {
  const materials = ref([])
  const searchQuery = ref('')
  const loading = ref(false)
  const error = ref(null)

  // 计算属性
  const filteredMaterials = computed(() => {
    if (!searchQuery.value) return materials.value
    return materials.value.filter(m =>
      m.material_name.includes(searchQuery.value) ||
      m.material_code.includes(searchQuery.value)
    )
  })

  const totalMaterials = computed(() => materials.value.length)

  const assignedMaterials = computed(() =>
    materials.value.filter(m => m.assigned_quantity > 0).length
  )

  const unassignedMaterials = computed(() =>
    materials.value.filter(m => m.assigned_quantity === 0).length
  )

  // 加载物料
  const loadMaterials = async (planId) => {
    loading.value = true
    try {
      const response = await api.get(`/api/materials?plan_id=${planId}`)
      materials.value = response.data
    } catch (err) {
      error.value = err.message
    } finally {
      loading.value = false
    }
  }

  // 创建物料
  const createMaterial = async (materialData) => {
    const response = await api.post('/api/materials', materialData)
    materials.value.push(response.data)
    return response.data
  }

  // 更新物料
  const updateMaterial = async (id, materialData) => {
    const response = await api.put(`/api/materials/${id}`, materialData)
    const index = materials.value.findIndex(m => m.id === id)
    if (index !== -1) {
      materials.value[index] = response.data
    }
    return response.data
  }

  // 删除物料
  const deleteMaterial = async (id) => {
    await api.delete(`/api/materials/${id}`)
    const index = materials.value.findIndex(m => m.id === id)
    if (index !== -1) {
      materials.value.splice(index, 1)
    }
  }

  // 获取物料详情
  const getMaterialDetail = async (id) => {
    const response = await api.get(`/api/materials/${id}`)
    return response.data
  }

  return {
    materials,
    searchQuery,
    filteredMaterials,
    loading,
    error,
    totalMaterials,
    assignedMaterials,
    unassignedMaterials,
    loadMaterials,
    createMaterial,
    updateMaterial,
    deleteMaterial,
    getMaterialDetail
  }
}
```

### useAssignment.js

```javascript
/**
 * 物料分配 Composable
 * 处理物料到箱件的分配、删除、数量调整
 */
export function useAssignment() {
  const { materials, updateMaterial } = useMaterialManagement()
  const { containers, updateContainer } = useContainerManagement()
  const { addPendingChange } = usePendingChanges()

  // 分配物料到箱件
  const assignMaterial = async (materialId, containerId, quantity) => {
    try {
      const response = await api.post('/api/material-assignments', {
        material_id: materialId,
        container_id: containerId,
        quantity: quantity
      })

      // 更新本地状态
      const material = materials.value.find(m => m.id === materialId)
      if (material) {
        material.assigned_quantity += quantity
      }

      const container = containers.value.find(c => c.id === containerId)
      if (container) {
        container.material_assignments.push(response.data)
      }

      // 记录待保存修改
      addPendingChange('assignment', response.data.id, response.data)

      return response.data
    } catch (error) {
      ElMessage.error('分配失败: ' + error.message)
      throw error
    }
  }

  // 删除分配
  const removeAssignment = async (assignmentId) => {
    try {
      await api.delete(`/api/material-assignments/${assignmentId}`)

      // 更新本地状态
      materials.value.forEach(m => {
        const index = m.assignments?.findIndex(a => a.id === assignmentId)
        if (index !== -1) {
          m.assigned_quantity -= m.assignments[index].quantity
          m.assignments.splice(index, 1)
        }
      })

      containers.value.forEach(c => {
        const index = c.material_assignments?.findIndex(a => a.id === assignmentId)
        if (index !== -1) {
          c.material_assignments.splice(index, 1)
        }
      })

      addPendingChange('assignment', assignmentId, { deleted: true })
    } catch (error) {
      ElMessage.error('删除失败: ' + error.message)
      throw error
    }
  }

  // 调整分配数量
  const adjustQuantity = async (assignmentId, newQuantity) => {
    try {
      const response = await api.put(`/api/material-assignments/${assignmentId}`, {
        quantity: newQuantity
      })

      // 更新本地状态
      materials.value.forEach(m => {
        const assignment = m.assignments?.find(a => a.id === assignmentId)
        if (assignment) {
          m.assigned_quantity += (newQuantity - assignment.quantity)
          assignment.quantity = newQuantity
        }
      })

      addPendingChange('assignment', assignmentId, response.data)
      return response.data
    } catch (error) {
      ElMessage.error('调整数量失败: ' + error.message)
      throw error
    }
  }

  // 拖拽处理
  const handleDrop = async (event, container) => {
    const materialId = event.dataTransfer.getData('materialId')
    if (!materialId) return

    const material = materials.value.find(m => m.id === parseInt(materialId))
    if (!material) return

    // 计算可分配数量
    const availableQuantity = material.quantity - material.assigned_quantity

    if (availableQuantity <= 0) {
      ElMessage.warning('该物料已全部分配')
      return
    }

    // 显示分配对话框
    const quantity = await showAssignmentDialog(material, container, availableQuantity)
    if (quantity) {
      await assignMaterial(material.id, container.id, quantity)
      ElMessage.success('分配成功')
    }
  }

  return {
    assignMaterial,
    removeAssignment,
    adjustQuantity,
    handleDrop
  }
}
```

### usePendingChanges.js

```javascript
/**
 * 待保存修改管理 Composable
 * 跟踪所有未保存的修改，支持撤销/重做
 */
export function usePendingChanges() {
  const pendingChanges = ref({})
  const hasUnsavedChanges = computed(() => Object.keys(pendingChanges.value).length > 0)

  // 添加待保存修改
  const addPendingChange = (type, id, data) => {
    const key = `${type}:${id}`
    pendingChanges.value[key] = {
      type,
      id,
      data,
      timestamp: Date.now()
    }
  }

  // 移除待保存修改
  const removePendingChange = (type, id) => {
    const key = `${type}:${id}`
    delete pendingChanges.value[key]
  }

  // 清空所有待保存修改
  const clearPendingChanges = () => {
    pendingChanges.value = {}
  }

  // 获取待保存数量
  const getPendingCount = (type = null) => {
    if (!type) {
      return Object.keys(pendingChanges.value).length
    }
    return Object.values(pendingChanges.value).filter(c => c.type === type).length
  }

  // 批量保存所有修改
  const saveAllChanges = async () => {
    try {
      // 按类型分组
      const containerChanges = Object.values(pendingChanges.value)
        .filter(c => c.type === 'container')
        .map(c => ({ id: c.id, ...c.data }))

      const materialChanges = Object.values(pendingChanges.value)
        .filter(c => c.type === 'material')
        .map(c => ({ id: c.id, ...c.data }))

      const assignmentChanges = Object.values(pendingChanges.value)
        .filter(c => c.type === 'assignment')
        .map(c => ({ id: c.id, ...c.data }))

      // 批量保存容器
      if (containerChanges.length > 0) {
        await api.put('/api/containers/batch', containerChanges)
      }

      // 保存物料 (TODO: 实现批量 API)
      for (const change of materialChanges) {
        await api.put(`/api/materials/${change.id}`, change)
      }

      // 保存分配 (TODO: 实现批量 API)
      for (const change of assignmentChanges) {
        if (change.deleted) {
          await api.delete(`/api/material-assignments/${change.id}`)
        } else {
          await api.put(`/api/material-assignments/${change.id}`, change)
        }
      }

      // 清空待保存队列
      clearPendingChanges()

      ElMessage.success(`保存成功: ${containerChanges.length} 个箱件, ${materialChanges.length} 个物料`)
    } catch (error) {
      ElMessage.error('保存失败: ' + error.message)
      throw error
    }
  }

  return {
    pendingChanges,
    hasUnsavedChanges,
    addPendingChange,
    removePendingChange,
    clearPendingChanges,
    getPendingCount,
    saveAllChanges
  }
}
```

## Data Flow

### 完整保存流程

```
用户操作 (编辑箱件/物料/分配)
    ↓
Composable (useContainerManagement/useMaterialManagement/useAssignment)
    ↓
addPendingChange(type, id, data)  // 暂存修改
    ↓
pendingChanges.value[`${type}:${id}`] = { ... }
    ↓
SaveIndicator 显示待保存数量 (实时更新)
    ↓
用户点击保存按钮
    ↓
saveAllChanges()
    ↓
分组收集修改:
  - containerChanges: 所有容器修改
  - materialChanges: 所有物料修改
  - assignmentChanges: 所有分配修改
    ↓
批量 API 调用:
  - PUT /api/containers/batch (批量容器)
  - PUT /api/materials/{id} (逐个物料)  // TODO: 批量 API
  - PUT /api/material-assignments/{id}  // TODO: 批量 API
    ↓
clearPendingChanges()  // 清空暂存
    ↓
ElMessage.success('保存成功')
    ↓
SaveIndicator 显示 "已保存" 状态 (3 秒后复原)
```

## Testing Strategy

### 单元测试示例

```javascript
// MaterialsList.spec.js
describe('MaterialsList.vue', () => {
  it('应该正确渲染物料列表', () => {
    const materials = [
      { id: 1, material_code: 'MAT-001', material_name: '发电机主体', quantity: 1 },
      { id: 2, material_code: 'MAT-002', material_name: '控制面板', quantity: 2 }
    ]

    const wrapper = mount(MaterialsList, {
      props: { materials }
    })

    expect(wrapper.findAll('.material-card')).toHaveLength(2)
  })

  it('应该支持虚拟滚动', async () => {
    const materials = Array.from({ length: 500 }, (_, i) => ({
      id: i + 1,
      material_code: `MAT-${i + 1}`,
      material_name: `物料 ${i + 1}`,
      quantity: 1
    }))

    const wrapper = mount(MaterialsList, {
      props: { materials }
    })

    // 应该只渲染可见的约 30 个
    await nextTick()
    expect(wrapper.findAll('.material-card').length).toBeLessThan(50)
  })
})

// useMaterialManagement.spec.js
describe('useMaterialManagement', () => {
  it('应该正确加载物料', async () => {
    const { materials, loadMaterials } = useMaterialManagement()

    await loadMaterials(1)

    expect(materials.value.length).toBeGreaterThan(0)
  })

  it('应该正确过滤物料', () => {
    const { materials, searchQuery, filteredMaterials } = useMaterialManagement()

    materials.value = [
      { id: 1, material_name: '发电机', material_code: 'MAT-001' },
      { id: 2, material_name: '控制面板', material_code: 'MAT-002' }
    ]

    searchQuery.value = '发电机'

    expect(filteredMaterials.value).toHaveLength(1)
    expect(filteredMaterials.value[0].material_name).toBe('发电机')
  })
})
```

## Performance Optimization

### Virtual Scrolling Implementation

与选项 A 相同的虚拟滚动技术，但集成到组件化架构中。

### Batch API Integration

与选项 A 相同的批量保存 API，通过 usePendingChanges 统一管理。

### Caching Strategy

使用 useCachedData composable 缓存常用数据，减少 API 请求。

## Migration Strategy

### 逐步迁移路径

**Phase 1-2 完成后**: 可作为只读查看模式上线

**Phase 3-4 完成后**: 可作为编辑模式上线（部分功能）

**Phase 5-6 完成后**: 完全替换原 PlanEditor.vue

**降级方案**: 保留原 PlanEditor.vue 作为 fallback，通过 feature flag 控制

## Success Criteria

- ✅ 所有组件单元测试覆盖率 ≥90%
- ✅ 所有 composables 单元测试覆盖率 ≥95%
- ✅ 集成测试通过率 100%
- ✅ 性能指标达到选项 A 相同标准
- ✅ 功能对等验证通过
- ✅ 用户验收测试通过
