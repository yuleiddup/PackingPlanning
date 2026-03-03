<template>
  <div class="packing-plans-page">
    <!-- Page Header -->
    <PageHeader 
      title="装箱方案" 
      :actions="headerActions"
      :debug-info="debugInfo"
      @action="handleHeaderAction"
    />
    
    <!-- Search Bar -->
    <PlanSearchBar
      v-model="searchKeyword"
      :filtered-count="filteredPlans.length"
    />

    <!-- Selection Counter -->
    <div v-if="selectionCount > 0" class="selection-counter-badge">
      <span :class="{ 'ready-to-compare': selectionCount === 2 }">
        {{ selectionMessage }}
      </span>
      <el-button size="small" text @click="clearSelection">
        清除选择
      </el-button>
    </div>

    <!-- Plans Table -->
    <div class="table-container">
      <PlanTable
        :plans="filteredPlans"
        :selected-plan-id="selectedPlanId"
        :selected-plans="selectedPlans"
        :expanded-actions="expandedActions"
        :permissions="permissions"
        :projects="projects"
        :users="users"
        @select="selectPlan"
        @toggle-selection="handleSelectPlan"
        @select-all="handleSelectAll"
        @toggle-actions="toggleActions"
        @view-detail="viewDetail"
        @open-editor="openPlanEditorPage"
        @export="handleExportPlan"
        @publish="publishPlan"
        @delete="deletePlan"
        @transfer-ownership="showTransferOwnershipDialog"
        @upgrade="openUpgradeDialog"
        @version-history="showVersionHistory"
      />
    </div>
    
    <!-- Loading State -->
    <div v-if="loading" class="loading-container" v-loading="loading">
      加载中...
    </div>
    
    <!-- Import Dialog -->
    <ImportDialog 
      v-model="showImportDialog"
      @success="handleImportSuccess"
    />
    
    <!-- Export Dialog -->
    <ExportDialog
      v-model="showExportDialog"
      :plan="selectedPlanForExport"
      :project-name="selectedProjectName"
      @success="handleExportSuccess"
    />

    <!-- Clone Dialog -->
    <CloneDialog
      v-model:visible="showCloneDialog"
      :plan="selectedPlanForClone"
      @success="handleCloneSuccess"
    />

    <!-- Unassigned Materials Dialog -->
    <UnassignedMaterialsDialog
      v-model="unassignedMaterialsDialog.visible"
      :plan-id="unassignedMaterialsDialog.planId"
      :material-count="unassignedMaterialsDialog.materials.length"
      @close="unassignedMaterialsDialog.visible = false"
    />

    <!-- Other dialogs would go here -->
    <!-- TODO: Extract other dialogs to separate components -->
    
    <!-- Create Plan Dialog (simplified) -->
    <el-dialog v-model="showCreateDialog" title="新建装箱方案" width="500px">
      <div class="create-form">
        <el-form :model="newPlan" label-width="100px">
          <el-form-item label="方案名称">
            <el-input v-model="newPlan.plan_name" placeholder="请输入方案名称" />
          </el-form-item>
          <el-form-item label="选择项目">
            <el-select v-model="newPlan.project_id" placeholder="请选择项目">
              <el-option
                v-for="project in projects"
                :key="project.id"
                :label="`${project.project_name}-${formatProjectCodeForDisplay(project.project_code)}`"
                :value="project.id"
              />
            </el-select>
          </el-form-item>
        </el-form>
      </div>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="createPlan" :loading="creating">创建</el-button>
      </template>
    </el-dialog>
    
    <!-- 升版备注对话框 -->
    <el-dialog
      v-model="showUpgradeRemarkDialog"
      title="升级版本"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form :model="upgradeData" label-width="100px">
        <el-form-item label="当前版本">
          <span>{{ upgradeData.plan?.version || '00' }}</span>
        </el-form-item>
        <el-form-item label="新版本">
          <span>{{ getNewVersion(upgradeData.plan?.version) }}</span>
        </el-form-item>
        <el-form-item label="升版备注" required>
          <el-input
            v-model="upgradeData.remark"
            type="textarea"
            :rows="4"
            placeholder="请输入升版备注"
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="closeUpgradeDialog">取消</el-button>
        <el-button type="primary" @click="confirmUpgrade" :loading="upgrading">
          确认升版
        </el-button>
      </template>
    </el-dialog>
    
    <!-- 版本历史对话框 -->
    <el-dialog
      v-model="showVersionHistoryDialogVisible"
      :title="`${versionHistoryData.plan?.plan_name} - 版本历史`"
      width="1200px"
      :close-on-click-modal="false"
    >
      <div class="version-history-table">
        <el-table
          :data="versionHistoryData.versions"
          style="width: 100%"
          highlight-current-row
        >
          <el-table-column prop="version" label="版本号" width="100">
            <template #default="{ row }">
              <span class="version-number">v{{ row.version }}</span>
              <el-tag v-if="row.is_current" type="success" size="small" style="margin-left: 8px">
                当前
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="80">
            <template #default="{ row }">
              <el-tag 
                :type="row.status === 'published' ? 'success' : 'info'" 
                size="small"
              >
                {{ row.status === 'published' ? '已发布' : '草稿' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="upgrade_remark" label="版本备注" min-width="200">
            <template #default="{ row }">
              {{ row.upgrade_remark || '无备注' }}
            </template>
          </el-table-column>
          <el-table-column prop="updated_at" label="最后保存时间" width="180">
            <template #default="{ row }">
              {{ row.updated_at ? new Date(row.updated_at).toLocaleString('zh-CN', {
                year: 'numeric',
                month: '2-digit',
                day: '2-digit',
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit',
                hour12: false
              }) : '未知时间' }}
            </template>
          </el-table-column>
          <el-table-column prop="created_at" label="版本创建时间" width="180">
            <template #default="{ row }">
              {{ row.created_at ? new Date(row.created_at).toLocaleString('zh-CN', {
                year: 'numeric',
                month: '2-digit',
                day: '2-digit',
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit',
                hour12: false
              }) : '未知时间' }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100">
            <template #default="{ row }">
              <el-button
                type="primary"
                size="small"
                @click.stop="viewVersion(row.version)"
              >
                查看
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
      
      <template #footer>
        <el-button @click="closeVersionHistoryDialog">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 转移所有权对话框 -->
    <el-dialog
      v-model="showTransferDialog"
      title="转移装箱方案所有权"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form :model="transferForm" label-width="100px">
        <el-form-item label="当前所有者">
          <span>{{ getCurrentOwnerName() }}</span>
        </el-form-item>
        <el-form-item label="新所有者" required>
          <el-select
            v-model="transferForm.newOwnerId"
            placeholder="请输入用户名或姓名搜索"
            style="width: 100%"
            filterable
            remote
            reserve-keyword
            :remote-method="searchUsers"
            :loading="loadingUsers"
            clearable
          >
            <el-option
              v-for="user in availableUsers"
              :key="user.id"
              :label="`${user.full_name || user.username} (${user.username})`"
              :value="user.id"
            >
              <span style="float: left">{{ user.full_name || user.username }}</span>
              <span style="float: right; color: #8492a6; font-size: 13px">{{ user.username }}</span>
            </el-option>
          </el-select>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="closeTransferDialog">取消</el-button>
        <el-button type="primary" @click="confirmTransfer" :loading="transferring">
          确认转移
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

// Components
import PageHeader from './components/PackingPlans/PageHeader.vue'
import PlanSearchBar from './components/PackingPlans/PlanSearchBar.vue'
import PlanTable from './components/PackingPlans/PlanTable.vue'
import ImportDialog from './components/PackingPlans/ImportDialog.vue'
import ExportDialog from './components/PackingPlans/ExportDialog.vue'
import CloneDialog from './components/PackingPlans/CloneDialog.vue'
import UnassignedMaterialsDialog from './components/UnassignedMaterialsDialog.vue'

// Composables
import { usePlansList } from './composables/packing-plans/usePlansList.js'
import { usePermissions } from './composables/packing-plans/usePermissions.js'
import { useImportExport } from './composables/packing-plans/useImportExport.js'
import { packingPlanApi } from '@/services/packing-plans'
import { userApi } from '@/services/users'
import { formatProjectCodeForDisplay } from '@/utils/projectUtils'

const router = useRouter()

// Use composables
const {
  plans,
  projects,
  loading,
  searchKeyword,
  selectedPlanId,
  expandedActions,
  unassignedMaterialsDialog,
  filteredPlans,
  loadPlans,
  loadProjects,
  deletePlan: deletePlanFromList,
  publishPlan,
  selectPlan,
  toggleActions
} = usePlansList()

const {
  permissions,
  users,
  getUserName,
  canEditPlan,
  canDeletePlan,
  canUpgradePlan
} = usePermissions()

const {
  showExportDialog,
  selectedPlanForExport,
  selectedProjectName,
  exportPlan,
  closeExportDialog
} = useImportExport()

// Local state
const showCreateDialog = ref(false)
const showImportDialog = ref(false)
const showUpgradeRemarkDialog = ref(false)
const showVersionHistoryDialogVisible = ref(false)
const creating = ref(false)
const newPlan = ref({
  plan_name: '',
  project_id: null
})
const upgradeData = ref({
  plan: null,
  remark: ''
})
const upgrading = ref(false)
const versionHistoryData = ref({
  plan: null,
  versions: []
})

// 转移所有权相关状态
const showTransferDialog = ref(false)
const transferForm = ref({
  planId: null,
  currentOwnerId: null,
  newOwnerId: null
})
const transferring = ref(false)
const availableUsers = ref([])
const allUsers = ref([])
const loadingUsers = ref(false)

// Multi-selection and clone/compare state
const selectedPlans = ref([])
const showCloneDialog = ref(false)
const selectedPlanForClone = ref(null)

// Computed
const selectionCount = computed(() => selectedPlans.value.length)

const isCloneEnabled = computed(() => selectionCount.value === 1)

const isCompareEnabled = computed(() => selectionCount.value === 2)

const isBatchDeleteEnabled = computed(() => selectionCount.value >= 1)

const selectionMessage = computed(() => {
  if (selectionCount.value === 0) return ''
  if (selectionCount.value === 2) return '已选择 2 个方案，可进行比较'
  return `已选择 ${selectionCount.value} 个方案`
})

const headerActions = computed(() => [
  {
    key: 'create',
    label: '新建方案',
    type: 'btn-primary'
  },
  {
    key: 'import',
    label: '导入装箱清单',
    type: 'btn-success'
  },
  {
    key: 'clone',
    label: '复制方案',
    type: 'btn-info',
    disabled: !isCloneEnabled.value,
    tooltip: isCloneEnabled.value ? '复制选中的方案' : '请选择1个方案进行复制'
  },
  {
    key: 'compare',
    label: '比较方案',
    type: 'btn-warning',
    disabled: !isCompareEnabled.value,
    tooltip: isCompareEnabled.value ? '比较选中的两个方案' : '请选择2个方案进行比较'
  },
  {
    key: 'batch-delete',
    label: '批量删除',
    type: 'btn-danger',
    disabled: !isBatchDeleteEnabled.value,
    tooltip: isBatchDeleteEnabled.value ? `删除选中的 ${selectionCount.value} 个方案` : '请选择要删除的方案'
  },
  {
    key: 'recycle-bin',
    label: '回收站',
    type: 'btn-secondary'
  }
])

const debugInfo = computed(() => 
  `升版对话框状态: ${showUpgradeRemarkDialog.value ? '显示' : '隐藏'}`
)

// Methods
// Multi-selection methods
const handleSelectPlan = (planId) => {
  const index = selectedPlans.value.indexOf(planId)
  if (index > -1) {
    selectedPlans.value.splice(index, 1)
  } else {
    selectedPlans.value.push(planId)
  }
}

const handleSelectAll = () => {
  if (selectedPlans.value.length === filteredPlans.value.length) {
    // Deselect all
    selectedPlans.value = []
  } else {
    // Select all visible plans
    selectedPlans.value = filteredPlans.value.map(p => p.id)
  }
}

const clearSelection = () => {
  selectedPlans.value = []
}

// Clone and compare methods
const handleCloneClick = () => {
  if (selectedPlans.value.length !== 1) {
    ElMessage.warning('请选择1个方案进行复制')
    return
  }

  const plan = plans.value.find(p => p.id === selectedPlans.value[0])
  if (!plan) {
    ElMessage.error('选中的方案不存在')
    return
  }

  selectedPlanForClone.value = plan
  showCloneDialog.value = true
}

const handleCloneSuccess = (newPlan) => {
  // Refresh plan list
  loadPlans()
  // Clear selection
  clearSelection()
  // Close dialog is handled by CloneDialog component
}

const handleCompareClick = () => {
  if (selectedPlans.value.length !== 2) {
    ElMessage.warning('请选择2个方案进行比较')
    return
  }

  router.push({
    path: '/packing-plans/compare',
    query: {
      source: selectedPlans.value[0],
      target: selectedPlans.value[1]
    }
  })
}

// 批量删除方法
const handleBatchDelete = async () => {
  if (selectedPlans.value.length === 0) {
    ElMessage.warning('请选择要删除的方案')
    return
  }

  // 获取选中方案的详细信息
  const selectedPlanDetails = selectedPlans.value.map(id => {
    const plan = plans.value.find(p => p.id === id)
    return plan ? `${plan.plan_name}` : `ID:${id}`
  })

  // 检查是否有已发布的方案
  const hasPublishedPlans = selectedPlans.value.some(id => {
    const plan = plans.value.find(p => p.id === id)
    return plan?.status === 'published'
  })

  try {
    // 确认删除
    const confirmMessage = hasPublishedPlans
      ? `即将删除 ${selectedPlans.value.length} 个方案（含已发布方案），包括：\n${selectedPlanDetails.join('\n')}\n\n删除后将移入回收站，是否继续？`
      : `即将删除 ${selectedPlans.value.length} 个方案：\n${selectedPlanDetails.join('\n')}\n\n删除后将移入回收站，是否继续？`

    await ElMessageBox.confirm(
      confirmMessage,
      '批量删除确认',
      {
        confirmButtonText: '确认删除',
        cancelButtonText: '取消',
        type: 'warning',
        dangerouslyUseHTMLString: false
      }
    )

    // 执行批量删除
    const response = await packingPlanApi.batchDelete(selectedPlans.value, hasPublishedPlans)
    const results = response.data.results

    // 显示结果
    let message = `成功删除 ${results.success.length} 个方案`

    if (results.no_permission.length > 0) {
      message += `\n无权限删除: ${results.no_permission.map(p => p.name).join(', ')}`
    }

    if (results.need_confirm.length > 0) {
      message += `\n需要确认: ${results.need_confirm.map(p => p.name).join(', ')}`
    }

    if (results.failed.length > 0) {
      message += `\n删除失败: ${results.failed.map(p => p.reason).join(', ')}`
    }

    if (results.success.length > 0) {
      ElMessage.success(message)
    } else if (results.no_permission.length > 0 || results.failed.length > 0) {
      ElMessage.warning(message)
    }

    // 清除选择并刷新列表
    clearSelection()
    await loadPlans()

  } catch (error) {
    if (error !== 'cancel') {
      console.error('批量删除失败:', error)
      ElMessage.error('批量删除失败: ' + (error.response?.data?.detail || error.message))
    }
  }
}

const handleHeaderAction = (actionKey) => {
  switch (actionKey) {
    case 'create':
      showCreateDialog.value = true
      break
    case 'import':
      showImportDialog.value = true
      break
    case 'clone':
      handleCloneClick()
      break
    case 'compare':
      handleCompareClick()
      break
    case 'batch-delete':
      handleBatchDelete()
      break
    case 'recycle-bin':
      router.push('/packing-plans/recycle-bin')
      break
  }
}

const createPlan = async () => {
  if (!newPlan.value.plan_name.trim()) {
    ElMessage.warning('请输入方案名称')
    return
  }
  
  if (!newPlan.value.project_id) {
    ElMessage.warning('请选择项目')
    return
  }

  creating.value = true
  try {
    // 生成自动流水码：项目ID + 时间戳 + 随机后缀
    const timestamp = Date.now()
    const randomSuffix = Math.random().toString(36).substr(2, 4).toUpperCase()
    const generatedPlanCode = `P${newPlan.value.project_id}_${timestamp}_${randomSuffix}`
    
    // 准备创建数据，添加必要的字段
    const createData = {
      ...newPlan.value,
      plan_code: generatedPlanCode,  // 自动生成的方案编码
      version: '00'  // 初始版本号
      // Note: created_by和status由后端自动设置，无需前端传递
    }
    
    console.log('尝试创建装箱方案，数据:', createData)
    const response = await packingPlanApi.createPackingPlan(createData)
    console.log('装箱方案创建成功:', response.data)
    ElMessage.success('装箱方案创建成功')
    showCreateDialog.value = false
    newPlan.value = { plan_name: '', project_id: null }
    await loadPlans()
  } catch (error) {
    console.error('创建装箱方案失败:', error)
    console.error('错误状态:', error.response?.status)
    console.error('错误数据:', error.response?.data)
    
    let errorMessage = '创建装箱方案失败'
    
    if (error.response?.status === 422) {
      // 处理验证错误
      errorMessage = '请求参数验证失败'
      
      if (error.response.data?.detail) {
        if (Array.isArray(error.response.data.detail)) {
          // FastAPI pydantic 验证错误格式
          const validationErrors = error.response.data.detail.map(err => {
            const field = err.loc ? err.loc.join('.') : '未知字段'
            return `${field}: ${err.msg}`
          }).join('\n')
          errorMessage = `参数验证失败:\n${validationErrors}`
        } else {
          errorMessage = `参数验证失败: ${error.response.data.detail}`
        }
      }
    } else if (error.response?.status === 400) {
      errorMessage = error.response.data?.detail || '请求参数错误'
    } else if (error.response?.status === 500) {
      errorMessage = '服务器内部错误，请联系管理员'
    } else {
      errorMessage = error.response?.data?.detail || error.message || '创建失败'
    }
    
    // 显示用户友好的错误信息
    ElMessage.error({
      message: errorMessage,
      duration: 0,
      showClose: true
    })

    // 显示详细错误信息供调试
    setTimeout(() => {
      ElMessageBox.alert(
        `${errorMessage}\n\n请检查：\n• 方案名称是否符合要求\n• 项目是否正确选择\n• 网络连接是否正常\n\n如果问题持续存在，请联系技术支持。`,
        '创建装箱方案失败详细信息',
        {
          confirmButtonText: '知道了',
          type: 'error'
        }
      )
    }, 500)
  } finally {
    creating.value = false
  }
}

const handleImportSuccess = () => {
  loadProjects() // Reload projects in case new project was created
  loadPlans() // Reload plans after successful import
}

const handleExportSuccess = () => {
  // Optional: Handle export success
  closeExportDialog()
}

const handleExportPlan = (plan) => {
  const projectName = getProjectName(plan.project_id)
  exportPlan(plan, projectName)
}

// Helper function to get project name
const getProjectName = (projectId) => {
  const project = projects.value.find(p => p.id === projectId)
  if (!project) return '未知项目'
  
  // 显示项目编号，去除Z-1307等前缀
  let projectCode = project.project_code || project.project_name || '未知项目'
  
  // 如果包含Z-1307等格式，去除这部分，只保留后面的编号
  const match = projectCode.match(/^[A-Z]+-\d+(.*)$/)
  if (match && match[1]) {
    projectCode = match[1].replace(/^-/, '') // 去除开头的连字符
  }
  
  return projectCode || project.project_code || '未知项目'
}

const viewDetail = (planId) => {
  router.push(`/packing-plans/${planId}`)
}

const openPlanEditorPage = (planId) => {
  // 在新标签页打开装箱编辑页面
  const routeUrl = router.resolve(`/packing-plans/${planId}/edit`)
  window.open(routeUrl.href, '_blank')
}

const deletePlan = async (planId) => {
  await deletePlanFromList(planId)
}

const showVersionHistory = async (plan) => {
  try {
    console.log('正在获取装箱方案版本历史, ID:', plan.id)
    const response = await packingPlanApi.getVersionHistory(plan.id)
    console.log('版本历史完整响应:', response)
    
    let versions = []
    
    // 从正确的位置提取版本数据
    if (response.data && response.data.versions && Array.isArray(response.data.versions)) {
      versions = response.data.versions
      console.log('从versions字段提取版本数据:', versions)
    } else if (Array.isArray(response.data)) {
      versions = response.data
      console.log('直接使用响应数据作为版本数组:', versions)
    } else {
      console.log('版本数据格式错误:', typeof response.data, response.data)
      versions = []
    }
    
    console.log('最终版本数组:', versions, '长度:', versions.length)
    
    if (versions.length === 0) {
      ElMessage.info({
        message: `方案"${plan.plan_name}"暂无版本历史记录`,
        duration: 3000
      })
      return
    }
    
    // 显示版本历史表格对话框
    showVersionHistoryDialog(plan, versions)
    
  } catch (error) {
    if (error !== 'cancel') {
      console.error('获取版本历史失败:', error)
      ElMessage.error('获取版本历史失败: ' + (error.response?.data?.detail || error.message))
    }
  }
}

// 显示版本历史对话框
const showVersionHistoryDialog = (plan, versions) => {
  versionHistoryData.value.plan = plan
  versionHistoryData.value.versions = versions
  showVersionHistoryDialogVisible.value = true
}

// 关闭版本历史对话框
const closeVersionHistoryDialog = () => {
  showVersionHistoryDialogVisible.value = false
  versionHistoryData.value.plan = null
  versionHistoryData.value.versions = []
}

// 查看指定版本
const viewVersion = (version) => {
  const plan = versionHistoryData.value.plan

  // 查找版本记录以获取状态
  const versionRecord = versionHistoryData.value.versions.find(v => v.version === version)
  const isPublished = versionRecord?.status === 'published'

  closeVersionHistoryDialog()

  // 草稿状态可编辑，已发布状态只读
  const query = { version: version }
  if (isPublished) {
    query.readonly = 'true'
  }

  const routeUrl = router.resolve({
    path: `/packing-plans/${plan.id}/edit`,
    query: query
  })
  window.open(routeUrl.href, '_blank')
}

const showTransferOwnershipDialog = async (plan) => {
  // 打开对话框并初始化数据
  transferForm.value = {
    planId: plan.id,
    currentOwnerId: plan.created_by,
    newOwnerId: null
  }
  showTransferDialog.value = true

  // 加载所有用户
  await loadAllUsers()
}

// 加载所有用户
const loadAllUsers = async () => {
  try {
    loadingUsers.value = true
    const usersResponse = await userApi.getUsers()
    const usersList = usersResponse.data.items || usersResponse.data || []

    // 处理用户数据
    allUsers.value = usersList.map(user => ({
      id: user.id,
      username: user.username,
      full_name: user.full_name || user.name || user.username,
      role: user.role
    }))

    // 初始显示所有用户
    availableUsers.value = [...allUsers.value]

    console.log('加载用户列表成功:', allUsers.value.length)
  } catch (error) {
    console.error('加载用户列表失败:', error)
    // 如果 API 失败，使用模拟数据
    allUsers.value = [
      { id: 1, username: 'admin', full_name: '管理员', role: 'admin' },
      { id: 2, username: 'test', full_name: 'Test User', role: 'operator' }
    ]
    availableUsers.value = [...allUsers.value]
    ElMessage.warning('无法加载用户列表，使用模拟数据')
  } finally {
    loadingUsers.value = false
  }
}

// 搜索用户（模糊搜索）
const searchUsers = (query) => {
  if (!query) {
    // 如果没有查询条件，显示所有用户
    availableUsers.value = [...allUsers.value]
    return
  }

  loadingUsers.value = true

  // 模拟异步搜索，添加延迟
  setTimeout(() => {
    const searchQuery = query.toLowerCase().trim()

    availableUsers.value = allUsers.value.filter(user => {
      return (
        user.username.toLowerCase().includes(searchQuery) ||
        user.full_name.toLowerCase().includes(searchQuery)
      )
    })

    console.log(`搜索用户 "${query}" 结果:`, availableUsers.value.length)
    loadingUsers.value = false
  }, 300) // 300ms 延迟模拟网络请求
}

// 获取当前所有者名称
const getCurrentOwnerName = () => {
  if (!transferForm.value.currentOwnerId) return '未知'
  const owner = allUsers.value.find(u => u.id === transferForm.value.currentOwnerId)
  return owner ? `${owner.full_name} (${owner.username})` : getUserName(transferForm.value.currentOwnerId)
}

// 确认转移
const confirmTransfer = async () => {
  if (!transferForm.value.newOwnerId) {
    ElMessage.error('请选择新的所有者')
    return
  }

  if (transferForm.value.newOwnerId === transferForm.value.currentOwnerId) {
    ElMessage.error('新所有者不能与当前所有者相同')
    return
  }

  transferring.value = true
  try {
    await packingPlanApi.transferOwnership(transferForm.value.planId, {
      new_owner_id: transferForm.value.newOwnerId
    })

    ElMessage.success('所有权转移成功')
    closeTransferDialog()
    await loadPlans() // 刷新列表

  } catch (error) {
    console.error('转移所有权失败:', error)
    ElMessage.error(error.response?.data?.detail || '转移所有权失败')
  } finally {
    transferring.value = false
  }
}

// 关闭转移对话框
const closeTransferDialog = () => {
  showTransferDialog.value = false
  transferForm.value = {
    planId: null,
    currentOwnerId: null,
    newOwnerId: null
  }
}

const openUpgradeDialog = (plan) => {
  if (!canUpgradePlan(plan)) {
    ElMessage.warning('您没有升版权限')
    return
  }
  upgradeData.value.plan = plan
  showUpgradeRemarkDialog.value = true
}

const testUpgradeDialog = () => {
  showUpgradeRemarkDialog.value = !showUpgradeRemarkDialog.value
}

const getNewVersion = (currentVersion) => {
  if (!currentVersion || currentVersion === '00') {
    return '01'
  }
  const versionNum = parseInt(currentVersion)
  return String(versionNum + 1).padStart(2, '0')
}

const closeUpgradeDialog = () => {
  showUpgradeRemarkDialog.value = false
  upgradeData.value.plan = null
  upgradeData.value.remark = ''
}

const confirmUpgrade = async () => {
  if (!upgradeData.value.remark.trim()) {
    ElMessage.error('请输入升版备注')
    return
  }
  
  upgrading.value = true
  try {
    await packingPlanApi.upgradePlan(upgradeData.value.plan.id, {
      remark: upgradeData.value.remark
    })
    
    ElMessage.success('版本升级成功')
    closeUpgradeDialog()
    await loadPlans()
    
  } catch (error) {
    console.error('升级版本失败:', error)
    ElMessage.error('升级版本失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    upgrading.value = false
  }
}

const debugPermissions = () => {
  console.log('Current permissions:', permissions.value)
  console.log('Current user:', permissions.value.currentUserId)
  console.log('Is admin:', permissions.value.isAdmin)
  ElMessage.info(`当前用户权限: ${permissions.value.isAdmin ? '管理员' : '普通用户'}`)
}

// 处理来自PlanEditor和Container组件的消息
const handlePlanEditorMessage = (event) => {
  // 确保消息来源安全
  if (event.origin !== window.location.origin) {
    return
  }
  
  if (event.data?.type === 'PLAN_EDITOR_DATA_UPDATED' || 
      event.data?.type === 'CONTAINER_DATA_UPDATED') {
    console.log('收到数据更新通知:', event.data)
    
    // 刷新装箱方案列表
    loadPlans().then(() => {
      console.log('装箱方案列表已刷新')
    }).catch(error => {
      console.error('刷新装箱方案列表失败:', error)
    })
  }
}

// 生命周期钩子
onMounted(() => {
  // 添加消息监听器
  window.addEventListener('message', handlePlanEditorMessage)
})

onUnmounted(() => {
  // 清理消息监听器
  window.removeEventListener('message', handlePlanEditorMessage)
})
</script>

<style scoped>
.packing-plans-page {
  padding: 24px;
  background: #f5f7fa;
  min-height: 100vh;
}

.table-container {
  background: white;
  border-radius: 8px;
  padding: 0;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  overflow: visible;
}

.loading-container {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 200px;
}

.create-form {
  padding: 20px 0;
}

.version-history-table {
  max-height: 400px;
  overflow-y: auto;
}

.version-number {
  font-weight: 600;
  color: #409eff;
}

.version-history-table .el-table__row {
  cursor: pointer;
}

.version-history-table .el-table__row:hover {
  background-color: #f5f7fa;
}

.selection-counter-badge {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  margin-bottom: 16px;
  background: #e3f2fd;
  border-radius: 8px;
  border-left: 4px solid #2196f3;
}

.selection-counter-badge span {
  color: #1976d2;
  font-size: 14px;
  font-weight: 500;
}

.selection-counter-badge .ready-to-compare {
  color: #2e7d32;
  background: #c8e6c9;
  padding: 4px 12px;
  border-radius: 16px;
}
</style>