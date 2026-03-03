import api from '@/services/api'

export const containerPrefixApi = {
  // 获取箱件前缀列表
  getContainerPrefixes() {
    return api.get('/container-prefixes/')
  },

  // 创建箱件前缀
  createContainerPrefix(data) {
    return api.post('/container-prefixes/', data)
  },

  // 更新箱件前缀
  updateContainerPrefix(id, data) {
    return api.put(`/container-prefixes/${id}`, data)
  },

  // 删除箱件前缀
  deleteContainerPrefix(id) {
    return api.delete(`/container-prefixes/${id}`)
  },

  // 批量更新排序
  async updateContainerPrefixSort(sortData) {
    console.log('API call: updateContainerPrefixSort', sortData)
    console.log('发送到后端的数据:', JSON.stringify(sortData, null, 2))
    
    try {
      const response = await api.put('/container-prefixes/sort', sortData)
      return response
    } catch (error) {
      console.error('排序API调用失败:', error)
      console.error('错误状态码:', error.response?.status)
      console.error('错误响应数据:', error.response?.data)
      console.error('错误详细信息:', JSON.stringify(error.response?.data, null, 2))
      throw error
    }
  },

  // 同步排序规则
  syncContainerSortRule() {
    return api.post('/container-prefixes/sync-sort-rule')
  }
}