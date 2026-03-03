import api from './api'

export const materialApi = {
  // 获取物料列表
  getMaterials(params) {
    return api.get('/materials/', { params })
  },

  // 创建物料
  createMaterial(data) {
    return api.post('/materials/', data)
  },

  // 获取物料详情
  getMaterial(id) {
    return api.get(`/materials/${id}`)
  },

  // 更新物料
  updateMaterial(id, data) {
    return api.put(`/materials/${id}`, data)
  },

  // Delete single material
  deleteMaterial(id) {
    return api.delete(`/materials/${id}`)
  },

  // Batch delete materials (optimized - single API call)
  batchDeleteMaterials(ids) {
    return api.post('/materials/batch-delete', ids)
  },

  // 清空所有物料
  clearAllMaterials() {
    return api.delete('/materials/clear-all')
  },

  // 获取物料分类
  getCategories() {
    return api.get('/materials/categories')
  },

  // 导入物料
  importMaterials(file, projectId = null) {
    const formData = new FormData()
    formData.append('file', file)
    if (projectId !== null) {
      formData.append('project_id', projectId)
    }
    return api.post('/upload/materials/import', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  },

  // 下载导入模板
  downloadTemplate() {
    return api.get('/upload/materials/template', {
      responseType: 'blob'
    })
  },

  /**
   * 批量导入物料（数据方式）
   * 用于在编辑页面直接导入解析好的物料数据
   * @param {Object} data - 导入数据
   * @param {Array} data.materials_data - 物料数据数组
   * @param {number} data.project_id - 项目ID
   * @param {number} data.plan_id - 方案ID（可选）
   * @returns {Promise} 导入结果
   */
  batchImportMaterials(data) {
    return api.post('/materials/batch-import', data)
  }
}