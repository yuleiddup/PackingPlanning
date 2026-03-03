import api from './api'

export const userApi = {
  // 获取用户列表
  getUsers(params) {
    return api.get('/users/', { params })
  },

  // 创建用户
  createUser(data) {
    return api.post('/users/', data)
  },

  // 获取用户详情
  getUserDetail(id) {
    return api.get(`/users/${id}`)
  },

  // 更新用户
  updateUser(id, data) {
    return api.put(`/users/${id}`, data)
  },

  // 删除用户
  deleteUser(id) {
    return api.delete(`/users/${id}`)
  },

  // 获取当前用户信息
  getCurrentUser() {
    return api.get('/users/me')
  },

  // 重置密码
  resetPassword(id, data) {
    return api.post(`/users/${id}/reset-password`, data)
  },

  // 更改用户状态
  updateUserStatus(id, isActive) {
    return api.put(`/users/${id}/status`, { is_active: isActive })
  }
}