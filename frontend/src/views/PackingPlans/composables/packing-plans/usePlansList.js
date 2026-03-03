import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { packingPlanApi } from '@/services/packing-plans'

export function usePlansList() {
  // Reactive state
  const plans = ref([])
  const projects = ref([])
  const loading = ref(false)
  const searchKeyword = ref('')
  const selectedPlanId = ref(null)
  const expandedActions = ref(null)

  // 未分配物料对话框状态
  const unassignedMaterialsDialog = ref({
    visible: false,
    planId: null,
    materials: []
  })

  // Computed
  const filteredPlans = computed(() => {
    if (!searchKeyword.value) return plans.value
    
    const keyword = searchKeyword.value.toLowerCase()
    return plans.value.filter(plan => 
      plan.plan_name?.toLowerCase().includes(keyword) ||
      plan.project_name?.toLowerCase().includes(keyword) ||
      plan.created_by_name?.toLowerCase().includes(keyword)
    )
  })

  // Methods
  const loadPlans = async () => {
    loading.value = true
    try {
      const response = await packingPlanApi.getPackingPlans()
      // 处理分页响应格式
      if (response.data?.items) {
        plans.value = response.data.items || []
      } else {
        plans.value = response.data || []
      }
    } catch (error) {
      console.error('加载装箱方案列表失败:', error)
      // 如果是认证错误，强制重新登录
      if (error.response?.status === 403 && error.response?.data?.message === 'Not authenticated') {
        ElMessage.error('登录已过期，正在跳转到登录页面...')
        const { useAuthStore } = await import('@/store/auth')
        const authStore = useAuthStore()
        authStore.logout()
        // API拦截器会处理重定向，这里不需要重复处理
        return
      }
      ElMessage.error('加载装箱方案列表失败: ' + (error.response?.data?.detail || error.message))
    } finally {
      loading.value = false
    }
  }

  const loadProjects = async () => {
    try {
      const response = await packingPlanApi.getProjects()
      // 确保返回数组格式
      if (response.data?.items) {
        projects.value = response.data.items || []
      } else if (Array.isArray(response.data)) {
        projects.value = response.data
      } else {
        projects.value = []
      }
    } catch (error) {
      console.error('加载项目列表失败:', error)
      projects.value = []
    }
  }

  const deletePlan = async (planId) => {
    try {
      await ElMessageBox.confirm(
        '确定要删除这个装箱方案吗？\n\n注意：删除后的方案将移至回收站，可以恢复。',
        '删除确认',
        {
          confirmButtonText: '确定删除',
          cancelButtonText: '取消',
          type: 'warning',
          dangerouslyUseHTMLString: true
        }
      )

      await packingPlanApi.deletePackingPlan(planId)
      ElMessage.success('装箱方案已删除')
      await loadPlans() // 重新加载列表
    } catch (error) {
      // 用户取消操作
      if (error === 'cancel' || error === 'close') {
        return
      }
      console.error('删除装箱方案失败:', error)
      ElMessage.error('删除装箱方案失败: ' + (error.response?.data?.detail || error.message))
    }
  }

  const publishPlan = async (plan) => {
    if (plan.status === 'published') {
      ElMessage.info('方案已经是发布状态')
      return
    }

    try {
      await ElMessageBox.confirm(
        `确定要发布方案"${plan.plan_name}"吗？\n\n发布后方案将变为只读状态，如需修改请升版。`,
        '发布确认',
        {
          confirmButtonText: '确定发布',
          cancelButtonText: '取消',
          type: 'warning',
          dangerouslyUseHTMLString: true
        }
      )

      await packingPlanApi.publishPackingPlan(plan.id)
      ElMessage.success('方案发布成功')
      await loadPlans() // 重新加载列表
    } catch (error) {
      // 用户取消操作
      if (error === 'cancel' || error === 'close') {
        return
      }

      // 检查是否是未分配物料错误
      const errorData = error.response?.data
      console.log('Publish error:', error)
      console.log('Error data:', errorData)

      if (errorData && errorData.error_type === 'unassigned_materials') {
        // 显示未分配物料对话框
        unassignedMaterialsDialog.value = {
          visible: true,
          planId: plan.id,
          materials: errorData.materials || []
        }
        return
      }

      // 显示验证错误信息（如工作流人员缺失等）
      if (errorData && errorData.detail) {
        ElMessage.error(errorData.detail)
        return
      }

      // 其他错误
      console.error('发布方案失败:', error)
      ElMessage.error('发布方案失败，请稍后重试')
    }
  }

  const selectPlan = (plan) => {
    selectedPlanId.value = plan.id
  }

  const toggleActions = (planId) => {
    expandedActions.value = expandedActions.value === planId ? null : planId
  }

  // Initialize data
  onMounted(() => {
    loadPlans()
    loadProjects()
  })

  return {
    // State
    plans,
    projects,
    loading,
    searchKeyword,
    selectedPlanId,
    expandedActions,
    unassignedMaterialsDialog, // 新增：未分配物料对话框状态

    // Computed
    filteredPlans,

    // Methods
    loadPlans,
    loadProjects,
    deletePlan,
    publishPlan,
    selectPlan,
    toggleActions
  }
}