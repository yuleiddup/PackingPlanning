import api from './api'

export const authAPI = {
  // 用户登录
  login(credentials) {
    return api.post('/auth/login', credentials)
  },

  // 用户注册
  register(userInfo) {
    return api.post('/auth/register', userInfo)
  },

  // 获取当前用户信息
  getCurrentUser() {
    return api.get('/auth/me')
  },

  // 用户登出
  logout() {
    return api.post('/auth/logout')
  }
}