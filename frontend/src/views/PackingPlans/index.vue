<template>
  <div class="packing-plans-page">
    <!-- Page Header -->
    <div class="page-header">
      <div class="header-left">
        <h2 class="page-title">装箱方案</h2>
        <el-tag v-if="filteredPlans.length > 0" size="large" type="info">
          共 {{ filteredPlans.length }} 个方案
        </el-tag>
      </div>
      <div class="header-actions">
        <el-button type="primary" :icon="Plus" @click="showCreateDialog = true">
          新建方案
        </el-button>
        <el-button type="success" :icon="Upload" @click="showImportDialog = true">
          导入装箱清单
        </el-button>
        <el-button :icon="Delete" @click="$router.push('/packing-plans/recycle-bin')">
          回收站
        </el-button>
      </div>
    </div>

    <!-- Search Section -->
    <div class="search-section">
      <el-card shadow="never">
        <div class="search-bar">
          <el-input
            v-model="searchInput"
            placeholder="搜索装箱方案名称或项目..."
            :prefix-icon="Search"
            clearable
            style="width: 400px"
            @input="handleSearchInput"
            @clear="searchInput = ''; searchKeyword = ''"
          >
            <template #append>
              <el-button :icon="Search" />
            </template>
          </el-input>

          <el-button type="primary" :icon="Refresh" @click="loadPlans">
            刷新
          </el-button>
        </div>
      </el-card>
    </div>

    <!-- Data Table -->
    <div class="table-section">
      <el-card shadow="never">
        <!-- Loading Skeleton -->
        <div v-if="loading && plans.length === 0" class="skeleton-container">
          <el-skeleton :rows="10" animated />
        </div>

        <!-- Data Table -->
        <el-table
          v-else
          v-loading="loading && plans.length > 0"
          :data="filteredPlans"
          stripe
          style="width: 100%"
          height="calc(100vh - 320px)"
          @row-click="selectPlan"
          :row-class-name="getRowClassName"
        >
          <el-table-column prop="plan_name" label="方案名称" min-width="200" fixed>
            <template #default="{ row }">
              <span class="plan-name">{{ row.plan_name }}</span>
            </template>
          </el-table-column>

          <el-table-column label="项目" width="160">
            <template #default="{ row }">
              <el-tag v-if="row.project_id" size="small" type="info">
                {{ getProjectName(row.project_id) }}
              </el-tag>
              <span v-else class="text-muted">-</span>
            </template>
          </el-table-column>

          <el-table-column label="版本" width="100" align="center">
            <template #default="{ row }">
              <el-tag
                class="version-tag"
                size="small"
                type="primary"
                @click.stop="showVersionHistory(row)"
                style="cursor: pointer;"
              >
                {{ formatVersion(row.version) }}
                <el-icon><Document /></el-icon>
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column prop="container_count" label="箱数" width="80" align="center">
            <template #default="{ row }">
              <span class="count-text">{{ row.container_count || 0 }}</span>
            </template>
          </el-table-column>

          <el-table-column prop="material_count" label="物料" width="80" align="center">
            <template #default="{ row }">
              <span class="count-text">{{ row.material_count || 0 }}</span>
            </template>
          </el-table-column>

          <el-table-column label="状态" width="100" align="center">
            <template #default="{ row }">
              <el-tag :type="getStatusType(row.status)" size="small">
                {{ getStatusText(row.status) }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column label="所有者" width="120">
            <template #default="{ row }">
              {{ getUserName(row.created_by) }}
            </template>
          </el-table-column>

          <el-table-column label="更新时间" width="120">
            <template #default="{ row }">
              {{ formatDate(row.updated_at || row.created_at) }}
            </template>
          </el-table-column>

          <el-table-column label="操作" width="240" fixed="right">
            <template #default="{ row }">
              <div class="action-buttons">
                <el-button
                  type="primary"
                  link
                  size="small"
                  :icon="View"
                  @click.stop="viewDetail(row.id)"
                >
                  详情
                </el-button>

                <el-button
                  v-if="canEditPlan(row)"
                  type="primary"
                  link
                  size="small"
                  :icon="Edit"
                  @click.stop="openPlanEditorPage(row.id)"
                >
                  编辑
                </el-button>

                <el-dropdown trigger="click" @command="(command) => handleCommand(command, row)">
                  <el-button link size="small" :icon="MoreFilled">
                    更多
                  </el-button>
                  <template #dropdown>
                    <el-dropdown-menu>
                      <el-dropdown-item
                        v-if="row.status === 'published' && canViewPlan(row)"
                        command="readonly"
                        :icon="View"
                      >
                        只读查看
                      </el-dropdown-item>
                      <el-dropdown-item
                        v-if="row.status === 'published' && canViewPlan(row)"
                        command="export"
                        :icon="Download"
                      >
                        导出
                      </el-dropdown-item>
                      <el-dropdown-item
                        v-if="row.status === 'draft' && canPublishPlan(row)"
                        command="publish"
                        :icon="CircleCheck"
                      >
                        发布
                      </el-dropdown-item>
                      <el-dropdown-item
                        v-if="canUpgradePlan(row)"
                        command="upgrade"
                        :icon="Refresh"
                      >
                        升版
                      </el-dropdown-item>
                      <el-dropdown-item
                        v-if="canTransferOwnership(row)"
                        command="transfer"
                        :icon="Switch"
                      >
                        转移所有权
                      </el-dropdown-item>
                      <el-dropdown-item
                        v-if="canDeletePlan(row)"
                        command="delete"
                        :icon="Delete"
                        divided
                      >
                        <span style="color: #f56c6c;">删除</span>
                      </el-dropdown-item>
                    </el-dropdown-menu>
                  </template>
                </el-dropdown>
              </div>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>

    <!-- 创建/编辑方案对话框 -->
    <div v-if="showCreateDialog" class="modal">
      <div class="modal-content">
        <h3>{{ editingPlan ? '编辑方案' : '新建方案' }}</h3>
        <form @submit.prevent="savePlan">
          <div class="form-group">
            <label>方案编码</label>
            <input v-model="planForm.plan_code" type="text" required placeholder="请输入方案编码" />
          </div>
          <div class="form-group">
            <label>方案名称</label>
            <input v-model="planForm.plan_name" type="text" required placeholder="请输入方案名称" />
          </div>
          <div class="form-group">
            <label>项目</label>
            <select v-model="planForm.project_id" required>
              <option value="">请选择项目</option>
              <option v-for="project in projects" :key="project.id" :value="project.id">
                {{ formatProjectCodeForDisplay(project.project_code) }}
              </option>
            </select>
          </div>
          <div class="form-group">
            <label>版本</label>
            <input 
              v-model="planForm.version" 
              type="text" 
              placeholder="版本号将自动生成" 
              :disabled="true"
              :value="getVersionDisplay()"
            />
          </div>
          <div class="form-actions">
            <button type="button" class="btn btn-secondary" @click="closeDialog">
              取消
            </button>
            <button type="submit" class="btn btn-primary">
              保存
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- 导入装箱清单对话框 -->
    <div v-if="showImportDialog" class="modal">
      <div class="modal-content">
        <h3>导入装箱清单</h3>
        <div class="import-info">
          <p><strong>智能导入功能说明：</strong></p>
          <p>• 📊 支持Excel格式 (.xlsx, .xls)</p>
          <p>• 🚀 <strong>全自动创建</strong>：根据Excel数据自动创建以下内容：</p>
          <ul style="margin-left: 20px;">
            <li><strong>项目</strong>：根据制造令自动创建项目（如不存在）</li>
            <li><strong>装箱方案</strong>：为每个项目自动创建装箱方案</li>
            <li><strong>容器/箱件</strong>：根据箱号自动创建容器</li>
            <li><strong>物料</strong>：根据零件图号/组件图号自动创建物料</li>
            <li><strong>分配关系</strong>：自动建立物料与容器的分配关系</li>
          </ul>
          <p>• 📝 <strong>必需列</strong>：工厂、制造令、箱号、组件图号、零件图号、品名规格、<span style="color: #e6a23c; font-weight: bold;">分箱数量</span></p>
          <p>• 📊 <strong>数量处理</strong>：只读取<span style="color: #e6a23c; font-weight: bold;">分箱数量</span>列作为物料数量，忽略"数量"和"已装箱数量"列</p>
          <p>• 🔄 <strong>智能处理</strong>：自动跳过重复数据，避免冲突</p>
        </div>
        <form @submit.prevent="handleImport">
          <div class="form-group">
            <label>选择Excel文件</label>
            <input 
              type="file" 
              ref="fileInput"
              accept=".xlsx,.xls" 
              @change="handleFileSelect"
              required 
            />
          </div>
          <div v-if="importResult" class="import-result">
            <h4>🎉 导入成功统计</h4>
            <div class="result-stats">
              <div class="stat-item">
                <span class="stat-icon">🏗️</span>
                <span class="stat-label">项目</span>
                <span class="stat-value">{{ importResult.projects_created || 0 }}</span>
              </div>
              <div class="stat-item">
                <span class="stat-icon">📦</span>
                <span class="stat-label">装箱方案</span>
                <span class="stat-value">{{ importResult.plans_created || 0 }}</span>
              </div>
              <div class="stat-item">
                <span class="stat-icon">🧱</span>
                <span class="stat-label">物料</span>
                <span class="stat-value">{{ importResult.materials_created || 0 }}</span>
              </div>
              <div class="stat-item">
                <span class="stat-icon">📦</span>
                <span class="stat-label">容器</span>
                <span class="stat-value">{{ importResult.containers_created || 0 }}</span>
              </div>
              <div class="stat-item">
                <span class="stat-icon">🔗</span>
                <span class="stat-label">分配关系</span>
                <span class="stat-value">{{ importResult.assignments_created || 0 }}</span>
              </div>
            </div>
            <p class="result-message">✅ 所有数据已自动创建并关联完成！</p>
          </div>
          <div class="form-actions">
            <button type="button" class="btn btn-secondary" @click="closeImportDialog">
              取消
            </button>
            <button type="submit" class="btn btn-success" :disabled="!selectedFile || importing">
              {{ importing ? '导入中...' : '开始导入' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>

  <!-- 浮动装箱方案编辑器 -->
  <div v-if="showPlanEditorDialog" class="plan-editor-overlay">
    <div class="plan-editor-dialog">
      <div class="dialog-header">
        <h2>装箱方案编辑</h2>
        <button class="close-btn" @click="closePlanEditor">✕</button>
      </div>
      <div class="dialog-content">
        <iframe 
          v-if="currentEditPlanId"
          :src="`/popup/packing-plans/${currentEditPlanId}/edit`"
          frameborder="0"
          class="editor-iframe"
        ></iframe>
      </div>
    </div>
  </div>

  <!-- 版本历史对话框 -->
  <el-dialog
    v-model="showVersionHistoryDialog"
    title="版本历史"
    width="600px"
    :before-close="closeVersionHistoryDialog"
  >
    <div v-if="selectedPlanForHistory" class="version-history">
      <div class="plan-info">
        <h4>{{ selectedPlanForHistory.plan_name }}</h4>
        <p>当前版本: {{ formatVersion(selectedPlanForHistory.version) }}</p>
      </div>
      
      <div v-if="loadingVersions" class="loading">
        <el-icon class="is-loading"><Loading /></el-icon>
        加载版本历史...
      </div>
      
      <div v-else-if="versionHistory.length > 0" class="versions-list">
        <div 
          v-for="version in versionHistory" 
          :key="version.id"
          class="version-item"
          :class="{ 'current-version': version.is_current }"
        >
          <div class="version-header">
            <span class="version-number">{{ formatVersion(version.version) }}</span>
            <span class="version-status" :class="getStatusClass(version.status)">
              {{ getStatusText(version.status) }}
            </span>
            <span class="version-date">{{ formatDate(version.created_at) }}</span>
          </div>
          
          <div v-if="version.upgrade_remark" class="version-remark">
            <strong>升版备注:</strong> {{ version.upgrade_remark }}
          </div>
          
          <div class="version-actions">
            <el-button 
              size="small" 
              type="primary"
              @click="viewVersionDetail(selectedPlanForHistory.id, version.version)"
            >
              查看详情
            </el-button>
            <el-button 
              v-if="version.status === 'published'"
              size="small" 
              type="success"
              @click="editVersionReadonly(selectedPlanForHistory.id, version.version)"
            >
              查看编辑页（只读）
            </el-button>
          </div>
        </div>
      </div>
      
      <div v-else class="no-versions">
        <p>暂无版本历史</p>
      </div>
    </div>
  </el-dialog>

  <!-- 升版备注对话框 -->
  <el-dialog
    v-model="showUpgradeRemarkDialog"
    title="升级版本"
    width="500px"
    :z-index="3000"
    append-to-body
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    modal
  >
    <el-form :model="upgradeForm" label-width="100px">
      <el-form-item label="当前版本">
        <span>{{ upgradeForm.currentVersion }}</span>
      </el-form-item>
      <el-form-item label="新版本">
        <span>{{ upgradeForm.newVersion }}</span>
      </el-form-item>
      <el-form-item label="升版备注" required>
        <el-input
          v-model="upgradeForm.remark"
          type="textarea"
          :rows="4"
          placeholder="请输入升版备注，说明此次升版的原因和主要变更..."
          maxlength="500"
          show-word-limit
        />
      </el-form-item>
    </el-form>
    
    <template #footer>
      <el-button @click="showUpgradeRemarkDialog = false">取消</el-button>
      <el-button type="primary" @click="confirmUpgrade" :loading="upgrading">
        确认升版
      </el-button>
    </template>
  </el-dialog>

  <!-- 转移所有权对话框 -->
  <el-dialog
    v-model="showTransferOwnershipRemarkDialog"
    title="转移装箱方案所有权"
    width="500px"
  >
    <el-form :model="transferForm" label-width="100px">
      <el-form-item label="当前所有者">
        <span>{{ getUserName(transferForm.currentOwnerId) }}</span>
      </el-form-item>
      <el-form-item label="新所有者" required>
        <el-select
          v-model="transferForm.newOwnerId"
          placeholder="请选择新的所有者"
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
            :label="user.display_name"
            :value="user.id"
          >
            <span style="float: left">{{ user.display_name }}</span>
            <span style="float: right; color: #8492a6; font-size: 13px">{{ user.username }}</span>
          </el-option>
        </el-select>
      </el-form-item>
    </el-form>
    
    <template #footer>
      <el-button @click="showTransferOwnershipRemarkDialog = false">取消</el-button>
      <el-button type="primary" @click="confirmTransferOwnership" :loading="transferring">
        确认转移
      </el-button>
    </template>
  </el-dialog>
</template>

<script>
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox, ElDialog, ElForm, ElFormItem, ElButton, ElSelect, ElOption, ElInput, ElTag, ElIcon, ElBadge, ElSkeleton } from 'element-plus'
import {
  Document,
  Loading,
  Plus,
  Upload,
  Download,
  Delete,
  Search,
  Refresh,
  Edit,
  MoreFilled,
  View,
  CircleCheck,
  Switch
} from '@element-plus/icons-vue'
import { packingPlanApi } from '@/services/packing-plans'
import { projectApi } from '@/services/projects'
import { userApi } from '@/services/users'
import { getProjectDisplayName, formatProjectCodeForDisplay } from '@/utils/projectUtils'
import { debounce } from '@/utils/debounce'

export default {
  name: 'PackingPlans',
  components: {
    ElDialog,
    ElForm,
    ElFormItem,
    ElButton,
    ElSelect,
    ElOption,
    ElInput,
    ElTag,
    ElIcon,
    ElBadge,
    ElSkeleton,
    Document,
    Loading,
    Plus,
    Upload,
    Download,
    Delete,
    Search,
    Refresh,
    Edit,
    MoreFilled,
    View,
    CircleCheck,
    Switch
  },
  setup() {
    const router = useRouter()
    const loading = ref(false)
    const plans = ref([])
    const projects = ref([])
    const searchKeyword = ref('')
    const searchInput = ref('')  // Raw input value for debouncing
    const showCreateDialog = ref(false)
    const editingPlan = ref(null)
    const showImportDialog = ref(false)
    const selectedFile = ref(null)
    const importing = ref(false)
    const importResult = ref(null)
    const selectedPlanId = ref(null)
    const expandedActions = ref(null)
    
    // 版本历史相关
    const showVersionHistoryDialog = ref(false)
    const selectedPlanForHistory = ref(null)
    const versionHistory = ref([])
    const loadingVersions = ref(false)
    
    // 升版相关
    const showUpgradeRemarkDialog = ref(false)
    const upgrading = ref(false)
    const upgradeForm = reactive({
      currentVersion: '',
      newVersion: '',
      remark: '',
      planId: null
    })
    
    // 转移所有权相关
    const showTransferOwnershipRemarkDialog = ref(false)
    const transferring = ref(false)
    const transferForm = reactive({
      planId: null,
      currentOwnerId: null,
      newOwnerId: null
    })
    
    // 用户搜索相关
    const availableUsers = ref([])
    const loadingUsers = ref(false)
    const allUsers = ref([])
    
    const planForm = reactive({
      plan_code: '',
      plan_name: '',
      project_id: '',
      version: ''
    })

    // 权限管理
    const currentUser = ref(null)
    const userMap = ref({})
    
    const loadCurrentUser = async () => {
      try {
        console.log('开始加载当前用户信息...')
        
        // 尝试从后端获取当前用户信息
        try {
          const response = await userApi.getCurrentUser()
          currentUser.value = response.data
          console.log('从API获取的当前用户信息:', currentUser.value)
        } catch (apiError) {
          // 静默处理用户API错误，避免显示404错误给用户
          console.log('用户API不可用，使用模拟管理员数据')
          
          // API失败时使用模拟用户数据
          currentUser.value = {
            id: 1,
            username: 'admin',
            name: '管理员',
            role: 'admin'
          }
          console.log('使用模拟用户信息:', currentUser.value)
        }
        
        console.log('最终用户信息:', {
          id: currentUser.value?.id,
          username: currentUser.value?.username,
          role: currentUser.value?.role
        })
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

    const loadUserMap = async () => {
      try {
        console.log('开始加载用户列表...')
        // 从后端获取用户列表
        const response = await userApi.getUsers()
        const users = response.data.items || response.data || []
        
        console.log('从API获取的用户列表:', users)
        
        // 处理用户数据用于映射
        userMap.value = users.reduce((map, user) => {
          map[user.id] = user.full_name || user.name || user.username
          return map
        }, {})
        
        // 处理用户数据用于搜索组件
        allUsers.value = users.map(user => ({
          id: user.id,
          username: user.username,
          display_name: user.full_name || user.name || user.username,
          full_name: user.full_name,
          name: user.name,
          role: user.role
        }))
        
        // 初始化可用用户列表（显示所有用户）
        availableUsers.value = [...allUsers.value]
        
        console.log('用户映射已加载:', userMap.value)
        console.log('用户搜索数据已加载:', allUsers.value)
      } catch (error) {
        console.warn('无法从后端获取用户列表，使用默认映射:', error)
        
        // 回退到扩展的默认映射
        userMap.value = {
          1: '管理员',
          2: 'test用户',
          3: 'user3',
          4: 'user4', 
          5: 'user5'
        }
        
        // 创建默认用户搜索数据
        allUsers.value = [
          { id: 1, username: 'admin', display_name: '管理员', role: 'admin' },
          { id: 2, username: 'test', display_name: 'test用户', role: 'operator' },
          { id: 3, username: 'user3', display_name: 'user3', role: 'operator' },
          { id: 4, username: 'user4', display_name: 'user4', role: 'operator' },
          { id: 5, username: 'user5', display_name: 'user5', role: 'operator' }
        ]
        
        availableUsers.value = [...allUsers.value]
        
        console.log('使用默认用户映射:', userMap.value)
        console.log('使用默认用户搜索数据:', allUsers.value)
      }
    }

    const getUserName = (userId) => {
      if (!userId) return '未知'
      return userMap.value[userId] || `用户${userId}`
    }

    // 用户搜索功能
    const searchUsers = (query) => {
      if (!query) {
        // 如果没有查询条件，显示所有用户
        availableUsers.value = [...allUsers.value]
        return
      }

      loadingUsers.value = true

      // 模拟异步搜索
      setTimeout(() => {
        const searchQuery = query.toLowerCase().trim()

        availableUsers.value = allUsers.value.filter(user => {
          return (
            user.display_name.toLowerCase().includes(searchQuery) ||
            user.username.toLowerCase().includes(searchQuery) ||
            (user.full_name && user.full_name.toLowerCase().includes(searchQuery)) ||
            (user.name && user.name.toLowerCase().includes(searchQuery))
          )
        })

        console.log(`用户搜索 "${query}" 结果:`, availableUsers.value)
        loadingUsers.value = false
      }, 300) // 300ms 延迟模拟网络请求
    }

    // Debounced search handler for packing plans
    const debouncedSearch = debounce((value) => {
      searchKeyword.value = value
    }, 300)

    const handleSearchInput = (event) => {
      const value = event.target.value
      searchInput.value = value
      debouncedSearch(value)
    }

    // 权限检查函数
    const canDeletePlan = (plan) => {
      console.log('=== 权限检查：删除方案 ===')
      console.log('方案信息:', { id: plan?.id, name: plan?.plan_name, created_by: plan?.created_by })
      console.log('当前用户:', { id: currentUser.value?.id, username: currentUser.value?.username, role: currentUser.value?.role })
      
      if (!plan || !currentUser.value) {
        console.log('权限检查失败：方案或用户信息为空')
        return false
      }
      
      // 管理员有所有方案的所有权限
      if (currentUser.value.role === 'admin') {
        console.log('权限检查通过：管理员权限')
        return true
      }
      
      // 对于created_by为空的旧记录，只有管理员可以操作
      if (plan.created_by === null || plan.created_by === undefined) {
        console.log('权限检查失败：created_by为空，且非管理员')
        return false
      }
      
      // 创建者可以删除自己的方案
      const canDelete = plan.created_by === currentUser.value.id
      console.log('权限检查结果：', canDelete ? '允许删除（创建者）' : '拒绝删除（非创建者）')
      return canDelete
    }

    const canEditPlan = (plan) => {
      if (!plan || !currentUser.value) return false
      
      // 已发布的方案不能直接编辑，需要升版
      if (plan.status === 'published') return false
      
      // 管理员有所有方案的所有权限（但已发布的仍需升版）
      if (currentUser.value.role === 'admin') return true
      
      // 对于created_by为空的旧记录，只有管理员可以操作
      if (plan.created_by === null || plan.created_by === undefined) return false
      
      // 创建者可以编辑自己的方案（仅草稿状态）
      return plan.created_by === currentUser.value.id
    }

    const canViewPlan = (plan) => {
      if (!plan || !currentUser.value) return false
      
      // 管理员可以查看所有方案
      if (currentUser.value.role === 'admin') return true
      
      // 创建者可以查看自己的方案
      return plan.created_by === currentUser.value.id
    }

    const openPlanReadonly = (id) => {
      // 在新标签页中打开只读模式的装箱方案编辑器（使用popup路由实现全屏）
      const url = `/popup/packing-plans/${id}/edit?readonly=true`
      window.open(url, '_blank')
    }

    const canUpgradePlan = (plan) => {
      if (!plan || !currentUser.value) {
        console.log('canUpgradePlan (list): Missing plan or user', { plan: !!plan, user: !!currentUser.value })
        return false
      }
      
      // 只有已发布的方案才能升版
      if (plan.status !== 'published') {
        console.log('canUpgradePlan (list): Plan not published', { 
          currentStatus: plan.status, 
          expectedStatus: 'published',
          planId: plan.id,
          planName: plan.plan_name
        })
        return false
      }
      
      // 管理员有所有方案的所有权限
      if (currentUser.value.role === 'admin') {
        console.log('canUpgradePlan (list): Admin can upgrade', { userId: currentUser.value.id, role: currentUser.value.role })
        return true
      }
      
      // 对于created_by为空的旧记录，只有管理员可以操作
      if (plan.created_by === null || plan.created_by === undefined) {
        console.log('canUpgradePlan (list): No creator info, admin only', { created_by: plan.created_by })
        return false
      }
      
      // 创建者可以升版自己的方案
      const canUpgrade = plan.created_by === currentUser.value.id
      console.log('canUpgradePlan (list): Creator check', { 
        planCreatedBy: plan.created_by, 
        currentUserId: currentUser.value.id, 
        canUpgrade 
      })
      return canUpgrade
    }

    const canPublishPlan = (plan) => {
      if (!plan || !currentUser.value) return false
      // 只有草稿状态的方案才能发布
      if (plan.status !== 'draft') return false
      // 管理员有所有方案的所有权限
      if (currentUser.value.role === 'admin') return true
      // 对于created_by为空的旧记录，只有管理员可以操作
      if (plan.created_by === null || plan.created_by === undefined) return false
      // 创建者可以发布自己的方案
      return plan.created_by === currentUser.value.id
    }

    const canTransferOwnership = (plan) => {
      if (!plan || !currentUser.value) return false
      // 只有管理员可以转移所有权
      return currentUser.value.role === 'admin'
    }

    const filteredPlans = computed(() => {
      // 首先过滤掉已删除/归档的方案
      const activePlans = plans.value.filter(plan => 
        plan.status !== 'archived' && plan.status !== 'deleted'
      )
      
      // 然后按搜索关键字过滤
      if (!searchKeyword.value) return activePlans
      return activePlans.filter(plan => 
        plan.plan_name.toLowerCase().includes(searchKeyword.value.toLowerCase()) ||
        getProjectName(plan.project_id).toLowerCase().includes(searchKeyword.value.toLowerCase())
      )
    })

    // New helper functions for table
    const getRowClassName = ({ row }) => {
      return selectedPlanId.value === row.id ? 'selected-row' : ''
    }

    const getStatusType = (status) => {
      const statusTypeMap = {
        'draft': '',
        'published': 'success',
        'archived': 'info'
      }
      return statusTypeMap[status] || ''
    }

    // Handle dropdown commands
    const handleCommand = (command, row) => {
      switch (command) {
        case 'readonly':
          openPlanReadonly(row.id)
          break
        case 'export':
          exportPlan(row)
          break
        case 'publish':
          publishPlan(row.id)
          break
        case 'upgrade':
          openUpgradeDialog(row)
          break
        case 'transfer':
          showTransferOwnershipDialog(row)
          break
        case 'delete':
          deletePlan(row)
          break
      }
    }

    const loadPlans = async () => {
      try {
        loading.value = true
        console.log('开始加载装箱方案...')
        const response = await packingPlanApi.getPlans()
        plans.value = response.data.items || response.data

        console.log('装箱方案加载成功，数量:', plans.value.length)
        
        // 调试：显示所有方案的状态
        console.log('已加载的方案:', plans.value.map(p => ({ 
          id: p.id, 
          name: p.plan_name, 
          status: p.status,
          created_by: p.created_by,
          container_count: p.container_count,
          material_count: p.material_count,
          updated_at: p.updated_at
        })))
        
        // 统计方案状态分布
        const statusCounts = {}
        plans.value.forEach(plan => {
          const status = plan.status || 'undefined'
          statusCounts[status] = (statusCounts[status] || 0) + 1
        })
        console.log('方案状态分布:', statusCounts)
        
        // 检查是否有异常数据（0箱数、0物料、NaN时间）
        const anomalousPlans = plans.value.filter(plan => 
          plan.container_count === 0 && 
          plan.material_count === 0 && 
          (isNaN(new Date(plan.updated_at)) || !plan.updated_at)
        )
        if (anomalousPlans.length > 0) {
          console.warn('发现异常方案数据:', anomalousPlans)
        }
      } catch (error) {
        console.error('❌ 加载装箱方案失败:', error)
        console.error('错误详情:', error.response?.data)
        console.error('错误状态:', error.response?.status)
        console.error('错误URL:', error.config?.url)
        
        if (error.response?.status === 404) {
          console.error('API端点不存在或路由配置错误')
          ElMessage.error('装箱方案API不存在，请检查后端服务')
        } else if (error.response?.status === 500) {
          console.error('服务器内部错误')
          ElMessage.error('服务器错误，请联系管理员')
        } else {
          ElMessage.error('加载装箱方案失败: ' + (error.response?.data?.detail || error.message))
        }
      } finally {
        loading.value = false
      }
    }

    const loadProjects = async () => {
      try {
        console.log('开始加载项目列表...')
        const response = await projectApi.getProjects()
        projects.value = response.data.items || response.data
        console.log('项目列表加载成功，数量:', projects.value.length)
      } catch (error) {
        console.error('❌ 加载项目失败:', error)
        console.error('错误详情:', error.response?.data)
        console.error('错误URL:', error.config?.url)
        
        if (error.response?.status === 404) {
          console.error('项目API端点不存在')
          ElMessage.warning('项目API不可用，部分功能可能受限')
        }
      }
    }

    const savePlan = async () => {
      try {
        if (editingPlan.value) {
          // 编辑时不修改版本号
          const updateData = {
            plan_code: planForm.plan_code,
            plan_name: planForm.plan_name,
            project_id: planForm.project_id
            // version不传递，保持原版本
          }
          await packingPlanApi.updatePlan(editingPlan.value.id, updateData)
          ElMessage.success('方案更新成功')
        } else {
          // 创建新方案时，设置初始版本为00
          const createData = {
            ...planForm,
            version: '00',
            created_by: currentUser.value?.id || 1
          }
          console.log('创建方案数据:', createData)
          await packingPlanApi.createPlan(createData)
          ElMessage.success('方案创建成功')
        }
        await loadPlans()
        closeDialog()
      } catch (error) {
        console.error('保存方案失败:', error)
        ElMessage.error('保存方案失败: ' + (error.response?.data?.detail || error.message))
      }
    }

    const editPlan = (plan) => {
      editingPlan.value = plan
      Object.assign(planForm, {
        plan_code: plan.plan_code,
        plan_name: plan.plan_name,
        project_id: plan.project_id,
        version: plan.version || ''
      })
      showCreateDialog.value = true
    }

    const deletePlan = async (plan) => {
      // 权限检查
      if (!canDeletePlan(plan)) {
        ElMessage.error('您没有权限删除此装箱方案，只有创建者可以删除')
        return
      }

      try {
        const isPublished = plan.status === 'published'
        
        // 第一次确认
        const firstMessage = isPublished 
          ? `⚠️ 警告：您要删除的是已发布的装箱方案 "${plan.plan_name}"！\n\n已发布的方案可能正在被其他人使用，删除后将影响相关工作流程。\n\n确定要继续删除吗？`
          : `确定要删除装箱方案 "${plan.plan_name}" 吗？`
        
        await ElMessageBox.confirm(
          firstMessage,
          isPublished ? '删除已发布方案' : '删除确认',
          {
            confirmButtonText: '继续删除',
            cancelButtonText: '取消',
            type: isPublished ? 'error' : 'warning',
            center: true
          }
        )

        // 第二次确认（双重提示）
        const secondMessage = isPublished
          ? `🚨 最后警告：您即将删除已发布的装箱方案 "${plan.plan_name}"！\n\n此操作将：\n• 将方案移动到回收站\n• 可能影响正在使用此方案的其他用户\n• 中断相关的生产或物流流程\n\n您确认要执行此危险操作吗？`
          : `此操作不可恢复！装箱方案 "${plan.plan_name}" 将被移动到回收站。\n确定要执行删除操作吗？`
        
        await ElMessageBox.confirm(
          secondMessage,
          isPublished ? '危险操作确认' : '最终确认',
          {
            confirmButtonText: isPublished ? '我确认删除已发布方案' : '确定删除',
            cancelButtonText: '取消',
            type: 'error',
            center: true,
            distinguishCancelAndClose: true
          }
        )

        // 执行删除操作（移动到回收站），已发布方案需要确认参数
        console.log('开始删除方案:', plan.id, plan.plan_name, '已发布:', isPublished)
        const response = await packingPlanApi.moveToRecycleBin(plan.id, isPublished)
        console.log('删除响应:', response)
        ElMessage.success(`装箱方案 "${plan.plan_name}" 已移动到回收站`)
        await loadPlans()
        
      } catch (error) {
        if (error === 'cancel' || error === 'close') {
          ElMessage.info('已取消删除操作')
        } else {
          console.error('删除方案失败:', error)
          console.error('错误详情:', error.response?.data)
          console.error('错误状态:', error.response?.status)
          
          let errorMessage = '删除方案失败'
          if (error.response?.data?.detail) {
            errorMessage = error.response.data.detail
          } else if (error.response?.data?.message) {
            errorMessage = error.response.data.message
          } else if (error.message) {
            errorMessage = error.message
          }
          
          ElMessage.error(errorMessage)
        }
      }
    }

    const publishPlan = async (id) => {
      try {
        await ElMessageBox.confirm(
          '确定要发布此装箱方案吗？发布后版本号会自动更新，状态变为已发布。',
          '发布确认',
          {
            confirmButtonText: '确定发布',
            cancelButtonText: '取消',
            type: 'warning',
            center: true
          }
        )

        console.log('开始发布装箱方案，ID:', id)
        const response = await packingPlanApi.publishPackingPlan(id)
        console.log('发布响应:', response)

        await loadPlans()
        ElMessage.success('方案发布成功！')
      } catch (error) {
        // 用户取消操作
        if (error === 'cancel' || error === 'close') {
          ElMessage.info('已取消发布操作')
          return
        }

        console.error('发布方案失败:', error)

        // 详细的错误信息处理
        let errorMessage = '发布失败'
        if (error.response) {
          console.log('错误响应状态:', error.response.status)
          console.log('错误响应数据:', error.response.data)

          if (error.response.status === 500) {
            errorMessage = '服务器内部错误，请检查方案数据是否完整'
          } else if (error.response.status === 400) {
            errorMessage = error.response.data?.detail || error.response.data?.message || '请求参数错误'
          } else if (error.response.status === 404) {
            errorMessage = '装箱方案不存在'
          } else if (error.response.status === 403) {
            errorMessage = '没有权限发布此方案'
          } else {
            errorMessage = error.response.data?.detail || error.response.data?.message || `HTTP ${error.response.status} 错误`
          }
        } else if (error.request) {
          errorMessage = '网络请求失败，请检查网络连接'
        } else {
          errorMessage = error.message || '发布失败'
        }

        ElMessage.error(`发布方案失败: ${errorMessage}`)
      }
    }

    const viewDetail = (id) => {
      router.push(`/packing-plans/${id}`)
    }

    // 浮动弹窗相关状态
    const showPlanEditorDialog = ref(false)
    const currentEditPlanId = ref(null)

    const openPlanEditor = (id) => {
      currentEditPlanId.value = id
      showPlanEditorDialog.value = true
    }

    const openPlanEditorPage = (id) => {
      try {
        console.log('🚀 开始打开装箱方案编辑页面, ID:', id)
        
        if (!id) {
          console.error('❌ 装箱方案ID为空')
          ElMessage.error('装箱方案ID无效')
          return
        }
        
        // 在新标签页中打开装箱方案编辑器
        const url = `/packing-plans/${id}/edit`
        console.log('📄 目标URL:', url)
        
        const newWindow = window.open(url, '_blank')
        
        if (newWindow) {
          console.log('✅ 页面打开成功')
          
          // 检查页面是否被阻止
          setTimeout(() => {
            try {
              if (newWindow.closed) {
                console.log('⚠️ 新窗口已关闭')
              } else {
                console.log('📋 新窗口仍然打开')
              }
            } catch (e) {
              console.log('🔒 无法访问新窗口状态（正常的跨域限制）')
            }
          }, 1000)
          
        } else {
          console.error('❌ window.open被阻止或失败')
          ElMessage.error('无法打开编辑页面，请检查浏览器弹出窗口设置')
          
          // 提供备选方案：尝试在当前标签页打开
          const userConfirmed = confirm('弹出窗口被阻止，是否在当前标签页中打开编辑页面？')
          if (userConfirmed) {
            router.push(url)
          }
        }
        
      } catch (error) {
        console.error('❌ 打开装箱方案编辑页面失败:', error)
        ElMessage.error('打开页面失败: ' + error.message)
      }
    }

    const closePlanEditor = () => {
      showPlanEditorDialog.value = false
      currentEditPlanId.value = null
      // 关闭时刷新列表
      loadPlans()
    }

    // 版本历史相关方法
    const showVersionHistory = async (plan) => {
      selectedPlanForHistory.value = plan
      showVersionHistoryDialog.value = true
      loadingVersions.value = true
      
      try {
        const response = await packingPlanApi.getVersionHistory(plan.id)
        versionHistory.value = response.data.versions || []
      } catch (error) {
        console.error('获取版本历史失败:', error)
        ElMessage.error('获取版本历史失败')
        versionHistory.value = []
      } finally {
        loadingVersions.value = false
      }
    }

    const closeVersionHistoryDialog = () => {
      showVersionHistoryDialog.value = false
      selectedPlanForHistory.value = null
      versionHistory.value = []
    }

    const viewVersionDetail = async (planId, version) => {
      try {
        const response = await packingPlanApi.getVersionSnapshot(planId, version)
        // 这里可以打开一个新的对话框显示版本详情
        console.log('版本详情:', response.data)
        ElMessage.info('版本详情功能待实现')
      } catch (error) {
        console.error('获取版本详情失败:', error)
        ElMessage.error('获取版本详情失败')
      }
    }

    const editVersionReadonly = (planId, version) => {
      // 在新标签页中打开只读编辑页面（使用popup路由实现全屏）
      const url = `/popup/packing-plans/${planId}/edit?version=${version}&readonly=true`
      window.open(url, '_blank')
    }

    // 升版相关方法
    const openUpgradeDialog = (plan) => {
      console.log('=== 点击升版按钮 ===')
      console.log('方案信息:', { id: plan.id, name: plan.plan_name, status: plan.status, version: plan.version })
      console.log('当前用户:', { id: currentUser.value?.id, role: currentUser.value?.role })
      console.log('权限检查:', canUpgradePlan(plan))
      
      upgradeForm.planId = plan.id
      upgradeForm.currentVersion = formatVersion(plan.version)
      
      // 计算新版本号
      const currentVersionNum = parseInt(plan.version || '00')
      const newVersionNum = currentVersionNum + 1
      upgradeForm.newVersion = `${newVersionNum.toString().padStart(2, '0')}`
      upgradeForm.remark = ''
      
      console.log('升版表单数据:', {
        planId: upgradeForm.planId,
        currentVersion: upgradeForm.currentVersion,
        newVersion: upgradeForm.newVersion
      })
      
      showUpgradeRemarkDialog.value = true
      console.log('升版对话框状态:', showUpgradeRemarkDialog.value)
      
      // 添加延时检查对话框是否真的显示
      setTimeout(() => {
        console.log('延时检查对话框状态:', showUpgradeRemarkDialog.value)
        const dialogElement = document.querySelector('.el-dialog')
        console.log('找到的对话框元素:', dialogElement)
        const allDialogs = document.querySelectorAll('.el-dialog')
        console.log('所有对话框元素数量:', allDialogs.length)
      }, 100)
      
      console.log('=== 升版按钮处理完成 ===')
    }

    const confirmUpgrade = async () => {
      if (!upgradeForm.remark.trim()) {
        ElMessage.error('请输入升版备注')
        return
      }
      
      upgrading.value = true
      try {
        await packingPlanApi.upgradePlan(upgradeForm.planId, {
          remark: upgradeForm.remark
        })
        
        ElMessage.success('版本升级成功')
        showUpgradeRemarkDialog.value = false
        await loadPlans()
        
      } catch (error) {
        console.error('升级版本失败:', error)
        ElMessage.error('升级版本失败: ' + (error.response?.data?.detail || error.message))
      } finally {
        upgrading.value = false
      }
    }

    // 转移所有权相关方法
    const showTransferOwnershipDialog = (plan) => {
      transferForm.planId = plan.id
      transferForm.currentOwnerId = plan.created_by
      transferForm.newOwnerId = null
      showTransferOwnershipRemarkDialog.value = true
    }

    const confirmTransferOwnership = async () => {
      if (!transferForm.newOwnerId) {
        ElMessage.error('请选择新的所有者')
        return
      }
      
      if (transferForm.newOwnerId === transferForm.currentOwnerId) {
        ElMessage.error('新所有者不能与当前所有者相同')
        return
      }
      
      transferring.value = true
      try {
        await packingPlanApi.transferOwnership(transferForm.planId, {
          new_owner_id: transferForm.newOwnerId
        })
        
        ElMessage.success('所有权转移成功')
        showTransferOwnershipRemarkDialog.value = false
        await loadPlans()
        
      } catch (error) {
        console.error('转移所有权失败:', error)
        ElMessage.error('转移所有权失败: ' + (error.response?.data?.detail || error.message))
      } finally {
        transferring.value = false
      }
    }

    const closeDialog = () => {
      showCreateDialog.value = false
      editingPlan.value = null
      Object.assign(planForm, {
        plan_code: '',
        plan_name: '',
        project_id: '',
        version: ''
      })
    }

    // 获取下一个版本号
    const getNextVersion = async (projectId) => {
      if (!projectId) return 1
      
      try {
        // 获取该项目下的所有方案
        const projectPlans = plans.value.filter(p => p.project_id === projectId)
        if (projectPlans.length === 0) return 1
        
        // 找到最大版本号
        const maxVersion = Math.max(...projectPlans.map(p => parseInt(p.version || 1)))
        return maxVersion + 1
      } catch (error) {
        console.error('获取版本号失败:', error)
        return 1
      }
    }

    // 获取版本显示
    const getVersionDisplay = () => {
      if (editingPlan.value) {
        return String(editingPlan.value.version || 1).padStart(2, '0')
      } else {
        return '自动生成'
      }
    }

    // 升级版本
    const upgradeVersion = async (planId) => {
      try {
        await ElMessageBox.confirm(
          '确定要升级此方案的版本吗？这将创建一个新的版本。',
          '升级版本确认',
          {
            confirmButtonText: '确定升级',
            cancelButtonText: '取消',
            type: 'warning',
            center: true
          }
        )

        const response = await packingPlanApi.upgradePackingPlan(planId)
        await loadPlans()
        ElMessage.success(`新版本 v${String(response.data.version).padStart(2, '0')} 创建成功！`)

      } catch (error) {
        // 用户取消操作
        if (error === 'cancel' || error === 'close') {
          ElMessage.info('已取消升级操作')
          return
        }

        console.error('升级版本失败:', error)

        let errorMessage = '升级版本失败'
        if (error.response && error.response.data && error.response.data.detail) {
          errorMessage = error.response.data.detail
        } else if (error.response && error.response.data && error.response.data.message) {
          errorMessage = error.response.data.message
        } else if (error.request) {
          errorMessage = '网络请求失败，请检查网络连接'
        } else {
          errorMessage = error.message || '升级版本失败'
        }

        ElMessage.error(`升级版本失败: ${errorMessage}`)
      }
    }

    const getProjectName = (projectId) => {
      return getProjectDisplayName(projectId, projects.value)
    }

    const getStatusClass = (status) => {
      const statusMap = {
        'draft': 'status-draft',
        'published': 'status-published',
        'archived': 'status-archived'
      }
      return statusMap[status] || 'status-default'
    }

    const getStatusText = (status) => {
      const statusMap = {
        'draft': '草稿',
        'published': '已发布',
        'archived': '已归档'
      }
      return statusMap[status] || '未知'
    }

    const formatDate = (dateString) => {
      if (!dateString) return '-'
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return '-'
      return date.toLocaleDateString('zh-CN')
    }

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

    const handleFileSelect = (event) => {
      selectedFile.value = event.target.files[0]
      importResult.value = null
    }

    const handleImport = async () => {
      if (!selectedFile.value) return
      
      importing.value = true
      importResult.value = null
      
      try {
        const formData = new FormData()
        formData.append('file', selectedFile.value)
        
        const response = await fetch('/api/upload/packing-plans/import', {
          method: 'POST',
          body: formData,
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token')}`
          }
        })
        
        if (!response.ok) {
          let errorMessage = `导入失败 (HTTP ${response.status})`
          
          // 尝试解析错误响应
          try {
            const errorData = await response.json()
            console.error('导入错误响应:', errorData)
            
            if (errorData.detail) {
              errorMessage = `导入失败: ${errorData.detail}`
            } else if (errorData.message) {
              errorMessage = `导入失败: ${errorData.message}`
            } else if (errorData.error) {
              errorMessage = `导入失败: ${errorData.error}`
            }
            
            // 如果是500错误，提供更详细的信息
            if (response.status === 500) {
              errorMessage += '\n\n这通常是由以下原因引起的：'
              errorMessage += '\n• Excel文件格式不正确或缺少必需的列'
              errorMessage += '\n• 数据库连接问题'
              errorMessage += '\n• 服务器内部错误'
              errorMessage += '\n\n请检查Excel文件是否包含所有必需的列：工厂、制造令、箱号、组件图号、零件图号、品名规格、分箱数量'
            }
          } catch (parseError) {
            console.error('无法解析错误响应:', parseError)
            errorMessage = `导入失败 (HTTP ${response.status}): ${response.statusText || '服务器错误'}`
          }
          
          throw new Error(errorMessage)
        }
        
        const result = await response.json()
        
        if (result.success) {
          importResult.value = result
          await loadPlans()
          console.log('导入成功:', result)
          
          // 构建详细的成功消息
          const successMessage = [
            '🎉 装箱清单导入成功！',
            '',
            '📊 创建统计：',
            `• 项目：${result.projects_created || 0} 个`,
            `• 装箱方案：${result.plans_created || 0} 个`,
            `• 物料：${result.materials_created || 0} 个`,
            `• 容器：${result.containers_created || 0} 个`,
            `• 分配关系：${result.assignments_created || 0} 个`,
            '',
            '✅ 所有数据已自动创建并关联完成！'
          ].join('\n')
          
          ElMessage.success({
            message: '装箱清单导入成功！',
            duration: 3000
          })
          
          // 详细信息用alert显示
          setTimeout(() => {
            alert(successMessage)
          }, 500)
          
          // 导入成功后自动关闭导入界面
          closeImportDialog()
        } else {
          throw new Error(result.message || result.detail || '导入失败')
        }
      } catch (error) {
        console.error('导入失败:', error)
        
        // 显示用户友好的错误消息
        ElMessage.error({
          message: error.message || '导入失败，请稍后重试',
          duration: 0,
          showClose: true
        })
        
        // 详细错误信息用alert显示（可以复制粘贴）
        setTimeout(() => {
          alert(`导入失败详细信息：\n\n${error.message || '未知错误'}\n\n如果问题持续存在，请联系技术支持并提供此错误信息。`)
        }, 500)
      } finally {
        importing.value = false
      }
    }

    const closeImportDialog = () => {
      showImportDialog.value = false
      selectedFile.value = null
      importing.value = false
      importResult.value = null
      if (document.querySelector('input[type="file"]')) {
        document.querySelector('input[type="file"]').value = ''
      }
    }

    // 选择方案行
    const selectPlan = (plan) => {
      selectedPlanId.value = plan.id
      // 点击行时只选中，不展开操作按钮
      console.log('选中方案:', plan.plan_name)
    }

    // 切换操作按钮展开/收缩
    const toggleActions = (planId) => {
      if (expandedActions.value === planId) {
        expandedActions.value = null
      } else {
        expandedActions.value = planId
      }
    }

    // 导出装箱方案
    const exportPlan = async (plan) => {
      if (!plan) {
        ElMessage.error('方案信息不存在')
        return
      }
      
      // 检查方案是否已发布
      if (plan.status !== 'published') {
        ElMessage.warning('只能导出已发布的装箱方案')
        return
      }
      
      // 显示导出选项对话框
      let exportType = 'both' // 默认两者都有
      
      // 询问用户导出选项
      const userChoice = prompt('请选择导出类型（输入对应数字）：\n\n1 - 装箱清单\n2 - 箱件清单\n3 - 两者都有（默认）\n\n直接按确定或输入其他内容将导出两者', '3')
      
      if (userChoice === null) {
        ElMessage.info('已取消导出')
        return
      }
      
      switch (userChoice.trim()) {
        case '1':
          exportType = 'packing'
          break
        case '2':
          exportType = 'container'
          break
        case '3':
        default:
          exportType = 'both'
          break
      }
      
      try {
        if (exportType === 'both') {
          // 导出两者都有
          const [packingResponse, containerResponse] = await Promise.all([
            packingPlanApi.exportPackingList(plan.id),
            packingPlanApi.exportContainerList(plan.id)
          ])
          
          // 下载装箱清单
          const packingBlob = new Blob([packingResponse.data], { 
            type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' 
          })
          const packingUrl = window.URL.createObjectURL(packingBlob)
          const packingLink = document.createElement('a')
          packingLink.href = packingUrl
          packingLink.download = `${plan.plan_name}_装箱清单_v${plan.version}.xlsx`
          document.body.appendChild(packingLink)
          packingLink.click()
          document.body.removeChild(packingLink)
          window.URL.revokeObjectURL(packingUrl)
          
          // 延迟一下再下载箱件清单
          setTimeout(() => {
            const containerBlob = new Blob([containerResponse.data], { 
              type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' 
            })
            const containerUrl = window.URL.createObjectURL(containerBlob)
            const containerLink = document.createElement('a')
            containerLink.href = containerUrl
            containerLink.download = `${plan.plan_name}_箱件清单_v${plan.version}.xlsx`
            document.body.appendChild(containerLink)
            containerLink.click()
            document.body.removeChild(containerLink)
            window.URL.revokeObjectURL(containerUrl)
          }, 1000)
          
          ElMessage.success('装箱清单和箱件清单导出成功')
        } else {
          // 导出单个类型
          let response
          let filename
          
          if (exportType === 'packing') {
            response = await packingPlanApi.exportPackingList(plan.id)
            filename = `${plan.plan_name}_装箱清单_v${plan.version}.xlsx`
          } else {
            response = await packingPlanApi.exportContainerList(plan.id)
            filename = `${plan.plan_name}_箱件清单_v${plan.version}.xlsx`
          }
          
          const blob = new Blob([response.data], { 
            type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' 
          })
          const url = window.URL.createObjectURL(blob)
          const link = document.createElement('a')
          link.href = url
          link.download = filename
          document.body.appendChild(link)
          link.click()
          document.body.removeChild(link)
          window.URL.revokeObjectURL(url)
          
          ElMessage.success(`${exportType === 'packing' ? '装箱清单' : '箱件清单'}导出成功`)
        }
          
      } catch (error) {
        console.error('导出失败:', error)
        if (error.response?.status === 404) {
          ElMessage.error('导出功能暂未实现或方案数据不完整')
        } else if (error.response?.status === 400) {
          ElMessage.error('方案数据不完整，无法导出: ' + (error.response?.data?.detail || ''))
        } else {
          ElMessage.error('导出失败: ' + (error.response?.data?.detail || error.message || '未知错误'))
        }
      }
    }

    // Message handler for container updates
    const handleMessage = (event) => {
      if (event.data.type === 'CONTAINER_DATA_UPDATED' || 
          event.data.type === 'PLAN_EDITOR_DATA_UPDATED') {
        console.log('Received container/plan data update message:', event.data)
        // Refresh the plans list to show updated container counts
        loadPlans()
      }
    }
    
    onMounted(() => {
      loadPlans()
      loadProjects()
      loadCurrentUser()
      loadUserMap()
      
      // Listen for container data updated messages from other components
      window.addEventListener('message', handleMessage)
    })
    
    onUnmounted(() => {
      window.removeEventListener('message', handleMessage)
    })

    return {
      plans,
      projects,
      loading,
      searchKeyword,
      searchInput,
      handleSearchInput,
      showCreateDialog,
      editingPlan,
      planForm,
      filteredPlans,
      savePlan,
      editPlan,
      deletePlan,
      publishPlan,
      upgradeVersion,
      viewDetail,
      openPlanEditor,
      openPlanEditorPage,
      showPlanEditorDialog,
      currentEditPlanId,
      closePlanEditor,
      closeDialog,
      getNextVersion,
      getVersionDisplay,
      getProjectName,
      getStatusClass,
      getStatusText,
      getStatusType,
      getRowClassName,
      handleCommand,
      formatDate,
      formatVersion,
      formatProjectCodeForDisplay,
      showImportDialog,
      selectedFile,
      importing,
      importResult,
      handleFileSelect,
      handleImport,
      closeImportDialog,
      loadPlans,
      // 权限相关
      currentUser,
      getUserName,
      canDeletePlan,
      canEditPlan,
      canViewPlan,
      canUpgradePlan,
      canPublishPlan,
      canTransferOwnership,
      openPlanReadonly,
      exportPlan,
      // 交互相关
      selectedPlanId,
      expandedActions,
      selectPlan,
      toggleActions,
      // 版本历史相关
      showVersionHistory,
      showVersionHistoryDialog,
      selectedPlanForHistory,
      versionHistory,
      loadingVersions,
      closeVersionHistoryDialog,
      viewVersionDetail,
      editVersionReadonly,
      // 升版相关
      openUpgradeDialog,
      showUpgradeRemarkDialog,
      upgradeForm,
      upgrading,
      confirmUpgrade,
      // 转移所有权相关
      showTransferOwnershipDialog,
      showTransferOwnershipRemarkDialog,
      transferForm,
      transferring,
      confirmTransferOwnership,
      // 用户搜索相关
      availableUsers,
      loadingUsers,
      searchUsers,
      // Icons
      Plus,
      Upload,
      Download,
      Delete,
      Search,
      Refresh,
      Edit,
      MoreFilled,
      View,
      CircleCheck,
      Switch,
      Document,
      Loading
    }
  }
}
</script>

<style scoped>
.packing-plans-page {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
  padding: 20px;
  gap: 20px;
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
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.page-title {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  color: #303133;
}

.header-actions {
  display: flex;
  gap: 12px;
}

/* Search Section */
.search-section {
  flex-shrink: 0;
}

.search-bar {
  display: flex;
  align-items: center;
  gap: 12px;
}

/* Table Section */
.table-section {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.table-section :deep(.el-card__body) {
  height: 100%;
  display: flex;
  flex-direction: column;
  padding: 0;
}

/* Skeleton Loading */
.skeleton-container {
  padding: 20px;
}

/* Table Styles */
.plan-name {
  font-weight: 500;
  color: #303133;
}

.count-text {
  font-weight: 500;
  color: #606266;
}

.text-muted {
  color: #909399;
}

.version-tag {
  cursor: pointer;
  transition: all 0.3s;
}

.version-tag:hover {
  transform: scale(1.05);
}

:deep(.selected-row) {
  background-color: #ecf5ff !important;
}

.action-buttons {
  display: flex;
  align-items: center;
  gap: 4px;
}

/* Responsive */
@media (max-width: 768px) {
  .page-header {
    flex-direction: column;
    gap: 12px;
    align-items: flex-start;
  }

  .header-actions {
    width: 100%;
    justify-content: flex-start;
  }

  .search-bar {
    flex-direction: column;
    align-items: stretch;
  }

  .search-bar :deep(.el-input) {
    width: 100% !important;
  }
}
  padding: 16px;
  gap: 16px;
  overflow: hidden;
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
  align-items: center;
}

/* Search Section */
.search-section {
  flex-shrink: 0;
}

.search-section :deep(.el-card__body) {
  padding: 16px;
}

.search-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

/* Table Section */
.table-section {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.table-section :deep(.el-card) {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.table-section :deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 16px;
}

/* Skeleton */
.skeleton-container {
  padding: 20px;
}

/* Table Styles */
.plan-name {
  font-weight: 600;
  color: #303133;
}

.count-text {
  font-weight: 500;
  color: #606266;
}

.text-muted {
  color: #909399;
  font-size: 12px;
}

.version-tag {
  cursor: pointer;
  transition: all 0.3s;
}

.version-tag:hover {
  transform: scale(1.05);
}

.action-buttons {
  display: flex;
  gap: 8px;
  align-items: center;
}

:deep(.selected-row) {
  background-color: #e3f2fd !important;
}

:deep(.el-table__row:hover) {
  background-color: #f5f5f5;
}

/* Modal/Dialog Styles (keep existing dialogs functional) */
.modal {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background-color: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
}

.modal-content {
  background: white;
  padding: 20px;
  border-radius: 8px;
  width: 500px;
  max-width: 90%;
  max-height: 90vh;
  overflow-y: auto;
}

.form-group {
  margin-bottom: 15px;
}

.form-group label {
  display: block;
  margin-bottom: 5px;
  font-weight: 600;
  color: #303133;
}

.form-group input,
.form-group textarea,
.form-group select {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  font-size: 14px;
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 20px;
}

.import-info {
  background-color: #f0f9ff;
  border: 1px solid #bae6fd;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 20px;
}

.import-info p {
  margin: 0 0 8px 0;
  color: #0369a1;
  font-size: 14px;
  line-height: 1.6;
}

.import-result {
  background-color: #d4edda;
  border: 1px solid #c3e6cb;
  border-radius: 8px;
  padding: 16px;
  margin-top: 16px;
}

.import-result h4 {
  color: #155724;
  margin: 0 0 12px 0;
  font-size: 16px;
  font-weight: 600;
}

.result-stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
  gap: 12px;
  margin: 15px 0;
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 12px;
  background: white;
  border-radius: 8px;
  border: 1px solid #c3e6cb;
}

.stat-icon {
  font-size: 24px;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 12px;
  color: #6c757d;
  margin-bottom: 4px;
}

.stat-value {
  font-size: 20px;
  font-weight: 700;
  color: #155724;
}

.result-message {
  text-align: center;
  font-weight: 500;
  color: #155724;
  margin-top: 12px;
  padding: 8px;
  background: rgba(212, 237, 218, 0.5);
  border-radius: 4px;
}

/* Version History Dialog Styles */
.version-history {
  max-height: 500px;
  overflow-y: auto;
}

.plan-info {
  margin-bottom: 20px;
  padding: 15px;
  background: #f8f9fa;
  border-radius: 8px;
}

.plan-info h4 {
  margin: 0 0 8px 0;
  color: #303133;
  font-weight: 600;
}

.plan-info p {
  margin: 0;
  color: #606266;
  font-size: 14px;
}

.loading {
  text-align: center;
  padding: 40px 20px;
  color: #909399;
  font-size: 14px;
}

.versions-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.version-item {
  padding: 16px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  transition: all 0.3s;
  background: white;
}

.version-item:hover {
  border-color: #409eff;
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.1);
}

.version-item.current-version {
  border-color: #67c23a;
  background: #f0f9ff;
}

.version-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.version-number {
  font-weight: 600;
  font-size: 16px;
  color: #303133;
}

.version-date {
  color: #909399;
  font-size: 12px;
  margin-left: auto;
}

.version-remark {
  margin: 8px 0;
  padding: 8px 12px;
  background: #f9fafb;
  border-left: 3px solid #409eff;
  border-radius: 0 4px 4px 0;
  font-size: 14px;
  color: #606266;
}

.version-actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}

.no-versions {
  text-align: center;
  padding: 60px 20px;
  color: #909399;
  font-size: 14px;
}

/* Responsive Design */
@media (max-width: 1200px) {
  .page-header {
    flex-direction: column;
    gap: 12px;
    align-items: flex-start;
  }

  .header-actions {
    width: 100%;
    flex-wrap: wrap;
  }

  .search-bar {
    flex-direction: column;
    align-items: stretch;
  }

  .search-bar el-input {
    width: 100% !important;
  }
}

@media (max-width: 768px) {
  .packing-plans-page {
    padding: 8px;
  }

  .page-header {
    padding: 12px 16px;
  }

  .search-section :deep(.el-card__body) {
    padding: 12px;
  }

  .table-section :deep(.el-card__body) {
    padding: 12px;
  }

  .modal-content {
    width: 95%;
    padding: 16px;
  }
}
</style>
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
}

.modal-content {
  background: white;
  padding: 20px;
  border-radius: 8px;
  width: 500px;
  max-width: 90%;
}

.form-group {
  margin-bottom: 15px;
}

.form-group label {
  display: block;
  margin-bottom: 5px;
  font-weight: bold;
}

.form-group input,
.form-group textarea,
.form-group select {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 4px;
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 20px;
}

.status-draft {
  color: #6c757d;
  background-color: #f8f9fa;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.status-published {
  color: #28a745;
  background-color: #d4edda;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.status-archived {
  color: #6c757d;
  background-color: #e9ecef;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.btn-success {
  background-color: #28a745;
  color: white;
}

.btn-info {
  background-color: #17a2b8;
  color: white;
}

.import-info {
  background-color: #f8f9fa;
  border: 1px solid #dee2e6;
  border-radius: 4px;
  padding: 15px;
  margin-bottom: 20px;
}

.import-info p {
  margin: 0 0 8px 0;
  color: #6c757d;
  font-size: 14px;
}

.import-info p:last-child {
  margin-bottom: 0;
}

.import-result {
  background-color: #d4edda;
  border: 1px solid #c3e6cb;
  border-radius: 4px;
  padding: 15px;
  margin-top: 15px;
}

.import-result h4 {
  color: #155724;
  margin: 0 0 10px 0;
  font-size: 16px;
}

.import-result p {
  margin: 0 0 5px 0;
  color: #155724;
  font-size: 14px;
}

.import-result p:last-child {
  margin-bottom: 0;
}

.result-stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
  gap: 12px;
  margin: 15px 0;
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 8px;
  border: 1px solid #e9ecef;
}

.stat-icon {
  font-size: 24px;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 12px;
  color: #6c757d;
  margin-bottom: 4px;
}

.stat-value {
  font-size: 20px;
  font-weight: bold;
  color: #155724;
}

.result-message {
  text-align: center;
  font-weight: 500;
  color: #155724;
  margin-top: 15px;
  padding: 8px;
  background: #d4edda;
  border-radius: 4px;
}

.header-actions {
  display: flex;
  gap: 10px;
}

/* 浮动编辑器样式 */
.plan-editor-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  background: rgba(0, 0, 0, 0.5);
  z-index: 10000;
  display: flex;
  align-items: center;
  justify-content: center;
}

.plan-editor-dialog {
  width: 95vw;
  height: 90vh;
  background: white;
  border-radius: 8px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.dialog-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px 20px;
  border-bottom: 1px solid #e9ecef;
  background: #f8f9fa;
}

.dialog-header h2 {
  margin: 0;
  font-size: 18px;
  color: #333;
}

.close-btn {
  background: none;
  border: none;
  font-size: 24px;
  cursor: pointer;
  color: #666;
  padding: 0;
  width: 30px;
  height: 30px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  transition: background-color 0.2s;
}

.close-btn:hover {
  background-color: #e9ecef;
  color: #333;
}

.dialog-content {
  flex: 1;
  overflow: hidden;
}

.editor-iframe {
  width: 100%;
  height: 100%;
  border: none;
}

/* 版本历史相关样式 */
.version-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  background: #f0f9ff;
  border: 1px solid #bae6fd;
  border-radius: 12px;
  color: #0369a1;
  font-weight: 500;
  font-size: 12px;
}

.version-badge.clickable {
  cursor: pointer;
  transition: all 0.2s ease;
}

.version-badge.clickable:hover {
  background: #0ea5e9;
  color: white;
  transform: scale(1.05);
}

.version-icon {
  font-size: 12px;
}

.version-history {
  max-height: 500px;
  overflow-y: auto;
}

.plan-info {
  margin-bottom: 20px;
  padding: 15px;
  background: #f8f9fa;
  border-radius: 6px;
}

.plan-info h4 {
  margin: 0 0 8px 0;
  color: #333;
}

.plan-info p {
  margin: 0;
  color: #666;
  font-size: 14px;
}

.loading {
  text-align: center;
  padding: 20px;
  color: #666;
}

.versions-list .version-item:not(:last-child) {
  margin-bottom: 12px;
}

.version-item {
  padding: 15px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  margin-bottom: 12px;
  transition: all 0.2s ease;
}

.version-item:hover {
  border-color: #3b82f6;
  box-shadow: 0 2px 8px rgba(59, 130, 246, 0.1);
}

.version-item.current-version {
  border-color: #10b981;
  background: #f0fdf4;
}

.version-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.version-number {
  font-weight: 600;
  font-size: 16px;
  color: #1f2937;
}

.version-status {
  padding: 2px 8px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
}

.version-date {
  color: #6b7280;
  font-size: 12px;
  margin-left: auto;
}

.version-remark {
  margin: 8px 0;
  padding: 8px 12px;
  background: #f9fafb;
  border-left: 3px solid #3b82f6;
  border-radius: 0 4px 4px 0;
  font-size: 14px;
  color: #374151;
}

.version-actions {
  display: flex;
  gap: 8px;
  margin-top: 10px;
}

.no-versions {
  text-align: center;
  padding: 40px 20px;
  color: #9ca3af;
}
</style>