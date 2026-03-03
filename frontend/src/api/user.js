import api from '@/services/api'

export const userApi = {
  // 获取当前用户信息
  getCurrentUser() {
    return api.get('/auth/me')
  },

  // 获取用户列表
  getUserList() {
    return api.get('/users/')
  },

  // 更新用户信息
  updateProfile(userData) {
    return api.put('/users/profile', userData)
  },

  // 修改密码
  changePassword(passwordData) {
    return api.put('/users/change-password', passwordData)
  },

  // 上传头像
  uploadAvatar(file) {
    const formData = new FormData()
    formData.append('avatar', file)
    return api.post('/users/avatar', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  },

  // 获取用户统计信息
  getUserStats() {
    return api.get('/users/stats')
  }
}