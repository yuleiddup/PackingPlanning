import api from './api'

/**
 * 草稿变更记录 API 服务
 */
export const draftChangesApi = {
  /**
   * 获取变更历史列表
   * @param {number} planId - 装箱方案ID
   * @param {object} params - 查询参数
   * @param {string} params.change_type - 变更类型筛选
   * @param {string} params.entity_type - 实体类型筛选
   * @param {string} params.start_date - 开始时间
   * @param {string} params.end_date - 结束时间
   * @param {number} params.is_archived - 是否已归档
   * @param {number} params.page - 页码
   * @param {number} params.page_size - 每页数量
   */
  getChanges(planId, params = {}) {
    return api.get(`/draft-changes/${planId}`, { params })
  },

  /**
   * 获取单个变更详情
   * @param {number} changeId - 变更记录ID
   */
  getChangeDetail(changeId) {
    return api.get(`/draft-changes/detail/${changeId}`)
  },

  /**
   * 获取Changelog预览
   * @param {number} planId - 装箱方案ID
   */
  getChangelogPreview(planId) {
    return api.get(`/draft-changes/${planId}/changelog`)
  },

  /**
   * 归档变更记录
   * @param {number} planId - 装箱方案ID
   */
  archiveChanges(planId) {
    return api.post(`/draft-changes/${planId}/archive`)
  },

  /**
   * 删除指定方案的所有变更历史记录（仅管理员）
   * @param {number} planId - 装箱方案ID
   */
  deleteAllChanges(planId) {
    return api.delete(`/draft-changes/${planId}`)
  }
}

export default draftChangesApi
