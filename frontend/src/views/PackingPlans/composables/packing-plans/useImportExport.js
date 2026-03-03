import { ref } from 'vue'
import { ElMessage } from 'element-plus'

export function useImportExport() {
  const exporting = ref(false)
  const showExportDialog = ref(false)
  const selectedPlanForExport = ref(null)
  const selectedProjectName = ref('')

  const openExportDialog = (plan, projectName = '未知项目') => {
    if (!plan) {
      ElMessage.error('方案信息不存在')
      return
    }
    
    // 检查方案是否已发布
    if (plan.status !== 'published') {
      ElMessage.warning('只能导出已发布的装箱方案')
      return
    }
    
    selectedPlanForExport.value = plan
    selectedProjectName.value = projectName
    showExportDialog.value = true
  }

  const closeExportDialog = () => {
    showExportDialog.value = false
    selectedPlanForExport.value = null
    selectedProjectName.value = ''
  }

  // 兼容性方法 - 保持与原有代码的兼容性
  const exportPlan = (plan, projectName) => {
    openExportDialog(plan, projectName)
  }

  return {
    exporting,
    showExportDialog,
    selectedPlanForExport,
    selectedProjectName,
    openExportDialog,
    closeExportDialog,
    exportPlan
  }
}