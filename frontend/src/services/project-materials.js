/**
 * 项目物料对比和导出 API 服务
 */
import api from './api'

export const projectMaterialApi = {
  /**
   * 对比两个项目的物料
   * @param {number} sourceId - 源项目ID
   * @param {number} targetId - 目标项目ID
   * @returns {Promise} 对比结果
   */
  compareProjects(sourceId, targetId) {
    return api.get('/project-materials/compare', {
      params: { source_id: sourceId, target_id: targetId }
    })
  },

  /**
   * 应用物料同步决策
   * @param {Object} data - 同步请求数据
   * @param {number} data.source_project_id - 源项目ID
   * @param {number} data.target_project_id - 目标项目ID
   * @param {Array} data.decisions - 决策列表
   * @returns {Promise} 同步结果
   */
  applySyncDecisions(data) {
    return api.post('/project-materials/apply-sync', data)
  },

  /**
   * 导出项目物料
   * @param {number} projectId - 项目ID
   * @param {string} format - 导出格式 (xlsx 或 xls)
   * @returns {Promise} 文件流
   */
  exportProjectMaterials(projectId, format = 'xlsx') {
    return api.get(`/project-materials/export/${projectId}`, {
      params: { format },
      responseType: 'blob'
    })
  },

  /**
   * 导出所有物料（可选按项目筛选）
   * @param {number|null} projectId - 项目ID（可选）
   * @param {string} format - 导出格式
   * @returns {Promise} 文件流
   */
  exportAllMaterials(projectId = null, format = 'xlsx') {
    const params = { format }
    if (projectId) {
      params.project_id = projectId
    }
    return api.get('/project-materials/export', {
      params,
      responseType: 'blob'
    })
  },

  /**
   * 下载导出的文件
   * @param {Blob} blob - 文件数据
   * @param {string} filename - 文件名
   */
  downloadFile(blob, filename) {
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
  },

  /**
   * 复制项目物料
   * @param {Object} data - 复制请求数据
   * @param {number} data.source_project_id - 源项目ID
   * @param {number} data.target_project_id - 目标项目ID
   * @param {boolean} data.overwrite_existing - 是否覆盖已存在的物料
   * @returns {Promise} 复制结果
   */
  copyMaterials(data) {
    return api.post('/project-materials/copy', data, {
      timeout: 120000  // 2分钟超时，因为复制大量物料可能需要较长时间
    })
  }
}
