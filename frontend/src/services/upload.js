import api from './api'

export const uploadApi = {
  // 检测Excel文件中的项目信息
  detectProjects(formData) {
    return api.post('/upload/materials/detect-projects', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  },

  // 导入装箱清单
  importPackingList(formData) {
    return api.post('/upload/packing-plans/import', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  },

  // 导出装箱清单
  exportPackingList(planId) {
    return api.get(`/upload/packing-plans/${planId}/export/packing-list`, {
      responseType: 'blob'
    })
  },

  // 导出箱件清单
  exportContainerList(planId) {
    return api.get(`/upload/packing-plans/${planId}/export/container-list`, {
      responseType: 'blob'
    })
  }
}