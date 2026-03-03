<template>
  <div class="recycle-bin-page">
    <div class="page-header">
      <h1>回收站</h1>
      <div class="header-actions">
        <el-button @click="$router.push('/packing-plans')" icon="ArrowLeft">
          返回装箱方案
        </el-button>
        <el-button 
          v-if="selectedPlans.length > 0"
          @click="batchRestore" 
          type="success"
          icon="RefreshRight"
        >
          批量复原 ({{ selectedPlans.length }})
        </el-button>
        <el-button 
          v-if="selectedPlans.length > 0"
          @click="batchPermanentDelete" 
          type="danger"
          icon="Delete"
        >
          批量彻底删除 ({{ selectedPlans.length }})
        </el-button>
      </div>
    </div>

    <div class="recycle-bin-content">
      <div v-if="loading" class="loading-state" v-loading="loading">
        <div style="height: 300px;"></div>
      </div>

      <div v-else-if="error" class="error-state">
        <el-alert
          title="加载失败"
          type="error"
          :description="error"
          show-icon
          :closable="false"
        />
        <el-button @click="loadRecycleBinPlans" style="margin-top: 16px;">重试</el-button>
      </div>

      <div v-else-if="recycleBinPlans.length === 0" class="empty-state">
        <el-empty description="回收站为空">
          <el-button @click="$router.push('/packing-plans')" type="primary">
            返回装箱方案
          </el-button>
        </el-empty>
      </div>

      <div v-else class="plans-table">
        <el-table
          v-model:selectedRows="selectedPlans"
          :data="recycleBinPlans"
          @selection-change="handleSelectionChange"
          stripe
          style="width: 100%"
        >
          <el-table-column type="selection" width="55" />
          
          <el-table-column prop="plan_name" label="方案名称" min-width="200">
            <template #default="{ row }">
              <div class="plan-name-cell">
                <span class="plan-name">{{ row.plan_name }}</span>
                <el-tag size="small" type="info">{{ formatVersion(row.version) }}</el-tag>
              </div>
            </template>
          </el-table-column>

          <el-table-column prop="project_name" label="项目" min-width="150" />

          <el-table-column prop="container_count" label="箱件数量" width="100" align="center">
            <template #default="{ row }">
              {{ row.container_count || 0 }}
            </template>
          </el-table-column>

          <el-table-column prop="material_count" label="物料总数" width="100" align="center">
            <template #default="{ row }">
              {{ row.material_count || 0 }}
            </template>
          </el-table-column>

          <el-table-column prop="deleted_at" label="删除时间" width="180">
            <template #default="{ row }">
              {{ formatDate(row.deleted_at) }}
            </template>
          </el-table-column>

          <el-table-column prop="deleted_by_name" label="删除者" width="120" />

          <el-table-column label="在回收站天数" width="120" align="center">
            <template #default="{ row }">
              <el-tag 
                :type="getDaysInRecycleBinType(row.deleted_at)"
                size="small"
              >
                {{ getDaysInRecycleBin(row.deleted_at) }} 天
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column label="操作" width="200" fixed="right">
            <template #default="{ row }">
              <el-button
                v-if="canRestorePlan(row)"
                @click="restorePlan(row)"
                type="success"
                size="small"
                icon="RefreshRight"
              >
                复原
              </el-button>
              <el-button
                v-if="canPermanentlyDeletePlan(row)"
                @click="permanentlyDeletePlan(row)"
                type="danger"
                size="small"
                icon="Delete"
              >
                彻底删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <!-- 自动清理提示 -->
    <div v-if="recycleBinPlans.length > 0" class="cleanup-notice">
      <el-alert
        title="自动清理提示"
        type="info"
        :closable="false"
        show-icon
      >
        <template #default>
          回收站中的方案将在删除后 30 天自动彻底删除。超过 30 天的方案会显示为红色标签。
        </template>
      </el-alert>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowLeft, RefreshRight, Delete } from '@element-plus/icons-vue'
import { packingPlanApi } from '@/services/packing-plans'

const router = useRouter()

// 响应式数据
const recycleBinPlans = ref([])
const selectedPlans = ref([])
const loading = ref(false)
const error = ref('')

// 权限管理（复用已有的用户管理逻辑）
const currentUser = ref(null)

const loadCurrentUser = async () => {
  try {
    console.log('回收站页面：开始加载当前用户信息...')
    
    // 尝试从后端获取当前用户信息
    try {
      const { userApi } = await import('@/services/users')
      const response = await userApi.getCurrentUser()
      currentUser.value = response.data
      console.log('从API获取的当前用户信息:', currentUser.value)
    } catch (apiError) {
      console.warn('API获取用户信息失败，使用模拟数据:', apiError)
      
      // API失败时使用模拟用户数据
      currentUser.value = {
        id: 1,
        username: 'admin',
        name: '管理员',
        role: 'admin'
      }
      console.log('使用模拟用户信息:', currentUser.value)
    }
  } catch (error) {
    console.error('获取用户信息失败:', error)
    // 确保有一个默认用户
    currentUser.value = {
      id: 1,
      username: 'admin',
      name: '管理员',
      role: 'admin'
    }
  }
}

// 版本格式化函数
const formatVersion = (version) => {
  if (!version) return 'v00'
  // 如果版本是数字，转换为v前缀的两位数格式
  if (typeof version === 'number') {
    return 'v' + version.toString().padStart(2, '0')
  }
  // 如果版本是字符串，确保有v前缀并转换为两位数格式
  const versionStr = version.toString().replace(/^v/, '')
  const versionNum = parseInt(versionStr) || 0
  return 'v' + versionNum.toString().padStart(2, '0')
}

// 权限检查函数
const canRestorePlan = (plan) => {
  if (!plan || !currentUser.value) return false
  console.log('权限检查：复原方案', { plan_id: plan.id, deleted_by: plan.deleted_by, current_user: currentUser.value.id, role: currentUser.value.role })
  
  // 管理员可以复原所有方案
  if (currentUser.value.role === 'admin') {
    console.log('管理员权限：允许复原')
    return true
  }
  
  // 删除者可以复原自己删除的方案
  const canRestore = plan.deleted_by === currentUser.value.id
  console.log('权限检查结果：', canRestore ? '允许复原（删除者）' : '拒绝复原（非删除者）')
  return canRestore
}

const canPermanentlyDeletePlan = (plan) => {
  if (!plan || !currentUser.value) return false
  console.log('权限检查：彻底删除方案', { plan_id: plan.id, deleted_by: plan.deleted_by, current_user: currentUser.value.id, role: currentUser.value.role })
  
  // 管理员可以彻底删除所有方案
  if (currentUser.value.role === 'admin') {
    console.log('管理员权限：允许彻底删除')
    return true
  }
  
  // 删除者可以彻底删除自己删除的方案
  const canDelete = plan.deleted_by === currentUser.value.id
  console.log('权限检查结果：', canDelete ? '允许彻底删除（删除者）' : '拒绝彻底删除（非删除者）')
  return canDelete
}

// 计算回收站天数
const getDaysInRecycleBin = (deletedAt) => {
  if (!deletedAt) {
    console.warn('删除时间为空，返回默认值0')
    return 0
  }
  
  try {
    const deleted = new Date(deletedAt)
    const now = new Date()
    
    // 检查日期是否有效
    if (isNaN(deleted.getTime())) {
      console.warn('删除时间无效:', deletedAt)
      return 0
    }
    
    const diffTime = Math.abs(now - deleted)
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24))
    
    // 确保返回值不为NaN
    return isNaN(diffDays) ? 0 : diffDays
  } catch (error) {
    console.error('计算回收站天数失败:', error, 'deletedAt:', deletedAt)
    return 0
  }
}

const getDaysInRecycleBinType = (deletedAt) => {
  const days = getDaysInRecycleBin(deletedAt)
  if (days >= 30) return 'danger'
  if (days >= 20) return 'warning'
  return 'info'
}

// 格式化日期
const formatDate = (dateString) => {
  if (!dateString) return '-'
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

// 加载回收站数据
const loadRecycleBinPlans = async () => {
  loading.value = true
  error.value = ''
  try {
    console.log('正在从API加载回收站数据...')
    
    // 调用真实API
    const response = await packingPlanApi.getRecycleBinPlans()
    console.log('回收站API响应:', response)
    
    // 处理API响应数据
    recycleBinPlans.value = response.data.plans || response.data || []
    
    console.log('从API加载的回收站数据:', recycleBinPlans.value)

    // 如果没有数据，添加调试信息
    if (recycleBinPlans.value.length === 0) {
      console.log('回收站为空 - 可能的原因:')
      console.log('1. 确实没有删除的方案')
      console.log('2. 删除操作未正确将状态设置为archived')
      console.log('3. API查询条件有问题')

      // 可选：调用调试API查看所有方案状态 (使用 packingPlanApi)
      try {
        const debugResponse = await packingPlanApi.debugAllPlans()
        if (debugResponse?.data?.plans) {
          console.log('所有方案状态调试信息:', debugResponse.data.plans)
          const archivedPlans = debugResponse.data.plans.filter(p => p.status === 'archived')
          console.log('应该在回收站的方案:', archivedPlans)
        }
      } catch (debugError) {
        console.log('无法获取调试信息:', debugError.message || debugError)
      }
    }
    
  } catch (err) {
    console.error('加载回收站数据失败:', err)
    console.error('错误详情:', err.response?.data)
    
    // 如果API失败，提供更详细的错误信息
    let errorMessage = '加载回收站数据失败'
    if (err.response?.data?.detail) {
      errorMessage = err.response.data.detail
    } else if (err.response?.status === 404) {
      errorMessage = '回收站API不存在'
    } else if (err.response?.status === 500) {
      errorMessage = '服务器内部错误'
    } else {
      errorMessage = err.message || '未知错误'
    }
    
    error.value = errorMessage
  } finally {
    loading.value = false
  }
}

// 选择变化处理
const handleSelectionChange = (selection) => {
  selectedPlans.value = selection
}

// 复原方案
const restorePlan = async (plan) => {
  try {
    await ElMessageBox.confirm(
      `确定要复原装箱方案 "${plan.plan_name}" 吗？复原后方案将回到装箱方案列表中。`,
      '复原确认',
      {
        confirmButtonText: '确定复原',
        cancelButtonText: '取消',
        type: 'success',
        center: true
      }
    )

    await packingPlanApi.restoreFromRecycleBin(plan.id)
    ElMessage.success(`装箱方案 "${plan.plan_name}" 已成功复原`)
    await loadRecycleBinPlans()
    
  } catch (error) {
    if (error === 'cancel' || error === 'close') {
      ElMessage.info('已取消复原操作')
    } else {
      console.error('复原方案失败:', error)
      ElMessage.error('复原方案失败：' + (error.message || '未知错误'))
    }
  }
}

// 彻底删除方案
const permanentlyDeletePlan = async (plan) => {
  try {
    // 双重确认
    await ElMessageBox.confirm(
      `确定要彻底删除装箱方案 "${plan.plan_name}" 吗？`,
      '删除确认',
      {
        confirmButtonText: '继续删除',
        cancelButtonText: '取消',
        type: 'warning',
        center: true
      }
    )

    await ElMessageBox.confirm(
      `此操作不可恢复！装箱方案 "${plan.plan_name}" 将被彻底删除。\n确定要执行删除操作吗？`,
      '最终确认',
      {
        confirmButtonText: '彻底删除',
        cancelButtonText: '取消',
        type: 'error',
        center: true,
        distinguishCancelAndClose: true
      }
    )

    await packingPlanApi.permanentlyDelete(plan.id)
    ElMessage.success(`装箱方案 "${plan.plan_name}" 已彻底删除`)
    await loadRecycleBinPlans()
    
  } catch (error) {
    if (error === 'cancel' || error === 'close') {
      ElMessage.info('已取消删除操作')
    } else {
      console.error('彻底删除方案失败:', error)
      ElMessage.error('彻底删除方案失败：' + (error.message || '未知错误'))
    }
  }
}

// 批量复原
const batchRestore = async () => {
  if (selectedPlans.value.length === 0) {
    ElMessage.warning('请先选择要复原的方案')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定要复原选中的 ${selectedPlans.value.length} 个装箱方案吗？`,
      '批量复原确认',
      {
        confirmButtonText: '确定复原',
        cancelButtonText: '取消',
        type: 'success',
        center: true
      }
    )

    const promises = selectedPlans.value.map(plan => 
      packingPlanApi.restoreFromRecycleBin(plan.id)
    )
    
    await Promise.all(promises)
    ElMessage.success(`成功复原 ${selectedPlans.value.length} 个装箱方案`)
    selectedPlans.value = []
    await loadRecycleBinPlans()
    
  } catch (error) {
    if (error === 'cancel' || error === 'close') {
      ElMessage.info('已取消批量复原操作')
    } else {
      console.error('批量复原失败:', error)
      ElMessage.error('批量复原失败：' + (error.message || '未知错误'))
    }
  }
}

// 批量彻底删除
const batchPermanentDelete = async () => {
  if (selectedPlans.value.length === 0) {
    ElMessage.warning('请先选择要删除的方案')
    return
  }

  try {
    // 双重确认
    await ElMessageBox.confirm(
      `确定要彻底删除选中的 ${selectedPlans.value.length} 个装箱方案吗？`,
      '删除确认',
      {
        confirmButtonText: '继续删除',
        cancelButtonText: '取消',
        type: 'warning',
        center: true
      }
    )

    await ElMessageBox.confirm(
      `此操作不可恢复！选中的 ${selectedPlans.value.length} 个装箱方案将被彻底删除。\n确定要执行删除操作吗？`,
      '最终确认',
      {
        confirmButtonText: '彻底删除',
        cancelButtonText: '取消',
        type: 'error',
        center: true,
        distinguishCancelAndClose: true
      }
    )

    console.log('开始批量彻底删除，选中方案:', selectedPlans.value)
    
    // 逐个删除，以便更好地处理错误
    const results = []
    const errors = []
    
    for (const plan of selectedPlans.value) {
      try {
        console.log(`删除方案 ${plan.id}: ${plan.plan_name}`)
        const result = await packingPlanApi.permanentlyDelete(plan.id)
        results.push({ plan, result })
        console.log(`成功删除方案 ${plan.id}`)
      } catch (error) {
        console.error(`删除方案 ${plan.id} 失败:`, error)
        console.error('错误详情:', error.response?.data)
        errors.push({ plan, error })
      }
    }
    
    // 显示结果
    if (results.length > 0) {
      ElMessage.success(`成功彻底删除 ${results.length} 个装箱方案`)
    }
    
    if (errors.length > 0) {
      console.error('批量删除错误汇总:', errors)
      const errorMessages = errors.map(e => 
        `${e.plan.plan_name}: ${e.error.response?.data?.detail || e.error.message || '未知错误'}`
      ).join('\n')
      ElMessage.error(`${errors.length} 个方案删除失败:\n${errorMessages}`)
    }
    
    selectedPlans.value = []
    await loadRecycleBinPlans()
    
  } catch (error) {
    if (error === 'cancel' || error === 'close') {
      ElMessage.info('已取消批量删除操作')
    } else {
      console.error('批量彻底删除失败:', error)
      ElMessage.error('批量彻底删除失败：' + (error.response?.data?.detail || error.message || '未知错误'))
    }
  }
}

// 生命周期
onMounted(async () => {
  await loadCurrentUser()
  await loadRecycleBinPlans()
})
</script>

<style scoped>
.recycle-bin-page {
  padding: 20px;
  min-height: 100vh;
  background-color: #f5f5f5;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding: 20px;
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.page-header h1 {
  margin: 0;
  color: #303133;
  font-size: 24px;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.recycle-bin-content {
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
  padding: 20px;
}

.loading-state {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 300px;
}

.error-state {
  text-align: center;
  padding: 40px;
}

.empty-state {
  text-align: center;
  padding: 60px 20px;
}

.plans-table {
  margin-bottom: 20px;
}

.plan-name-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.plan-name {
  font-weight: 500;
  color: #303133;
}

.cleanup-notice {
  margin-top: 20px;
  padding: 0 20px;
}

/* 确保表格响应式 */
.plans-table :deep(.el-table) {
  border-radius: 6px;
  overflow: hidden;
}

.plans-table :deep(.el-table__header) {
  background-color: #fafafa;
}

.plans-table :deep(.el-table__row:hover) {
  background-color: #f5f7fa;
}
</style>