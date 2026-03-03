import { ref, computed, onMounted } from 'vue'
import { userApi } from '@/api/user'

export function usePermissions() {
  // Reactive state
  const currentUser = ref(null)
  const users = ref({})
  const loading = ref(false)

  // Computed permissions
  const permissions = computed(() => {
    if (!currentUser.value) {
      return {
        isAdmin: false,
        currentUserId: null,
        canCreatePlan: false,
        canImport: false
      }
    }

    return {
      isAdmin: currentUser.value.role === 'admin',
      currentUserId: currentUser.value.id,
      canCreatePlan: true,
      canImport: currentUser.value.role === 'admin' || currentUser.value.permissions?.includes('import')
    }
  })

  // Methods
  const loadCurrentUser = async () => {
    loading.value = true
    try {
      const response = await userApi.getCurrentUser()
      currentUser.value = response.data
    } catch (error) {
      console.error('获取当前用户信息失败:', error)
    } finally {
      loading.value = false
    }
  }

  const loadUserMap = async () => {
    try {
      const response = await userApi.getUserList()
      const userList = response.data || []
      
      // Convert to map for quick lookup - prioritize full_name over username
      users.value = userList.reduce((map, user) => {
        map[user.id] = user.full_name || user.username || user.name || '未知用户'
        return map
      }, {})
    } catch (error) {
      console.error('获取用户列表失败:', error)
    }
  }

  const getUserName = (userId) => {
    return users.value[userId] || '未知用户'
  }

  const canEditPlan = (plan) => {
    if (permissions.value.isAdmin) return true
    if (plan.status === 'published') return false
    return plan.created_by === permissions.value.currentUserId
  }

  const canDeletePlan = (plan) => {
    if (plan.status === 'published') return false
    return permissions.value.isAdmin || plan.created_by === permissions.value.currentUserId
  }

  const canPublishPlan = (plan) => {
    if (plan.status !== 'draft') return false
    return canEditPlan(plan)
  }

  const canUpgradePlan = (plan) => {
    if (plan.status !== 'published') return false
    return permissions.value.isAdmin || plan.created_by === permissions.value.currentUserId
  }

  const canTransferOwnership = (plan) => {
    return permissions.value.isAdmin || plan.created_by === permissions.value.currentUserId
  }

  // Initialize
  onMounted(() => {
    loadCurrentUser()
    loadUserMap()
  })

  return {
    // State
    currentUser,
    users,
    loading,
    
    // Computed
    permissions,
    
    // Methods
    loadCurrentUser,
    loadUserMap,
    getUserName,
    canEditPlan,
    canDeletePlan,
    canPublishPlan,
    canUpgradePlan,
    canTransferOwnership
  }
}