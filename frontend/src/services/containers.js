import api from './api'

export const containerApi = {
  // 获取容器列表
  getContainers(params) {
    return api.get('/containers/', { params })
  },

  // 创建容器
  createContainer(data) {
    return api.post('/containers/', data)
  },

  // 获取容器详情
  getContainer(id) {
    return api.get(`/containers/${id}`)
  },

  // 更新容器
  updateContainer(id, data) {
    return api.put(`/containers/${id}`, data)
  },

  // 批量更新容器
  batchUpdateContainers(updates) {
    // 清理数据：移除undefined字段
    const cleanUpdates = updates.map(item => {
      const cleaned = {}
      Object.keys(item).forEach(key => {
        if (item[key] !== undefined) {
          cleaned[key] = item[key]
        }
      })
      return cleaned
    })

    // 后端期望接收 {updates: [...]} 格式
    return api.put('/containers/batch', { updates: cleanUpdates })
  },

  // 删除容器
  deleteContainer(id) {
    return api.delete(`/containers/${id}`)
  }
}