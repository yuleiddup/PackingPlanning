import api from './api'

export const boxCodeApi = {
  // 获取可用的箱号前缀
  getAvailablePrefixes() {
    return api.get('/box-codes/prefixes')
  },

  // 生成箱号序列
  generateBoxCode(data) {
    return api.post('/box-codes/generate', data)
  },

  // 验证箱号格式
  validateBoxCode(data) {
    return api.post('/box-codes/validate', data)
  },

  // 获取下一个序号
  getNextSequenceNumber(prefixCode) {
    return api.get(`/box-codes/next-sequence/${prefixCode}`)
  },

  // 创建箱号编码规则
  createBoxCodeRule(data) {
    return api.post('/box-codes/rules', data)
  },

  // 更新箱号编码规则
  updateBoxCodeRule(ruleId, data) {
    return api.put(`/box-codes/rules/${ruleId}`, data)
  },

  // 删除箱号编码规则
  deleteBoxCodeRule(ruleId) {
    return api.delete(`/box-codes/rules/${ruleId}`)
  },

  // 初始化默认规则
  initializeDefaultRules() {
    return api.post('/box-codes/rules/initialize')
  },

  // 获取箱号生成示例
  getBoxCodeDemo() {
    return api.get('/box-codes/demo')
  }
}