<template>
  <div class="materials-page">
    <!-- Page Header -->
    <div class="page-header">
      <div class="header-left">
        <h2 class="page-title">物料管理</h2>
        <el-tag v-if="pagination.total > 0" size="small" type="info">
          共 {{ pagination.total }} 条
        </el-tag>
        <!-- Selection info moved here -->
        <span v-if="allSelectedIds.size > 0" class="header-selection-info">
          | 已选 {{ allSelectedIds.size }} 个
          <span v-if="allSelectedIds.size > selectedMaterials.length" class="cross-page-hint">(跨页)</span>
        </span>
      </div>
      <div class="header-actions">
        <!-- Filter toggle button -->
        <el-button
          :type="showFilterPanel ? 'primary' : 'default'"
          :icon="Filter"
          @click="showFilterPanel = !showFilterPanel"
        >
          筛选
        </el-button>
        <el-button type="primary" :icon="Plus" @click="handleCreate">
          新建物料
        </el-button>
        <el-button
          type="warning"
          :icon="Edit"
          :disabled="allSelectedIds.size === 0"
          @click="handleBatchEdit"
        >
          批量编辑 {{ allSelectedIds.size > 0 ? `(${allSelectedIds.size})` : '' }}
        </el-button>

        <!-- 导入导出下拉菜单 -->
        <el-dropdown trigger="click" @command="handleImportExportCommand">
          <el-button :icon="FolderOpened">
            导入导出
            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="import" :icon="Upload">
                导入物料
              </el-dropdown-item>
              <el-dropdown-item command="export" :icon="Download">
                导出物料
              </el-dropdown-item>
              <el-dropdown-item command="template" :icon="Document">
                下载模板
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>

        <!-- 项目物料操作下拉菜单 -->
        <el-dropdown trigger="click" @command="handleProjectMaterialCommand" class="project-material-dropdown">
          <el-button type="info" :icon="Connection">
            项目物料
            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="compare" :icon="DocumentCopy">
                项目物料对比
              </el-dropdown-item>
              <el-dropdown-item command="copy" :icon="CopyDocument">
                项目物料复制
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>

        <el-dropdown trigger="click" @command="handleMoreActions">
          <el-button :icon="MoreFilled">
            更多操作
            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item
                command="batchDelete"
                :icon="Delete"
                :disabled="allSelectedIds.size === 0"
              >
                <span :style="{ color: allSelectedIds.size > 0 ? '#f56c6c' : undefined }">
                  批量删除 {{ allSelectedIds.size > 0 ? `(${allSelectedIds.size})` : '' }}
                </span>
              </el-dropdown-item>
              <el-dropdown-item divided command="clearAll" :icon="Delete">
                <span style="color: #f56c6c;">清空所有物料</span>
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <!-- Collapsible Filter Panel -->
    <transition name="filter-slide">
      <div v-if="showFilterPanel" class="filter-panel">
        <div class="filter-content">
          <el-input
            v-model="filters.search"
            placeholder="搜索物料号、物料描述、组件图号..."
            :prefix-icon="Search"
            clearable
            style="width: 280px"
            @input="handleSearchInput"
            @clear="handleSearchClear"
          >
            <template #append>
              <el-button :icon="Search" @click="handleSearch" />
            </template>
          </el-input>

          <el-select
            v-model="filters.project_id"
            placeholder="选择项目"
            clearable
            filterable
            style="width: 180px"
            @change="handleFilterChange"
          >
            <el-option
              key="no-project"
              label="无项目"
              value="null"
            />
            <el-option
              v-for="project in projects"
              :key="project.id"
              :label="formatProjectCodeForDisplay(project.project_code)"
              :value="project.id"
            />
          </el-select>

          <el-select
            v-model="filters.category"
            placeholder="选择分类"
            clearable
            filterable
            style="width: 140px"
            @change="handleFilterChange"
          >
            <el-option
              v-for="category in categories"
              :key="category"
              :label="category"
              :value="category"
            />
          </el-select>

          <el-button @click="handleReset" :icon="RefreshRight">重置</el-button>

          <el-divider direction="vertical" />

          <!-- Select All / Clear buttons in filter panel -->
          <el-button
            size="small"
            type="primary"
            plain
            @click="handleSelectAllFiltered"
            :loading="selectingAll"
            :title="`选择当前筛选条件下的所有 ${pagination.total} 个物料`"
          >
            全选筛选结果 ({{ pagination.total }})
          </el-button>
          <el-button
            size="small"
            @click="handleClearSelection"
            :disabled="allSelectedIds.size === 0"
          >
            清空选择
          </el-button>
          <el-button
            size="small"
            @click="handleRefresh"
            :icon="Refresh"
            title="刷新物料列表（保留筛选条件）"
          >
            刷新
          </el-button>
        </div>
      </div>
    </transition>

    <!-- Data Table -->
    <div class="table-section">
      <!-- Loading Skeleton -->
      <div v-if="loading && materials.length === 0" class="skeleton-container">
        <el-skeleton :rows="12" animated />
      </div>

      <!-- Data Table -->
      <el-table
        ref="tableRef"
        v-else
        v-loading="loading && materials.length > 0"
        :data="materials"
        stripe
        style="width: 100%"
        height="100%"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="50" fixed />
        <el-table-column prop="material_code" label="物料号" width="130" fixed>
          <template #default="{ row }">
            <span class="material-code">{{ row.part_drawing || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="物料描述" min-width="180">
          <template #default="{ row }">
            <div class="description-cell">
              <span class="description-text">{{ row.description }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="component_drawing" label="组件图号" width="130" />
        <el-table-column prop="notes" label="备注" min-width="120">
          <template #default="{ row }">
            <el-tooltip
              v-if="row.notes && row.notes.length > 15"
              :content="row.notes"
              placement="top"
              :show-after="300"
            >
              <span class="notes-text">{{ row.notes.substring(0, 15) }}...</span>
            </el-tooltip>
            <span v-else-if="row.notes" class="notes-text">{{ row.notes }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column label="所属项目" width="150">
          <template #default="{ row }">
            <el-tag v-if="row.project_id" size="small">
              {{ getProjectName(row.project_id) }}
            </el-tag>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="unit" label="单位" width="70" align="center" />
        <el-table-column prop="total_quantity" label="总数量" width="90" align="right">
          <template #default="{ row }">
            <span class="quantity-text">{{ row.total_quantity }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="80" fixed="right" align="center">
          <template #default="{ row }">
            <el-tooltip content="编辑" placement="top">
              <el-button
                type="primary"
                link
                size="small"
                :icon="Edit"
                @click="handleEdit(row)"
              />
            </el-tooltip>
            <el-tooltip content="删除" placement="top">
              <el-button
                type="danger"
                link
                size="small"
                :icon="Delete"
                @click="handleDelete(row)"
              />
            </el-tooltip>
          </template>
        </el-table-column>
      </el-table>

      <!-- Pagination -->
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.size"
          :total="pagination.total"
          :page-sizes="[20, 50, 100, 200]"
          :background="true"
          size="small"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </div>

    <!-- Dialogs -->
    <MaterialForm
      v-model:visible="formVisible"
      :material="currentMaterial"
      @success="handleFormSuccess"
    />

    <ImportDialog
      v-model:visible="importVisible"
      @success="handleImportSuccess"
    />

    <!-- 批量编辑对话框 -->
    <el-dialog
      v-model="batchEditVisible"
      title="批量编辑物料"
      width="600px"
      :close-on-click-modal="false"
    >
      <el-alert
        type="info"
        :closable="false"
        show-icon
        style="margin-bottom: 20px;"
      >
        <template #default>
          <p style="margin: 0;">已选择 <strong>{{ allSelectedIds.size }}</strong> 个物料</p>
          <p style="margin: 4px 0 0 0; font-size: 12px; color: #606266;">
            以下更改将应用到所有选中的物料
          </p>
        </template>
      </el-alert>

      <el-form
        ref="batchFormRef"
        :model="batchFormData"
        label-width="100px"
      >
        <el-form-item label="组件图号">
          <el-input
            v-model="batchFormData.component_drawing"
            placeholder="留空表示不修改此字段"
            maxlength="50"
            clearable
          />
          <div style="margin-top: 4px; font-size: 12px; color: #909399;">
            将覆盖所有选中物料的组件图号
          </div>
        </el-form-item>

        <el-form-item label="所属项目">
          <el-select
            v-model="batchFormData.project_id"
            placeholder="留空表示不修改此字段"
            clearable
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="project in projects"
              :key="project.id"
              :label="formatProjectCodeForDisplay(project.project_code)"
              :value="project.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="工厂">
          <el-input
            v-model="batchFormData.factory"
            placeholder="留空表示不修改此字段"
            maxlength="50"
            clearable
          />
        </el-form-item>

        <el-form-item label="备注">
          <el-input
            v-model="batchFormData.notes"
            type="textarea"
            :rows="3"
            placeholder="留空表示不修改此字段"
            maxlength="500"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="batchEditVisible = false">取消</el-button>
        <el-button
          type="primary"
          :loading="batchEditing"
          @click="handleBatchEditSubmit"
        >
          确定更新
        </el-button>
      </template>
    </el-dialog>

    <!-- 项目物料复制对话框 -->
    <el-dialog
      v-model="copyMaterialsVisible"
      title="项目物料复制"
      width="500px"
      :close-on-click-modal="false"
      :close-on-press-escape="!copyingMaterials"
      :show-close="!copyingMaterials"
    >
      <el-alert
        type="info"
        :closable="false"
        show-icon
        style="margin-bottom: 20px;"
      >
        <template #default>
          <p style="margin: 0;">将源项目的所有物料复制到目标项目</p>
          <p style="margin: 4px 0 0 0; font-size: 12px; color: #606266;">
            适用于不同项目使用相同物料的情况
          </p>
        </template>
      </el-alert>

      <!-- 复制中提示 -->
      <div v-if="copyingMaterials" class="copy-loading-section">
        <el-icon class="is-loading" :size="40" color="#409eff"><Loading /></el-icon>
        <div class="loading-text">正在复制物料，请稍候...</div>
        <div class="loading-hint">复制大量物料可能需要一些时间，请勿关闭窗口</div>
      </div>

      <el-form
        v-show="!copyingMaterials"
        ref="copyFormRef"
        :model="copyFormData"
        :rules="copyFormRules"
        label-width="100px"
      >
        <el-form-item label="源项目" prop="source_project_id">
          <el-select
            v-model="copyFormData.source_project_id"
            placeholder="选择要复制物料的源项目"
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="project in projects"
              :key="project.id"
              :label="`${formatProjectCodeForDisplay(project.project_code)} - ${project.project_name}`"
              :value="project.id"
              :disabled="project.id === copyFormData.target_project_id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="目标项目" prop="target_project_id">
          <el-select
            v-model="copyFormData.target_project_id"
            placeholder="选择要复制物料到的目标项目"
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="project in projects"
              :key="project.id"
              :label="`${formatProjectCodeForDisplay(project.project_code)} - ${project.project_name}`"
              :value="project.id"
              :disabled="project.id === copyFormData.source_project_id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="覆盖选项">
          <el-checkbox v-model="copyFormData.overwrite_existing">
            覆盖目标项目中已存在的同名物料
          </el-checkbox>
          <div style="font-size: 12px; color: #909399; margin-top: 4px;">
            不勾选时，目标项目中已存在的物料将被跳过
          </div>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="copyMaterialsVisible = false" :disabled="copyingMaterials">取消</el-button>
        <el-button
          type="primary"
          :loading="copyingMaterials"
          @click="handleCopyMaterials"
        >
          {{ copyingMaterials ? '复制中...' : '开始复制' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 复制结果对话框 -->
    <el-dialog
      v-model="copyResultVisible"
      title="复制结果"
      width="450px"
      :close-on-click-modal="false"
    >
      <div class="copy-result-content">
        <div class="result-icon" :class="copyResultData.success ? 'success' : 'error'">
          <el-icon v-if="copyResultData.success" :size="48"><SuccessFilled /></el-icon>
          <el-icon v-else :size="48"><CircleCloseFilled /></el-icon>
        </div>

        <div class="result-title">
          {{ copyResultData.success ? '复制完成' : '复制失败' }}
        </div>

        <div class="result-projects">
          <span class="project-label">{{ copyResultData.sourceProjectName }}</span>
          <el-icon><Right /></el-icon>
          <span class="project-label">{{ copyResultData.targetProjectName }}</span>
        </div>

        <div v-if="copyResultData.success" class="result-stats">
          <div class="stat-item">
            <div class="stat-value success">{{ copyResultData.materials_copied }}</div>
            <div class="stat-label">复制成功</div>
          </div>
          <div class="stat-item" v-if="copyResultData.materials_overwritten > 0">
            <div class="stat-value warning">{{ copyResultData.materials_overwritten }}</div>
            <div class="stat-label">覆盖更新</div>
          </div>
          <div class="stat-item" v-if="copyResultData.materials_skipped > 0">
            <div class="stat-value info">{{ copyResultData.materials_skipped }}</div>
            <div class="stat-label">跳过(已存在)</div>
          </div>
        </div>

        <div v-else class="result-message">
          {{ copyResultData.message }}
        </div>
      </div>

      <template #footer>
        <el-button type="primary" @click="copyResultVisible = false">确定</el-button>
      </template>
    </el-dialog>

    <!-- 导出物料对话框 -->
    <el-dialog
      v-model="exportDialogVisible"
      title="导出物料"
      width="450px"
      :close-on-click-modal="false"
      :close-on-press-escape="!exportingMaterials"
      :show-close="!exportingMaterials"
    >
      <!-- 导出中提示 -->
      <div v-if="exportingMaterials" class="export-loading-section">
        <el-icon class="is-loading" :size="40" color="#409eff"><Loading /></el-icon>
        <div class="loading-text">正在导出物料，请稍候...</div>
      </div>

      <el-form v-show="!exportingMaterials" label-width="80px">
        <el-form-item label="选择项目" required>
          <el-select
            v-model="exportFormData.project_id"
            placeholder="请选择要导出物料的项目"
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="project in projects"
              :key="project.id"
              :label="`${formatProjectCodeForDisplay(project.project_code)} - ${project.project_name}`"
              :value="project.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="导出格式">
          <el-radio-group v-model="exportFormData.format">
            <el-radio value="xlsx">Excel 2007+ (.xlsx)</el-radio>
            <el-radio value="xls">Excel 97-2003 (.xls)</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="exportDialogVisible = false" :disabled="exportingMaterials">取消</el-button>
        <el-button
          type="primary"
          :loading="exportingMaterials"
          :disabled="!exportFormData.project_id"
          @click="confirmExportMaterials"
        >
          {{ exportingMaterials ? '导出中...' : '导出' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, watch, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Plus,
  Upload,
  Download,
  Delete,
  Search,
  Refresh,
  Edit,
  MoreFilled,
  ArrowDown,
  Filter,
  RefreshRight,
  DocumentCopy,
  CopyDocument,
  FolderOpened,
  Document,
  Connection,
  SuccessFilled,
  CircleCloseFilled,
  Right,
  Loading
} from '@element-plus/icons-vue'
import { materialApi } from '@/services/materials'
import { projectApi } from '@/services/projects'
import { projectMaterialApi } from '@/services/project-materials'
import { getProjectDisplayName, formatProjectCodeForDisplay } from '@/utils/projectUtils'
import MaterialForm from './components/MaterialForm.vue'
import ImportDialog from './components/ImportDialog.vue'

// Router
const router = useRouter()

// Data State
const loading = ref(false)
const materials = ref([])
const categories = ref([])
const projects = ref([])
const formVisible = ref(false)
const importVisible = ref(false)
const currentMaterial = ref(null)
const selectedMaterials = ref([])
const batchEditVisible = ref(false)
const batchEditing = ref(false)
const batchFormRef = ref()
const tableRef = ref()
const showFilterPanel = ref(false) // Collapsible filter panel state

// Select all across pages state
const allSelectedIds = ref(new Set())
const selectingAll = ref(false)
const isBulkSelecting = ref(false) // Flag to prevent handleSelectionChange during bulk operations

// Batch edit form data
const batchFormData = reactive({
  component_drawing: '',
  project_id: null,
  factory: '',
  notes: ''
})

// Copy materials state
const copyMaterialsVisible = ref(false)
const copyingMaterials = ref(false)
const copyFormRef = ref()
const copyFormData = reactive({
  source_project_id: null,
  target_project_id: null,
  overwrite_existing: false
})
const copyFormRules = {
  source_project_id: [
    { required: true, message: '请选择源项目', trigger: 'change' }
  ],
  target_project_id: [
    { required: true, message: '请选择目标项目', trigger: 'change' }
  ]
}

// Copy results dialog state
const copyResultVisible = ref(false)
const copyResultData = reactive({
  success: false,
  materials_copied: 0,
  materials_skipped: 0,
  materials_overwritten: 0,
  message: '',
  sourceProjectName: '',
  targetProjectName: ''
})

// Export materials dialog state
const exportDialogVisible = ref(false)
const exportingMaterials = ref(false)
const exportFormData = reactive({
  project_id: null,
  format: 'xlsx'
})

// Search Filters
const filters = reactive({
  search: '',
  category: '',
  project_id: ''
})

// Pagination
const pagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

// Search debounce timer
let searchTimer = null

// Load Materials List
const loadMaterials = async () => {
  try {
    loading.value = true
    const params = {
      skip: (pagination.page - 1) * pagination.size,
      limit: pagination.size,
      search: filters.search || undefined,
      category: filters.category || undefined,
      project_id: filters.project_id || undefined
    }

    const response = await materialApi.getMaterials(params)
    const data = response.data

    materials.value = data.items
    pagination.total = data.total
  } catch (error) {
    console.error('加载物料列表失败:', error)
    ElMessage.error('加载物料列表失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    loading.value = false
  }
}

// Load Categories
const loadCategories = async () => {
  try {
    const response = await materialApi.getCategories()
    categories.value = response.data
  } catch (error) {
    console.error('加载分类失败:', error)
  }
}

// Load Projects
const loadProjects = async () => {
  try {
    const response = await projectApi.getProjects()
    projects.value = response.data.items || response.data
  } catch (error) {
    console.error('加载项目失败:', error)
  }
}

// Search with debounce (realtime search as user types)
const handleSearchInput = () => {
  if (searchTimer) {
    clearTimeout(searchTimer)
  }

  searchTimer = setTimeout(() => {
    pagination.page = 1
    loadMaterials()
  }, 500) // 500ms debounce
}

// Clear search
const handleSearchClear = () => {
  if (searchTimer) {
    clearTimeout(searchTimer)
  }
  pagination.page = 1
  loadMaterials()
}

// Manual search trigger
const handleSearch = () => {
  if (searchTimer) {
    clearTimeout(searchTimer)
  }
  pagination.page = 1
  loadMaterials()
}

// Filter change
const handleFilterChange = () => {
  pagination.page = 1
  loadMaterials()
}

// Reset filters
const handleReset = () => {
  filters.search = ''
  filters.category = ''
  filters.project_id = ''
  pagination.page = 1
  loadMaterials()
}

// Refresh
const handleRefresh = () => {
  loadMaterials()
  loadCategories()
  loadProjects()
  ElMessage.success('刷新成功')
}

// Get project name
const getProjectName = (projectId) => {
  return getProjectDisplayName(projectId, projects.value)
}

// Pagination handlers
const handlePageChange = () => {
  loadMaterials()
}

const handleSizeChange = () => {
  pagination.page = 1
  loadMaterials()
}

// Selection change - sync with allSelectedIds
const handleSelectionChange = (selection) => {
  selectedMaterials.value = selection

  // Skip allSelectedIds sync during bulk operations
  if (isBulkSelecting.value) {
    return
  }

  // Get current page material IDs
  const currentPageIds = new Set(materials.value.map(m => m.id))

  // Remove current page IDs from allSelectedIds first
  for (const id of currentPageIds) {
    allSelectedIds.value.delete(id)
  }

  // Add currently selected IDs
  for (const material of selection) {
    allSelectedIds.value.add(material.id)
  }

  // Trigger reactivity
  allSelectedIds.value = new Set(allSelectedIds.value)
}

// Select all filtered materials across all pages
const handleSelectAllFiltered = async () => {
  if (pagination.total === 0) {
    ElMessage.info('没有可选择的物料')
    return
  }

  try {
    selectingAll.value = true
    isBulkSelecting.value = true // Prevent handleSelectionChange from interfering

    // Fetch all material IDs matching current filter
    const params = {
      skip: 0,
      limit: pagination.total, // Get all
      search: filters.search || undefined,
      category: filters.category || undefined,
      project_id: filters.project_id || undefined
    }

    const response = await materialApi.getMaterials(params)
    const allMaterials = response.data.items || []

    // Add all IDs to selection
    allSelectedIds.value = new Set(allMaterials.map(m => m.id))

    // Update table selection for current page
    if (tableRef.value) {
      materials.value.forEach(row => {
        if (allSelectedIds.value.has(row.id)) {
          tableRef.value.toggleRowSelection(row, true)
        }
      })
    }

    // Update selectedMaterials for current page
    selectedMaterials.value = materials.value.filter(m => allSelectedIds.value.has(m.id))

    ElMessage.success(`已选中全部 ${allSelectedIds.value.size} 个筛选结果`)
  } catch (error) {
    console.error('全选失败:', error)
    ElMessage.error('全选失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    selectingAll.value = false
    isBulkSelecting.value = false // Reset the flag
  }
}

// Clear all selection
const handleClearSelection = () => {
  allSelectedIds.value = new Set()
  selectedMaterials.value = []

  // Clear table selection
  if (tableRef.value) {
    tableRef.value.clearSelection()
  }

  ElMessage.info('已清空选择')
}

// Create material
const handleCreate = () => {
  currentMaterial.value = null
  formVisible.value = true
}

// Edit material
const handleEdit = (material) => {
  currentMaterial.value = material
  formVisible.value = true
}

// Delete material
const handleDelete = async (material) => {
  try {
    await ElMessageBox.confirm(
      `确定删除物料 "${material.material_code}" 吗？`,
      '删除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    await materialApi.deleteMaterial(material.id)
    ElMessage.success('删除成功')
    loadMaterials()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败: ' + (error.response?.data?.detail || error.message))
    }
  }
}

// Batch delete materials - uses allSelectedIds for cross-page selection
const handleBatchDelete = async () => {
  if (allSelectedIds.value.size === 0) {
    ElMessage.warning('请先选择要删除的物料')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定删除选中的 ${allSelectedIds.value.size} 个物料吗？`,
      '批量删除确认',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    loading.value = true

    const idsToDelete = Array.from(allSelectedIds.value)

    // Use batch delete API - single request for all materials
    const response = await materialApi.batchDeleteMaterials(idsToDelete)
    const { success_count, fail_count } = response.data

    if (success_count > 0) {
      ElMessage.success(`成功删除 ${success_count} 个物料${fail_count > 0 ? `, ${fail_count} 个失败` : ''}`)
      handleClearSelection()
      loadMaterials()
    } else {
      ElMessage.error('批量删除失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('批量删除失败: ' + (error.response?.data?.detail || error.message))
    }
  } finally {
    loading.value = false
  }
}

// Clear all materials
const handleClearAll = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要清空所有物料吗？此操作不可恢复！',
      '清空确认',
      {
        confirmButtonText: '确定清空',
        cancelButtonText: '取消',
        type: 'warning',
        dangerouslyUseHTMLString: true,
        message: '<p>此操作将删除所有物料数据，包括：</p><ul><li>所有物料记录</li><li>相关的物料分配记录</li><li>物料关联的装箱信息</li></ul><p style="color: red; font-weight: bold;">此操作不可恢复，请谨慎操作！</p>'
      }
    )

    loading.value = true

    // Get all material IDs (paginated to avoid loading too much data at once)
    const allMaterialIds = []
    let page = 1
    const pageSize = 500
    let hasMore = true

    while (hasMore) {
      const response = await materialApi.getMaterials({
        skip: (page - 1) * pageSize,
        limit: pageSize
      })
      const items = response.data.items || []
      allMaterialIds.push(...items.map(m => m.id))

      hasMore = items.length === pageSize
      page++
    }

    if (allMaterialIds.length === 0) {
      ElMessage.info('当前没有物料需要清空')
      return
    }

    // Use batch delete API - single request for all materials
    const response = await materialApi.batchDeleteMaterials(allMaterialIds)
    const { success_count } = response.data

    ElMessage.success(`清空完成！共删除 ${success_count} 个物料`)
    loadMaterials()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('清空失败：' + (error.response?.data?.detail || error.message))
    }
  } finally {
    loading.value = false
  }
}

// More actions dropdown handler
const handleMoreActions = (command) => {
  switch (command) {
    case 'batchDelete':
      handleBatchDelete()
      break
    case 'clearAll':
      handleClearAll()
      break
  }
}

// Import
const handleImport = () => {
  importVisible.value = true
}

// Download template
const handleDownloadTemplate = async () => {
  try {
    const response = await materialApi.downloadTemplate()

    // 从响应头中提取文件名
    let filename = '物料批量导入模板.xlsx' // 默认文件名
    const contentDisposition = response.headers['content-disposition']
    if (contentDisposition) {
      // 支持 filename*=UTF-8''编码的文件名
      const filenameMatch = contentDisposition.match(/filename\*=UTF-8''(.+)/)
      if (filenameMatch && filenameMatch[1]) {
        filename = decodeURIComponent(filenameMatch[1])
      } else {
        // 兼容普通 filename= 格式
        const simpleMatch = contentDisposition.match(/filename="?(.+)"?/)
        if (simpleMatch && simpleMatch[1]) {
          filename = simpleMatch[1]
        }
      }
    }

    // Create download link
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', filename)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)

    ElMessage.success('模板下载成功')
  } catch (error) {
    console.error('模板下载失败:', error)
    ElMessage.error('模板下载失败: ' + (error.response?.data?.detail || error.message))
  }
}

// 跳转到项目物料对比页面
const goToMaterialCompare = () => {
  router.push('/projects/material-compare')
}

// 打开导出物料弹窗
const handleExportMaterials = () => {
  // 如果当前筛选了项目，预选该项目
  if (filters.project_id && filters.project_id !== 'null') {
    exportFormData.project_id = parseInt(filters.project_id)
  } else {
    exportFormData.project_id = null
  }
  exportFormData.format = 'xlsx'
  exportDialogVisible.value = true
}

// 确认导出物料
const confirmExportMaterials = async () => {
  if (!exportFormData.project_id) {
    ElMessage.warning('请选择要导出的项目')
    return
  }

  try {
    exportingMaterials.value = true

    const project = projects.value.find(p => p.id === exportFormData.project_id)
    const projectName = project ? project.project_name : `项目${exportFormData.project_id}`

    const response = await projectMaterialApi.exportProjectMaterials(
      exportFormData.project_id,
      exportFormData.format
    )
    const filename = `${projectName}_物料清单.${exportFormData.format}`
    projectMaterialApi.downloadFile(response.data, filename)

    ElMessage.success('导出成功')
    exportDialogVisible.value = false
  } catch (error) {
    console.error('导出物料失败:', error)
    ElMessage.error('导出物料失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    exportingMaterials.value = false
  }
}

// 导入导出下拉菜单处理
const handleImportExportCommand = (command) => {
  switch (command) {
    case 'import':
      handleImport()
      break
    case 'export':
      handleExportMaterials()
      break
    case 'template':
      handleDownloadTemplate()
      break
  }
}

// 项目物料下拉菜单处理
const handleProjectMaterialCommand = (command) => {
  switch (command) {
    case 'compare':
      goToMaterialCompare()
      break
    case 'copy':
      // 重置表单
      copyFormData.source_project_id = null
      copyFormData.target_project_id = null
      copyFormData.overwrite_existing = false
      copyMaterialsVisible.value = true
      break
  }
}

// 复制项目物料
const handleCopyMaterials = async () => {
  // 表单验证
  if (!copyFormRef.value) return

  try {
    await copyFormRef.value.validate()
  } catch {
    return
  }

  // 确认对话框
  const sourceProject = projects.value.find(p => p.id === copyFormData.source_project_id)
  const targetProject = projects.value.find(p => p.id === copyFormData.target_project_id)
  const sourceProjectName = sourceProject ? formatProjectCodeForDisplay(sourceProject.project_code) : `项目${copyFormData.source_project_id}`
  const targetProjectName = targetProject ? formatProjectCodeForDisplay(targetProject.project_code) : `项目${copyFormData.target_project_id}`

  try {
    await ElMessageBox.confirm(
      `确定要将 "${sourceProjectName}" 的所有物料复制到 "${targetProjectName}" 吗？${copyFormData.overwrite_existing ? '（将覆盖已存在的同名物料）' : '（已存在的同名物料将被跳过）'}`,
      '复制确认',
      {
        confirmButtonText: '确定复制',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    // 开始复制，显示加载中
    copyingMaterials.value = true

    try {
      const response = await projectMaterialApi.copyMaterials({
        source_project_id: copyFormData.source_project_id,
        target_project_id: copyFormData.target_project_id,
        overwrite_existing: copyFormData.overwrite_existing
      })

      // 关闭复制对话框
      copyMaterialsVisible.value = false

      // 填充结果数据并显示结果对话框
      copyResultData.success = response.data.success
      copyResultData.materials_copied = response.data.materials_copied || 0
      copyResultData.materials_skipped = response.data.materials_skipped || 0
      copyResultData.materials_overwritten = response.data.materials_overwritten || 0
      copyResultData.message = response.data.message || ''
      copyResultData.sourceProjectName = sourceProjectName
      copyResultData.targetProjectName = targetProjectName

      // 显示结果对话框
      copyResultVisible.value = true

      // 如果当前筛选的是目标项目，刷新列表
      if (filters.project_id && parseInt(filters.project_id) === copyFormData.target_project_id) {
        loadMaterials()
      }
    } catch (apiError) {
      throw apiError
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('复制物料失败:', error)

      // 填充错误结果并显示结果对话框
      copyResultData.success = false
      copyResultData.materials_copied = 0
      copyResultData.materials_skipped = 0
      copyResultData.materials_overwritten = 0
      copyResultData.message = error.response?.data?.detail || error.message || '复制失败'
      copyResultData.sourceProjectName = sourceProject ? formatProjectCodeForDisplay(sourceProject.project_code) : ''
      copyResultData.targetProjectName = targetProject ? formatProjectCodeForDisplay(targetProject.project_code) : ''

      copyMaterialsVisible.value = false
      copyResultVisible.value = true
    }
  } finally {
    copyingMaterials.value = false
  }
}

// Form submit success
const handleFormSuccess = () => {
  formVisible.value = false
  loadMaterials()
  loadCategories() // Reload categories
}

// Import success
const handleImportSuccess = () => {
  importVisible.value = false
  loadMaterials()
  loadCategories()
}

// Batch edit handler - uses allSelectedIds for cross-page selection
const handleBatchEdit = () => {
  if (allSelectedIds.value.size === 0) {
    ElMessage.warning('请先选择要编辑的物料')
    return
  }

  // Reset form
  batchFormData.component_drawing = ''
  batchFormData.project_id = null
  batchFormData.factory = ''
  batchFormData.notes = ''

  batchEditVisible.value = true
}

// Batch edit submit - uses allSelectedIds for cross-page selection
const handleBatchEditSubmit = async () => {
  try {
    // Check if at least one field is filled
    const hasChanges =
      batchFormData.component_drawing !== '' ||
      batchFormData.project_id !== null ||
      batchFormData.factory !== '' ||
      batchFormData.notes !== ''

    if (!hasChanges) {
      ElMessage.warning('请至少填写一个要修改的字段')
      return
    }

    // Confirm dialog
    await ElMessageBox.confirm(
      `确定要批量更新选中的 ${allSelectedIds.value.size} 个物料吗？`,
      '批量编辑确认',
      {
        confirmButtonText: '确定更新',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    batchEditing.value = true

    // Prepare update data (only non-empty fields)
    const updateData = {}
    if (batchFormData.component_drawing !== '') {
      updateData.component_drawing = batchFormData.component_drawing
    }
    if (batchFormData.project_id !== null) {
      updateData.project_id = batchFormData.project_id
    }
    if (batchFormData.factory !== '') {
      updateData.factory = batchFormData.factory
    }
    if (batchFormData.notes !== '') {
      updateData.notes = batchFormData.notes
    }

    // Batch update each selected material
    let successCount = 0
    let failCount = 0
    const idsToUpdate = Array.from(allSelectedIds.value)

    for (const materialId of idsToUpdate) {
      try {
        await materialApi.updateMaterial(materialId, updateData)
        successCount++
      } catch (error) {
        console.error(`更新物料 ID=${materialId} 失败:`, error)
        failCount++
      }
    }

    if (successCount > 0) {
      ElMessage.success(
        `成功更新 ${successCount} 个物料${failCount > 0 ? `，${failCount} 个失败` : ''}`
      )
      batchEditVisible.value = false
      handleClearSelection()
      await loadMaterials()
    } else {
      ElMessage.error('批量更新失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('批量更新失败: ' + (error.response?.data?.detail || error.message))
    }
  } finally {
    batchEditing.value = false
  }
}

// Initialize
onMounted(() => {
  loadMaterials()
  loadCategories()
  loadProjects()
})

// Watch materials to restore selection state when page changes
watch(
  () => materials.value,
  async () => {
    // Wait for table to render
    await nextTick()

    // Restore selection for items that are in allSelectedIds
    if (tableRef.value && allSelectedIds.value.size > 0) {
      isBulkSelecting.value = true // Prevent handleSelectionChange from interfering
      try {
        materials.value.forEach(row => {
          if (allSelectedIds.value.has(row.id)) {
            tableRef.value.toggleRowSelection(row, true)
          }
        })
        // Update selectedMaterials for current page
        selectedMaterials.value = materials.value.filter(m => allSelectedIds.value.has(m.id))
      } finally {
        isBulkSelecting.value = false
      }
    }
  },
  { flush: 'post' }
)
</script>

<style scoped>
.materials-page {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
  padding: 12px;
  gap: 10px;
  overflow: hidden;
}

/* Page Header */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: white;
  padding: 12px 20px;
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
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.header-selection-info {
  font-size: 13px;
  color: #409eff;
  font-weight: 500;
}

.cross-page-hint {
  color: #67c23a;
  font-size: 12px;
}

.header-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

/* Material Compare Button - match Projects page style */
.btn-material-compare {
  background-color: #17a2b8 !important;
  border-color: #17a2b8 !important;
  color: white !important;
}

.btn-material-compare:hover {
  background-color: #138496 !important;
  border-color: #117a8b !important;
}

/* Collapsible Filter Panel */
.filter-panel {
  background: white;
  padding: 12px 20px;
  border-radius: 8px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  flex-shrink: 0;
}

.filter-content {
  display: flex;
  gap: 12px;
  align-items: center;
  flex-wrap: wrap;
}

/* Filter Panel Transition */
.filter-slide-enter-active,
.filter-slide-leave-active {
  transition: all 0.3s ease;
  max-height: 120px;
  overflow: hidden;
}

.filter-slide-enter-from,
.filter-slide-leave-to {
  max-height: 0;
  opacity: 0;
  padding-top: 0;
  padding-bottom: 0;
  margin-top: -10px;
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

.search-left {
  display: flex;
  gap: 12px;
  flex: 1;
  flex-wrap: wrap;
}

.search-right {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}

/* Table Section */
.table-section {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  background: white;
  border-radius: 8px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  padding: 12px;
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
  padding: 12px;
}

/* Skeleton */
.skeleton-container {
  padding: 20px;
}

/* Select All Toolbar */
.select-all-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 0;
  margin-bottom: 12px;
  border-bottom: 1px solid #ebeef5;
}

.selection-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.selected-count {
  font-size: 14px;
  font-weight: 600;
  color: #409eff;
}

.cross-page-hint {
  font-size: 12px;
  color: #67c23a;
  font-weight: normal;
}

.no-selection {
  font-size: 14px;
  color: #909399;
}

.selection-actions {
  display: flex;
  gap: 8px;
}

/* Table Styles */
.material-code {
  font-family: 'Monaco', 'Courier New', monospace;
  font-size: 13px;
  font-weight: 600;
  color: #409eff;
}

.description-cell {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.description-text {
  color: #303133;
  line-height: 1.4;
}

.quantity-text {
  font-weight: 600;
  color: #303133;
}

.weight-text {
  color: #606266;
}

.text-muted {
  color: #909399;
  font-size: 12px;
}

.notes-text {
  font-size: 12px;
  color: #606266;
  cursor: default;
}

/* Pagination */
.pagination-container {
  margin-top: 12px;
  display: flex;
  justify-content: center;
  flex-shrink: 0;
}

/* Responsive */
@media (max-width: 1200px) {
  .page-header {
    flex-direction: column;
    gap: 10px;
    align-items: flex-start;
  }

  .header-actions {
    width: 100%;
    flex-wrap: wrap;
  }

  .filter-content {
    flex-direction: column;
    align-items: stretch;
  }

  .filter-content .el-input,
  .filter-content .el-select {
    width: 100% !important;
  }
}

@media (max-width: 768px) {
  .materials-page {
    padding: 8px;
    gap: 8px;
  }

  .page-header {
    padding: 10px 12px;
  }

  .filter-panel {
    padding: 10px 12px;
  }

  .table-section {
    padding: 8px;
  }
}

/* Copy/Export Loading Section */
.copy-loading-section,
.export-loading-section {
  padding: 30px 0;
  text-align: center;
}

.copy-loading-section .el-icon,
.export-loading-section .el-icon {
  margin-bottom: 16px;
}

.loading-text {
  font-size: 16px;
  font-weight: 500;
  color: #303133;
  margin-bottom: 8px;
}

.loading-hint {
  font-size: 12px;
  color: #909399;
}

/* Copy Result Dialog */
.copy-result-content {
  text-align: center;
  padding: 10px 0;
}

.result-icon {
  margin-bottom: 16px;
}

.result-icon.success {
  color: #67c23a;
}

.result-icon.error {
  color: #f56c6c;
}

.result-title {
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 16px;
}

.result-projects {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  margin-bottom: 24px;
  color: #606266;
}

.project-label {
  padding: 6px 12px;
  background: #f5f7fa;
  border-radius: 4px;
  font-weight: 500;
}

.result-stats {
  display: flex;
  justify-content: center;
  gap: 32px;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
}

.stat-item {
  text-align: center;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  margin-bottom: 4px;
}

.stat-value.success {
  color: #67c23a;
}

.stat-value.warning {
  color: #e6a23c;
}

.stat-value.info {
  color: #909399;
}

.stat-label {
  font-size: 13px;
  color: #606266;
}

.result-message {
  padding: 16px;
  background: #fef0f0;
  border-radius: 8px;
  color: #f56c6c;
  font-size: 14px;
}
</style>
