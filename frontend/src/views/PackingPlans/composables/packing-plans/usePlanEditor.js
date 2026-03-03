import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { packingPlanApi } from '@/services/packing-plans'
import { useAuthStore } from '@/store/auth'

export function usePlanEditor() {
  const route = useRoute()
  const router = useRouter()
  const authStore = useAuthStore()
  
  // Reactive state
  const plan = ref(null)
  const loading = ref(false)
  const saving = ref(false)
  const exporting = ref(false)
  const error = ref('')
  const hasEverSaved = ref(true)
  const justSaved = ref(false)
  
  // Alert states
  const showPublishedAlert = ref(false)
  const showReadonlyAlert = ref(false)
  const showUnsavedWarning = ref(false)
  
  // Auto-dismiss timers
  let publishedAlertTimer = null
  let readonlyAlertTimer = null
  let justSavedTimer = null

  // Computed
  const planId = computed(() => parseInt(route.params.id, 10))
  const isPopupMode = computed(() => route.query.popup === 'true')
  const isReadonlyMode = computed(() => {
    return route.query.readonly === 'true' || plan.value?.status === 'published'
  })
  
  const canEditPlan = computed(() => {
    if (isReadonlyMode.value) return false
    // Add more permission logic here
    return true
  })
  
  const canUpgradePlan = computed(() => {
    if (!plan.value) return false

    // 只有已发布的方案才能升版
    if (plan.value.status !== 'published') {
      return false
    }

    const currentUser = authStore.user
    if (!currentUser) return false

    // 管理员可以升版任何已发布的方案
    if (currentUser.role === 'admin') {
      return true
    }

    // 方案创建者可以升版自己的已发布方案
    return plan.value.created_by === currentUser.id
  })

  // Methods
  const loadPlan = async (id = planId.value) => {
    if (!id) return
    
    loading.value = true
    error.value = ''
    
    try {
      const response = await packingPlanApi.getPackingPlan(id)
      plan.value = response.data
      
      // Show alerts based on plan status
      if (plan.value.status === 'published' && !route.query.readonly) {
        showPublishedAlert.value = true
        publishedAlertTimer = setTimeout(() => {
          showPublishedAlert.value = false
        }, 10000)
      }
      
      if (route.query.readonly === 'true') {
        showReadonlyAlert.value = true
        readonlyAlertTimer = setTimeout(() => {
          showReadonlyAlert.value = false
        }, 5000)
      }
      
    } catch (err) {
      console.error('加载装箱方案失败:', err)
      error.value = err.response?.data?.detail || err.message || '加载失败'
      ElMessage.error('加载装箱方案失败: ' + error.value)
    } finally {
      loading.value = false
    }
  }

  const savePlan = async () => {
    if (!plan.value) return false
    
    saving.value = true
    
    try {
      // This would include pending changes logic
      await packingPlanApi.updatePackingPlan(plan.value.id, plan.value)
      
      hasEverSaved.value = true
      justSaved.value = true
      
      // Auto-hide "just saved" indicator
      if (justSavedTimer) clearTimeout(justSavedTimer)
      justSavedTimer = setTimeout(() => {
        justSaved.value = false
      }, 3000)
      
      ElMessage.success('装箱方案保存成功')
      return true
      
    } catch (err) {
      console.error('保存装箱方案失败:', err)
      ElMessage.error('保存装箱方案失败: ' + (err.response?.data?.detail || err.message))
      return false
    } finally {
      saving.value = false
    }
  }

  const handleRetry = () => {
    loadPlan()
  }

  const closePlanEditor = () => {
    // TODO: Check for unsaved changes
    if (isPopupMode.value) {
      window.close()
    } else {
      router.push('/packing-plans')
    }
  }

  const closePublishedAlert = () => {
    showPublishedAlert.value = false
    if (publishedAlertTimer) {
      clearTimeout(publishedAlertTimer)
      publishedAlertTimer = null
    }
  }

  const closeReadonlyAlert = () => {
    showReadonlyAlert.value = false
    if (readonlyAlertTimer) {
      clearTimeout(readonlyAlertTimer)
      readonlyAlertTimer = null
    }
  }

  const closeUnsavedWarning = () => {
    showUnsavedWarning.value = false
  }

  // Watchers
  watch(() => route.params.id, (newId) => {
    if (newId) {
      loadPlan(newId)
    }
  })

  // Cleanup
  const cleanup = () => {
    if (publishedAlertTimer) clearTimeout(publishedAlertTimer)
    if (readonlyAlertTimer) clearTimeout(readonlyAlertTimer)
    if (justSavedTimer) clearTimeout(justSavedTimer)
  }

  // Initialize
  onMounted(() => {
    if (planId.value) {
      loadPlan()
    }
  })

  // Cleanup on unmount
  onUnmounted(() => {
    cleanup()
  })

  return {
    // State
    plan,
    loading,
    saving,
    exporting,
    error,
    hasEverSaved,
    justSaved,
    showPublishedAlert,
    showReadonlyAlert,
    showUnsavedWarning,
    
    // Computed
    planId,
    isPopupMode,
    isReadonlyMode,
    canEditPlan,
    canUpgradePlan,
    
    // Methods
    loadPlan,
    savePlan,
    handleRetry,
    closePlanEditor,
    closePublishedAlert,
    closeReadonlyAlert,
    closeUnsavedWarning
  }
}