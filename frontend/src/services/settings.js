import api from './api'

/**
 * 设置相关API
 * 用于获取系统配置选项，如包装方式、包装供应商等
 */
export const settingsApi = {
  /**
   * 获取包装方式列表
   * @returns {Promise} 包装方式数组
   */
  getPackagingMethods() {
    return api.get('/settings?setting_type=PACKAGING_METHOD')
  },

  /**
   * 获取包装供应商列表
   * @returns {Promise} 包装供应商数组
   */
  getPackagingSuppliers() {
    return api.get('/settings?setting_type=PACKAGING_SUPPLIER')
  },

  /**
   * 获取工厂列表
   * @returns {Promise} 工厂数组
   */
  getFactories() {
    return api.get('/settings?setting_type=FACTORY')
  },

  /**
   * 获取所有设置
   * @returns {Promise} 设置对象
   */
  getAllSettings() {
    return api.get('/settings/')
  },

  /**
   * 创建设置
   * @param {Object} data - 设置数据
   * @returns {Promise}
   */
  createSetting(data) {
    return api.post('/settings', data)
  },

  /**
   * 创建或更新设置（通过key）
   * 如果key已存在则更新，不存在则创建
   * @param {Object} data - 设置数据
   * @returns {Promise}
   */
  upsertSetting(data) {
    return api.put('/settings/upsert', data)
  },

  /**
   * 更新设置
   * @param {number} id - 设置ID
   * @param {Object} data - 设置数据
   * @returns {Promise}
   */
  updateSetting(id, data) {
    return api.put(`/settings/${id}`, data)
  },

  /**
   * 删除设置
   * @param {number} id - 设置ID
   * @returns {Promise}
   */
  deleteSetting(id) {
    return api.delete(`/settings/${id}`)
  },

  /**
   * 更新设置（旧方法）
   * @param {Object} data - 设置数据
   * @returns {Promise}
   */
  updateSettings(data) {
    return api.put('/settings/', data)
  }
}
