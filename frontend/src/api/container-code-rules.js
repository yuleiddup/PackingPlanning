import api from '@/services/api'

export const containerCodeRuleApi = {
  // 获取箱件编码规则列表
  getContainerCodeRules() {
    return api.get('/settings/container-code-rules')
  },

  // 创建箱件编码规则
  createContainerCodeRule(data) {
    return api.post('/settings/container-code-rules', data)
  },

  // 更新箱件编码规则
  updateContainerCodeRule(id, data) {
    return api.put(`/settings/container-code-rules/${id}`, data)
  },

  // 删除箱件编码规则
  deleteContainerCodeRule(id) {
    return api.delete(`/settings/container-code-rules/${id}`)
  },

  // 设置默认箱件编码规则
  setDefaultContainerCodeRule(id) {
    return api.post(`/settings/container-code-rules/${id}/set-default`)
  }
}
