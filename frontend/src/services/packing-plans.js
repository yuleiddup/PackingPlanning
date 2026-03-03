import api from './api'

export const packingPlanApi = {
  // 获取装箱方案列表
  getPlans(params) {
    return api.get('/packing-plans/', { params })
  },

  getPackingPlans(params) {
    return api.get('/packing-plans/', { params })
  },

  // 创建装箱方案
  createPlan(data) {
    return api.post('/packing-plans/', data)
  },

  createPackingPlan(data) {
    return api.post('/packing-plans/', data)
  },

  // 获取装箱方案详情
  getPlanDetail(id) {
    return api.get(`/packing-plans/${id}`)
  },

  getPackingPlan(id) {
    return api.get(`/packing-plans/${id}`)
  },

  // 更新装箱方案
  updatePlan(id, data) {
    return api.put(`/packing-plans/${id}`, data)
  },

  updatePackingPlan(id, data) {
    return api.put(`/packing-plans/${id}`, data)
  },

  // 删除装箱方案
  deletePlan(id) {
    return api.delete(`/packing-plans/${id}`)
  },

  deletePackingPlan(id) {
    return api.delete(`/packing-plans/${id}`)
  },

  // 移动到回收站
  moveToRecycleBin(id, confirmed = false) {
    return api.post(`/packing-plans/${id}/move-to-recycle-bin?confirmed=${confirmed}`)
  },

  // 批量删除（移动到回收站）
  batchDelete(planIds, confirmed = false) {
    return api.post(`/packing-plans/batch-delete?confirmed=${confirmed}`, planIds)
  },

  // 回收站相关操作
  getRecycleBinPlans() {
    return api.get('/packing-plans/recycle-bin')
  },

  restoreFromRecycleBin(id) {
    return api.post(`/packing-plans/${id}/restore`)
  },

  permanentlyDelete(id) {
    return api.delete(`/packing-plans/${id}/permanent`)
  },

  // 调试：获取所有方案（包括回收站）
  debugAllPlans() {
    return api.get('/packing-plans/debug/all')
  },

  // 箱件管理
  addContainer(data) {
    return api.post('/containers', data)
  },

  updateContainer(id, data) {
    return api.put(`/containers/${id}`, data)
  },

  deleteContainer(id) {
    return api.delete(`/containers/${id}`)
  },

  // 物料分配管理
  getMaterialAssignments(containerId) {
    return api.get(`/material-assignments/?container_id=${containerId}`)
  },

  addMaterialAssignment(data) {
    return api.post('/material-assignments', data)
  },

  updateMaterialAssignment(id, data) {
    return api.put(`/material-assignments/${id}`, data)
  },

  deleteMaterialAssignment(id) {
    return api.delete(`/material-assignments/${id}`)
  },

  // 审批装箱方案
  approvePackingPlan(id) {
    return api.post(`/packing-plans/${id}/approve`)
  },

  // 发布装箱方案
  publishPackingPlan(id) {
    return api.post(`/packing-plans/${id}/publish`)
  },

  // 升级装箱方案版本
  upgradePackingPlan(id) {
    return api.post(`/packing-plans/${id}/upgrade`)
  },

  // 升级方案版本（新版本管理）
  upgradePlan(id, data) {
    return api.post(`/packing-plans/${id}/upgrade`, data)
  },

  // 获取版本历史
  getVersionHistory(id) {
    return api.get(`/packing-plans/${id}/versions`)
  },

  // 获取版本快照
  getVersionSnapshot(id, version) {
    return api.get(`/packing-plans/${id}/versions/${version}/snapshot`)
  },

  // 转移所有权
  transferOwnership(id, data) {
    return api.put(`/packing-plans/${id}/transfer-ownership`, data)
  },

  // 导出装箱清单
  exportPackingList(id) {
    return api.get(`/upload/packing-plans/${id}/export/packing-list`, {
      responseType: 'blob'
    })
  },

  // 导出箱件清单
  exportContainerList(id) {
    return api.get(`/upload/packing-plans/${id}/export/container-list`, {
      responseType: 'blob'
    })
  },

  // 获取项目列表
  getProjects() {
    return api.get('/projects/')
  },

  // 导入装箱清单
  importPackingList(formData) {
    return api.post('/upload/packing-plans/import', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      },
      timeout: 300000  // 5 minutes for import operations (large files can take time)
    })
  },

  // 导入装箱方案
  importPackingPlan(formData) {
    return api.post('/upload/packing-plans/import', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      },
      timeout: 300000  // 5 minutes for import operations (large files can take time)
    })
  },

  // 预览装箱方案（解析Excel但不导入）
  previewPackingPlan(formData) {
    return api.post('/upload/packing-plans/preview', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      },
      timeout: 60000  // 1 minute for preview operations
    })
  },

  // 克隆装箱方案
  clonePlan(id, data) {
    return api.post(`/packing-plans/${id}/clone`, data, {
      timeout: 300000  // 5 minutes for clone operations (can take long with many materials)
    })
  },

  // 对比装箱方案
  comparePlans(sourceId, targetId) {
    return api.get(`/packing-plans/compare?source_id=${sourceId}&target_id=${targetId}`)
  },

  // 根据对比决策另存为新方案
  saveComparisonAsNewPlan(data) {
    return api.post('/packing-plans/save-comparison', data, {
      timeout: 300000  // 5 minutes for save operations
    })
  },

  // 更新装箱方案的最后修改时间
  touchPackingPlan(id) {
    return api.put(`/packing-plans/${id}/touch`)
  }
}