/**
 * useMaterialAssignments.js
 * 物料分配管理 Composable
 *
 * 功能：
 * - 加载和管理物料分配关系
 * - 创建、更新、删除物料分配
 * - 部分移除物料
 * - 清空容器物料
 * - 协调物料和容器数据更新
 */

import { ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { materialAssignmentApi } from '@/services/material-assignments'

/**
 * 物料分配管理 Composable
 * @param {Object} options - 配置选项
 * @param {Ref} options.planId - 方案ID
 * @param {Object} options.pendingChangesComposable - usePendingChanges实例
 * @param {Object} options.materialsComposable - useMaterials实例（可选）
 * @param {Object} options.containersComposable - useContainers实例（可选）
 * @returns {Object} 物料分配管理方法和状态
 */
export function useMaterialAssignments({
  planId,
  pendingChangesComposable,
  materialsComposable = null,
  containersComposable = null
}) {
  // ========================================
  // 状态
  // ========================================
  const allMaterialAssignments = ref([])  // 所有物料分配记录
  const containerMaterials = ref([])      // 当前选中容器的物料
  const loading = ref(false)
  const error = ref('')

  // ========================================
  // 核心加载方法
  // ========================================

  /**
   * 加载所有物料分配关系
   * @param {string|number} planIdValue - 方案ID
   */
  const loadAllMaterialAssignments = async (planIdValue = planId.value) => {
    if (!planIdValue) {
      console.warn('No plan ID provided for loading material assignments')
      return
    }

    loading.value = true
    error.value = ''

    try {
      const response = await materialAssignmentApi.getMaterialAssignments({
        plan_id: planIdValue
      })

      allMaterialAssignments.value = (response.data || []).map(assignment => ({
        ...assignment,
        assignment_id: assignment.id,
        material_code: assignment.material?.material_code || '',
        description: assignment.material?.description || '',
        unit: assignment.material?.unit || '个'
      }))

      console.log(`✅ 加载了 ${allMaterialAssignments.value.length} 条物料分配记录`)
    } catch (err) {
      console.error('加载物料分配失败:', err)
      error.value = err.response?.data?.detail || err.message || '加载物料分配失败'
      ElMessage.error('加载物料分配失败: ' + error.value)
    } finally {
      loading.value = false
    }
  }

  /**
   * 加载特定容器的物料
   * @param {string|number} containerId - 容器ID
   */
  const loadContainerMaterials = (containerId) => {
    if (!containerId) {
      containerMaterials.value = []
      return
    }

    // 从所有分配中筛选该容器的物料
    containerMaterials.value = allMaterialAssignments.value
      .filter(assignment => assignment.container_id === containerId)
      .map(assignment => ({
        ...assignment,
        id: assignment.id || assignment.assignment_id,
        material_id: assignment.material_id,
        material_code: assignment.material?.material_code || assignment.material_code,
        description: assignment.material?.description || assignment.description,
        packed_quantity: assignment.packed_quantity,
        unit: assignment.material?.unit || assignment.unit || '个'
      }))

    console.log(`✅ 容器 ${containerId} 有 ${containerMaterials.value.length} 个物料`)
  }

  // ========================================
  // 物料分配CRUD操作
  // ========================================

  /**
   * 创建物料分配（拖拽或对话框）
   * @param {Object} params - 分配参数
   * @param {number} params.materialId - 物料ID
   * @param {number} params.containerId - 容器ID
   * @param {number} params.packedQuantity - 分配数量
   * @param {Object} params.material - 物料对象（用于显示）
   * @param {boolean} params.skipRefresh - 是否跳过刷新物料列表（批量操作时使用）
   * @returns {Object} 创建的分配记录
   */
  const createMaterialAssignment = ({ materialId, containerId, packedQuantity, material, skipRefresh = false }) => {
    if (!pendingChangesComposable) {
      console.error('PendingChanges composable not provided')
      return null
    }

    // 只验证 materialId，containerId 可以为 null（表示物料添加到物料库，未分配到箱件）
    if (!materialId) {
      ElMessage.error('物料ID不能为空')
      return null
    }

    // 生成临时ID
    const tempId = `temp_assign_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`

    const newAssignment = {
      id: tempId,
      assignment_id: tempId,
      plan_id: planId.value,
      material_id: materialId,
      container_id: containerId,
      packed_quantity: packedQuantity || 1,
      material: material || {},
      material_code: material?.material_code || '',
      description: material?.description || '',
      unit: material?.unit || '个',
      isNew: true
    }

    // 添加到本地数据
    allMaterialAssignments.value.push(newAssignment)

    // 添加到待保存更改
    pendingChangesComposable.addAssignmentCreate(newAssignment)

    // 如果是当前选中容器，更新容器物料列表
    if (containersComposable?.selectedContainerId.value === containerId) {
      loadContainerMaterials(containerId)
    }

    // 触发物料数据重新计算（可选）
    if (!skipRefresh && materialsComposable) {
      materialsComposable.loadPlanMaterials()
    }

    return newAssignment
  }

  /**
   * 批量创建物料分配
   * @param {Array} materials - 物料数组
   * @param {string|number} containerId - 目标容器ID
   * @param {Array} quantities - 数量数组（与materials对应）
   */
  const batchCreateAssignments = (materials, containerId, quantities) => {
    if (!materials || materials.length === 0) {
      ElMessage.warning('请选择要分配的物料')
      return
    }

    const createdAssignments = []

    // 批量创建时跳过每次刷新，最后统一刷新
    materials.forEach((material, index) => {
      const quantity = quantities?.[index] || material.assignQuantity || material.remaining_quantity || 1

      // 检查并删除该物料的 container_id=null 记录（导入物料时创建的"未分配"记录）
      const unassignedIndex = allMaterialAssignments.value.findIndex(
        a => a.material_id === material.id && a.container_id === null
      )
      if (unassignedIndex >= 0) {
        const unassignedRecord = allMaterialAssignments.value[unassignedIndex]
        console.log('[Batch Assign] Removing unassigned record for material:', material.id)
        // 从本地数据移除
        allMaterialAssignments.value.splice(unassignedIndex, 1)
        // 添加到待删除列表
        if (pendingChangesComposable) {
          pendingChangesComposable.addAssignmentDelete(unassignedRecord)
        }
      }

      const assignment = createMaterialAssignment({
        materialId: material.id,
        containerId,
        packedQuantity: quantity,
        material,
        skipRefresh: true  // 批量操作时跳过刷新
      })

      if (assignment) {
        createdAssignments.push(assignment)
      }
    })

    // 批量创建完成后统一刷新一次
    if (createdAssignments.length > 0) {
      // 如果是当前选中容器，刷新容器物料列表
      if (containersComposable?.selectedContainerId.value === containerId) {
        loadContainerMaterials(containerId)
      }

      // 刷新物料列表
      if (materialsComposable) {
        materialsComposable.loadPlanMaterials()
      }
    }

    ElMessage.success(`成功分配 ${createdAssignments.length} 个物料到容器，请保存方案`)
    return createdAssignments
  }

  /**
   * 更新物料分配数量
   * @param {Object} assignment - 分配记录
   * @param {number} newQuantity - 新数量
   * @param {boolean} skipRefresh - 是否跳过刷新物料列表
   */
  const updateAssignmentQuantity = (assignment, newQuantity, skipRefresh = false) => {
    if (!pendingChangesComposable) {
      console.error('PendingChanges composable not provided')
      return
    }

    const assignmentId = assignment.assignment_id || assignment.id

    if (!assignmentId) {
      console.error('Assignment ID is required')
      return
    }

    console.log(`[updateAssignmentQuantity] 更新分配 ${assignmentId} 数量: ${assignment.packed_quantity} -> ${newQuantity}`)
    console.log(`[updateAssignmentQuantity] assignmentId类型: ${typeof assignmentId}, 值: ${assignmentId}`)

    // 更新本地数据 - 使用字符串比较确保类型一致
    const assignmentIdStr = String(assignmentId)
    const localAssignment = allMaterialAssignments.value.find(
      a => String(a.assignment_id || a.id) === assignmentIdStr
    )

    console.log(`[updateAssignmentQuantity] 查找结果: ${localAssignment ? 'found' : 'NOT FOUND'}`)
    if (localAssignment) {
      console.log(`[updateAssignmentQuantity] 更新前 packed_quantity: ${localAssignment.packed_quantity}`)
      localAssignment.packed_quantity = newQuantity
      console.log(`[updateAssignmentQuantity] 更新后 packed_quantity: ${localAssignment.packed_quantity}`)
    } else {
      console.warn(`[updateAssignmentQuantity] 在 allMaterialAssignments 中未找到分配记录 ${assignmentId}`)
      console.log(`[updateAssignmentQuantity] allMaterialAssignments 中的ID:`,
        allMaterialAssignments.value.map(a => ({ id: a.id, assignment_id: a.assignment_id, type_id: typeof a.id, type_aid: typeof a.assignment_id }))
      )
    }

    // 更新容器物料列表
    const containerMaterial = containerMaterials.value.find(
      m => String(m.assignment_id || m.id) === assignmentIdStr
    )

    if (containerMaterial) {
      containerMaterial.packed_quantity = newQuantity
    }

    // 更新箱件中的 material_assignments 数组（如果有 containersComposable）
    if (containersComposable && assignment.container_id) {
      const container = containersComposable.containers.value.find(
        c => c.id === assignment.container_id
      )
      if (container && container.material_assignments) {
        const containerAssignment = container.material_assignments.find(
          a => String(a.assignment_id || a.id) === assignmentIdStr || String(a.id) === assignmentIdStr
        )
        if (containerAssignment) {
          containerAssignment.packed_quantity = newQuantity
          console.log(`[updateAssignmentQuantity] 已更新箱件 ${container.container_code} 中的分配数量`)
        }
      }
    }

    // 添加到待保存更改 - 包含 old_data 用于变更历史显示
    const oldQuantity = assignment.packed_quantity
    pendingChangesComposable.addAssignmentUpdate({
      ...assignment,
      assignment_id: assignmentId,
      packed_quantity: newQuantity,
      old_data: {
        packed_quantity: oldQuantity,
        container_id: assignment.container_id,
        material_id: assignment.material_id
      }
    })

    // 触发物料数据重新计算（可选）
    if (!skipRefresh && materialsComposable) {
      materialsComposable.loadPlanMaterials()
    }
  }

  /**
   * 完全移除物料分配
   * @param {Object} assignment - 分配记录
   * @param {boolean} skipConfirm - 跳过确认对话框（默认false）
   * @param {boolean} showMessage - 显示成功提示（默认true）
   */
  const removeAssignment = async (assignment, skipConfirm = false, showMessage = true, skipRefresh = false) => {
    if (!pendingChangesComposable) {
      console.error('PendingChanges composable not provided')
      return
    }

    const assignmentId = assignment.assignment_id || assignment.id

    // 确认删除（可选）
    if (!skipConfirm) {
      try {
        await ElMessageBox.confirm(
          `确定要移除物料 "${assignment.material_code} - ${assignment.description}" 吗？`,
          '确认移除',
          {
            confirmButtonText: '确定',
            cancelButtonText: '取消',
            type: 'warning'
          }
        )
      } catch {
        return // 用户取消
      }
    }

    // 检查这是否是该物料的最后一个分配记录
    const materialId = assignment.material_id
    const materialAssignments = allMaterialAssignments.value.filter(
      a => a.material_id === materialId && a.container_id != null
    )

    console.log(`[removeAssignment] 物料 ${materialId} 当前有 ${materialAssignments.length} 条有效分配记录（不含未分配状态）`)

    // 如果这是物料的最后一个有效分配（且正是要删除的那条），需要创建一个 container_id=null 的记录保持物料存在
    const isLastAssignment = materialAssignments.length === 1 &&
      (materialAssignments[0].assignment_id || materialAssignments[0].id) === assignmentId

    // 删除分配记录
    console.log(`[removeAssignment] 删除分配记录 ${assignmentId}`)

    // 从本地数据移除
    const localIndex = allMaterialAssignments.value.findIndex(
      a => (a.assignment_id || a.id) === assignmentId
    )

    if (localIndex >= 0) {
      allMaterialAssignments.value.splice(localIndex, 1)
    }

    // 从容器物料列表移除
    const containerIndex = containerMaterials.value.findIndex(
      m => (m.assignment_id || m.id) === assignmentId
    )

    if (containerIndex >= 0) {
      containerMaterials.value.splice(containerIndex, 1)
    }

    // 添加到待保存更改
    pendingChangesComposable.addAssignmentDelete(assignment)

    // 如果是最后一个分配，创建一个 container_id=null 的记录保持物料存在
    if (isLastAssignment) {
      console.log(`[removeAssignment] 这是物料 ${materialId} 的最后一个分配，创建未分配记录保持物料存在`)

      // 生成临时ID
      const tempId = `temp_unassigned_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`

      const unassignedRecord = {
        id: tempId,
        assignment_id: tempId,
        plan_id: planId.value,
        material_id: materialId,
        container_id: null,  // 未分配
        packed_quantity: assignment.packed_quantity || 0,
        material: assignment.material || {},
        material_code: assignment.material_code || assignment.material?.material_code || '',
        description: assignment.description || assignment.material?.description || '',
        unit: assignment.unit || assignment.material?.unit || '',
        isNew: true
      }

      // 添加到本地数据
      allMaterialAssignments.value.push(unassignedRecord)

      // 添加到待保存更改
      pendingChangesComposable.addAssignmentCreate(unassignedRecord)
    }

    // 触发物料数据重新计算（可选）
    if (!skipRefresh && materialsComposable) {
      materialsComposable.loadPlanMaterials()
    }

    // 可选的成功提示
    if (showMessage) {
      ElMessage.success('物料已移除，请保存方案')
    }
  }

  /**
   * 批量移除分配记录（优化版本，避免循环调用）
   * @param {Array} assignments - 分配记录数组
   * @param {boolean} skipRefresh - 是否跳过刷新
   */
  const batchRemoveAssignments = (assignments, skipRefresh = false) => {
    console.log(`[batchRemoveAssignments] 调用参数: assignments.length=${assignments?.length}, skipRefresh=${skipRefresh}`)

    if (!pendingChangesComposable) {
      console.error('PendingChanges composable not provided')
      return
    }

    if (!assignments || assignments.length === 0) {
      return
    }

    console.log(`[Batch Remove] 批量删除 ${assignments.length} 条分配记录`)

    // 收集要删除的ID
    const assignmentIds = new Set(
      assignments.map(a => a.assignment_id || a.id)
    )

    // 批量从本地数据移除
    allMaterialAssignments.value = allMaterialAssignments.value.filter(
      a => !assignmentIds.has(a.assignment_id || a.id)
    )

    // 批量从容器物料列表移除
    containerMaterials.value = containerMaterials.value.filter(
      m => !assignmentIds.has(m.assignment_id || m.id)
    )

    // 批量添加到待保存更改
    for (const assignment of assignments) {
      pendingChangesComposable.addAssignmentDelete(assignment)
    }

    // 只在最后刷新一次
    console.log(`[batchRemoveAssignments] 检查是否需要刷新: skipRefresh=${skipRefresh}, materialsComposable=${!!materialsComposable}`)
    if (!skipRefresh && materialsComposable) {
      console.log(`[batchRemoveAssignments] >>> 调用 loadPlanMaterials`)
      materialsComposable.loadPlanMaterials()
    } else {
      console.log(`[batchRemoveAssignments] >>> 跳过 loadPlanMaterials`)
    }

    console.log(`[Batch Remove] 批量删除完成`)
  }

  /**
   * 部分移除物料（减少数量）
   * @param {Object} assignment - 分配记录
   * @param {number} removeQuantity - 要移除的数量
   */
  const partialRemoveAssignment = async (assignment, removeQuantity) => {
    if (!removeQuantity || removeQuantity <= 0) {
      ElMessage.warning('移除数量必须大于0')
      return
    }

    if (removeQuantity >= assignment.packed_quantity) {
      // 全部移除
      await removeAssignment(assignment)
      return
    }

    const newQuantity = assignment.packed_quantity - removeQuantity

    // 更新数量
    updateAssignmentQuantity(assignment, newQuantity)

    ElMessage.success(`已移除 ${removeQuantity} 个，剩余 ${newQuantity} 个，请保存方案`)
  }

  /**
   * 清空容器的所有物料
   * @param {string|number} containerId - 容器ID
   */
  const clearContainerMaterials = async (containerId) => {
    if (!pendingChangesComposable) {
      console.error('PendingChanges composable not provided')
      return
    }

    // 获取该容器的所有物料
    const containerAssignments = allMaterialAssignments.value.filter(
      a => a.container_id === containerId
    )

    if (containerAssignments.length === 0) {
      ElMessage.warning('该容器没有物料')
      return
    }

    // 确认清空
    try {
      await ElMessageBox.confirm(
        `确定要清空该容器的所有 ${containerAssignments.length} 个物料吗？`,
        '确认清空',
        {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        }
      )
    } catch {
      return // 用户取消
    }

    // 批量删除
    containerAssignments.forEach(assignment => {
      const assignmentId = assignment.assignment_id || assignment.id

      // 从本地数据移除
      const index = allMaterialAssignments.value.findIndex(
        a => (a.assignment_id || a.id) === assignmentId
      )

      if (index >= 0) {
        allMaterialAssignments.value.splice(index, 1)
      }

      // 添加到待保存更改
      pendingChangesComposable.addAssignmentDelete(assignment)
    })

    // 清空容器物料列表
    containerMaterials.value = []

    // 触发物料数据重新计算
    if (materialsComposable) {
      materialsComposable.loadPlanMaterials()
    }

    ElMessage.success(`已清空容器物料，请保存方案`)
  }

  // ========================================
  // 辅助方法
  // ========================================

  /**
   * 根据ID查找分配记录
   * @param {string|number} assignmentId
   * @returns {Object|null}
   */
  const findAssignmentById = (assignmentId) => {
    return allMaterialAssignments.value.find(
      a => (a.assignment_id || a.id) === assignmentId
    ) || null
  }

  /**
   * 获取物料的所有分配记录
   * @param {number} materialId
   * @returns {Array}
   */
  const getMaterialAssignments = (materialId) => {
    return allMaterialAssignments.value.filter(a => a.material_id === materialId)
  }

  /**
   * 获取容器的所有分配记录
   * @param {string|number} containerId
   * @returns {Array}
   */
  const getContainerAssignments = (containerId) => {
    return allMaterialAssignments.value.filter(a => a.container_id === containerId)
  }

  /**
   * 检查物料是否已分配到容器
   * @param {number} materialId
   * @param {string|number} containerId
   * @returns {boolean}
   */
  const isMaterialAssignedToContainer = (materialId, containerId) => {
    return allMaterialAssignments.value.some(
      a => a.material_id === materialId && a.container_id === containerId
    )
  }

  /**
   * 刷新分配数据
   */
  const refreshAssignments = async () => {
    await loadAllMaterialAssignments()
  }

  // ========================================
  // 监听器
  // ========================================

  /**
   * 监听选中容器变化，自动加载容器物料
   */
  if (containersComposable) {
    watch(
      () => containersComposable.selectedContainerId.value,
      (newContainerId) => {
        if (newContainerId) {
          loadContainerMaterials(newContainerId)
        } else {
          containerMaterials.value = []
        }
      }
    )
  }

  // ========================================
  // 返回公开接口
  // ========================================
  return {
    // 状态
    allMaterialAssignments,
    containerMaterials,
    loading,
    error,

    // 核心加载方法
    loadAllMaterialAssignments,
    loadContainerMaterials,

    // 物料分配CRUD
    createMaterialAssignment,
    batchCreateAssignments,
    updateAssignmentQuantity,
    removeAssignment,
    batchRemoveAssignments,
    partialRemoveAssignment,
    clearContainerMaterials,

    // 辅助方法
    findAssignmentById,
    getMaterialAssignments,
    getContainerAssignments,
    isMaterialAssignedToContainer,
    refreshAssignments
  }
}
