import axios from 'axios'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/store/auth'
import router from '@/router'

// 创建axios实例
const api = axios.create({
  baseURL: '/api',
  timeout: 10000
})

// 请求拦截器
api.interceptors.request.use(
  (config) => {
    const authStore = useAuthStore()
    if (authStore.token) {
      config.headers.Authorization = `Bearer ${authStore.token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器
api.interceptors.response.use(
  (response) => {
    return response
  },
  (error) => {
    const authStore = useAuthStore()
    
    if (error.response) {
      const { status, data } = error.response
      
      switch (status) {
        case 401:
          // 401未授权：直接跳转到登录页，不停留在当前页面
          ElMessage.error('登录已过期，请重新登录')
          authStore.logout()
          // 直接跳转到登录页面
          if (router.currentRoute.value.path !== '/login') {
            router.replace('/login')
          }
          break
        case 403:
          // 403权限不足：可能是token过期或权限问题
          ElMessage.error(data?.message || '权限不足')
          authStore.logout()
          // 也跳转到登录页面
          if (router.currentRoute.value.path !== '/login') {
            router.replace('/login')
          }
          break
        case 404:
          ElMessage.error('请求的资源不存在')
          break
        case 422:
          // 422验证错误：由各组件自行处理错误消息，不在此显示
          // 后端返回的detail字段包含用户友好的中文错误消息
          break
        case 500:
          ElMessage.error('服务器内部错误')
          break
        default:
          ElMessage.error(data?.detail || data?.message || '请求失败')
      }
    } else if (error.request) {
      if (error.code === 'ECONNABORTED' && error.message.includes('timeout')) {
        // Skip timeout warnings for clone and import operations (they can legitimately take 5 minutes)
        const isLongOperation = error.config?.url?.includes('/clone') || error.config?.url?.includes('/import')
        if (!isLongOperation) {
          ElMessage.error('请求超时，请检查网络连接或稍后重试')
        }
      } else {
        ElMessage.error('网络连接失败')
      }
    } else {
      ElMessage.error('请求配置错误')
    }
    
    return Promise.reject(error)
  }
)

export default api