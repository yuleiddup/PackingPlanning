/**
 * usePendingChanges.js
 * 待保存更改系统 - 核心Composable
 *
 * 功能：
 * - 管理所有待保存的容器和物料分配更改
 * - 提供原始数据备份机制
 * - 计算待保存更改总数
 * - 提供更改追加、清除、恢复方法
 */

import { ref, computed } from 'vue'

export function usePendingChanges() {
  // ========================================
  // 待保存更改数据结构
  // ========================================
  const pendingChanges = ref({
    containers: {
      created: [],   // 待创建的容器 [{id: 'temp_xxx', ...containerData}]
      updated: [],   // 待更新的容器 [{id: number, ...updates}]
      deleted: []    // 待删除的容器 [{id: number, container_code, ...}]
    },
    materialAssignments: {
      created: [],   // 待创建的分配 [{id: 'temp_assign_xxx', ...assignmentData}]
      updated: [],   // 待更新的分配 [{assignment_id: number, ...updates}]
      deleted: []    // 待删除的分配 [{assignment_id: number, ...}]
    },
    // 删除容器影响的物料分配数量（用于计数，不实际保存）
    containerDeletionAffectedCount: 0
  })

  // ========================================
  // 原始数据备份
  // ========================================
  const originalData = ref({
    containers: [],           // 深拷贝的原始容器数据
    materialAssignments: []   // 深拷贝的原始分配数据
  })

  // ========================================
  // 计算属性
  // ========================================

  /**
   * 计算待保存更改总数
   */
  const totalPendingChanges = computed(() => {
    let total = 0
    total += pendingChanges.value.containers.created.length
    total += pendingChanges.value.containers.updated.length
    total += pendingChanges.value.containers.deleted.length
    total += pendingChanges.value.materialAssignments.created.length
    total += pendingChanges.value.materialAssignments.updated.length
    total += pendingChanges.value.materialAssignments.deleted.length
    // 包括删除容器影响的物料分配数量
    total += pendingChanges.value.containerDeletionAffectedCount
    return total
  })

  /**
   * 是否有未保存的更改
   */
  const hasUnsavedChanges = computed(() => totalPendingChanges.value > 0)

  // ========================================
  // 容器更改管理方法
  // ========================================

  /**
   * 添加待创建容器
   * @param {Object} containerData - 容器数据（包含临时ID）
   */
  const addContainerCreate = (containerData) => {
    // 检查是否已存在
    const exists = pendingChanges.value.containers.created.some(
      c => c.id === containerData.id
    )
    if (!exists) {
      pendingChanges.value.containers.created.push(containerData)
    }
  }

  /**
   * 添加待更新容器
   * @param {Object} containerData - 容器更新数据（必须包含id）
   * @param {Object} options - 可选参数
   * @param {boolean} options.isSystemUpdate - 是否为系统更新（如自动排序）
   */
  const addContainerUpdate = (containerData, options = {}) => {
    if (!containerData.id) {
      console.error('Container update requires id')
      return
    }

    // 如果是临时ID，更新created列表
    if (containerData.id.toString().startsWith('temp_')) {
      const index = pendingChanges.value.containers.created.findIndex(
        c => c.id === containerData.id
      )
      if (index >= 0) {
        pendingChanges.value.containers.created[index] = {
          ...pendingChanges.value.containers.created[index],
          ...containerData
        }
      }
      return
    }

    // 真实ID，添加到updated列表
    const existingIndex = pendingChanges.value.containers.updated.findIndex(
      c => c.id === containerData.id
    )

    if (existingIndex >= 0) {
      // 合并更新，保留原有的 timestamp 和 old_data（首次修改的时间和原始数据）
      const existingRecord = pendingChanges.value.containers.updated[existingIndex]
      pendingChanges.value.containers.updated[existingIndex] = {
        ...existingRecord,
        ...containerData
        // timestamp 和 old_data 不更新，保留首次修改时的值
        // is_system_update 保持原有值（用户修改优先级高于系统更新）
      }
      // 只有当之前也是系统更新时，才标记为系统更新
      // 如果之前是用户修改，则保持为用户修改（用户修改优先级更高）
      if (options.isSystemUpdate && existingRecord.is_system_update !== false) {
        pendingChanges.value.containers.updated[existingIndex].is_system_update = true
      }
    } else {
      // 首次添加，记录时间戳和原始数据
      const originalContainer = originalData.value.containers.find(c => c.id === containerData.id)
      pendingChanges.value.containers.updated.push({
        ...containerData,
        timestamp: new Date().toISOString(),
        old_data: originalContainer ? { ...originalContainer } : null,  // 保存原始数据用于对比
        is_system_update: options.isSystemUpdate || false  // 标记是否为系统更新
      })
    }
  }

  /**
   * 添加待删除容器
   * @param {Object} container - 要删除的容器
   */
  const addContainerDelete = (container) => {
    // 检查ID是否有效
    if (!container || !container.id) {
      console.warn('[addContainerDelete] Container or ID is null/undefined, skipping')
      return
    }

    // 如果是临时ID，从created列表中移除
    if (container.id.toString().startsWith('temp_')) {
      const index = pendingChanges.value.containers.created.findIndex(
        c => c.id === container.id
      )
      if (index >= 0) {
        pendingChanges.value.containers.created.splice(index, 1)
      }
      return
    }

    // 真实ID，添加到deleted列表（避免重复）
    const exists = pendingChanges.value.containers.deleted.some(
      c => c.id === container.id
    )
    if (!exists) {
      pendingChanges.value.containers.deleted.push({
        id: container.id,
        container_code: container.container_code,
        container_name: container.container_name,
        plan_id: container.plan_id,
        timestamp: new Date().toISOString()  // 记录操作发生的时间
      })
    }

    // 从updated列表中移除（如果存在）
    const updateIndex = pendingChanges.value.containers.updated.findIndex(
      c => c.id === container.id
    )
    if (updateIndex >= 0) {
      pendingChanges.value.containers.updated.splice(updateIndex, 1)
    }
  }

  // ========================================
  // 物料分配更改管理方法
  // ========================================

  /**
   * 添加待创建物料分配
   * @param {Object} assignmentData - 分配数据（包含临时ID）
   */
  const addAssignmentCreate = (assignmentData) => {
    const exists = pendingChanges.value.materialAssignments.created.some(
      a => a.id === assignmentData.id
    )
    if (!exists) {
      pendingChanges.value.materialAssignments.created.push({
        ...assignmentData,
        timestamp: new Date().toISOString()  // 记录创建操作发生的时间
      })
    }
  }

  /**
   * 添加待更新物料分配
   * @param {Object} assignmentData - 分配更新数据（必须包含assignment_id）
   */
  const addAssignmentUpdate = (assignmentData) => {
    const assignmentId = assignmentData.assignment_id || assignmentData.id

    if (!assignmentId) {
      console.error('Assignment update requires assignment_id or id')
      return
    }

    // 如果是临时ID，更新created列表
    if (assignmentId.toString().startsWith('temp_assign_')) {
      const index = pendingChanges.value.materialAssignments.created.findIndex(
        a => a.id === assignmentId
      )
      if (index >= 0) {
        pendingChanges.value.materialAssignments.created[index] = {
          ...pendingChanges.value.materialAssignments.created[index],
          ...assignmentData
        }
      }
      return
    }

    // 真实ID，添加到updated列表
    const existingIndex = pendingChanges.value.materialAssignments.updated.findIndex(
      a => (a.assignment_id || a.id) === assignmentId
    )

    if (existingIndex >= 0) {
      // 合并更新，保留原有的 timestamp（首次修改的时间）
      pendingChanges.value.materialAssignments.updated[existingIndex] = {
        ...pendingChanges.value.materialAssignments.updated[existingIndex],
        ...assignmentData,
        assignment_id: assignmentId
        // timestamp 不更新，保留首次修改时间
      }
    } else {
      // 首次添加，记录时间戳
      pendingChanges.value.materialAssignments.updated.push({
        ...assignmentData,
        assignment_id: assignmentId,
        timestamp: new Date().toISOString()
      })
    }
  }

  /**
   * 添加待删除物料分配
   * @param {Object} assignment - 要删除的分配
   */
  const addAssignmentDelete = (assignment) => {
    const assignmentId = assignment.assignment_id || assignment.id

    // 检查ID是否有效
    if (!assignmentId) {
      console.warn('[addAssignmentDelete] Assignment ID is null or undefined, skipping')
      return
    }

    const idStr = assignmentId.toString()

    // 如果是临时ID（包括 temp_assign_ 和 temp_unassigned_ 前缀），从created列表中移除
    // 临时ID不需要发送到后端删除，只需从本地created列表中移除即可
    if (idStr.startsWith('temp_assign_') || idStr.startsWith('temp_unassigned_')) {
      const index = pendingChanges.value.materialAssignments.created.findIndex(
        a => a.id === assignmentId
      )
      if (index >= 0) {
        pendingChanges.value.materialAssignments.created.splice(index, 1)
        console.log(`[addAssignmentDelete] Removed temp assignment ${assignmentId} from created list`)
      } else {
        console.log(`[addAssignmentDelete] Temp assignment ${assignmentId} not found in created list, ignoring`)
      }
      return
    }

    // 真实ID，添加到deleted列表（避免重复）
    const exists = pendingChanges.value.materialAssignments.deleted.some(
      a => (a.assignment_id || a.id) === assignmentId
    )
    if (!exists) {
      pendingChanges.value.materialAssignments.deleted.push({
        assignment_id: assignmentId,
        id: assignmentId,
        material_id: assignment.material_id,
        material_code: assignment.material_code || assignment.material?.material_code,  // 保存物料编号用于显示
        container_id: assignment.container_id,
        container_code: assignment.container_code || assignment.container?.container_code,  // 保存箱件编号用于显示
        packed_quantity: assignment.packed_quantity,
        plan_id: assignment.plan_id,
        timestamp: new Date().toISOString()  // 记录删除操作发生的时间
      })
    }

    // 从updated列表中移除（如果存在）
    const updateIndex = pendingChanges.value.materialAssignments.updated.findIndex(
      a => (a.assignment_id || a.id) === assignmentId
    )
    if (updateIndex >= 0) {
      pendingChanges.value.materialAssignments.updated.splice(updateIndex, 1)
    }
  }

  // ========================================
  // 批量操作方法
  // ========================================

  /**
   * 批量添加待删除物料分配（用于清空容器或删除容器时）
   * @param {Array} assignments - 分配数组
   */
  const addBatchAssignmentDelete = (assignments) => {
    assignments.forEach(assignment => {
      addAssignmentDelete(assignment)
    })
  }

  /**
   * 清除所有待保存更改
   */
  const clearPendingChanges = () => {
    pendingChanges.value = {
      containers: { created: [], updated: [], deleted: [] },
      materialAssignments: { created: [], updated: [], deleted: [] },
      containerDeletionAffectedCount: 0
    }
  }

  /**
   * 清除特定容器的所有待保存更改
   * @param {string|number} containerId - 容器ID
   */
  const clearContainerPendingChanges = (containerId) => {
    // 从created中移除
    pendingChanges.value.containers.created = pendingChanges.value.containers.created.filter(
      c => c.id !== containerId
    )
    // 从updated中移除
    pendingChanges.value.containers.updated = pendingChanges.value.containers.updated.filter(
      c => c.id !== containerId
    )
    // 从deleted中移除
    pendingChanges.value.containers.deleted = pendingChanges.value.containers.deleted.filter(
      c => c.id !== containerId
    )
  }

  // ========================================
  // 原始数据管理方法
  // ========================================

  /**
   * 备份原始数据（在加载数据后调用）
   * @param {Array} containers - 容器数组
   * @param {Array} materialAssignments - 物料分配数组
   */
  const backupOriginalData = (containers, materialAssignments) => {
    originalData.value.containers = JSON.parse(JSON.stringify(containers || []))
    originalData.value.materialAssignments = JSON.parse(JSON.stringify(materialAssignments || []))
  }

  /**
   * 恢复原始数据（废弃更改时调用）
   * @returns {Object} { containers, materialAssignments }
   */
  const restoreOriginalData = () => {
    const containers = JSON.parse(JSON.stringify(originalData.value.containers))
    const materialAssignments = JSON.parse(JSON.stringify(originalData.value.materialAssignments))

    // 清除所有待保存更改
    clearPendingChanges()

    return { containers, materialAssignments }
  }

  /**
   * 更新原始数据备份（保存成功后调用）
   * @param {Array} containers - 更新后的容器数组
   * @param {Array} materialAssignments - 更新后的物料分配数组
   */
  const updateOriginalDataBackup = (containers, materialAssignments) => {
    backupOriginalData(containers, materialAssignments)
  }

  // ========================================
  // 辅助方法
  // ========================================

  /**
   * 增加删除容器影响的物料分配计数
   * @param {number} count - 受影响的物料分配数量
   */
  const incrementContainerDeletionAffectedCount = (count) => {
    pendingChanges.value.containerDeletionAffectedCount += count
    console.log(`[PendingChanges] 删除容器影响了 ${count} 个物料分配，当前总计: ${pendingChanges.value.containerDeletionAffectedCount}`)
  }

  /**
   * 减少删除容器影响的物料分配计数
   * @param {number} count - 受影响的物料分配数量
   */
  const decrementContainerDeletionAffectedCount = (count) => {
    pendingChanges.value.containerDeletionAffectedCount = Math.max(0, pendingChanges.value.containerDeletionAffectedCount - count)
    console.log(`[PendingChanges] 减少删除容器影响计数 ${count}，当前总计: ${pendingChanges.value.containerDeletionAffectedCount}`)
  }

  /**
   * 获取待保存更改的详细信息（用于调试）
   * @returns {Object}
   */
  const getPendingChangesSummary = () => {
    return {
      containers: {
        created: pendingChanges.value.containers.created.length,
        updated: pendingChanges.value.containers.updated.length,
        deleted: pendingChanges.value.containers.deleted.length
      },
      materialAssignments: {
        created: pendingChanges.value.materialAssignments.created.length,
        updated: pendingChanges.value.materialAssignments.updated.length,
        deleted: pendingChanges.value.materialAssignments.deleted.length
      },
      containerDeletionAffected: pendingChanges.value.containerDeletionAffectedCount,
      total: totalPendingChanges.value
    }
  }

  /**
   * 检查特定容器是否有待保存更改
   * @param {string|number} containerId
   * @returns {boolean}
   */
  const hasContainerPendingChanges = (containerId) => {
    const inCreated = pendingChanges.value.containers.created.some(c => c.id === containerId)
    const inUpdated = pendingChanges.value.containers.updated.some(c => c.id === containerId)
    const inDeleted = pendingChanges.value.containers.deleted.some(c => c.id === containerId)
    return inCreated || inUpdated || inDeleted
  }

  /**
   * 检查特定物料分配是否有待保存更改
   * @param {string|number} assignmentId
   * @returns {boolean}
   */
  const hasAssignmentPendingChanges = (assignmentId) => {
    const inCreated = pendingChanges.value.materialAssignments.created.some(
      a => a.id === assignmentId
    )
    const inUpdated = pendingChanges.value.materialAssignments.updated.some(
      a => (a.assignment_id || a.id) === assignmentId
    )
    const inDeleted = pendingChanges.value.materialAssignments.deleted.some(
      a => (a.assignment_id || a.id) === assignmentId
    )
    return inCreated || inUpdated || inDeleted
  }

  /**
   * 清除特定物料的所有待保存分配记录
   * 用于物料被彻底删除后清理相关的待保存记录
   * @param {Array<number>} materialIds - 物料ID数组
   */
  const clearMaterialPendingAssignments = (materialIds) => {
    if (!materialIds || materialIds.length === 0) return

    const materialIdSet = new Set(materialIds.map(id => Number(id)))

    // 从 created 中移除该物料的分配
    const createdBefore = pendingChanges.value.materialAssignments.created.length
    pendingChanges.value.materialAssignments.created = pendingChanges.value.materialAssignments.created.filter(
      a => !materialIdSet.has(Number(a.material_id))
    )
    const createdRemoved = createdBefore - pendingChanges.value.materialAssignments.created.length

    // 从 updated 中移除该物料的分配
    const updatedBefore = pendingChanges.value.materialAssignments.updated.length
    pendingChanges.value.materialAssignments.updated = pendingChanges.value.materialAssignments.updated.filter(
      a => !materialIdSet.has(Number(a.material_id))
    )
    const updatedRemoved = updatedBefore - pendingChanges.value.materialAssignments.updated.length

    // 从 deleted 中移除该物料的分配
    const deletedBefore = pendingChanges.value.materialAssignments.deleted.length
    pendingChanges.value.materialAssignments.deleted = pendingChanges.value.materialAssignments.deleted.filter(
      a => !materialIdSet.has(Number(a.material_id))
    )
    const deletedRemoved = deletedBefore - pendingChanges.value.materialAssignments.deleted.length

    console.log(`[clearMaterialPendingAssignments] Cleared pending assignments for materials ${Array.from(materialIdSet).join(', ')}:`, {
      createdRemoved,
      updatedRemoved,
      deletedRemoved
    })
  }

  // ========================================
  // 返回公开接口
  // ========================================
  return {
    // 状态
    pendingChanges,
    originalData,

    // 计算属性
    totalPendingChanges,
    hasUnsavedChanges,

    // 容器更改方法
    addContainerCreate,
    addContainerUpdate,
    addContainerDelete,
    clearContainerPendingChanges,

    // 物料分配更改方法
    addAssignmentCreate,
    addAssignmentUpdate,
    addAssignmentDelete,
    addBatchAssignmentDelete,

    // 批量操作
    clearPendingChanges,

    // 原始数据管理
    backupOriginalData,
    restoreOriginalData,
    updateOriginalDataBackup,

    // 辅助方法
    getPendingChangesSummary,
    hasContainerPendingChanges,
    hasAssignmentPendingChanges,
    incrementContainerDeletionAffectedCount,
    decrementContainerDeletionAffectedCount,
    clearMaterialPendingAssignments
  }
}
