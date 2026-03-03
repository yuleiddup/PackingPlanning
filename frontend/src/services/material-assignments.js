import api from './api'

export const materialAssignmentApi = {
  // 获取物料分配列表
  getMaterialAssignments(params) {
    return api.get('/material-assignments/', { params })
  },

  // 创建物料分配
  createMaterialAssignment(data) {
    return api.post('/material-assignments/', data)
  },

  // 获取物料分配详情
  getMaterialAssignment(id) {
    return api.get(`/material-assignments/${id}`)
  },

  // 更新物料分配
  updateMaterialAssignment(id, data) {
    return api.put(`/material-assignments/${id}`, data)
  },

  // 批量更新物料分配
  batchUpdateMaterialAssignments(updates) {
    return api.put('/material-assignments/batch', { updates })
  },

  // 删除物料分配
  deleteMaterialAssignment(id) {
    return api.delete(`/material-assignments/${id}`)
  },

  // 批量删除物料分配
  batchDeleteMaterialAssignments(ids) {
    console.log('[Frontend API] Batch delete called')
    console.log('[Frontend API] IDs:', ids)
    console.log('[Frontend API] IDs type:', typeof ids, Array.isArray(ids))
    console.log('[Frontend API] IDs length:', ids?.length)
    console.log('[Frontend API] First few IDs:', ids?.slice(0, 5))
    console.log('[Frontend API] Request body:', JSON.stringify({ ids }))
    return api.delete('/material-assignments/batch', { data: { ids } })
  },

  // 批量创建物料分配
  batchCreateMaterialAssignments(packingPlanId, assignments) {
    console.log('[Frontend API] Batch create called')
    console.log('[Frontend API] Plan ID:', packingPlanId)
    console.log('[Frontend API] Assignments count:', assignments?.length)
    return api.post('/material-assignments/batch', {
      packing_plan_id: packingPlanId,
      assignments: assignments
    })
  }
}