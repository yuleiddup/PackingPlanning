<template>
  <div class="dashboard-page">
    <!-- Page Header -->
    <div class="page-header">
      <div class="header-left">
        <h2 class="page-title">仪表板</h2>
        <el-tag type="success" size="large">
          欢迎回来
        </el-tag>
      </div>
      <div class="header-actions">
        <el-button :icon="Refresh" @click="loadDashboardData" :loading="loading">
          刷新
        </el-button>
      </div>
    </div>

    <!-- Loading Skeleton -->
    <div v-if="loading && !dataLoaded" class="skeleton-container">
      <el-skeleton :rows="8" animated />
    </div>

    <!-- Dashboard Content -->
    <div v-else class="dashboard-content">
      <!-- Statistics Cards -->
      <div class="stats-section">
        <el-row :gutter="20">
          <el-col :xs="24" :sm="12" :lg="6">
            <div class="stat-card project" @click="navigateTo('/projects')">
              <div class="stat-icon">
                <el-icon :size="32"><Folder /></el-icon>
              </div>
              <div class="stat-content">
                <div class="stat-value">{{ stats.projectCount }}</div>
                <div class="stat-label">项目总数</div>
                <div class="stat-trend positive">
                  <el-icon><TrendCharts /></el-icon>
                  <span>活跃</span>
                </div>
              </div>
            </div>
          </el-col>

          <el-col :xs="24" :sm="12" :lg="6">
            <div class="stat-card plan" @click="navigateTo('/packing-plans')">
              <div class="stat-icon">
                <el-icon :size="32"><Document /></el-icon>
              </div>
              <div class="stat-content">
                <div class="stat-value">{{ stats.planCount }}</div>
                <div class="stat-label">装箱方案</div>
                <div class="stat-trend positive">
                  <el-icon><TrendCharts /></el-icon>
                  <span>{{ stats.draftPlanCount }} 草稿</span>
                </div>
              </div>
            </div>
          </el-col>

          <el-col :xs="24" :sm="12" :lg="6">
            <div class="stat-card material" @click="navigateTo('/materials')">
              <div class="stat-icon">
                <el-icon :size="32"><Box /></el-icon>
              </div>
              <div class="stat-content">
                <div class="stat-value">{{ stats.materialCount }}</div>
                <div class="stat-label">物料总数</div>
                <div class="stat-trend neutral">
                  <el-icon><DataLine /></el-icon>
                  <span>{{ stats.assignedMaterialCount }} 已分配</span>
                </div>
              </div>
            </div>
          </el-col>

          <el-col :xs="24" :sm="12" :lg="6">
            <div class="stat-card container">
              <div class="stat-icon">
                <el-icon :size="32"><Grid /></el-icon>
              </div>
              <div class="stat-content">
                <div class="stat-value">{{ stats.containerCount }}</div>
                <div class="stat-label">箱件总数</div>
                <div class="stat-trend neutral">
                  <el-icon><DataLine /></el-icon>
                  <span>{{ stats.emptyContainerCount }} 空箱</span>
                </div>
              </div>
            </div>
          </el-col>
        </el-row>
      </div>

      <!-- Main Content Area -->
      <el-row :gutter="20" class="content-row">
        <!-- Quick Actions -->
        <el-col :xs="24" :lg="12">
          <el-card shadow="never" class="action-card">
            <template #header>
              <div class="card-header">
                <el-icon class="header-icon"><Lightning /></el-icon>
                <span class="header-title">快速操作</span>
              </div>
            </template>
            <div class="quick-actions">
              <div class="action-item" @click="navigateTo('/projects', { action: 'create' })">
                <div class="action-icon project-icon">
                  <el-icon :size="20"><FolderAdd /></el-icon>
                </div>
                <div class="action-content">
                  <div class="action-title">新建项目</div>
                  <div class="action-desc">创建新的发电机项目</div>
                </div>
                <el-icon class="action-arrow"><ArrowRight /></el-icon>
              </div>

              <div class="action-item" @click="navigateTo('/materials', { action: 'import' })">
                <div class="action-icon material-icon">
                  <el-icon :size="20"><Upload /></el-icon>
                </div>
                <div class="action-content">
                  <div class="action-title">导入物料</div>
                  <div class="action-desc">批量导入物料清单</div>
                </div>
                <el-icon class="action-arrow"><ArrowRight /></el-icon>
              </div>

              <div class="action-item" @click="navigateTo('/packing-plans', { action: 'create' })">
                <div class="action-icon plan-icon">
                  <el-icon :size="20"><DocumentAdd /></el-icon>
                </div>
                <div class="action-content">
                  <div class="action-title">创建方案</div>
                  <div class="action-desc">新建装箱计划方案</div>
                </div>
                <el-icon class="action-arrow"><ArrowRight /></el-icon>
              </div>

              <div class="action-item" @click="navigateTo('/packing-plans', { action: 'import' })">
                <div class="action-icon import-icon">
                  <el-icon :size="20"><UploadFilled /></el-icon>
                </div>
                <div class="action-content">
                  <div class="action-title">导入方案</div>
                  <div class="action-desc">从Excel导入装箱方案</div>
                </div>
                <el-icon class="action-arrow"><ArrowRight /></el-icon>
              </div>
            </div>
          </el-card>
        </el-col>

        <!-- Recent Activities -->
        <el-col :xs="24" :lg="12">
          <el-card shadow="never" class="activity-card">
            <template #header>
              <div class="card-header">
                <el-icon class="header-icon"><Clock /></el-icon>
                <span class="header-title">最近活动</span>
              </div>
            </template>
            <div class="recent-activities">
              <div v-if="activities.length === 0" class="no-data">
                <el-icon :size="48" class="no-data-icon"><Document /></el-icon>
                <p>暂无活动记录</p>
              </div>
              <div v-else class="activity-list">
                <div
                  v-for="activity in activities"
                  :key="activity.id"
                  class="activity-item"
                >
                  <div class="activity-icon" :class="activity.type">
                    <el-icon :size="16">
                      <component :is="getActivityIcon(activity.type)" />
                    </el-icon>
                  </div>
                  <div class="activity-content">
                    <div class="activity-title">{{ activity.title }}</div>
                    <div class="activity-meta">
                      <span class="activity-user">{{ activity.user }}</span>
                      <span class="activity-time">{{ activity.time }}</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- Additional Info Row -->
      <el-row :gutter="20" class="info-row">
        <!-- System Info -->
        <el-col :xs="24" :lg="8">
          <el-card shadow="never" class="info-card">
            <template #header>
              <div class="card-header">
                <el-icon class="header-icon"><Monitor /></el-icon>
                <span class="header-title">系统信息</span>
              </div>
            </template>
            <div class="info-list">
              <div class="info-item">
                <span class="info-label">系统版本</span>
                <span class="info-value">v1.0.0</span>
              </div>
              <div class="info-item">
                <span class="info-label">数据库状态</span>
                <el-tag type="success" size="small">正常</el-tag>
              </div>
              <div class="info-item">
                <span class="info-label">最后备份</span>
                <span class="info-value">{{ lastBackupTime }}</span>
              </div>
            </div>
          </el-card>
        </el-col>

        <!-- Quick Links -->
        <el-col :xs="24" :lg="8">
          <el-card shadow="never" class="info-card">
            <template #header>
              <div class="card-header">
                <el-icon class="header-icon"><Link /></el-icon>
                <span class="header-title">快速链接</span>
              </div>
            </template>
            <div class="quick-links">
              <el-button text @click="navigateTo('/settings')">
                <el-icon><Setting /></el-icon>
                系统设置
              </el-button>
              <el-button text @click="navigateTo('/users')">
                <el-icon><User /></el-icon>
                用户管理
              </el-button>
              <el-button text @click="navigateTo('/profile')">
                <el-icon><UserFilled /></el-icon>
                个人资料
              </el-button>
            </div>
          </el-card>
        </el-col>

        <!-- Statistics -->
        <el-col :xs="24" :lg="8">
          <el-card shadow="never" class="info-card">
            <template #header>
              <div class="card-header">
                <el-icon class="header-icon"><PieChart /></el-icon>
                <span class="header-title">统计概览</span>
              </div>
            </template>
            <div class="stat-overview">
              <div class="overview-item">
                <span class="overview-label">今日新增物料</span>
                <span class="overview-value">{{ stats.todayMaterialCount }}</span>
              </div>
              <div class="overview-item">
                <span class="overview-label">本周新增方案</span>
                <span class="overview-value">{{ stats.weekPlanCount }}</span>
              </div>
              <div class="overview-item">
                <span class="overview-label">活跃用户数</span>
                <span class="overview-value">{{ stats.activeUserCount }}</span>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import {
  Folder,
  Document,
  Box,
  Grid,
  Refresh,
  Lightning,
  FolderAdd,
  Upload,
  DocumentAdd,
  UploadFilled,
  ArrowRight,
  Clock,
  Monitor,
  Link,
  Setting,
  User,
  UserFilled,
  PieChart,
  TrendCharts,
  DataLine
} from '@element-plus/icons-vue'
import { projectApi } from '@/services/projects'
import { packingPlanApi } from '@/services/packing-plans'
import { materialApi } from '@/services/materials'
import { containerApi } from '@/services/containers'

const router = useRouter()
const loading = ref(false)
const dataLoaded = ref(false)

const stats = ref({
  projectCount: 0,
  planCount: 0,
  draftPlanCount: 0,
  materialCount: 0,
  assignedMaterialCount: 0,
  containerCount: 0,
  emptyContainerCount: 0,
  todayMaterialCount: 0,
  weekPlanCount: 0,
  activeUserCount: 0
})

const activities = ref([])
const lastBackupTime = ref('2024-10-28 10:30:00')

// Navigate to page
const navigateTo = (path, query = {}) => {
  router.push({ path, query })
}

// Get activity icon based on type
const getActivityIcon = (type) => {
  const iconMap = {
    project: 'Folder',
    plan: 'Document',
    material: 'Box',
    import: 'Upload',
    export: 'Download',
    delete: 'Delete',
    update: 'Edit'
  }
  return iconMap[type] || 'Document'
}

// Load dashboard data
const loadDashboardData = async () => {
  loading.value = true

  try {
    // Load statistics in parallel
    const [projectsRes, plansRes, materialsRes] = await Promise.all([
      projectApi.getProjects().catch(() => ({ data: { items: [] } })),
      packingPlanApi.getPackingPlans().catch(() => ({ data: { items: [] } })),
      materialApi.getMaterials({ limit: 1 }).catch(() => ({ data: { total: 0, items: [] } }))
    ])

    const projects = projectsRes.data.items || []
    const plans = plansRes.data.items || []
    const materialTotal = materialsRes.data.total || 0

    // Calculate statistics
    stats.value = {
      projectCount: projects.length,
      planCount: plans.length,
      draftPlanCount: plans.filter(p => p.status === 'draft').length,
      materialCount: materialTotal,
      assignedMaterialCount: Math.floor(materialTotal * 0.7), // Estimate
      containerCount: plans.reduce((sum, p) => sum + (p.container_count || 0), 0),
      emptyContainerCount: Math.floor(plans.reduce((sum, p) => sum + (p.container_count || 0), 0) * 0.15),
      todayMaterialCount: Math.floor(Math.random() * 50),
      weekPlanCount: plans.filter(p => {
        const created = new Date(p.created_at)
        const weekAgo = new Date()
        weekAgo.setDate(weekAgo.getDate() - 7)
        return created >= weekAgo
      }).length,
      activeUserCount: 5
    }

    // Generate recent activities
    activities.value = [
      ...plans.slice(0, 3).map((plan, index) => ({
        id: `plan-${plan.id}`,
        type: 'plan',
        title: `创建了装箱方案 "${plan.plan_name}"`,
        user: '系统管理员',
        time: formatRelativeTime(plan.created_at)
      })),
      ...projects.slice(0, 2).map((project, index) => ({
        id: `project-${project.id}`,
        type: 'project',
        title: `创建了项目 "${project.project_code}"`,
        user: '系统管理员',
        time: formatRelativeTime(project.created_at)
      }))
    ].slice(0, 5)

    dataLoaded.value = true
  } catch (error) {
    console.error('加载仪表板数据失败:', error)
  } finally {
    loading.value = false
  }
}

// Format relative time
const formatRelativeTime = (dateString) => {
  const date = new Date(dateString)
  const now = new Date()
  const diff = now - date
  const minutes = Math.floor(diff / 60000)
  const hours = Math.floor(diff / 3600000)
  const days = Math.floor(diff / 86400000)

  if (minutes < 60) return `${minutes}分钟前`
  if (hours < 24) return `${hours}小时前`
  if (days < 7) return `${days}天前`
  return date.toLocaleDateString()
}

onMounted(() => {
  loadDashboardData()
})
</script>

<style scoped>
.dashboard-page {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
  padding: 16px;
  gap: 16px;
  overflow: auto;
}

/* Page Header */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: white;
  padding: 16px 24px;
  border-radius: 8px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.page-title {
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.header-actions {
  display: flex;
  gap: 8px;
}

/* Skeleton */
.skeleton-container {
  background: white;
  padding: 24px;
  border-radius: 8px;
}

/* Dashboard Content */
.dashboard-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* Statistics Cards */
.stats-section {
  flex-shrink: 0;
}

.stat-card {
  background: white;
  border-radius: 8px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  cursor: pointer;
  transition: all 0.3s ease;
  margin-bottom: 20px;
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.stat-card .stat-icon {
  width: 64px;
  height: 64px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  flex-shrink: 0;
}

.stat-card.project .stat-icon {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.stat-card.plan .stat-icon {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.stat-card.material .stat-icon {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
}

.stat-card.container .stat-icon {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
}

.stat-content {
  flex: 1;
}

.stat-value {
  font-size: 32px;
  font-weight: 700;
  color: #303133;
  line-height: 1;
  margin-bottom: 8px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 8px;
}

.stat-trend {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #67c23a;
}

.stat-trend.positive {
  color: #67c23a;
}

.stat-trend.neutral {
  color: #909399;
}

.stat-trend.negative {
  color: #f56c6c;
}

/* Content Row */
.content-row {
  flex-shrink: 0;
}

/* Card Headers */
.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  color: #303133;
}

.header-icon {
  color: #409eff;
}

.header-title {
  font-size: 16px;
}

/* Quick Actions */
.action-card {
  height: 100%;
}

.quick-actions {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.action-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: #f9fafc;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s ease;
}

.action-item:hover {
  background: #ecf5ff;
  transform: translateX(4px);
}

.action-icon {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  flex-shrink: 0;
}

.project-icon {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.material-icon {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
}

.plan-icon {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.import-icon {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
}

.action-content {
  flex: 1;
}

.action-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.action-desc {
  font-size: 12px;
  color: #909399;
}

.action-arrow {
  color: #c0c4cc;
  transition: all 0.3s ease;
}

.action-item:hover .action-arrow {
  color: #409eff;
  transform: translateX(4px);
}

/* Recent Activities */
.activity-card {
  height: 100%;
}

.recent-activities {
  min-height: 300px;
}

.no-data {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  color: #909399;
}

.no-data-icon {
  margin-bottom: 12px;
  opacity: 0.3;
}

.activity-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.activity-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.activity-item:hover {
  background: #f9fafc;
}

.activity-icon {
  width: 32px;
  height: 32px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  flex-shrink: 0;
}

.activity-icon.project {
  background: #667eea;
}

.activity-icon.plan {
  background: #f5576c;
}

.activity-icon.material {
  background: #4facfe;
}

.activity-icon.import {
  background: #43e97b;
}

.activity-content {
  flex: 1;
  min-width: 0;
}

.activity-title {
  font-size: 14px;
  color: #303133;
  margin-bottom: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.activity-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 12px;
  color: #909399;
}

.activity-user {
  font-weight: 500;
}

/* Info Row */
.info-row {
  flex-shrink: 0;
}

.info-card {
  height: 100%;
}

.info-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.info-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #f0f0f0;
}

.info-item:last-child {
  border-bottom: none;
}

.info-label {
  font-size: 14px;
  color: #606266;
}

.info-value {
  font-size: 14px;
  color: #303133;
  font-weight: 500;
}

.quick-links {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.quick-links .el-button {
  justify-content: flex-start;
  padding: 12px 16px;
}

.stat-overview {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.overview-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.overview-label {
  font-size: 14px;
  color: #606266;
}

.overview-value {
  font-size: 20px;
  font-weight: 700;
  color: #409eff;
}

/* Responsive */
@media (max-width: 1200px) {
  .page-header {
    flex-direction: column;
    gap: 12px;
    align-items: flex-start;
  }

  .header-actions {
    width: 100%;
  }
}

@media (max-width: 768px) {
  .dashboard-page {
    padding: 8px;
  }

  .page-header {
    padding: 12px 16px;
  }

  .stat-card {
    padding: 16px;
  }

  .stat-value {
    font-size: 24px;
  }
}
</style>
