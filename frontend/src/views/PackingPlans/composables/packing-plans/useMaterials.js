/**
 * useMaterials.js
 * 物料管理 Composable
 *
 * 功能：
 * - 加载和管理物料数据
 * - 物料搜索与过滤
 * - 物料选择管理
 * - 分配状态计算（考虑待保存更改）
 * - 从项目添加物料
 */

import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { materialAssignmentApi } from '@/services/material-assignments'
import { materialApi } from '@/services/materials'

/**
 * 物料管理 Composable
 * @param {Object} options - 配置选项
 * @param {Ref} options.planId - 方案ID
 * @param {Object} options.pendingChangesComposable - usePendingChanges实例
 * @returns {Object} 物料管理方法和状态
 */
export function useMaterials({ planId, pendingChangesComposable }) {
  // ========================================
  // 状态
  // ========================================
  const materialTreeData = ref([])  // 物料树形数据
  const selectedMaterials = ref([]) // 多选的物料
  const loading = ref(false)
  const error = ref('')

  // 过滤条件
  const materialFilters = ref({
    search: '',              // 综合搜索
    componentDrawing: '',    // 组件图号过滤
    partDrawing: '',         // 零件图号过滤
    allocationStatus: ''     // 分配状态过滤 ('unallocated' | 'partial' | 'allocated')
  })

  // 从项目添加物料相关
  const projectMaterials = ref([])
  const selectedProjectMaterials = ref([])
  const loadingProjectMaterials = ref(false)

  // ========================================
  // 计算属性
  // ========================================

  /**
   * 过滤后的物料数据
   */
  const filteredMaterialData = computed(() => {
    let filtered = [...materialTreeData.value]

    // 综合搜索
    if (materialFilters.value.search) {
      const searchLower = materialFilters.value.search.toLowerCase()
      filtered = filtered.filter(material => {
        return (
          material.material_code?.toLowerCase().includes(searchLower) ||
          material.description?.toLowerCase().includes(searchLower) ||
          material.component_drawing?.toLowerCase().includes(searchLower) ||
          material.part_drawing?.toLowerCase().includes(searchLower) ||
          material.specification?.toLowerCase().includes(searchLower) ||
          material.notes?.toLowerCase().includes(searchLower)  // 添加备注搜索
        )
      })
    }

    // 组件图号过滤
    if (materialFilters.value.componentDrawing) {
      const componentLower = materialFilters.value.componentDrawing.toLowerCase()
      filtered = filtered.filter(material =>
        material.component_drawing?.toLowerCase().includes(componentLower)
      )
    }

    // 零件图号过滤
    if (materialFilters.value.partDrawing) {
      const partLower = materialFilters.value.partDrawing.toLowerCase()
      filtered = filtered.filter(material =>
        material.part_drawing?.toLowerCase().includes(partLower)
      )
    }

    // 分配状态过滤
    if (materialFilters.value.allocationStatus) {
      filtered = filtered.filter(material => {
        const status = getMaterialAllocationStatus(material)
        return status === materialFilters.value.allocationStatus
      })
    }

    return filtered
  })

  // ========================================
  // 核心方法
  // ========================================

  /**
   * 加载方案物料数据
   * @param {string|number} planIdValue - 方案ID
   */
  const loadPlanMaterials = async (planIdValue = planId.value) => {
    console.log('[loadPlanMaterials] >>> 被调用，调用栈:', new Error().stack?.split('\n').slice(1, 5).join('\n'))

    if (!planIdValue) {
      console.warn('No plan ID provided for loading materials')
      return
    }

    loading.value = true
    error.value = ''

    try {
      // 获取该方案的所有物料分配记录
      const response = await materialAssignmentApi.getMaterialAssignments({
        plan_id: planIdValue
      })

      const assignments = response.data || []

      console.log('[useMaterials] API返回的分配记录数:', assignments.length)
      console.log('[useMaterials] 分配记录详情:', assignments.map(a => ({
        id: a.id || a.assignment_id,
        material_id: a.material_id,
        material_code: a.material?.material_code,
        container_id: a.container_id,
        packed_quantity: a.packed_quantity
      })))

      // 统计 container_id 为 NULL 的分配
      const unassignedCount = assignments.filter(a => a.container_id === null).length
      if (unassignedCount > 0) {
        console.log(`[useMaterials] 发现 ${unassignedCount} 个未分配到箱件的物料分配 (container_id=NULL)`)
      }

      // 使用 Map 去重并聚合数据
      const materialsMap = new Map()

      // 处理每个分配记录
      for (const assignment of assignments) {
        // 重要：跳过没有 material 的分配记录（可能是删除物料后的孤儿记录）
        if (!assignment.material_id || !assignment.material) {
          console.warn('[useMaterials] Skipping orphan assignment (deleted material):', assignment.id)
          continue
        }

        if (!materialsMap.has(assignment.material_id)) {
          const material = assignment.material

          // 计算该物料的已分配数量（考虑待保存更改）
          const allocatedQuantity = calculateAllocatedQuantity(
            assignment.material_id,
            assignments
          )

          // 获取物料的总数量
          const totalQuantity = material.total_quantity || material.quantity || assignment.planned_quantity || 0

          // 调试日志：记录物料数量的来源
          console.log(`[loadPlanMaterials] 物料 ${material.material_code}:`, {
            'material.total_quantity': material.total_quantity,
            'material.quantity': material.quantity,
            'assignment.planned_quantity': assignment.planned_quantity,
            '最终使用的 totalQuantity': totalQuantity,
            'allocatedQuantity': allocatedQuantity
          })

          materialsMap.set(assignment.material_id, {
            id: assignment.material_id,
            material_code: material.material_code || '',
            material_name: material.material_name || material.description || '-', // 添加物料名称
            component_drawing: material.component_drawing || '',
            part_drawing: material.part_drawing || '',
            description: material.description || '',
            specification: material.specification || '-',
            category: material.category || '未知',
            unit: material.unit || '个',
            notes: material.notes || '',  // 添加备注字段
            total_quantity: totalQuantity,
            quantity: totalQuantity, // 兼容字段
            allocated_quantity: allocatedQuantity,
            assigned_quantity: allocatedQuantity, // 兼容字段
            remaining_quantity: Math.max(0, totalQuantity - allocatedQuantity),
            assignQuantity: Math.max(0, totalQuantity - allocatedQuantity), // 默认分配剩余数量
            children: []
          })
        }
      }

      // 处理待创建的分配中的新物料
      if (pendingChangesComposable) {
        const pendingCreated = pendingChangesComposable.pendingChanges.value.materialAssignments.created

        for (const created of pendingCreated) {
          if (created.material_id && !materialsMap.has(created.material_id)) {
            const material = created.material || {}
            const totalQuantity = material.total_quantity || material.quantity || 0

            // 计算待创建的分配数量（只计算已分配到箱件的，container_id !== null）
            const pendingQuantity = pendingCreated
              .filter(c => c.material_id === created.material_id && c.container_id !== null)
              .reduce((sum, c) => sum + (c.packed_quantity || 0), 0)

            materialsMap.set(created.material_id, {
              id: created.material_id,
              material_code: material.material_code || '',
              material_name: material.material_name || material.description || '-', // 添加物料名称
              component_drawing: material.component_drawing || '',
              part_drawing: material.part_drawing || '',
              description: material.description || '',
              specification: material.specification || '-',
              category: material.category || '未知',
              unit: material.unit || '个',
              notes: material.notes || '',  // 添加备注字段
              total_quantity: totalQuantity,
              quantity: totalQuantity, // 兼容字段
              allocated_quantity: pendingQuantity,
              assigned_quantity: pendingQuantity, // 兼容字段
              remaining_quantity: Math.max(0, totalQuantity - pendingQuantity),
              assignQuantity: Math.max(0, totalQuantity - pendingQuantity),
              children: []
            })
          }
        }
      }

      // 转换为数组并按 material_code 排序，保持稳定顺序
      materialTreeData.value = Array.from(materialsMap.values())
        .sort((a, b) => {
          // 优先按 material_code 排序
          if (a.material_code && b.material_code) {
            return a.material_code.localeCompare(b.material_code, 'zh-CN', { numeric: true })
          }
          // 其次按 id 排序
          return (a.id || 0) - (b.id || 0)
        })

      console.log(`[useMaterials] 加载了 ${materialTreeData.value.length} 个物料`)
      console.log('[useMaterials] 物料详情:', materialTreeData.value.map(m => ({
        id: m.id,
        material_code: m.material_code,
        total_quantity: m.total_quantity,
        allocated_quantity: m.allocated_quantity,
        remaining_quantity: m.remaining_quantity
      })))

      if (materialTreeData.value.length === 0 && assignments.length > 0) {
        console.error('[useMaterials] 警告：API返回了分配记录，但没有生成物料数据！')
        console.error('[useMaterials] 可能原因：所有 assignment.material_id 为 null 或 undefined')
      }
    } catch (err) {
      console.error('加载物料失败:', err)
      error.value = err.response?.data?.detail || err.message || '加载物料失败'
      ElMessage.error('加载物料失败: ' + error.value)
    } finally {
      loading.value = false
    }
  }

  /**
   * 计算物料的已分配数量（考虑待保存更改）
   * @param {number} materialId - 物料ID
   * @param {Array} assignments - 所有分配记录
   * @returns {number} 已分配数量
   */
  const calculateAllocatedQuantity = (materialId, assignments) => {
    // 获取该物料的所有分配记录
    const materialAssignments = assignments.filter(a => a.material_id === materialId)

    let totalAllocated = 0

    if (!pendingChangesComposable) {
      // 没有待保存更改，直接计算
      // 重要：只计算已分配到箱件的数量（container_id !== null）
      return materialAssignments
        .filter(a => a.container_id !== null)
        .reduce((sum, a) => sum + (a.packed_quantity || 0), 0)
    }

    const { pendingChanges } = pendingChangesComposable

    // 记录已处理的分配ID，避免重复计算
    const processedIds = new Set()

    // 遍历每个分配记录
    for (const assignment of materialAssignments) {
      const assignmentId = assignment.assignment_id || assignment.id

      // 重要：跳过未分配到箱件的（container_id=null）
      if (assignment.container_id === null) {
        continue
      }

      // ✅ 新增：检查容器是否在待删除列表中
      const containerDeleted = pendingChanges.value.containers.deleted.some(
        d => d.id === assignment.container_id
      )
      if (containerDeleted) {
        console.log(`[calculateAllocatedQuantity] 跳过已删除容器的分配: assignment=${assignmentId}, container=${assignment.container_id}`)
        continue // 跳过待删除容器的分配
      }

      // 检查是否在待删除列表中
      const isDeleted = pendingChanges.value.materialAssignments.deleted.some(
        d => (d.assignment_id || d.id) === assignmentId
      )

      if (isDeleted) {
        continue // 跳过待删除的
      }

      // 记录已处理的ID
      processedIds.add(assignmentId)

      // 检查是否在待更新列表中
      const pendingUpdate = pendingChanges.value.materialAssignments.updated.find(
        u => (u.assignment_id || u.id) === assignmentId
      )

      if (pendingUpdate) {
        // 使用待更新的数量
        totalAllocated += pendingUpdate.packed_quantity || 0
      } else {
        // 使用原始数量
        totalAllocated += assignment.packed_quantity || 0
      }
    }

    // 加上待创建的分配（只计算有container_id的，且未被上面循环处理过的）
    const pendingCreated = pendingChanges.value.materialAssignments.created.filter(
      c => c.material_id === materialId &&
           c.container_id !== null &&
           !processedIds.has(c.assignment_id || c.id)  // 避免重复计算已在assignments中的
    )
    totalAllocated += pendingCreated.reduce((sum, c) => sum + (c.packed_quantity || 0), 0)

    return totalAllocated
  }

  /**
   * 获取物料的分配状态
   * @param {Object} material - 物料对象
   * @returns {string} 'unallocated' | 'partial' | 'allocated'
   */
  const getMaterialAllocationStatus = (material) => {
    const totalQuantity = Number(material.total_quantity) || 0
    const allocatedQuantity = Number(material.allocated_quantity) || 0
    const remainingQuantity = Number(material.remaining_quantity) || 0

    if (remainingQuantity === 0 && totalQuantity > 0) {
      return 'allocated' // 全部分配
    } else if (allocatedQuantity > 0 && remainingQuantity > 0) {
      return 'partial' // 部分分配
    } else {
      return 'unallocated' // 未分配
    }
  }

  /**
   * 获取物料分配状态标签
   * @param {Object} material - 物料对象
   * @returns {Object} { type, color, text }
   */
  const getMaterialAllocationStatusTag = (material) => {
    const status = getMaterialAllocationStatus(material)

    switch (status) {
      case 'allocated':
        return { type: 'success', color: '#67c23a', text: '全部分配' }
      case 'partial':
        return { type: 'warning', color: '#e6a23c', text: '部分分配' }
      case 'unallocated':
      default:
        return { type: 'info', color: '#909399', text: '未分配' }
    }
  }

  /**
   * 获取物料行的CSS类名（用于表格行样式）
   * @param {Object} row - 表格行数据
   * @returns {string} CSS类名
   */
  const getMaterialRowClassName = ({ row }) => {
    const status = getMaterialAllocationStatus(row)

    switch (status) {
      case 'unallocated':
        return 'material-row-unallocated'
      case 'allocated':
        return 'material-row-allocated'
      case 'partial':
        return 'material-row-partial'
      default:
        return ''
    }
  }

  // ========================================
  // 物料选择管理
  // ========================================

  /**
   * 处理物料选择变化
   * @param {Array} selection - 选中的物料数组
   */
  const handleMaterialSelectionChange = (selection) => {
    selectedMaterials.value = selection.map(material => ({
      ...material,
      assignQuantity: material.remaining_quantity || material.total_quantity || 1
    }))
  }

  /**
   * 清除物料选择
   */
  const clearMaterialSelection = () => {
    selectedMaterials.value = []
  }

  /**
   * 检查是否有选中的物料
   * @returns {boolean}
   */
  const hasSelectedMaterials = computed(() => selectedMaterials.value.length > 0)

  // ========================================
  // 从项目添加物料
  // ========================================

  /**
   * 加载项目物料（用于添加物料对话框）
   * @param {number} projectId - 项目ID
   */
  const loadMaterialsFromProject = async (projectId) => {
    if (!projectId) {
      console.warn('No project ID provided')
      return
    }

    loadingProjectMaterials.value = true

    try {
      const response = await materialApi.getMaterials({ project_id: projectId })
      projectMaterials.value = response.data || []
      console.log(`✅ 加载了 ${projectMaterials.value.length} 个项目物料`)
    } catch (err) {
      console.error('加载项目物料失败:', err)
      ElMessage.error('加载项目物料失败: ' + (err.response?.data?.detail || err.message))
    } finally {
      loadingProjectMaterials.value = false
    }
  }

  /**
   * 添加项目物料到方案
   * @param {Array} materials - 要添加的物料数组
   * @returns {Promise<boolean>} 是否成功
   */
  const addProjectMaterialsToPlan = async (materials = selectedProjectMaterials.value) => {
    if (!materials || materials.length === 0) {
      ElMessage.warning('请选择要添加的物料')
      return false
    }

    if (!planId.value) {
      ElMessage.error('方案ID不存在')
      return false
    }

    try {
      // 为每个物料创建分配记录（初始数量为0）
      const promises = materials.map(material =>
        materialAssignmentApi.createMaterialAssignment({
          plan_id: planId.value,
          material_id: material.id,
          packed_quantity: 0,
          container_id: null
        })
      )

      await Promise.all(promises)

      ElMessage.success(`成功添加 ${materials.length} 个物料到方案`)

      // 重新加载物料数据
      await loadPlanMaterials()

      // 清空选择
      selectedProjectMaterials.value = []

      return true
    } catch (err) {
      console.error('添加物料失败:', err)
      ElMessage.error('添加物料失败: ' + (err.response?.data?.detail || err.message))
      return false
    }
  }

  // ========================================
  // 辅助方法
  // ========================================

  /**
   * 根据物料ID查找物料
   * @param {number} materialId
   * @returns {Object|null}
   */
  const findMaterialById = (materialId) => {
    return materialTreeData.value.find(m => m.id === materialId) || null
  }

  /**
   * 刷新物料数据
   */
  const refreshMaterials = async () => {
    await loadPlanMaterials()
  }

  /**
   * 重置过滤条件
   */
  const resetFilters = () => {
    materialFilters.value = {
      search: '',
      componentDrawing: '',
      partDrawing: '',
      allocationStatus: ''
    }
  }

  // ========================================
  // 监听器
  // ========================================

  /**
   * 监听待保存更改，触发状态更新提示
   * 注意：实际的分配数量计算由 calculateAllocatedQuantity 和 loadPlanMaterials 处理
   * 这个 watch 主要用于触发 UI 刷新
   */
  if (pendingChangesComposable) {
    watch(
      () => pendingChangesComposable.pendingChanges.value.materialAssignments,
      (newAssignments) => {
        console.log('[useMaterials] Watch 检测到分配变更:', {
          created: newAssignments.created?.length || 0,
          updated: newAssignments.updated?.length || 0,
          deleted: newAssignments.deleted?.length || 0
        })
        // 注意：不在这里重新计算分配数量，因为会导致双重计算
        // 分配数量的更新由 loadPlanMaterials() 或 calculateAllocatedQuantity() 处理
      },
      { deep: true }
    )
  }

  // ========================================
  // 返回公开接口
  // ========================================
  return {
    // 状态
    materialTreeData,
    selectedMaterials,
    loading,
    error,
    materialFilters,
    projectMaterials,
    selectedProjectMaterials,
    loadingProjectMaterials,

    // 计算属性
    filteredMaterialData,
    hasSelectedMaterials,

    // 核心方法
    loadPlanMaterials,
    calculateAllocatedQuantity,
    getMaterialAllocationStatus,
    getMaterialAllocationStatusTag,
    getMaterialRowClassName,

    // 物料选择
    handleMaterialSelectionChange,
    clearMaterialSelection,

    // 从项目添加物料
    loadMaterialsFromProject,
    addProjectMaterialsToPlan,

    // 辅助方法
    findMaterialById,
    refreshMaterials,
    resetFilters
  }
}
