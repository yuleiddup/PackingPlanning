<template>
  <div class="plan-editor" :class="{ 'popup-mode': isPopupMode, 'readonly-mode': isReadonlyMode }">
    <!-- Loading State -->
    <div v-if="loading" class="loading-state" v-loading="loading" element-loading-text="正在加载装箱方案...">
      <div style="height: 400px; display: flex; align-items: center; justify-content: center;">
        <p>正在加载装箱方案...</p>
      </div>
    </div>

    <!-- Error State -->
    <div v-else-if="error" class="error-state">
      <el-alert
          title="加载失败"
          type="error"
          :description="error"
          show-icon
          :closable="false"
      />
      <el-button @click="handleRetry" style="margin-top: 16px;">重试</el-button>
    </div>

    <!-- Normal Content -->
    <div v-else class="normal-content">
      <!-- Editor Header -->
      <EditorHeader
          :plan="plan"
          :is-readonly="isReadonlyMode"
          :can-edit="canEditPlan"
          :can-upgrade="canUpgradePlan"
          :saving="saving"
          :exporting="false"
          :has-unsaved-changes="hasUnsavedChanges"
          :has-ever-saved="hasEverSaved"
          :just-saved="justSaved"
          :pending-changes-count="getTotalPendingChanges()"
          @upgrade="showUpgradeDialog"
          @save="savePlan"
          @restore="handleRestore"
          @export="handleExport"
          @show-history="showChangeHistoryDialog"
          @close="closePlanEditor"
          @import-from-project="handleImportFromProject"
          @import-from-excel="handleImportFromExcel"
      />

      <!-- Status Alerts -->
      <StatusAlerts
          :show-published-alert="showPublishedAlert"
          :show-readonly-alert="showReadonlyAlert"
          :show-unsaved-warning="showUnsavedWarning"
          :pending-changes-count="getTotalPendingChanges()"
          @close-published-alert="closePublishedAlert"
          @close-readonly-alert="closeReadonlyAlert"
          @close-unsaved-warning="closeUnsavedWarning"
          @save="savePlan"
      />

      <!-- Editor Content -->
      <div class="editor-content" :style="editorContentStyle">
        <!-- Left panel - Materials BOM -->
        <div class="materials-panel-wrapper" :style="leftPanelStyle">
          <MaterialsPanel
              ref="materialsPanelRef"
              :materials="materials"
              :is-readonly="isReadonlyMode"
              :highlighted-material-in-list-id="highlightedMaterialInListId"
              @drag-start="handleMaterialDragStart"
              @material-click="handleMaterialClick"
              @search="handleMaterialSearch"
              @locate-container="handleLocateContainer"
              @quick-assign="handleQuickAssign"
              @batch-assign="handleBatchAssign"
              @multi-select-mode-change="handleMaterialMultiSelectModeChange"
              @delete-assignment="handleDeleteAssignmentFromDrawer"
              @batch-delete-materials="handleBatchDeleteMaterials"
              @refresh-materials="handleRefreshMaterials"
          />
        </div>

        <!-- Panel Splitter -->
        <PanelSplitter
            :min-left-width="300"
            :min-right-width="400"
            :default-left-width="40"
            storage-key="plan-editor-splitter"
            @resize="handlePanelResize"
            @reset="handlePanelReset"
        />

        <!-- Right panel - Containers -->
        <div class="containers-panel-wrapper" :style="rightPanelStyle">
          <ContainersPanel
              ref="containersPanelRef"
              :containers="containers"
              :is-readonly="isReadonlyMode"
              :highlighted-container-id="highlightedContainerId"
              :highlighted-material-id="highlightedMaterialId"
              :expanded-container-id="expandedContainerIds"
              :active-container-id="selectedContainerId"
              :material-multi-select-mode="isMaterialMultiSelectMode"
              :freeze-container-codes="plan?.freeze_container_codes"
              :plan-status="plan?.status"
              :published-at="plan?.published_at"
              @drop="handleMaterialDrop"
              @context-menu="handleContainerContextMenu"
              @container-click="handleContainerClick"
              @toggle-expand="handleToggleExpand"
              @expand-all="handleExpandAll"
              @collapse-all="handleCollapseAll"
              @create-container="showBatchCreateContainerDialog = true"
              @edit-container="handleEditContainer"
              @delete-container="handleDeleteContainer"
              @clear-container="handleClearContainer"
              @batch-edit="handleBatchEditContainers"
              @batch-delete="handleBatchDeleteContainers"
              @view-materials="handleViewContainerMaterials"
              @renumber-containers="renumberAllContainers"
              @refresh-containers="refreshContainers"
              @delete-all-containers="deleteAllContainers"
              @remove-material="handleRemoveMaterial"
              @material-click="handleContainerMaterialClick"
              @update-freeze-setting="handleFreezeSettingChange"
          />
        </div>
      </div>
    </div>

    <!-- Dialogs -->
    <!-- Create Container Dialog -->
    <ContainerDialog
        v-model="showCreateContainerDialog"
        @confirm="handleCreateContainerConfirm"
    />

    <!-- Edit Container Dialog -->
    <ContainerDialog
        v-model="showEditContainerDialog"
        :container="editingContainer"
        @confirm="handleEditContainerConfirm"
    />

    <!-- Batch Create Container Dialog -->
    <BatchCreateContainerDialog
        v-model="showBatchCreateContainerDialog"
        :plan-id="planId"
        :existing-containers="containers"
        @confirm="handleBatchCreateContainerConfirm"
    />

    <!-- Batch Edit Container Dialog -->
    <BatchEditContainerDialog
        v-model="showBatchEditContainerDialog"
        :containers="batchEditingContainers"
        @confirm="handleBatchEditContainerConfirm"
    />

    <!-- Delete Material Options Dialog -->
    <el-dialog
        v-model="showDeleteMaterialDialog"
        title="删除物料确认"
        width="500px"
        :close-on-click-modal="false"
        append-to-body
    >
      <div class="delete-material-dialog">
        <p class="delete-count-info">
          您选择了 <strong>{{ pendingDeleteMaterials.length }}</strong> 个物料，请选择删除方式：
        </p>

        <div class="delete-options">
          <!-- Option 1: Delete from plan only -->
          <div class="delete-option-card option-safe" @click="handleDeleteFromPlanOnly">
            <div class="option-icon">
              <el-icon :size="32" color="#67C23A"><FolderRemove /></el-icon>
            </div>
            <div class="option-content">
              <div class="option-title">仅从本方案删除</div>
              <div class="option-badge">推荐</div>
            </div>
            <div class="option-desc">
              只删除未分配到箱件的数量，已分配到箱件的物料保留，物料记录不删除
            </div>
          </div>

          <!-- Option 2: Permanent delete -->
          <div class="delete-option-card option-danger" @click="handleDeletePermanently">
            <div class="option-icon">
              <el-icon :size="32" color="#F56C6C"><Delete /></el-icon>
            </div>
            <div class="option-content">
              <div class="option-title">彻底删除物料</div>
              <div class="option-badge danger">危险</div>
            </div>
            <div class="option-desc">
              仅限删除没有分配到任何箱件的物料，已分配到箱件的物料无法彻底删除
            </div>
          </div>
        </div>
      </div>

      <template #footer>
        <el-button @click="handleCancelDelete">取消</el-button>
      </template>
    </el-dialog>

    <!-- Quick Assign Dialog -->
    <el-dialog
        v-model="showQuickAssignDialog"
        title="快速分配物料"
        width="600px"
        :close-on-click-modal="false"
        append-to-body
        :destroy-on-close="false"
    >
      <template v-if="quickAssignMaterial">
        <div class="quick-assign-dialog">
        <!-- 物料信息 -->
        <div class="material-info">
          <h4>物料信息</h4>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="物料号">{{ quickAssignMaterial.part_drawing || '-' }}</el-descriptions-item>
            <el-descriptions-item label="物料描述">{{ quickAssignMaterial.description }}</el-descriptions-item>
            <el-descriptions-item label="总数量">{{
                quickAssignMaterial.quantity || quickAssignMaterial.total_quantity
              }}
            </el-descriptions-item>
            <el-descriptions-item label="已分配">{{ quickAssignMaterial.assigned_quantity || 0 }}</el-descriptions-item>
            <el-descriptions-item label="剩余数量" :span="2">
              <el-tag type="warning">{{
                  quickAssignMaterial.remaining_quantity || 
                  (quickAssignMaterial.quantity || quickAssignMaterial.total_quantity || 0) - (quickAssignMaterial.assigned_quantity || 0)
                }}
              </el-tag>
            </el-descriptions-item>
          </el-descriptions>
        </div>

        <!-- 分配设置 -->
        <div class="assign-settings">
          <h4>分配设置</h4>
          <el-form label-width="100px">
            <el-form-item label="目标箱件">
              <el-select
                  v-model="quickAssignContainerId"
                  placeholder="请选择箱件"
                  filterable
                  style="width: 100%"
              >
                <el-option
                    v-for="container in containers"
                    :key="container.id"
                    :label="`${container.container_code}${container.container_name ? ' - ' + container.container_name : ''}`"
                    :value="container.id"
                />
              </el-select>
            </el-form-item>

            <el-form-item label="分配数量">
              <el-input-number
                  v-model="quickAssignQuantity"
                  :min="1"
                  :max="Math.max(1, quickAssignMaterial.remaining_quantity || (quickAssignMaterial.quantity || quickAssignMaterial.total_quantity || 0) - (quickAssignMaterial.assigned_quantity || 0))"
                  style="width: 200px"
              />
            </el-form-item>
          </el-form>
        </div>
        </div>
      </template>
      <template v-else>
        <div>加载中...</div>
      </template>

      <template #footer>
        <el-button @click="showQuickAssignDialog = false">取消</el-button>
        <el-button type="primary" @click="confirmQuickAssign" :disabled="!quickAssignMaterial">确定分配</el-button>
      </template>
    </el-dialog>

    <!-- Batch Assign Dialog -->
    <BatchAssignDialog
        v-model="showBatchAssignDialog"
        :materials="batchAssignMaterials"
        :pre-selected-container-id="selectedContainerId"
        @confirm="handleBatchAssignConfirm"
    />

    <!-- Export Dialog -->
    <ExportDialog
        v-model="showExportDialog"
        :plan="selectedPlanForExport"
        :project-name="selectedProjectName"
        @success="handleExportSuccess"
    />

    <!-- 升版对话框 -->
    <el-dialog
      v-model="showUpgradeRemarkDialog"
      title="升级版本"
      width="500px"
      :close-on-click-modal="false"
      append-to-body
    >
      <el-form :model="upgradeData" label-width="100px">
        <el-form-item label="当前版本">
          <span>{{ plan?.version || '00' }}</span>
        </el-form-item>
        <el-form-item label="新版本">
          <span>{{ getNewVersion(plan?.version) }}</span>
        </el-form-item>
        <el-form-item label="升版备注" required>
          <el-input
            v-model="upgradeData.remark"
            type="textarea"
            :rows="4"
            placeholder="请输入升版原因或说明..."
            maxlength="500"
            show-word-limit
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="closeUpgradeDialog">取消</el-button>
        <el-button type="primary" @click="confirmUpgrade" :loading="upgrading">确定升版</el-button>
      </template>
    </el-dialog>

    <!-- 变更历史对话框 -->
    <el-dialog
      v-model="changeHistoryDialogVisible"
      title="变更历史"
      width="90%"
      top="5vh"
      :close-on-click-modal="false"
      destroy-on-close
    >
      <ChangeHistory
        ref="changeHistoryRef"
        :plan-id="planId"
        :pending-changes="pendingChanges"
        :containers="containers"
        :materials="materials"
      />
    </el-dialog>

    <!-- 从项目物料选择对话框 -->
    <el-dialog
      v-model="showProjectMaterialDialog"
      title="从项目物料选择"
      width="80%"
      :close-on-click-modal="false"
      append-to-body
      destroy-on-close
    >
      <div style="margin-bottom: 16px;">
        <el-alert
          type="info"
          :closable="false"
          show-icon
        >
          <template #title>
            从当前项目的物料库中选择物料添加到装箱方案
          </template>
        </el-alert>
      </div>

      <!-- 搜索和全选操作区 -->
      <div style="margin-bottom: 16px; display: flex; gap: 12px; align-items: center; flex-wrap: wrap;">
        <el-select
          v-model="projectMaterialStatusFilter"
          placeholder="状态筛选"
          style="width: 130px;"
        >
          <el-option label="全部物料" value="all" />
          <el-option label="未添加" value="canAdd">
            <span style="color: #67c23a;">未添加</span>
          </el-option>
          <el-option label="已存在" value="exists">
            <span style="color: #909399;">已存在</span>
          </el-option>
        </el-select>
        <el-select
          v-model="projectMaterialComponentFilter"
          placeholder="选择组件图号"
          clearable
          filterable
          style="width: 220px;"
        >
          <el-option
            v-for="drawing in uniqueComponentDrawings"
            :key="drawing"
            :label="drawing"
            :value="drawing"
          />
        </el-select>
        <el-input
          v-model="projectMaterialSearchQuery"
          placeholder="搜索物料号、物料描述..."
          clearable
          style="width: 300px;"
          :prefix-icon="Search"
        />
        <el-button
          type="primary"
          @click="handleSelectAllProjectMaterials"
        >
          {{ selectedProjectMaterials.length === filteredProjectMaterials.length && filteredProjectMaterials.length > 0 ? '取消全选' : '全选' }}
        </el-button>
        <span style="color: #909399; font-size: 14px;">
          显示 {{ filteredProjectMaterials.length }} / {{ projectMaterials.length }} 个物料
          <span v-if="projectMaterialStatusFilter === 'all'" style="margin-left: 8px;">
            (可分配: {{ projectMaterialStats.canAdd }},
            已存在: {{ projectMaterialStats.exists }})
          </span>
        </span>
      </div>

      <el-table
        ref="projectMaterialTableRef"
        :data="paginatedProjectMaterials"
        @selection-change="handleProjectMaterialSelectionChange"
        border
        stripe
        height="350"
      >
        <el-table-column type="selection" width="55" :selectable="isProjectMaterialSelectable" />
        <el-table-column prop="material_code" label="物料号" width="150">
          <template #default="{ row }">
            {{ row.part_drawing || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="description" label="物料描述" width="200" />
        <el-table-column prop="component_drawing" label="组件图号" width="150" />
        <el-table-column prop="quantity" label="数量" width="100">
          <template #default="{ row }">
            {{ row.quantity || row.total_quantity || 0 }}
          </template>
        </el-table-column>
        <el-table-column prop="unit" label="单位" width="80" />
        <el-table-column prop="notes" label="备注" min-width="150" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.notes || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.existsInPlan" type="info" size="small">{{ row.statusText }}</el-tag>
            <el-tag v-else type="success" size="small">{{ row.statusText }}</el-tag>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页控件 -->
      <div style="margin-top: 12px; display: flex; justify-content: center;">
        <el-pagination
          v-model:current-page="projectMaterialCurrentPage"
          v-model:page-size="projectMaterialPageSize"
          :page-sizes="[50, 100, 200, 500]"
          :total="filteredProjectMaterials.length"
          layout="total, sizes, prev, pager, next, jumper"
          background
        />
      </div>

      <template #footer>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span style="color: #909399; font-size: 14px;">
            已选中 {{ selectedProjectMaterials.length }} 个物料
            <span v-if="hasExistingInFiltered" style="margin-left: 12px;">
              ({{ filteredCanAddCount }} 个可添加)
            </span>
          </span>
          <div>
            <el-button @click="showProjectMaterialDialog = false">取消</el-button>
            <el-button
              type="primary"
              @click="confirmAddProjectMaterials"
              :disabled="selectedProjectMaterials.length === 0"
            >
              确定添加
            </el-button>
          </div>
        </div>
      </template>
    </el-dialog>

    <!-- 添加物料进度对话框 -->
    <el-dialog
      v-model="showAddProgressDialog"
      title="正在添加物料"
      width="400px"
      :close-on-click-modal="false"
      :close-on-press-escape="false"
      :show-close="false"
      append-to-body
    >
      <div style="text-align: center; padding: 20px 0;">
        <p style="margin-bottom: 16px; font-size: 14px; color: #606266;">
          正在添加 {{ addProgressCurrent }} / {{ addProgressTotal }} 件物料...
        </p>
        <el-progress
          :percentage="addProgressTotal > 0 ? Math.round(addProgressCurrent / addProgressTotal * 100) : 0"
          :stroke-width="20"
          :text-inside="true"
        />
        <p v-if="addProgressCancelled" style="margin-top: 16px; color: #e6a23c;">
          正在取消，请稍候...
        </p>
      </div>
      <template #footer>
        <el-button
          type="danger"
          @click="addProgressCancelled = true"
          :disabled="addProgressCancelled"
        >
          {{ addProgressCancelled ? '正在取消...' : '取消添加' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 从Excel导入对话框 -->
    <el-dialog
      v-model="showExcelImportDialog"
      title="从Excel导入物料"
      width="600px"
      :close-on-click-modal="false"
      append-to-body
      destroy-on-close
    >
      <div style="margin-bottom: 16px;">
        <el-alert
          type="info"
          :closable="false"
          show-icon
        >
          <template #title>
            上传Excel文件导入物料到当前装箱方案
          </template>
          <template #default>
            <div style="margin-top: 8px;">
              支持 .xlsx 和 .xls 格式，导入的物料将自动关联到当前项目
            </div>
          </template>
        </el-alert>
      </div>

      <el-upload
        class="upload-demo"
        drag
        :auto-upload="false"
        :on-change="handleExcelFileChange"
        :limit="1"
        accept=".xlsx,.xls"
      >
        <el-icon class="el-icon--upload"><upload-filled /></el-icon>
        <div class="el-upload__text">
          拖拽文件到此处或 <em>点击上传</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">
            支持 .xlsx 和 .xls 格式，文件大小不超过 10MB
          </div>
        </template>
      </el-upload>

      <div v-if="excelImportFile" style="margin-top: 16px;">
        <el-tag type="success">
          已选择文件: {{ excelImportFile.name }}
        </el-tag>
      </div>

      <template #footer>
        <el-button @click="showExcelImportDialog = false">取消</el-button>
        <el-button
          type="primary"
          @click="confirmExcelImport"
          :loading="excelImporting"
          :disabled="!excelImportFile"
        >
          开始导入
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import {computed, nextTick, onMounted, onUnmounted, provide, ref, watch, watchEffect, h} from 'vue'
import {ElMessage, ElMessageBox, ElLoading} from 'element-plus'
import {UploadFilled, Search, FolderRemove, Delete} from '@element-plus/icons-vue'

// Components
import EditorHeader from './components/PlanEditor/EditorHeader.vue'
import StatusAlerts from './components/PlanEditor/StatusAlerts.vue'
import MaterialsPanel from './components/PlanEditor/MaterialsPanel.vue'
import ContainersPanel from './components/PlanEditor/ContainersPanel.vue'
import PanelSplitter from './components/PlanEditor/PanelSplitter.vue'
import BatchAssignDialog from './components/PlanEditor/BatchAssignDialog.vue'
import ContainerDialog from './components/PlanEditor/ContainerDialog.vue'
import BatchCreateContainerDialog from './components/PlanEditor/BatchCreateContainerDialog.vue'
import BatchEditContainerDialog from './components/PlanEditor/BatchEditContainerDialog.vue'
import ExportDialog from './components/PackingPlans/ExportDialog.vue'
import ChangeHistory from './components/ChangeHistory.vue'

// API Services
import {containerApi} from '@/services/containers'
import {materialAssignmentApi} from '@/services/material-assignments'
import {materialApi} from '@/services/materials'
import {packingPlanApi} from '@/services/packing-plans'
import {settingsApi} from '@/api/settings'

// Composables
import {usePlanEditor} from './composables/packing-plans/usePlanEditor.js'
import {useImportExport} from './composables/packing-plans/useImportExport.js'
import {usePendingChanges} from './composables/packing-plans/usePendingChanges.js'
import {useMaterials} from './composables/packing-plans/useMaterials.js'
import {useContainers} from './composables/packing-plans/useContainers.js'
import {useMaterialAssignments} from './composables/packing-plans/useMaterialAssignments.js'

// ========================================
// 1. 基础 Plan Editor Composable
// ========================================
const {
  plan,
  planId,
  loading,
  saving,
  error,
  hasEverSaved,
  justSaved,
  showPublishedAlert,
  showReadonlyAlert,
  showUnsavedWarning,
  isPopupMode,
  isReadonlyMode,
  canEditPlan,
  canUpgradePlan,
  loadPlan,
  savePlan: savePlanBase,
  handleRetry,
  closePlanEditor: closePlanEditorBase,
  closePublishedAlert,
  closeReadonlyAlert,
  closeUnsavedWarning
} = usePlanEditor()

// ========================================
// 2. 待保存更改系统（核心）
// ========================================
const pendingChangesComposable = usePendingChanges()
const {
  pendingChanges,
  totalPendingChanges,
  hasUnsavedChanges,
  clearPendingChanges,
  backupOriginalData,
  restoreOriginalData,
  getPendingChangesSummary,
  addAssignmentUpdate,
  addAssignmentDelete,
  incrementContainerDeletionAffectedCount,
  decrementContainerDeletionAffectedCount,
  clearMaterialPendingAssignments
} = pendingChangesComposable

// ========================================
// 3. 物料管理
// ========================================
const materialsComposable = useMaterials({
  planId,
  pendingChangesComposable
})

const {
  materialTreeData,
  selectedMaterials,
  materialFilters,
  filteredMaterialData,
  loadPlanMaterials,
  calculateAllocatedQuantity,
  handleMaterialSelectionChange,
  clearMaterialSelection
} = materialsComposable

// ========================================
// 4. 容器管理
// ========================================
const containersComposable = useContainers({
  planId,
  plan,  // 传递方案对象，用于冻结箱号逻辑
  pendingChangesComposable,
  materialAssignmentsComposable: null  // 稍后会设置
})

const {
  containers,
  selectedContainer,
  packagingMethods,
  packagingSuppliers,
  containerPrefixes,
  loadContainers,
  loadPackagingOptions,
  loadContainerPrefixes,
  loadDefaultCodeRule,
  createContainer,
  batchCreateContainers,
  updateContainer,
  deleteContainer,
  deleteAllContainers: deleteAllContainersBase,
  renumberAllContainers: renumberAllContainersBase,
  selectContainer,
  renumbering,
  deletingAll
} = containersComposable

// ========================================
// 5. 物料分配管理
// ========================================
const materialAssignmentsComposable = useMaterialAssignments({
  planId,
  pendingChangesComposable,
  materialsComposable,
  containersComposable
})

const {
  allMaterialAssignments,
  containerMaterials,
  loadAllMaterialAssignments,
  loadContainerMaterials,
  createMaterialAssignment,
  batchCreateAssignments,
  updateAssignmentQuantity,
  removeAssignment,
  batchRemoveAssignments,
  clearContainerMaterials
} = materialAssignmentsComposable

// ========================================
// 6. 导入导出
// ========================================
const {
  showExportDialog,
  selectedPlanForExport,
  selectedProjectName,
  exportPlan: openExportDialog,
  closeExportDialog
} = useImportExport()

// ========================================
// 本地状态
// ========================================
const showCreateContainerDialog = ref(false)
const showBatchCreateContainerDialog = ref(false)
const showEditContainerDialog = ref(false)
const editingContainer = ref(null)
const showBatchEditContainerDialog = ref(false)
const batchEditingContainers = ref([])
const showQuickAssignDialog = ref(false)
const showBatchAssignDialog = ref(false)
const batchAssignMaterials = ref([])
const selectedContainerId = ref(null) // 当前选中的容器ID（用于批量分配预选）
const quickAssignMaterial = ref(null)
const quickAssignContainerId = ref(null)
const quickAssignQuantity = ref(1)
const leftPanelWidth = ref(40) // Percentage

// Delete material dialog state
const showDeleteMaterialDialog = ref(false)
const pendingDeleteMaterials = ref([])

// Material import related
const showProjectMaterialDialog = ref(false)
const showExcelImportDialog = ref(false)
const excelImportFile = ref(null)
const excelImporting = ref(false)
const projectMaterials = ref([])
const loadingProjectMaterials = ref(false) // Loading state for project materials
const cachedProjectId = ref(null) // Cache project ID to avoid duplicate loading
const selectedProjectMaterials = ref([])
const projectMaterialSearchQuery = ref('') // 项目物料搜索关键字（用户输入）
const debouncedProjectMaterialQuery = ref('') // 防抖后的搜索关键字（用于实际过滤）
const projectMaterialComponentFilter = ref('') // 组件图号筛选（用户选择）
const debouncedComponentFilter = ref('') // 防抖后的组件图号筛选（用于实际过滤）
const projectMaterialStatusFilter = ref('all') // 状态筛选: 'all' | 'canAdd' | 'exists'
const projectMaterialPageSize = ref(100) // 每页显示数量
const projectMaterialCurrentPage = ref(1) // 当前页码
let projectMaterialSearchTimer = null // 搜索防抖定时器
let projectMaterialComponentTimer = null // 组件筛选防抖定时器

// 添加物料进度对话框状态
const showAddProgressDialog = ref(false)
const addProgressCurrent = ref(0)
const addProgressTotal = ref(0)
const addProgressCancelled = ref(false)

// 监听搜索输入，使用防抖优化性能
watch(projectMaterialSearchQuery, (newValue) => {
  if (projectMaterialSearchTimer) {
    clearTimeout(projectMaterialSearchTimer)
  }
  projectMaterialSearchTimer = setTimeout(() => {
    debouncedProjectMaterialQuery.value = newValue
  }, 300) // 300ms 防抖延迟
})

// 监听组件图号筛选，使用防抖优化性能
watch(projectMaterialComponentFilter, (newValue) => {
  if (projectMaterialComponentTimer) {
    clearTimeout(projectMaterialComponentTimer)
  }
  projectMaterialComponentTimer = setTimeout(() => {
    debouncedComponentFilter.value = newValue
  }, 150) // 150ms 防抖延迟（比搜索短，因为是精确选择）
})

// 变更历史相关
const changeHistoryDialogVisible = ref(false)
const changeHistoryRef = ref(null)

// 升版相关
const showUpgradeRemarkDialog = ref(false)
const upgrading = ref(false)
const upgradeData = ref({
  remark: ''
})

// 组件引用
const containersPanelRef = ref(null)
const materialsPanelRef = ref(null)

// 是否处于物料多选模式（用于批量分配时禁用容器展开）
const isMaterialMultiSelectMode = ref(false)

// 使用 watchEffect 来追踪 MaterialsPanel 的多选模式状态
// watchEffect 会自动追踪所有被访问的响应式依赖
watchEffect(() => {
  const panelRef = materialsPanelRef.value
  if (panelRef && panelRef.isMultiSelectMode !== undefined) {
    // 注意：exposed ref 在模板 ref 中已经自动解包，所以直接访问
    const newValue = panelRef.isMultiSelectMode.value ?? panelRef.isMultiSelectMode
    if (isMaterialMultiSelectMode.value !== newValue) {
      isMaterialMultiSelectMode.value = newValue
      console.log('[PlanEditor] 物料多选模式状态变化(watchEffect):', newValue ? '开启' : '关闭')
    }
  }
})

// 处理物料多选模式变化事件（更可靠的方式）
const handleMaterialMultiSelectModeChange = (isMultiSelect) => {
  isMaterialMultiSelectMode.value = isMultiSelect
  console.log('[PlanEditor] 物料多选模式变化(事件):', isMultiSelect ? '开启' : '关闭')

  // 退出多选模式时，清空容器选中状态
  if (!isMultiSelect) {
    selectedContainerId.value = null
  }
}

// 监听待保存更改数量，自动显示/隐藏未保存警告
watch(
  () => totalPendingChanges.value,
  (newCount, oldCount) => {
    // 如果从0变为有修改，显示警告
    if (oldCount === 0 && newCount > 0) {
      setTimeout(() => {
        showUnsavedWarning.value = true
      }, 1000) // 延迟1秒显示，避免过于突兀
    }
    // 如果从有修改变为0（即保存后），隐藏警告
    else if (newCount === 0 && oldCount > 0) {
      showUnsavedWarning.value = false
    }
  }
)

// 高亮状态
const highlightedContainerId = ref(null) // 当前高亮的箱子ID
const highlightedMaterialId = ref(null) // 当前高亮的物料ID（右侧箱子中的物料）
const highlightedMaterialInListId = ref(null) // 左侧物料列表中的高亮物料ID

// 扩展状态 - 改为 Set 支持多个容器同时展开
const expandedContainerIds = ref(new Set()) // 展开的箱子ID集合（持久化，不自动折叠）
const expandedOrderQueue = ref([]) // 记录展开顺序的队列（FIFO）
const MAX_EXPANDED_CONTAINERS = 20 // 最大同时展开的箱件数量

// 记录上次点击的物料ID（用于判断是否为同一物料的重复点击）
const lastClickedMaterialId = ref(null)

// 高亮定时器管理（防止多个定时器冲突）
let highlightMaterialInListTimer = null

// ========================================
// Provide数据给子组件
// ========================================
provide('containers', containers)
provide('allMaterialAssignments', allMaterialAssignments)
provide('packagingMethods', packagingMethods)
provide('packagingSuppliers', packagingSuppliers)
provide('containerPrefixes', containerPrefixes)

// ========================================
// 计算属性
// ========================================
const editorContentStyle = computed(() => ({
  display: 'flex',
  gap: '0',
  flex: 1,
  overflow: 'hidden'
}))

const leftPanelStyle = computed(() => ({
  width: `${leftPanelWidth.value}%`,
  flexShrink: 0,
  overflow: 'hidden'
}))

const rightPanelStyle = computed(() => ({
  flex: 1,
  overflow: 'hidden'
}))

// 使用 filteredMaterialData 作为显示的物料数据
const materials = computed(() => filteredMaterialData.value)

// ========================================
// 数据加载
// ========================================

/**
 * 初始化加载所有数据
 */
const initializeData = async () => {
  if (!planId.value) {
    console.warn('No plan ID, skipping data initialization')
    return
  }

  loading.value = true

  try {
    // 1. 并行加载基础数据
    await Promise.all([
      loadPackagingOptions(),
      loadContainerPrefixes(),
      loadDefaultCodeRule(),
      loadContainers(),
      loadAllMaterialAssignments()
    ])

    // 2. 加载物料（依赖分配数据）
    await loadPlanMaterials()

    // 3. 为每个容器附加物料分配数据
    containers.value.forEach(container => {
      container.material_assignments = allMaterialAssignments.value.filter(
          assignment => assignment.container_id === container.id
      )
    })

    // 4. 备份原始数据
    backupOriginalData(containers.value, allMaterialAssignments.value)

    console.log('✅ 数据初始化完成')
    console.log('- 容器数:', containers.value.length)
    console.log('- 物料数:', materialTreeData.value.length)
    console.log('- 分配数:', allMaterialAssignments.value.length)
  } catch (err) {
    console.error('数据初始化失败:', err)
    ElMessage.error('数据初始化失败: ' + (err.message || '未知错误'))
  } finally {
    loading.value = false
  }
}

// ========================================
// 保存与关闭
// ========================================

/**
 * 获取待保存更改总数
 */
const getTotalPendingChanges = () => {
  return totalPendingChanges.value
}

/**
 * 恢复到上次保存的状态
 */
const handleRestore = async () => {
  if (!hasUnsavedChanges.value) {
    ElMessage.info('没有需要恢复的更改')
    return
  }

  try {
    await ElMessageBox.confirm(
      '确定要放弃所有未保存的更改，恢复到上次保存的状态吗？',
      '恢复确认',
      {
        confirmButtonText: '确定恢复',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    console.log('Restoring to last saved state...')

    // 1. 使用备份的原始数据恢复容器和物料分配
    const restoredData = restoreOriginalData()

    if (restoredData) {
      // 更新容器数据
      containers.value = [...restoredData.containers]

      // 更新物料分配数据
      allMaterialAssignments.value.length = 0
      allMaterialAssignments.value.push(...restoredData.materialAssignments)

      // 重新关联容器的物料分配
      containers.value.forEach(container => {
        container.material_assignments = allMaterialAssignments.value.filter(
          assignment => assignment.container_id === container.id
        )
      })

      // 清理空容器的展开状态
      cleanupEmptyContainersExpandState()
    }

    // 2. 清除待保存更改
    clearPendingChanges()

    // 3. 重新加载物料列表以更新分配状态
    await loadPlanMaterials(planId.value)

    // 4. 如果有选中的容器，重新加载其物料
    if (selectedContainer.value) {
      await loadContainerMaterials(selectedContainer.value.id)
    }

    ElMessage.success('已恢复到上次保存的状态')
    console.log('Restore completed')
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') {
      console.error('Restore failed:', error)
      ElMessage.error('恢复失败: ' + (error.message || '未知错误'))
    }
  }
}

/**
 * 保存方案（完整流程）
 */
const savePlan = async () => {
  if (!plan.value) {
    ElMessage.error('没有找到装箱方案')
    return false
  }

  if (totalPendingChanges.value === 0) {
    ElMessage.info('没有需要保存的修改')
    return true
  }

  saving.value = true

  try {
    const summary = getPendingChangesSummary()
    console.log('💾 开始保存，待保存更改:', summary)

    // 完整的6步保存流程
    const {containers: pendingContainers, materialAssignments: pendingAssignments} = pendingChanges.value

    // Step 1: 删除容器
    if (pendingContainers.deleted.length > 0) {
      console.log(`🗑️ 步骤1: 删除 ${pendingContainers.deleted.length} 个容器`)
      console.log('即将删除的容器:', pendingContainers.deleted.map(c => ({
        id: c.id,
        code: c.container_code,
        materials: c.materials?.length || 0
      })))

      for (const container of pendingContainers.deleted) {
        console.log(`🗑️ 删除容器 ${container.id} (${container.container_code})`)
        await containerApi.deleteContainer(container.id)
        console.log(`✅ 容器 ${container.id} 已删除，后端应已将其物料的 container_id 设置为 NULL`)
      }

      console.log('📊 删除容器后，检查物料状态')
    }

    // Step 2: 创建容器
    if (pendingContainers.created.length > 0) {
      console.log(`➕ 步骤2: 创建 ${pendingContainers.created.length} 个容器`)
      const createdMap = new Map() // 临时ID -> 真实ID映射

      for (const container of pendingContainers.created) {
        const {id, isNew, isContainer, materials, ...createData} = container
        const response = await containerApi.createContainer(createData)
        const realId = response.data.id

        // 记录ID映射（用于后续物料分配）
        createdMap.set(id, realId)

        // 更新本地容器列表的ID
        const localContainer = containers.value.find(c => c.id === id)
        if (localContainer) {
          localContainer.id = realId
          delete localContainer.isNew
        }
      }

      // 更新待创建的物料分配中的container_id
      for (const assignment of pendingAssignments.created) {
        if (createdMap.has(assignment.container_id)) {
          assignment.container_id = createdMap.get(assignment.container_id)
        }
      }
    }

    // Step 3: 批量更新容器
    if (pendingContainers.updated.length > 0) {
      console.log(`📝 步骤3: 批量更新 ${pendingContainers.updated.length} 个容器`)
      console.log('📋 待更新容器列表（原始）:', pendingContainers.updated.map(c => ({
        id: c.id,
        container_code: c.container_code,
        id_type: typeof c.id,
        is_valid: !!(c.id && typeof c.id === 'number')
      })))

      // 准备批量更新数据（只包含id和需要更新的字段）
      // 后端 ContainerBatchUpdate schema 只接受以下字段
      const allowedFields = [
        'id', 'container_code', 'container_name', 'sequence_number',
        'batch_number', 'packing_drawing', 'packaging_supplier',
        'packaging_method', 'length', 'width', 'height',
        'net_weight', 'gross_weight', 'notes'
      ]

      const updates = pendingContainers.updated
          .filter(container => {
            // 过滤掉没有有效ID的容器
            if (!container.id || typeof container.id !== 'number') {
              console.warn('⚠️ 跳过无效容器（缺少有效ID）:', container)
              return false
            }
            // 过滤掉已删除的容器
            const isDeleted = pendingContainers.deleted.some(d => d.id === container.id)
            if (isDeleted) {
              console.warn('⚠️ 跳过已删除的容器:', container.id, container.container_code)
              return false
            }
            return true
          })
          .map(container => {
            const updateData = {}
            allowedFields.forEach(field => {
              if (field in container) {
                updateData[field] = container[field]
              }
            })
            return updateData
          })

      if (updates.length === 0) {
        console.log('⏭️ 跳过步骤3: 没有有效的容器需要更新')
      } else {
        console.log(`📤 批量更新容器数据 (${updates.length}个):`, updates)

        // 详细检查每个更新数据的字段类型
        console.log('[422 调试] 检查更新数据的字段类型:')
        updates.forEach((update, idx) => {
          console.log(`  [${idx}] id=${update.id} (${typeof update.id}), ` +
                     `container_code="${update.container_code}" (${typeof update.container_code}), ` +
                     `sequence_number=${update.sequence_number} (${typeof update.sequence_number})`)
        })

        try {
          // 使用批量更新API（一次请求完成所有更新）
          // 后端期望 List[ContainerBatchUpdate]，直接传递数组
          await containerApi.batchUpdateContainers(updates)
        } catch (error) {
          console.error('[422 错误详情] 批量更新失败:', error)
          console.error('[422 错误详情] 错误响应:', error.response)
          if (error.response) {
            console.error('[422 错误详情] 状态码:', error.response.status)
            console.error('[422 错误详情] 响应数据:', error.response.data)
            console.error('[422 错误详情] 响应头:', error.response.headers)
          }
          throw error  // 重新抛出错误以保持原有错误处理流程
        }
      }
    }

    // Step 4-6: 处理物料分配变更（只有数量完全匹配才识别为移动）
    const {deleted: deletedAssignments, created: createdAssignments, updated: updatedAssignments} = pendingAssignments

    // 获取已删除的容器ID列表 - 这些容器的分配由后端处理（设置container_id=NULL），前端不需要再删除
    const deletedContainerIds = new Set(pendingContainers.deleted.map(c => c.id))
    console.log('[Save] 已删除的容器IDs:', Array.from(deletedContainerIds))

    // 按 material_id 分组
    const deletedByMaterialId = new Map()
    const createdByMaterialId = new Map()

    deletedAssignments.forEach(assignment => {
      if (assignment.material_id) {
        if (!deletedByMaterialId.has(assignment.material_id)) {
          deletedByMaterialId.set(assignment.material_id, [])
        }
        deletedByMaterialId.get(assignment.material_id).push(assignment)
      }
    })

    createdAssignments.forEach(assignment => {
      if (assignment.material_id) {
        if (!createdByMaterialId.has(assignment.material_id)) {
          createdByMaterialId.set(assignment.material_id, [])
        }
        createdByMaterialId.get(assignment.material_id).push(assignment)
      }
    })

    // 识别移动操作：需要区分三种情况
    // 1. 同容器的 delete+create (包括都是 null) = 抵消，不需要任何操作
    // 2. 不同容器的 delete+create = 移动操作 (update container_id)
    // 3. 无法配对的 = 纯删除或纯创建
    const moveOperations = []
    const pureDeletes = []
    const pureCreates = []
    const processedDeletes = new Set()
    const processedCreates = new Set()
    const cancelledOperations = [] // 记录被抵消的操作（用于日志）

    // 两遍配对算法
    deletedByMaterialId.forEach((deletedList, materialId) => {
      const createdList = createdByMaterialId.get(materialId)

      if (!createdList || createdList.length === 0) {
        // 没有对应的创建，全部是纯删除
        // 但要跳过属于已删除容器的分配（后端已处理，设置container_id=NULL）
        deletedList.forEach(assignment => {
          if (deletedContainerIds.has(assignment.container_id)) {
            console.log(`[Skip] 跳过属于已删除容器的分配: material_id=${materialId}, container_id=${assignment.container_id}`)
          } else {
            pureDeletes.push(assignment)
          }
        })
        return
      }

      // 第一遍：找同容器的配对（抵消操作）
      // 同容器 + 同数量 = 完全抵消，不需要任何数据库操作
      deletedList.forEach(deletedAssignment => {
        if (processedDeletes.has(deletedAssignment.assignment_id || deletedAssignment.id)) {
          return
        }

        // 查找同容器+同数量的创建记录（抵消）
        const cancelMatchIndex = createdList.findIndex(
          created => !processedCreates.has(created.id) &&
                    created.container_id === deletedAssignment.container_id &&
                    created.packed_quantity === deletedAssignment.packed_quantity
        )

        if (cancelMatchIndex >= 0) {
          // 找到同容器匹配，抵消操作
          const createdAssignment = createdList[cancelMatchIndex]
          const assignmentId = deletedAssignment.assignment_id || deletedAssignment.id

          processedDeletes.add(assignmentId)
          processedCreates.add(createdAssignment.id)

          // 记录抵消信息用于日志
          cancelledOperations.push({
            material_id: materialId,
            container_id: deletedAssignment.container_id,
            packed_quantity: deletedAssignment.packed_quantity
          })

          console.log(`[Cancel] Same-container cancel: material_id=${materialId}, container_id=${deletedAssignment.container_id}, qty=${deletedAssignment.packed_quantity}`)
        }
      })

      // 第二遍：找不同容器的配对（移动操作）
      // 不同容器 + 同数量 = 移动操作（update container_id）
      deletedList.forEach(deletedAssignment => {
        if (processedDeletes.has(deletedAssignment.assignment_id || deletedAssignment.id)) {
          return
        }

        // 查找不同容器+同数量的创建记录（移动）
        const moveMatchIndex = createdList.findIndex(
          created => !processedCreates.has(created.id) &&
                    created.container_id !== deletedAssignment.container_id &&
                    created.packed_quantity === deletedAssignment.packed_quantity
        )

        if (moveMatchIndex >= 0) {
          // 找到不同容器匹配，生成移动操作
          const createdAssignment = createdList[moveMatchIndex]
          const assignmentId = deletedAssignment.assignment_id || deletedAssignment.id
          const {id: _, assignment_id: __, ...otherFields} = createdAssignment

          moveOperations.push({
            id: assignmentId,
            material_id: materialId,
            old_container_id: deletedAssignment.container_id,
            new_container_id: createdAssignment.container_id,
            container_id: createdAssignment.container_id,
            packed_quantity: createdAssignment.packed_quantity,
            ...otherFields
          })

          processedDeletes.add(assignmentId)
          processedCreates.add(createdAssignment.id)

          console.log(`[Move] Different-container move: material_id=${materialId}, qty=${createdAssignment.packed_quantity}`)
          console.log(`   From container_id=${deletedAssignment.container_id} -> ${createdAssignment.container_id}`)
        } else {
          // 没有匹配的，记为纯删除
          // 但要跳过属于已删除容器的分配（后端已处理，设置container_id=NULL）
          if (deletedContainerIds.has(deletedAssignment.container_id)) {
            console.log(`[Skip] 跳过属于已删除容器的分配: material_id=${materialId}, container_id=${deletedAssignment.container_id}`)
          } else {
            pureDeletes.push(deletedAssignment)
          }
          processedDeletes.add(deletedAssignment.assignment_id || deletedAssignment.id)
        }
      })

      // 剩余未配对的创建记录
      createdList.forEach(createdAssignment => {
        if (!processedCreates.has(createdAssignment.id)) {
          pureCreates.push(createdAssignment)
          processedCreates.add(createdAssignment.id)
        }
      })

      createdByMaterialId.delete(materialId)
    })

    // 处理没有对应删除的创建
    createdByMaterialId.forEach(createdList => {
      createdList.forEach(assignment => pureCreates.push(assignment))
    })

    console.log('[Save] Operation classification:')
    console.log(`  - Cancelled (same-container): ${cancelledOperations.length}`)
    console.log(`  - Move operations: ${moveOperations.length}`)
    console.log(`  - Pure deletes: ${pureDeletes.length}`)
    console.log(`  - Pure creates: ${pureCreates.length}`)
    console.log(`  - Updates: ${updatedAssignments.length}`)

    // Log cancelled operations details
    if (cancelledOperations.length > 0) {
      console.log('[Save] Cancelled operations (no DB action needed):')
      cancelledOperations.forEach((op, idx) => {
        console.log(`  [${idx + 1}] material_id=${op.material_id}, container_id=${op.container_id}, qty=${op.packed_quantity}`)
      })
    }

    // Log move operations details
    if (moveOperations.length > 0) {
      console.log('[Save] Move operations details:')
      moveOperations.forEach((move, idx) => {
        console.log(`  [${idx + 1}] ID=${move.id}, material_id=${move.material_id}`)
        console.log(`      From container_id=${move.old_container_id} -> ${move.new_container_id}`)
      })
    }

    // Log pure deletes details
    if (pureDeletes.length > 0) {
      console.log('[Save] Pure delete operations:')
      pureDeletes.forEach((del, idx) => {
        console.log(`  [${idx + 1}] ID=${del.assignment_id || del.id}, material_id=${del.material_id}, container_id=${del.container_id}, qty=${del.packed_quantity}`)
      })
    }

    // Step 4: 批量删除物料分配（只删除纯删除操作）
    if (pureDeletes.length > 0) {
      console.log(`🗑️ 步骤4: 批量删除 ${pureDeletes.length} 个物料分配（纯删除，不含移动）`)

      const deleteIds = pureDeletes
        .map(a => a.assignment_id || a.id)
        .filter(id => id !== undefined && id !== null && !isNaN(id))
        .map(id => parseInt(id, 10))

      if (deleteIds.length > 0) {
        if (deleteIds.some(id => !Number.isInteger(id) || id <= 0)) {
          console.error('❌ 发现无效ID:', deleteIds.filter(id => !Number.isInteger(id) || id <= 0))
          throw new Error('删除列表包含无效ID')
        }

        try {
          await materialAssignmentApi.batchDeleteMaterialAssignments(deleteIds)
          console.log(`✅ 步骤4完成：成功批量删除 ${deleteIds.length} 个分配`)
        } catch (error) {
          console.error('❌ 批量删除失败:', error)
          throw error
        }
      }
    }

    // Step 5: 批量创建物料分配（只创建纯创建操作）
    if (pureCreates.length > 0) {
      console.log(`➕ 步骤5: 批量创建 ${pureCreates.length} 个物料分配（纯创建，不含移动）`)

      // 准备批量创建数据 - 排除前端专用字段
      const createDataList = pureCreates.map(assignment => {
        const {
          id, assignment_id, isNew, material, material_code, description, unit,
          timestamp,  // 前端记录的时间戳，后端不需要
          ...createData
        } = assignment
        return createData
      })

      // 记录临时ID顺序，用于后续映射
      const tempIds = pureCreates.map(a => a.id)

      try {
        const response = await materialAssignmentApi.batchCreateMaterialAssignments(planId.value, createDataList)
        const createdIds = response.data?.created_ids || []

        console.log(`✅ 步骤5完成: 成功批量创建 ${createdIds.length} 个分配`)

        // 按顺序映射临时ID到真实ID
        tempIds.forEach((tempId, index) => {
          if (index < createdIds.length) {
            const realId = createdIds[index]
            const localAssignment = allMaterialAssignments.value.find(a => a.id === tempId)
            if (localAssignment) {
              localAssignment.id = realId
              localAssignment.assignment_id = realId
              delete localAssignment.isNew
            }
          }
        })
      } catch (error) {
        console.error('❌ 批量创建失败:', error)
        throw error
      }
    }

    // Step 6: 批量更新物料分配（包含移动操作 + 普通更新）
    const allUpdates = [...moveOperations, ...updatedAssignments]

    if (allUpdates.length > 0) {
      console.log(`📝 步骤6: 批量更新 ${allUpdates.length} 个物料分配（${moveOperations.length}个移动 + ${updatedAssignments.length}个更新）`)

      const allowedFields = [
        'id', 'container_id', 'sequence_number', 'planned_quantity', 'packed_quantity',
        'actually_packed', 'small_box_quantity', 'category_type',
        'source', 'sap_reference_box', 'list_version_notes', 'notes', 'status'
      ]

      const updates = allUpdates.map(assignment => {
        const assignmentId = assignment.assignment_id || assignment.id
        const updateData = {id: assignmentId}

        // 提取允许的字段
        allowedFields.forEach(field => {
          if (field !== 'id' && field in assignment) {
            updateData[field] = assignment[field]
          }
        })

        return updateData
      })

      console.log('📤 批量更新物料分配数据:', updates)
      console.log(`   其中移动操作示例:`, updates.filter(u => moveOperations.some(m => m.id === u.id)).slice(0, 2))

      await materialAssignmentApi.batchUpdateMaterialAssignments(updates)

      // 更新本地状态（移动操作需要更新container_id）
      moveOperations.forEach(move => {
        const localAssignment = allMaterialAssignments.value.find(a => (a.assignment_id || a.id) === move.id)
        if (localAssignment) {
          localAssignment.container_id = move.new_container_id
        }
      })
    }

    // 保存成功后清除待保存更改
    console.log('💾 保存完成，即将清除待保存更改')
    clearPendingChanges()

    // 更新原始数据备份
    backupOriginalData(containers.value, allMaterialAssignments.value)

    // 重新加载物料数据（更新分配状态）
    console.log('🔄 重新加载物料数据...')
    console.log('当前物料数量:', materialTreeData.value.length)
    await loadPlanMaterials()
    console.log('✅ 物料数据加载完成，当前物料数量:', materialTreeData.value.length)

    if (materialTreeData.value.length === 0) {
      console.error('❌ 警告：保存后物料列表为空！')
      console.log('检查点：')
      console.log('1. plan_id:', planId.value)
      console.log('2. API响应应包含 container_id=NULL 的分配记录')
    }

    // 更新保存状态
    hasEverSaved.value = true
    justSaved.value = true

    setTimeout(() => {
      justSaved.value = false
    }, 3000)

    // 重新加载变更历史，显示刚保存的变更
    console.log('🔄 重新加载变更历史...')
    if (changeHistoryRef.value?.loadChanges) {
      await changeHistoryRef.value.loadChanges()
      console.log('✅ 变更历史加载完成')
    }

    // 触发装箱方案updated_at字段的更新
    console.log('🕐 更新装箱方案的最后修改时间...')
    try {
      await packingPlanApi.touchPackingPlan(planId.value)
      console.log('✅ 最后修改时间已更新')
    } catch (error) {
      console.warn('⚠️ 更新最后修改时间失败（不影响保存结果）:', error.message)
    }

    console.log('✅ 保存完成')
    ElMessage.success(`装箱方案已保存`)
    return true
  } catch (err) {
    console.error('❌ 保存失败:', err)
    ElMessage.error('保存失败: ' + (err.message || '未知错误'))
    return false
  } finally {
    saving.value = false
  }
}

/**
 * 关闭编辑器
 */
const closePlanEditor = async () => {
  // 只读模式下直接关闭，无需检查变更
  if (isReadonlyMode.value) {
    console.log('🔒 只读模式，直接关闭无需检查变更')
    closePlanEditorBase()
    return
  }

  const pendingCount = getTotalPendingChanges()

  if (pendingCount > 0 || !hasEverSaved.value) {
    let message = ''
    if (!hasEverSaved.value) {
      message = `您还未手动保存过装箱方案，当前有 ${pendingCount} 项修改，关闭后所有更改将丢失！`
    } else if (pendingCount > 0) {
      message = `当前有 ${pendingCount} 项未保存的更改，关闭后这些更改将丢失！`
    }

    try {
      // 第一层确认：是否保存
      await ElMessageBox.confirm(
        message,
        '保存提示',
        {
          distinguishCancelAndClose: true,
          confirmButtonText: '保存并关闭',
          cancelButtonText: '不保存直接关闭',
          type: 'warning'
        }
      )

      // 用户选择"保存并关闭"
      const saveSuccess = await savePlan()
      if (!saveSuccess) {
        ElMessage.error('保存失败，无法关闭')
        return
      }
      ElMessage.success('保存成功，正在关闭...')
    } catch (action) {
      // 用户点击右上角X或ESC - 取消关闭
      if (action === 'close') {
        ElMessage.info('已取消关闭')
        return
      }

      // action === 'cancel' 表示用户选择"不保存直接关闭"
      // 第二层确认：确认废弃修改
      try {
        await ElMessageBox.confirm(
          '确定要废弃所有修改吗？此操作无法撤销！',
          '确认废弃修改',
          {
            confirmButtonText: '确定废弃',
            cancelButtonText: '取消',
            type: 'error'
          }
        )

        // 用户确认废弃，恢复原始数据
        const {containers: originalContainers, materialAssignments: originalAssignments} = restoreOriginalData()
        containers.value = originalContainers
        allMaterialAssignments.value = originalAssignments
      } catch {
        // 用户取消废弃
        ElMessage.info('已取消关闭')
        return
      }
    }
  }

  // 调用原始关闭方法
  closePlanEditorBase()
}

// ========================================
// 容器操作
// ========================================

const renumberAllContainers = async () => {
  await renumberAllContainersBase()
}

const deleteAllContainers = async () => {
  await deleteAllContainersBase()
}

const refreshContainers = async () => {
  await initializeData()
}

// ========================================
// 面板调整
// ========================================

const handlePanelResize = (newWidth) => {
  leftPanelWidth.value = newWidth
}

const handlePanelReset = () => {
  leftPanelWidth.value = 40
}

// ========================================
// 物料事件处理
// ========================================

const handleMaterialDragStart = (material) => {
  console.log('物料拖拽开始:', material)
  // TODO: 实现拖拽数据传递
}

const handleMaterialClick = async (material) => {
  console.log('🖱️ 物料点击:', material.material_code, material)

  // 检查是否是同一物料的重复点击
  if (lastClickedMaterialId.value === material.id) {
    console.log('🔄 重复点击同一物料，清除所有高亮和展开状态')

    // 清除所有状态
    highlightedMaterialId.value = null
    highlightedContainerId.value = null
    // 注意：不清除 expandedContainerIds，保持展开状态持久化
    lastClickedMaterialId.value = null

    return
  }

  // 记录当前点击的物料ID
  lastClickedMaterialId.value = material.id

  // 实现全局高亮模式：高亮所有包含该物料的箱子
  const containersWithMaterial = containers.value.filter(container => {
    const hasThisMaterial = container.material_assignments?.some(
        assignment => assignment.material_id === material.id || assignment.material?.id === material.id
    )
    console.log(`  箱子 ${container.container_code}: hasThisMaterial=${hasThisMaterial}`, container.material_assignments)
    return hasThisMaterial
  })

  console.log(`📦 物料 ${material.material_code} 分配到 ${containersWithMaterial.length} 个箱子:`,
      containersWithMaterial.map(c => c.container_code))

  if (containersWithMaterial.length > 0) {
    // 设置物料高亮（常驻，不自动清除）
    highlightedMaterialId.value = material.id
    console.log(`✨ 设置物料高亮（常驻）: material_id=${material.id}`)

    // 定位到第一个箱子并高亮
    const firstContainerId = containersWithMaterial[0].id
    console.log(`🎯 定位到第一个箱子: container_id=${firstContainerId}, code=${containersWithMaterial[0].container_code}`)
    await handleLocateContainer(firstContainerId, material)
  } else {
    console.log('⚠️ 该物料尚未分配到任何箱子')
    // 清除状态
    highlightedMaterialId.value = null
    highlightedContainerId.value = null
    // 注意：不清除 expandedContainerIds，保持展开状态持久化
    lastClickedMaterialId.value = null
  }
}

const handleMaterialSearch = (query) => {
  materialFilters.value.search = query
}

/**
 * 刷新物料列表（不清空筛选条件）
 */
const handleRefreshMaterials = async () => {
  console.log('[PlanEditor] Refreshing materials list (keeping filters)')
  try {
    await loadAllMaterialAssignments(planId.value)
    await loadPlanMaterials(planId.value)
    ElMessage.success('物料列表已刷新')
  } catch (error) {
    console.error('[PlanEditor] Failed to refresh materials:', error)
    ElMessage.error('刷新物料列表失败')
  }
}

/**
 * 批量删除物料 - 显示删除选项对话框
 */
const handleBatchDeleteMaterials = async (materials) => {
  console.log('[Batch Delete Materials] 准备删除物料:', materials.map(m => m.material_code))
  console.log('[Batch Delete Materials] 当前 materialTreeData 数量:', materialTreeData.value.length)
  console.log('[Batch Delete Materials] materialTreeData 物料编号:', materialTreeData.value.map(m => m.material_code))

  // 显示删除选项对话框
  pendingDeleteMaterials.value = materials
  showDeleteMaterialDialog.value = true
}

/**
 * 处理删除选项选择 - 仅从本方案删除
 */
const handleDeleteFromPlanOnly = async () => {
  const materials = pendingDeleteMaterials.value
  showDeleteMaterialDialog.value = false
  console.log('[Batch Delete Materials] 用户选择：仅从本方案删除')
  console.log('[handleDeleteFromPlanOnly] 删除前 materialTreeData:', materialTreeData.value.map(m => m.material_code))
  await performPlanOnlyDelete(materials)
  console.log('[handleDeleteFromPlanOnly] 删除后 materialTreeData:', materialTreeData.value.map(m => m.material_code))
  pendingDeleteMaterials.value = []
}

/**
 * 处理删除选项选择 - 彻底删除物料
 */
const handleDeletePermanently = async () => {
  const materials = pendingDeleteMaterials.value

  // 二次确认
  try {
    await ElMessageBox.confirm(
      `确定要彻底删除这 ${materials.length} 个物料吗？\n\n注意：\n- 只有未分配到任何箱件的物料会被删除\n- 已分配到箱件的物料将保留\n- 此操作不可撤销！`,
      '彻底删除确认',
      {
        confirmButtonText: '确定彻底删除',
        cancelButtonText: '取消',
        type: 'error'
      }
    )

    showDeleteMaterialDialog.value = false
    console.log('[Batch Delete Materials] 用户选择：彻底删除物料')
    await performPermanentDelete(materials)
    pendingDeleteMaterials.value = []
  } catch {
    console.log('[Batch Delete Materials] 用户取消彻底删除')
  }
}

/**
 * 取消删除操作
 */
const handleCancelDelete = () => {
  showDeleteMaterialDialog.value = false
  pendingDeleteMaterials.value = []
  console.log('[Batch Delete Materials] 用户取消删除操作')
}

/**
 * 仅从本方案删除物料（推荐）
 * 重要：只删除未分配到箱件的数量，已分配到箱件的物料保留
 *
 * 处理两种情况：
 * 1. 存在 container_id=null 的分配记录 → 删除该记录
 * 2. 没有 null 记录但有剩余数量（计算值）→ 从物料列表移除，保留箱件分配
 */
const performPlanOnlyDelete = async (materials) => {
  console.log('[Plan Only Delete] 从本方案删除物料分配:', materials.length)
  console.log('[Plan Only Delete] 开始时 materialTreeData:', materialTreeData.value.map(m => m.material_code))

  const materialIds = materials.map(m => m.id)
  let totalDeletedQuantity = 0
  let materialsProcessed = 0
  const materialsNeedingQuantityUpdate = []  // 需要修改项目级别数量的物料

  // 辅助函数：检查容器是否存在（未被删除）
  const isContainerValid = (containerId) => {
    if (containerId === null || containerId === undefined) return false
    return containers.value.some(c => c.id === containerId)
  }

  for (const material of materials) {
    const materialId = Number(material.id)  // 确保类型一致

    // 获取该物料的所有分配记录 - 使用 Number() 确保类型一致
    const unassignedAssignments = allMaterialAssignments.value.filter(
      a => Number(a.material_id) === materialId && a.container_id === null
    )
    // 已分配到【存在的】容器的记录（排除已删除容器的分配）
    const assignedAssignments = allMaterialAssignments.value.filter(
      a => Number(a.material_id) === materialId && a.container_id !== null && isContainerValid(a.container_id)
    )
    // 分配到已删除容器的记录（孤儿记录）
    const orphanAssignments = allMaterialAssignments.value.filter(
      a => Number(a.material_id) === materialId && a.container_id !== null && !isContainerValid(a.container_id)
    )

    // 计算已分配数量和剩余数量（只计算有效容器的分配）
    const totalQuantity = material.quantity || material.total_quantity || 0
    const assignedQuantity = assignedAssignments.reduce((sum, a) => sum + (a.packed_quantity || 0), 0)
    const remainingQuantity = Math.max(0, totalQuantity - assignedQuantity)

    console.log(`[Plan Only Delete] 物料 ${material.material_code}:`)
    console.log(`  总数量: ${totalQuantity}, 已分配(有效): ${assignedQuantity}, 剩余: ${remainingQuantity}`)
    console.log(`  未分配记录数: ${unassignedAssignments.length}, 已分配(有效)记录数: ${assignedAssignments.length}, 孤儿记录数: ${orphanAssignments.length}`)
    // 详细显示分配记录
    if (assignedAssignments.length > 0) {
      console.log(`  已分配记录详情:`, assignedAssignments.map(a => ({
        id: a.id,
        assignment_id: a.assignment_id,
        container_id: a.container_id,
        packed_quantity: a.packed_quantity
      })))
    }

    // 首先处理孤儿记录（分配到已删除容器的）
    if (orphanAssignments.length > 0) {
      const orphanQty = orphanAssignments.reduce((sum, a) => sum + (a.packed_quantity || 0), 0)
      console.log(`  发现 ${orphanAssignments.length} 条孤儿记录（已删除容器），数量: ${orphanQty}，将被删除`)
      batchRemoveAssignments(orphanAssignments, true)
      totalDeletedQuantity += orphanQty
      materialsProcessed++
    }

    // 情况1: 存在 container_id=null 的分配记录
    if (unassignedAssignments.length > 0) {
      const deletedQty = unassignedAssignments.reduce((sum, a) => sum + (a.packed_quantity || 0), 0)
      batchRemoveAssignments(unassignedAssignments, true)
      totalDeletedQuantity += deletedQty
      materialsProcessed++
      console.log(`  删除了 ${deletedQty} 件未分配记录`)
    }
    // 情况2: 没有 null 记录但有剩余数量（计算值）
    // 重要修复: 对于"仅从本方案删除"，我们不能修改项目级别的物料记录
    // 剩余数量只是一个计算值（total_quantity - assignedQuantity），不是实际的分配记录
    // 用户需要使用"彻底删除"来真正删除物料的数量
    else if (remainingQuantity > 0 && assignedAssignments.length === 0) {
      // 没有任何箱件分配，但物料在方案中有剩余数量
      // 这意味着物料添加到了方案但还没分配到任何箱件
      // 对于"仅从本方案删除"，我们只是从物料列表中移除显示
      console.log(`  物料有 ${remainingQuantity} 件剩余（无箱件分配），将从本方案列表移除`)
      materialsProcessed++
      totalDeletedQuantity += remainingQuantity
    }
    // 情况3: 有剩余数量但也有箱件分配
    // 业务场景：物料数量变更（如16→14），需要删除剩余的2件，保留已分配的14件
    // 注意：这会修改项目级别的物料数量！
    else if (remainingQuantity > 0 && assignedAssignments.length > 0) {
      console.log(`  物料有 ${remainingQuantity} 件剩余，${assignedQuantity} 件已分配到箱件`)
      // 记录需要确认的物料，稍后统一弹窗确认
      materialsNeedingQuantityUpdate.push({
        material,
        oldQuantity: totalQuantity,
        newQuantity: assignedQuantity,
        remainingQuantity
      })
    }
    // 情况4: 没有剩余数量，全部都在箱件中
    else if (assignedAssignments.length > 0) {
      console.log(`  该物料已全部分配到箱件（${assignedQuantity} 件），跳过`)
    }
    // 情况5: 没有任何分配记录
    else {
      console.log(`  该物料没有任何分配记录，跳过`)
    }
  }

  // 处理需要修改项目级别数量的物料（情况3）
  // 这些物料有剩余数量且有箱件分配，需要用户确认后才能修改
  if (materialsNeedingQuantityUpdate.length > 0) {
    // 使用 HTML 格式化物料列表，提升可读性
    const updateInfoHtml = materialsNeedingQuantityUpdate
      .map(item => {
        const materialCode = item.material.material_code || '-'
        const description = item.material.description || ''
        // 截断过长的描述
        const shortDesc = description.length > 20 ? description.substring(0, 20) + '...' : description
        return `<div style="margin: 8px 0; padding: 8px 12px; background: #fdf6ec; border-radius: 4px; border-left: 3px solid #e6a23c;">
          <div style="font-weight: 600; color: #303133; margin-bottom: 4px;">${materialCode}</div>
          <div style="font-size: 12px; color: #606266; margin-bottom: 4px;">${shortDesc}</div>
          <div style="font-size: 13px; color: #e6a23c;">
            <span style="color: #909399;">${item.oldQuantity}</span>
            <span style="margin: 0 6px;">-></span>
            <span style="color: #67c23a; font-weight: 600;">${item.newQuantity}</span>
            <span style="margin-left: 8px; color: #f56c6c;">(删除${item.remainingQuantity}件剩余)</span>
          </div>
        </div>`
      })
      .join('')

    try {
      await ElMessageBox.confirm(
        `<div style="max-height: 400px; overflow-y: auto;">
          <div style="margin-bottom: 12px; color: #606266; line-height: 1.6;">
            以下物料将修改<strong style="color: #e6a23c;">项目级别</strong>的数量<br/>
            <span style="font-size: 12px; color: #909399;">（此操作会影响项目范围内的所有方案）</span>
          </div>
          ${updateInfoHtml}
          <div style="margin-top: 12px; color: #606266;">确定要继续吗？</div>
        </div>`,
        '确认修改项目物料数量',
        {
          confirmButtonText: '确定修改',
          cancelButtonText: '取消',
          type: 'warning',
          dangerouslyUseHTMLString: true,
          customClass: 'material-quantity-update-dialog'
        }
      )

      // 用户确认后，执行数量更新（同时更新前端和后端）
      for (const item of materialsNeedingQuantityUpdate) {
        const materialInList = materialTreeData.value.find(m => m.id === item.material.id)
        if (materialInList) {
          console.log(`  [项目级别更新] 物料 ${item.material.material_code} 数量: ${item.oldQuantity} -> ${item.newQuantity}`)

          // 调用后端API更新物料的total_quantity
          try {
            await materialApi.updateMaterial(item.material.id, {
              total_quantity: item.newQuantity
            })
            console.log(`  [项目级别更新] 后端API调用成功: material_id=${item.material.id}`)
          } catch (error) {
            console.error(`  [项目级别更新] 后端API调用失败:`, error)
            ElMessage.error(`更新物料 ${item.material.material_code} 数量失败: ${error.response?.data?.detail || error.message}`)
            continue // 跳过这个物料，继续处理其他的
          }

          // 更新前端本地数据
          materialInList.total_quantity = item.newQuantity
          materialInList.quantity = item.newQuantity
          materialInList.remaining_quantity = 0
          materialInList.assignQuantity = 0
          materialInList.allocated_quantity = item.newQuantity
          materialInList.assigned_quantity = item.newQuantity
        }
        materialsProcessed++
        totalDeletedQuantity += item.remainingQuantity
      }

      console.log(`[Plan Only Delete] 用户确认修改了 ${materialsNeedingQuantityUpdate.length} 个物料的项目级别数量（已同步到后端）`)
    } catch {
      // 用户取消
      console.log('[Plan Only Delete] 用户取消了项目级别数量修改')
      // 如果没有其他物料被处理，直接返回
      if (materialsProcessed === 0) {
        ElMessage.info('已取消操作')
        return
      }
    }
  }

  // 检查是否有任何物料被处理
  if (materialsProcessed === 0) {
    // 分析为什么没有物料被处理 - 提供更准确的错误消息
    const analysisResults = materials.map(m => {
      const materialId = Number(m.id)
      const assigned = allMaterialAssignments.value.filter(
        a => Number(a.material_id) === materialId && a.container_id !== null && isContainerValid(a.container_id)
      )
      const assignedQty = assigned.reduce((sum, a) => sum + (a.packed_quantity || 0), 0)
      const totalQty = m.quantity || m.total_quantity || 0
      const remainingQty = Math.max(0, totalQty - assignedQty)
      return {
        material: m,
        hasAssignments: assigned.length > 0,
        isFullyAssigned: remainingQty === 0 && assignedQty > 0,
        hasRemaining: remainingQty > 0,
        assignedQty,
        remainingQty
      }
    })

    const hasFullyAssigned = analysisResults.some(r => r.isFullyAssigned)
    const hasAnyAssigned = analysisResults.some(r => r.hasAssignments)

    console.log('[Plan Only Delete] 分析结果:', analysisResults)

    if (hasFullyAssigned) {
      // 物料已全部分配到箱件，没有剩余可删除
      const info = analysisResults
        .filter(r => r.isFullyAssigned)
        .map(r => `${r.material.material_code}: ${r.assignedQty}件全部在箱件中`)
        .join('；')
      ElMessage.warning({
        message: `所选物料已全部分配到箱件中，如需删除请先从箱件中移除分配。\n详情：${info}`,
        duration: 5000
      })
    } else if (hasAnyAssigned) {
      ElMessage.warning('所选物料已分配到箱件中，如需删除请先从箱件中移除')
    } else {
      ElMessage.info('这些物料在当前方案中没有分配记录')
    }
    return
  }

  // 从物料列表中移除已处理的物料
  // 注意：对于"仅从本方案删除"：
  // - 只有删除了未分配记录的物料才从列表移除
  // - 如果有箱件分配，物料应该保留在列表中（不修改显示数量，因为项目级别数据未变）
  const materialsToRemoveFromList = []
  for (const material of materials) {
    const materialId = Number(material.id)
    const remainingAssignments = allMaterialAssignments.value.filter(
      a => Number(a.material_id) === materialId
    )
    // 如果物料没有任何分配记录了，从列表移除
    if (remainingAssignments.length === 0) {
      materialsToRemoveFromList.push(material.id)
    }
    // 如果物料有箱件分配，保留在列表中
    // 重要修复：不修改本地数据的 total_quantity，因为项目级别的数据未被修改
    // 用户可以看到物料仍有分配在箱件中
    else {
      const validAssignments = remainingAssignments.filter(a => a.container_id !== null && isContainerValid(a.container_id))
      if (validAssignments.length > 0) {
        console.log(`[Plan Only Delete] 保留物料 ${material.material_code}，有 ${validAssignments.length} 条有效箱件分配`)
      }
      // 不修改 localMaterial.total_quantity - 保持与数据库一致
    }
  }

  if (materialsToRemoveFromList.length > 0) {
    console.log('[Plan Only Delete] 准备从 materialTreeData 移除物料:', materialsToRemoveFromList)
    console.log('[Plan Only Delete] 移除前 materialTreeData 数量:', materialTreeData.value.length)
    const idsToRemove = new Set(materialsToRemoveFromList)
    materialTreeData.value = materialTreeData.value.filter(m => !idsToRemove.has(m.id))
    console.log('[Plan Only Delete] 移除后 materialTreeData 数量:', materialTreeData.value.length)
    console.log('[Plan Only Delete] 移除后 materialTreeData:', materialTreeData.value.map(m => m.material_code))
  } else {
    console.log('[Plan Only Delete] 没有物料需要从 materialTreeData 移除')
  }

  // 清除选中状态
  clearMaterialSelection()

  ElMessage.success(`已删除 ${totalDeletedQuantity} 件未分配物料，${materialsProcessed} 个物料已处理`)
  console.log('[Plan Only Delete] 删除完成')
}

/**
 * 彻底删除物料（危险操作）
 * 重要：只删除未分配到箱件的数量
 * - 如果物料完全没有箱件分配 → 彻底删除物料记录
 * - 如果物料有部分箱件分配 → 只删除未分配部分，物料记录保留
 * - 如果物料完全分配到箱件 → 无法删除
 */
const performPermanentDelete = async (materials) => {
  console.log('[Permanent Delete] 彻底删除物料:', materials.map(m => m.material_code))

  // 辅助函数：检查容器是否存在（未被删除）
  const isContainerValid = (containerId) => {
    if (containerId === null || containerId === undefined) return false
    return containers.value.some(c => c.id === containerId)
  }

  // 分类物料
  const materialsToFullyDelete = []  // 可以彻底删除（无箱件分配）
  const materialsToPartiallyDelete = []  // 有剩余数量但也有箱件分配（只能删除未分配部分）
  const materialsCannotDelete = []  // 无法删除（全部分配到箱件）

  for (const material of materials) {
    const materialId = Number(material.id)  // 确保类型一致
    // 已分配到【存在的】容器的记录
    const assignedAssignments = allMaterialAssignments.value.filter(
      a => Number(a.material_id) === materialId && a.container_id !== null && isContainerValid(a.container_id)
    )
    const unassignedAssignments = allMaterialAssignments.value.filter(
      a => Number(a.material_id) === materialId && a.container_id === null
    )
    // 分配到已删除容器的记录（孤儿记录）
    const orphanAssignments = allMaterialAssignments.value.filter(
      a => Number(a.material_id) === materialId && a.container_id !== null && !isContainerValid(a.container_id)
    )

    const totalQuantity = material.quantity || material.total_quantity || 0
    const assignedQuantity = assignedAssignments.reduce((sum, a) => sum + (a.packed_quantity || 0), 0)
    const remainingQuantity = Math.max(0, totalQuantity - assignedQuantity)

    console.log(`[Permanent Delete] 物料 ${material.material_code} (ID: ${material.id}):`)
    console.log(`  总数量: ${totalQuantity}, 已分配(有效): ${assignedQuantity}, 剩余: ${remainingQuantity}`)
    console.log(`  有效分配记录: ${assignedAssignments.length}, 未分配记录: ${unassignedAssignments.length}, 孤儿记录: ${orphanAssignments.length}`)

    // 把孤儿分配也加入未分配列表一起处理
    const allUnassignedAssignments = [...unassignedAssignments, ...orphanAssignments]

    if (assignedAssignments.length === 0) {
      // 没有任何有效箱件分配，可以彻底删除
      console.log(`  → 分类: 可彻底删除 (无有效箱件分配)`)
      materialsToFullyDelete.push(material)
    } else if (remainingQuantity > 0 || allUnassignedAssignments.length > 0) {
      // 有箱件分配，但也有剩余数量，只能删除未分配部分
      materialsToPartiallyDelete.push({
        material,
        remainingQuantity,
        assignedQuantity,
        unassignedAssignments: allUnassignedAssignments
      })
    } else {
      // 全部分配到箱件，无法删除
      materialsCannotDelete.push({
        material,
        assignedQuantity
      })
    }
  }

  console.log('[Permanent Delete] 可以彻底删除:', materialsToFullyDelete.length)
  console.log('[Permanent Delete] 只能部分删除:', materialsToPartiallyDelete.length)
  console.log('[Permanent Delete] 无法删除:', materialsCannotDelete.length)

  // 检查是否有可处理的物料
  if (materialsToFullyDelete.length === 0 && materialsToPartiallyDelete.length === 0) {
    const info = materialsCannotDelete
      .map(m => `${m.material.material_code}: ${m.assignedQuantity}件已分配`)
      .join('\n')
    ElMessage.warning(`所选物料已全部分配到箱件中，无法删除。\n如需删除请先从箱件中移除。\n\n${info}`)
    return
  }

  // 警告用户无法删除的物料
  if (materialsCannotDelete.length > 0) {
    const info = materialsCannotDelete
      .map(m => `${m.material.material_code}: ${m.assignedQuantity}件在箱件中`)
      .join('; ')
    ElMessage.warning(`部分物料已全部分配到箱件，无法删除：${info}`)
  }

  let totalDeletedQuantity = 0

  // 处理可以彻底删除的物料（调用后端API删除物料记录）
  if (materialsToFullyDelete.length > 0) {
    // 确保ID为整数类型
    const idsToDelete = materialsToFullyDelete.map(m => {
      const id = parseInt(m.id, 10)
      if (isNaN(id)) {
        console.error('[Permanent Delete] 无效的物料ID:', m.id, '物料:', m.material_code)
      }
      return id
    }).filter(id => !isNaN(id) && id > 0)

    console.log('[Permanent Delete] 彻底删除物料 IDs:', idsToDelete)
    console.log('[Permanent Delete] 物料详情:', materialsToFullyDelete.map(m => ({
      id: m.id,
      material_code: m.material_code,
      total_quantity: m.total_quantity || m.quantity
    })))

    if (idsToDelete.length === 0) {
      console.error('[Permanent Delete] 没有有效的物料ID可删除')
      ElMessage.error('没有有效的物料ID可删除')
      return
    }

    try {
      const result = await materialApi.batchDeleteMaterials(idsToDelete)
      console.log('[Permanent Delete] API响应:', result)

      // Clear pending assignments for deleted materials
      clearMaterialPendingAssignments(idsToDelete)
      console.log('[Permanent Delete] Cleared pending assignments for deleted materials:', idsToDelete)

      totalDeletedQuantity += materialsToFullyDelete.reduce(
        (sum, m) => sum + (m.quantity || m.total_quantity || 0), 0
      )
    } catch (error) {
      console.error('[Permanent Delete] 彻底删除物料API调用失败:', error)
      ElMessage.error(`彻底删除物料失败: ${error.response?.data?.detail || error.message}`)
      return
    }
  }

  // 处理只能部分删除的物料（删除未分配记录，保留箱件分配）
  // 收集需要彻底删除的物料（当total_quantity变为0时）
  const additionalMaterialsToDelete = []

  for (const item of materialsToPartiallyDelete) {
    if (item.unassignedAssignments.length > 0) {
      // 有实际的未分配记录，删除它们
      batchRemoveAssignments(item.unassignedAssignments, true)
      totalDeletedQuantity += item.unassignedAssignments.reduce(
        (sum, a) => sum + (a.packed_quantity || 0), 0
      )
    } else if (item.remainingQuantity > 0) {
      // 没有未分配记录，剩余数量是计算值
      // 需要更新物料的 total_quantity 来真正删除
      try {
        // 重要修复：如果更新后的数量为0，应该彻底删除物料记录
        if (item.assignedQuantity === 0) {
          console.log(`[Permanent Delete] 物料 ${item.material.material_code} 更新后数量为0，将彻底删除物料记录`)
          additionalMaterialsToDelete.push(item.material.id)
        } else {
          await materialApi.updateMaterial(item.material.id, { total_quantity: item.assignedQuantity })
          console.log(`[Permanent Delete] 更新物料 ${item.material.material_code} 总数量: ${item.material.total_quantity} -> ${item.assignedQuantity}`)
        }
        totalDeletedQuantity += item.remainingQuantity
      } catch (error) {
        console.error(`[Permanent Delete] 更新物料 ${item.material.material_code} 失败:`, error)
      }
    }
  }

  // 彻底删除数量变为0的物料
  if (additionalMaterialsToDelete.length > 0) {
    console.log('[Permanent Delete] 彻底删除数量变为0的物料 IDs:', additionalMaterialsToDelete)
    try {
      await materialApi.batchDeleteMaterials(additionalMaterialsToDelete)
      // Clear pending assignments for these deleted materials
      clearMaterialPendingAssignments(additionalMaterialsToDelete)
    } catch (error) {
      console.error('[Permanent Delete] 删除数量为0的物料失败:', error)
    }
  }

  // 刷新数据
  console.log('[Permanent Delete] Refreshing all data...')

  await loadAllMaterialAssignments(planId.value)
  await loadPlanMaterials(planId.value)

  if (selectedContainer.value) {
    await loadContainerMaterials(selectedContainer.value.id)
  }

  containers.value.forEach(container => {
    updateContainerAssignments(container.id)
  })
  cleanupEmptyContainersExpandState()

  console.log('[Permanent Delete] All data refreshed successfully')

  const processedCount = materialsToFullyDelete.length + materialsToPartiallyDelete.length
  ElMessage.success(`成功删除 ${totalDeletedQuantity} 件物料（${processedCount} 个物料已处理）`)
}

/**
 * 快速分配物料到箱件
 */
const handleQuickAssign = (material) => {
  console.log('🚀 [快速分配] 打开快速分配对话框:', material)

  // 实时计算已分配数量（包括待保存的变更）
  const realAllocatedQuantity = calculateAllocatedQuantity(material.id, allMaterialAssignments.value)
  const totalQuantity = material.quantity || material.total_quantity || 0
  const realRemainingQuantity = Math.max(0, totalQuantity - realAllocatedQuantity)

  console.log('🚀 [快速分配] 物料属性检查:', {
    material_code: material.material_code,
    quantity: material.quantity,
    total_quantity: material.total_quantity,
    stored_assigned_quantity: material.assigned_quantity,
    real_allocated_quantity: realAllocatedQuantity,
    real_remaining_quantity: realRemainingQuantity
  })

  // 更新物料对象的分配数量为实时计算的值
  quickAssignMaterial.value = {
    ...material,
    assigned_quantity: realAllocatedQuantity,
    remaining_quantity: realRemainingQuantity
  }
  quickAssignContainerId.value = null
  quickAssignQuantity.value = realRemainingQuantity || 1

  console.log('🚀 [快速分配] 设置状态:', {
    showDialog: true,
    quantity: quickAssignQuantity.value,
    materialSet: quickAssignMaterial.value
  })

  showQuickAssignDialog.value = true

  // Force next tick to ensure DOM updates
  setTimeout(() => {
    console.log('🚀 [快速分配] Dialog状态检查:', showQuickAssignDialog.value)
  }, 100)
}

/**
 * 确认快速分配
 */
const confirmQuickAssign = async () => {
  if (!quickAssignContainerId.value) {
    ElMessage.warning('请选择目标箱件')
    return
  }

  if (!quickAssignQuantity.value || quickAssignQuantity.value <= 0) {
    ElMessage.warning('请输入有效的分配数量')
    return
  }

  const material = quickAssignMaterial.value
  const container = containers.value.find(c => c.id === quickAssignContainerId.value)

  if (!container) {
    ElMessage.error('未找到目标箱件')
    return
  }

  // 实时计算已分配数量（包括待保存的变更）
  const realAllocatedQuantity = calculateAllocatedQuantity(material.id, allMaterialAssignments.value)
  const totalQuantity = material.quantity || material.total_quantity || 0
  const realRemainingQuantity = Math.max(0, totalQuantity - realAllocatedQuantity)

  console.log('✅ [快速分配] 分配验证:', {
    material: material.material_code,
    totalQuantity,
    realAllocatedQuantity,
    realRemainingQuantity,
    requestedQuantity: quickAssignQuantity.value
  })

  // 验证分配数量不超过实际剩余数量
  if (quickAssignQuantity.value > realRemainingQuantity) {
    ElMessage.error(`分配数量超出剩余数量！总数：${totalQuantity}，已分配：${realAllocatedQuantity}，剩余：${realRemainingQuantity}`)
    return
  }

  console.log('✅ [快速分配] 执行分配:', {
    material: material.material_code,
    container: container.container_code,
    quantity: quickAssignQuantity.value
  })

  // 检查是否已经分配到该箱件
  const existingAssignment = allMaterialAssignments.value.find(
      a => a.material_id === material.id && a.container_id === container.id
  )

  if (existingAssignment) {
    ElMessage.warning(`物料 ${material.material_code} 已经在箱件 ${container.container_code} 中`)
    return
  }

  // 检查并删除该物料的 container_id=null 记录（导入物料时创建的"未分配"记录）
  const unassignedRecord = allMaterialAssignments.value.find(
    a => a.material_id === material.id && a.container_id === null
  )
  if (unassignedRecord) {
    console.log('🗑️ [快速分配] 删除未分配记录:', unassignedRecord)
    await removeAssignment(unassignedRecord, true, false, true) // skipConfirm=true, showMessage=false, skipRefresh=true
  }

  // 创建物料分配
  createMaterialAssignment({
    materialId: material.id,
    containerId: container.id,
    packedQuantity: quickAssignQuantity.value,
    material
  })

  // 更新容器的material_assignments
  updateContainerAssignments(container.id)

  // 刷新物料数据以更新分配状态
  await loadPlanMaterials()

  // 关闭对话框
  showQuickAssignDialog.value = false

  ElMessage.success(`成功将 ${material.material_code} 分配到 ${container.container_code}`)
}

/**
 * 打开批量分配对话框
 */
const handleBatchAssign = (selectedMaterials) => {
  console.log('📦 [批量分配] 打开批量分配对话框，选中物料数量:', selectedMaterials.length)
  batchAssignMaterials.value = selectedMaterials
  showBatchAssignDialog.value = true
}

/**
 * 确认批量分配
 */
const handleBatchAssignConfirm = async ({materials, containerId, quantities, strategy}) => {
  console.log('✅ [批量分配] 执行批量分配:', {
    materialsCount: materials.length,
    containerId,
    strategy
  })

  const container = containers.value.find(c => c.id === containerId)
  if (!container) {
    ElMessage.error('未找到目标容器')
    return
  }

  try {
    // 调用批量创建方法
    const createdAssignments = await batchCreateAssignments(materials, containerId, quantities)

    // 更新容器的material_assignments
    updateContainerAssignments(containerId)

    // 刷新物料数据
    await loadPlanMaterials()

    ElMessage.success(`成功将 ${createdAssignments.length} 个物料分配到 ${container.container_code}`)

    // 批量分配完成后，取消容器选中状态
    selectedContainerId.value = null
    console.log('📦 [批量分配] 取消容器选中状态')

    // 如果物料面板在多选模式，退出多选模式
    if (materialsPanelRef.value?.exitMultiSelectMode) {
      materialsPanelRef.value.exitMultiSelectMode()
      console.log('☑️ [批量分配] 已退出物料多选模式')
    }
  } catch (error) {
    console.error('批量分配失败:', error)
    ElMessage.error('批量分配失败: ' + (error.message || '未知错误'))
  }
}

/**
 * 从项目物料选择导入
 */
const handleImportFromProject = async () => {
  console.log('[From Project] Opening project materials selection dialog')

  if (!plan.value?.project_id) {
    ElMessage.error('Unable to get project info')
    return
  }

  const currentProjectId = plan.value.project_id

  // Check if cache is valid (same project and has data)
  if (cachedProjectId.value === currentProjectId && projectMaterials.value.length > 0) {
    console.log(`[From Project] Using cached data: ${projectMaterials.value.length} materials`)
    // Reset filters but keep cached data
    projectMaterialSearchQuery.value = ''
    debouncedProjectMaterialQuery.value = ''
    projectMaterialComponentFilter.value = ''
    debouncedComponentFilter.value = ''
    projectMaterialStatusFilter.value = 'all' // Reset status filter
    selectedProjectMaterials.value = []
    showProjectMaterialDialog.value = true
    return
  }

  // Show loading indicator before fetching data
  loadingProjectMaterials.value = true
  const loadingInstance = ElLoading.service({
    lock: true,
    text: '正在加载项目物料，请稍等...',
    background: 'rgba(255, 255, 255, 0.7)'
  })

  try {
    // Load project materials (use large limit to get all materials)
    const response = await fetch(`/api/materials/?project_id=${currentProjectId}&limit=99999`, {
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('token')}`
      }
    })

    if (!response.ok) {
      throw new Error('Failed to load project materials')
    }

    const data = await response.json()
    projectMaterials.value = data.items || data
    cachedProjectId.value = currentProjectId // Update cache key
    projectMaterialSearchQuery.value = '' // Reset search keyword
    debouncedProjectMaterialQuery.value = '' // Also reset debounced query
    projectMaterialComponentFilter.value = '' // Reset component drawing filter
    debouncedComponentFilter.value = '' // Also reset debounced component filter
    projectMaterialStatusFilter.value = 'all' // Reset status filter
    selectedProjectMaterials.value = [] // Reset selection
    showProjectMaterialDialog.value = true

    console.log(`[From Project] Loaded ${projectMaterials.value.length} project materials`)
  } catch (error) {
    console.error('[From Project] Load failed:', error)
    ElMessage.error('Failed to load project materials')
  } finally {
    loadingProjectMaterials.value = false
    loadingInstance.close()
  }
}

/**
 * 从Excel导入
 */
const handleImportFromExcel = () => {
  console.log('📄 [从Excel导入] 打开Excel导入对话框')
  excelImportFile.value = null
  showExcelImportDialog.value = true
}

/**
 * 处理Excel文件选择
 */
const handleExcelFileChange = (file) => {
  excelImportFile.value = file
  return false // Prevent auto upload
}

/**
 * 确认Excel导入
 */
const confirmExcelImport = async () => {
  if (!excelImportFile.value) {
    ElMessage.warning('请选择要导入的Excel文件')
    return
  }

  if (!plan.value?.project_id) {
    ElMessage.error('无法获取项目信息')
    return
  }

  excelImporting.value = true
  try {
    console.log('📄 [Excel导入] 开始导入:', {
      fileName: excelImportFile.value.name,
      projectId: plan.value.project_id
    })

    const formData = new FormData()
    formData.append('file', excelImportFile.value.raw)
    formData.append('project_id', plan.value.project_id)

    const response = await fetch('/api/upload/materials/import', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('token')}`
      },
      body: formData
    })

    if (!response.ok) {
      const error = await response.json()
      throw new Error(error.detail || '导入失败')
    }

    const result = await response.json()

    console.log('📄 [Excel导入] 导入结果:', result)

    if (result.failed > 0) {
      ElMessage.warning(`导入完成：成功 ${result.success} 条，失败 ${result.failed} 条`)
    } else {
      ElMessage.success(`成功导入 ${result.success} 条物料`)
    }

    // Refresh materials list
    await loadPlanMaterials()

    showExcelImportDialog.value = false
    excelImportFile.value = null
  } catch (error) {
    console.error('❌ [Excel导入] 导入失败:', error)
    ElMessage.error(`导入失败: ${error.message}`)
  } finally {
    excelImporting.value = false
  }
}

// 已存在物料ID的Set（用于O(1)查找，优化性能）
const existingMaterialIdsSet = computed(() => {
  return new Set(allMaterialAssignments.value.map(a => a.material_id))
})

// 带状态的项目物料列表（标记已存在的物料，预计算小写字符串用于搜索）
const projectMaterialsWithStatus = computed(() => {
  const existingIds = existingMaterialIdsSet.value
  return projectMaterials.value.map(material => {
    // 使用Set进行O(1)查找代替some()的O(n)查找
    const exists = existingIds.has(material.id)

    // 预计算小写字符串，避免每次过滤时重复计算
    return {
      ...material,
      existsInPlan: exists,
      statusText: exists ? '已存在' : '未添加',
      // 预计算的搜索字段（小写）
      _searchCode: (material.material_code || '').toLowerCase(),
      _searchDesc: (material.description || '').toLowerCase(),
      _searchComponent: (material.component_drawing || '').toLowerCase(),
      _searchPart: (material.part_drawing || '').toLowerCase()
    }
  })
})

// 唯一的组件图号列表（用于下拉筛选）
const uniqueComponentDrawings = computed(() => {
  const drawings = new Set()
  projectMaterials.value.forEach(material => {
    if (material.component_drawing) {
      drawings.add(material.component_drawing)
    }
  })
  // 转换为数组并排序
  return Array.from(drawings).sort()
})

// 过滤后的项目物料列表（用于搜索，使用防抖后的查询以优化性能）
const filteredProjectMaterials = computed(() => {
  let materialsToFilter = projectMaterialsWithStatus.value

  // 先按状态筛选
  if (projectMaterialStatusFilter.value === 'canAdd') {
    materialsToFilter = materialsToFilter.filter(material => !material.existsInPlan)
  } else if (projectMaterialStatusFilter.value === 'exists') {
    materialsToFilter = materialsToFilter.filter(material => material.existsInPlan)
  }

  // 再按组件图号筛选（使用防抖后的值）
  if (debouncedComponentFilter.value) {
    materialsToFilter = materialsToFilter.filter(material =>
      material.component_drawing === debouncedComponentFilter.value
    )
  }

  // 再按搜索关键字筛选
  if (!debouncedProjectMaterialQuery.value) {
    return materialsToFilter
  }

  // 使用预计算的小写字符串进行匹配，性能更好
  const query = debouncedProjectMaterialQuery.value.toLowerCase()
  return materialsToFilter.filter(material => {
    return (
      material._searchCode.includes(query) ||
      material._searchDesc.includes(query) ||
      material._searchComponent.includes(query) ||
      material._searchPart.includes(query)
    )
  })
})

// 预计算的物料统计数（避免模板中重复filter计算）
const projectMaterialStats = computed(() => {
  const withStatus = projectMaterialsWithStatus.value
  const canAdd = withStatus.filter(m => !m.existsInPlan).length
  const exists = withStatus.filter(m => m.existsInPlan).length
  return { canAdd, exists }
})

// 过滤后可添加的物料数
const filteredCanAddCount = computed(() => {
  return filteredProjectMaterials.value.filter(m => !m.existsInPlan).length
})

// 过滤后是否有已存在的物料
const hasExistingInFiltered = computed(() => {
  return filteredProjectMaterials.value.some(m => m.existsInPlan)
})

// 分页后的项目物料列表（实际显示在表格中的数据）
const paginatedProjectMaterials = computed(() => {
  const start = (projectMaterialCurrentPage.value - 1) * projectMaterialPageSize.value
  const end = start + projectMaterialPageSize.value
  return filteredProjectMaterials.value.slice(start, end)
})

// 重置分页（当筛选条件变化时）
watch([debouncedProjectMaterialQuery, debouncedComponentFilter, projectMaterialStatusFilter], () => {
  projectMaterialCurrentPage.value = 1
})

/**
 * 全选/取消全选项目物料（跳过已存在的物料）
 */
const projectMaterialTableRef = ref(null)
const handleSelectAllProjectMaterials = () => {
  if (!projectMaterialTableRef.value) return

  // 只处理未添加的物料
  const selectableMaterials = filteredProjectMaterials.value.filter(m => !m.existsInPlan)

  // 检查当前是否全选（只检查可选择的物料）
  const allSelected = selectableMaterials.every(material =>
    selectedProjectMaterials.value.some(selected => selected.id === material.id)
  )

  if (allSelected) {
    // 取消全选：清空所有选中
    projectMaterialTableRef.value.clearSelection()
  } else {
    // 全选：只选中未添加的物料
    selectableMaterials.forEach(material => {
      projectMaterialTableRef.value.toggleRowSelection(material, true)
    })
  }
}

/**
 * 判断物料是否可选（已存在的物料不可选）
 */
const isProjectMaterialSelectable = (row) => {
  return !row.existsInPlan
}

/**
 * 处理项目物料选择变化
 */
const handleProjectMaterialSelectionChange = (selection) => {
  selectedProjectMaterials.value = selection
  console.log('☑️ [项目物料] 选择变化:', selectedProjectMaterials.value.length)
}

/**
 * 确认添加项目物料（使用待保存更改系统）
 */
const confirmAddProjectMaterials = async () => {
  if (selectedProjectMaterials.value.length === 0) {
    ElMessage.warning('请至少选择一个物料')
    return
  }

  // 保存选中的物料和数量（因为后续会清空选择）
  const materialsToAdd = [...selectedProjectMaterials.value]
  const addCount = materialsToAdd.length

  // 立即关闭选择对话框
  showProjectMaterialDialog.value = false
  selectedProjectMaterials.value = []

  // 立即显示进度对话框
  addProgressCurrent.value = 0
  addProgressTotal.value = addCount
  addProgressCancelled.value = false
  showAddProgressDialog.value = true

  // 使用 nextTick 确保对话框渲染后再开始处理
  await nextTick()

  try {
    console.log('[Project Materials] Adding materials:', addCount)

    let addedCount = 0

    // 使用待保存更改系统，而不是直接调用API
    // 添加物料到物料库（container_id = null）
    for (const material of materialsToAdd) {
      // 检查用户是否取消
      if (addProgressCancelled.value) {
        console.log('[Project Materials] User cancelled at:', addedCount)
        break
      }

      // 创建物料分配（未分配到箱件）
      // packedQuantity 设为 0，因为物料尚未分配到任何箱件
      // skipRefresh: true 避免每次都触发刷新，最后统一刷新一次
      createMaterialAssignment({
        materialId: material.id,
        containerId: null,  // 未分配到箱件，添加到物料库
        packedQuantity: 0,  // 未分配时数量为0
        material,
        skipRefresh: true   // 批量添加时跳过刷新，避免多次API调用
      })

      addedCount++
      addProgressCurrent.value = addedCount

      // 每添加一个物料后让出执行权，确保UI更新
      if (addedCount % 5 === 0) {
        await new Promise(resolve => setTimeout(resolve, 0))
      }
    }

    // 刷新物料列表（只调用一次）
    await loadPlanMaterials()

    // 关闭进度对话框
    showAddProgressDialog.value = false

    if (addProgressCancelled.value) {
      ElMessage.warning(`已取消添加，成功添加 ${addedCount} 个物料（共选择 ${addCount} 个）`)
    } else {
      ElMessage.success(`成功添加 ${addCount} 个物料到待保存更改`)
    }
  } catch (error) {
    console.error('[Project Materials] Add failed:', error)
    showAddProgressDialog.value = false
    ElMessage.error('添加物料失败: ' + (error.message || '未知错误'))
  }
}

// ========================================
// 容器事件处理
// ========================================

/**
 * 更新指定容器的物料分配列表
 */
const updateContainerAssignments = (containerId) => {
  const container = containers.value.find(c => c.id === containerId)
  if (container) {
    container.material_assignments = allMaterialAssignments.value.filter(
        assignment => assignment.container_id === containerId
    )
  }
}

/**
 * 清理空容器的展开状态
 * 检查所有在展开列表中的容器，如果容器已经没有物料，则从展开列表中移除
 */
const cleanupEmptyContainersExpandState = () => {
  if (expandedContainerIds.value.size === 0) {
    return // 没有展开的容器，无需清理
  }

  let hasChanges = false
  const idsToRemove = []

  expandedContainerIds.value.forEach(containerId => {
    const container = containers.value.find(c => c.id === containerId)
    if (!container || !container.material_assignments || container.material_assignments.length === 0) {
      idsToRemove.push(containerId)
      hasChanges = true
    }
  })

  if (hasChanges) {
    idsToRemove.forEach(id => expandedContainerIds.value.delete(id))
    expandedContainerIds.value = new Set(expandedContainerIds.value) // 触发响应式更新
    console.log('📂 [清理展开状态] 移除了', idsToRemove.length, '个空容器的展开状态')
  }
}

const handleMaterialDrop = (event, container, material) => {
  console.log('📦 [拖放] 物料拖放到容器:', {
    event,
    container_id: container?.id,
    container_code: container?.container_code,
    material_id: material?.id,
    material_code: material?.material_code,
    material,
    container
  })

  if (!material) {
    console.error('❌ [拖放] 物料对象为空')
    ElMessage.warning('无效的拖放操作：物料数据缺失')
    return
  }

  if (!container) {
    console.error('❌ [拖放] 容器对象为空')
    ElMessage.warning('无效的拖放操作：容器数据缺失')
    return
  }

  if (!material.id) {
    console.error('❌ [拖放] 物料ID缺失:', material)
    ElMessage.warning('无效的拖放操作：物料ID缺失')
    return
  }

  if (!container.id) {
    console.error('❌ [拖放] 容器ID缺失:', container)
    ElMessage.warning('无效的拖放操作：容器ID缺失')
    return
  }

  // 检查物料是否已经分配到该箱件
  const existingAssignment = allMaterialAssignments.value.find(
      a => a.material_id === material.id && a.container_id === container.id
  )

  if (existingAssignment) {
    console.warn('⚠️ [拖放] 物料已经分配到该箱件:', existingAssignment)
    ElMessage.warning(`物料 ${material.material_code} 已经在箱件 ${container.container_code} 中`)
    return
  }

  console.log('✅ [拖放] 开始创建物料分配')

  // 检查并删除该物料的 container_id=null 记录（导入物料时创建的"未分配"记录）
  const unassignedRecord = allMaterialAssignments.value.find(
    a => a.material_id === material.id && a.container_id === null
  )
  if (unassignedRecord) {
    console.log('🗑️ [拖放] 删除未分配记录:', unassignedRecord)
    removeAssignment(unassignedRecord, true, false, true) // skipConfirm=true, showMessage=false, skipRefresh=true
  }

  // 创建物料分配
  createMaterialAssignment({
    materialId: material.id,
    containerId: container.id,
    packedQuantity: material.assignQuantity || material.remaining_quantity || 1,
    material
  })

  // 更新容器的material_assignments
  updateContainerAssignments(container.id)

  console.log('✅ [拖放] 物料分配创建成功')
}

const handleContainerContextMenu = (event, container) => {
  console.log('容器右键菜单:', container)
  // TODO: 实现右键菜单
}

const handleContainerClick = (container) => {
  console.log('容器点击:', container)

  // 如果处于物料多选模式（批量分配），只处理选中状态，不加载物料
  if (isMaterialMultiSelectMode.value) {
    // 切换选中状态：如果点击的是已选中的容器，取消选中；否则选中新容器
    if (selectedContainerId.value === container.id) {
      selectedContainerId.value = null
      console.log('📦 [容器选中-批量分配] 取消选中容器')
    } else {
      selectedContainerId.value = container.id
      console.log('📦 [容器选中-批量分配] 选中容器用于批量分配:', container.container_code, 'ID:', container.id)
    }
    return
  }

  // 正常模式：选中容器并加载物料
  selectContainer(container)
  loadContainerMaterials(container.id)

  // 设置选中的容器ID（用于批量分配预选）
  selectedContainerId.value = container.id
  console.log('📦 [容器选中] 设置selectedContainerId:', container.id)
}

const handleEditContainer = (container) => {
  console.log('✏️ [编辑容器] 打开编辑对话框:', container)
  editingContainer.value = container
  showEditContainerDialog.value = true
}

const handleDeleteContainer = async (container) => {
  console.log('[Delete Container] Preparing to delete container:', container)

  // Get material assignments for this container
  const containerAssignments = allMaterialAssignments.value.filter(
      a => a.container_id === container.id
  )

  console.log(`[Delete Container] Container has ${containerAssignments.length} material assignments`)

  // 先将每个物料分配标记为删除（附加箱件编号信息）
  containerAssignments.forEach(assignment => {
    // 增强 assignment 对象，添加箱件编号用于变更历史显示
    const enhancedAssignment = {
      ...assignment,
      container_code: container.container_code  // 添加箱件编号
    }
    addAssignmentDelete(enhancedAssignment)
    console.log(`  - 标记删除物料分配: material_id=${assignment.material_id}, container=${container.container_code}, qty=${assignment.packed_quantity}`)
  })

  // Delete container (add to pending changes, not immediate deletion)
  await deleteContainer(container)

  // 增加删除容器影响的物料分配计数（用于待保存更改数量显示）
  if (containerAssignments.length > 0) {
    incrementContainerDeletionAffectedCount(containerAssignments.length)
    console.log(`[Delete Container] Incremented affected count by ${containerAssignments.length}`)
  }

  // ✅ 重要：刷新物料列表，重新计算未分配数量
  // calculateAllocatedQuantity 会自动检查容器是否在待删除列表中
  console.log('[Delete Container] Refreshing materials list...')
  await loadPlanMaterials(planId.value)

  console.log('[Delete Container] Pending changes after delete:', getPendingChangesSummary())

  // If the deleted container was selected, clear selection
  if (selectedContainer.value?.id === container.id) {
    selectedContainer.value = null
    selectedContainerMaterials.value = []
  }

  console.log('[Delete Container] Container deleted, materials will be unassigned after save')
}

/**
 * 清空容器（删除所有物料分配，保留容器）
 */
const handleClearContainer = async (container) => {
  console.log('🧹 [清空容器] 准备清空容器:', container)

  // Get all material assignments for this container
  const containerAssignments = allMaterialAssignments.value.filter(
      a => a.container_id === container.id
  )

  if (containerAssignments.length === 0) {
    ElMessage.info(`箱件 "${container.container_code}" 已经是空的`)
    return
  }

  try {
    await ElMessageBox.confirm(
        `确定要清空箱件 "${container.container_code}" 中的所有物料吗？（共 ${containerAssignments.length} 个物料）`,
        '清空箱件确认',
        {
          confirmButtonText: '确定清空',
          cancelButtonText: '取消',
          type: 'warning'
        }
    )

    console.log(`📊 [清空容器] 容器有 ${containerAssignments.length} 个物料分配`)

    // 增加删除容器影响的物料分配计数（用于待保存更改数量显示）
    incrementContainerDeletionAffectedCount(containerAssignments.length)
    console.log(`[Clear Container] Incremented affected count by ${containerAssignments.length}`)

    // Remove all material assignments (skipConfirm=true, showMessage=false, skipRefresh=true)
    // 批量删除时跳过每次刷新，只在最后刷新一次
    for (const assignment of containerAssignments) {
      await removeAssignment(assignment, true, false, true) // skipConfirm=true, showMessage=false, skipRefresh=true
    }

    // Update the container's material_assignments array
    updateContainerAssignments(container.id)

    // 批量删除完成后，只刷新一次物料列表（避免N次API请求）
    console.log('🔄 [清空容器] 刷新物料列表（仅一次）')
    await loadPlanMaterials(planId.value)

    ElMessage.success(`已清空箱件 "${container.container_code}"，移除了 ${containerAssignments.length} 个物料`)
    console.log('✅ [清空容器] 容器已清空')

    // 清空后，从展开状态中移除该容器（因为已经没有物料了）
    if (expandedContainerIds.value.has(container.id)) {
      expandedContainerIds.value.delete(container.id)
      expandedContainerIds.value = new Set(expandedContainerIds.value) // 触发响应式更新
      console.log('📂 [清空容器] 已从展开列表中移除容器:', container.container_code)
    }
  } catch (error) {
    // User cancelled or error occurred
    if (error !== 'cancel' && error !== 'close') {
      console.error('❌ [清空容器] 清空失败:', error)
      ElMessage.error('清空箱件失败')
    }
  }
}

/**
 * 批量删除容器
 */
const handleBatchDeleteContainers = async (selectedContainers) => {
  console.log('🗑️ [批量删除] 准备删除容器:', selectedContainers.length)

  let totalAffectedAssignments = 0

  for (const container of selectedContainers) {
    console.log(`[Batch Delete] Processing container: ${container.container_code}`)

    // Get material assignments for this container
    const containerAssignments = allMaterialAssignments.value.filter(
        a => a.container_id === container.id
    )

    console.log(`[Batch Delete] Container has ${containerAssignments.length} material assignments`)
    totalAffectedAssignments += containerAssignments.length

    // Delete container (add to pending changes)
    await deleteContainer(container)
  }

  // 增加删除容器影响的物料分配总计数
  if (totalAffectedAssignments > 0) {
    incrementContainerDeletionAffectedCount(totalAffectedAssignments)
    console.log(`[Batch Delete] Total affected assignments: ${totalAffectedAssignments}`)
  }

  // ✅ 刷新物料列表，重新计算未分配数量
  // calculateAllocatedQuantity 会自动检查容器是否在待删除列表中
  console.log('🔄 [批量删除] 刷新物料列表')
  await loadPlanMaterials(planId.value)

  ElMessage.success(`已删除 ${selectedContainers.length} 个箱件，物料将在保存后变为未分配状态`)
  console.log('✅ [批量删除] 批量删除完成')
  console.log('[Batch Delete] Pending changes:', getPendingChangesSummary())
}

/**
 * 批量编辑容器
 */
const handleBatchEditContainers = (selectedContainers) => {
  console.log('✏️ [批量编辑] 打开批量编辑对话框:', selectedContainers.length)
  batchEditingContainers.value = selectedContainers
  showBatchEditContainerDialog.value = true
}

/**
 * 处理容器展开/折叠切换
 * 限制最多同时展开 20 个箱件，超过限制时自动关闭最早展开的箱件
 */
const handleToggleExpand = (containerId) => {
  if (expandedContainerIds.value.has(containerId)) {
    // 折叠：从 Set 和队列中移除
    expandedContainerIds.value.delete(containerId)
    expandedOrderQueue.value = expandedOrderQueue.value.filter(id => id !== containerId)
    console.log('📂 [容器折叠] 容器ID:', containerId, '| 当前展开数:', expandedContainerIds.value.size)
  } else {
    // 展开：检查是否超过限制
    if (expandedContainerIds.value.size >= MAX_EXPANDED_CONTAINERS) {
      // 移除最早展开的箱件（FIFO）
      const oldestId = expandedOrderQueue.value.shift()
      expandedContainerIds.value.delete(oldestId)
      console.log('⚠️ [容器展开限制] 已达上限，自动关闭最早展开的箱件:', oldestId)

      // 显示提示
      ElMessage.warning({
        message: `同时展开箱件数量已达上限（${MAX_EXPANDED_CONTAINERS}个），已自动关闭最早展开的箱件`,
        duration: 2000
      })
    }

    // 添加到 Set 和队列
    expandedContainerIds.value.add(containerId)
    expandedOrderQueue.value.push(containerId)
    console.log('📂 [容器展开] 容器ID:', containerId, '| 当前展开数:', expandedContainerIds.value.size)
  }

  // 触发响应式更新
  expandedContainerIds.value = new Set(expandedContainerIds.value)
}

/**
 * 全部展开箱件
 */
const handleExpandAll = (containerIds) => {
  containerIds.forEach(id => expandedContainerIds.value.add(id))
  expandedContainerIds.value = new Set(expandedContainerIds.value)
  console.log(`📂 [全部展开] 展开了 ${containerIds.length} 个箱件`)
}

/**
 * 全部折叠箱件
 */
const handleCollapseAll = () => {
  expandedContainerIds.value.clear()
  expandedContainerIds.value = new Set(expandedContainerIds.value)
  console.log('📂 [全部折叠] 已清空所有展开状态')
}

/**
 * 创建容器确认
 */
const handleCreateContainerConfirm = (containerData) => {
  console.log('✅ [创建容器] 确认创建:', containerData)
  createContainer(containerData)
}

/**
 * 编辑容器确认
 */
const handleEditContainerConfirm = (containerData) => {
  console.log('✅ [编辑容器] 确认编辑:', containerData)
  updateContainer(containerData)
  editingContainer.value = null
}

/**
 * 批量创建容器确认
 */
const handleBatchCreateContainerConfirm = ({boxCodes, packagingInfo}) => {
  console.log('✅ [批量创建容器] 确认创建:', {
    boxCodesCount: boxCodes.length,
    packagingInfo
  })
  batchCreateContainers(boxCodes, packagingInfo)
}

/**
 * 批量编辑容器确认
 */
const handleBatchEditContainerConfirm = (updates) => {
  console.log('✅ [批量编辑容器] 确认编辑:', {
    containerCount: batchEditingContainers.value.length,
    updates
  })

  // Apply updates to all selected containers
  for (const container of batchEditingContainers.value) {
    const updatedData = {
      id: container.id,
      ...updates
    }
    updateContainer(updatedData)
  }

  ElMessage.success(`已更新 ${batchEditingContainers.value.length} 个箱件`)
  batchEditingContainers.value = []
}

const handleViewContainerMaterials = (container) => {
  selectContainer(container)
  loadContainerMaterials(container.id)
}

const handleRemoveMaterial = async (container, assignment) => {
  console.log('🗑️ [移除物料] 请求移除:', {container, assignment})

  if (!assignment) {
    ElMessage.warning('无效的物料分配')
    return
  }

  const totalQuantity = assignment.packed_quantity || 1
  const materialCode = assignment.material?.part_drawing || '-'

  let removeQuantity

  // 弹出对话框让用户选择移除数量
  try {
    const result = await ElMessageBox.prompt(
        `该物料在此箱件中共有 ${totalQuantity} 件`,
        '移除物料',
        {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          inputPlaceholder: `请输入移除数量 (1-${totalQuantity})`,
          inputValue: totalQuantity.toString(),
          inputPattern: /^[1-9]\d*$/,
          inputErrorMessage: '请输入有效的数量',
          inputValidator: (value) => {
            const num = parseInt(value)
            if (isNaN(num) || num < 1 || num > totalQuantity) {
              return `请输入1到${totalQuantity}之间的数字`
            }
            return true
          }
        }
    )
    removeQuantity = result.value
  } catch (error) {
    // 用户点击取消、关闭或按ESC，直接返回
    console.log('❌ [移除物料] 用户取消操作:', error)
    return
  }

  const numToRemove = parseInt(removeQuantity)
  console.log('✅ [移除物料] 用户确认移除数量:', numToRemove)

  try {
    // 如果移除数量等于总数量，删除整个分配记录
    if (numToRemove >= totalQuantity) {
      console.log('[Remove Material] Deleting entire assignment record')
      // Pass skipConfirm=true, showMessage=false, skipRefresh=true to avoid API call overwriting local changes
      await removeAssignment(assignment, true, false, true)
    } else {
      // 否则，更新数量
      console.log('[Remove Material] Updating quantity:', totalQuantity - numToRemove)
      const newQuantity = totalQuantity - numToRemove
      // Pass skipRefresh=true to avoid API call overwriting local changes
      await updateAssignmentQuantity(assignment, newQuantity, true)
    }

    // 更新容器的material_assignments
    updateContainerAssignments(container.id)

    // 检查容器是否变空，如果变空则从展开列表中移除
    const updatedContainer = containers.value.find(c => c.id === container.id)
    if (updatedContainer && (!updatedContainer.material_assignments || updatedContainer.material_assignments.length === 0)) {
      if (expandedContainerIds.value.has(container.id)) {
        expandedContainerIds.value.delete(container.id)
        expandedContainerIds.value = new Set(expandedContainerIds.value)
        console.log('[Remove Material] Container empty, removing from expanded list:', container.container_code)
      }
    }

    // 刷新容器物料列表
    if (selectedContainer.value?.id === container.id) {
      await loadContainerMaterials(container.id)
    }

    // Update material quantities locally to avoid API call overwriting pending local changes
    const materialId = assignment.material_id || assignment.material?.id
    if (materialId) {
      const materialToUpdate = materialTreeData.value.find(m => m.id === materialId)
      if (materialToUpdate) {
        // Decrease allocated quantity
        materialToUpdate.allocated_quantity = Math.max(0, (materialToUpdate.allocated_quantity || 0) - numToRemove)
        materialToUpdate.assigned_quantity = materialToUpdate.allocated_quantity
        // Increase remaining quantity
        const totalQty = materialToUpdate.total_quantity || materialToUpdate.quantity || 0
        materialToUpdate.remaining_quantity = Math.max(0, totalQty - materialToUpdate.allocated_quantity)
        materialToUpdate.assignQuantity = materialToUpdate.remaining_quantity
        console.log('[Remove Material] Updated material locally:', {
          material_code: materialToUpdate.material_code,
          allocated_quantity: materialToUpdate.allocated_quantity,
          remaining_quantity: materialToUpdate.remaining_quantity
        })
      }
    }

    ElMessage.success(`已从箱件 ${container.container_code} 中移除 ${numToRemove} 件 ${materialCode}`)
  } catch (error) {
    console.error('❌ [移除物料] 操作失败:', error)
    ElMessage.error('移除物料失败: ' + (error.message || '未知错误'))
  }
}

/**
 * 从Drawer删除物料分配
 * 支持部分删除或完全删除
 * @param {object} deleteInfo - 删除信息 { assignmentId, materialId, containerId, material, assignmentItem, deleteQuantity, originalQuantity }
 */
const handleDeleteAssignmentFromDrawer = async (deleteInfo) => {
  console.log('🗑️ [Drawer删除] 开始删除分配:', deleteInfo)

  const {assignmentId, material, containerId, assignmentItem, deleteQuantity, originalQuantity} = deleteInfo

  if (!assignmentId || !material) {
    console.error('❌ [Drawer删除] 缺少必要参数')
    ElMessage.error('删除失败：缺少必要参数')
    return
  }

  try {
    // 构造assignment对象
    const assignment = {
      id: assignmentId,
      assignment_id: assignmentId,
      material_id: material.id,
      container_id: containerId,
      packed_quantity: assignmentItem.packed_quantity,
      material: material,
      material_code: material.material_code
    }

    // 查找容器
    const container = containers.value.find(c => c.id === containerId)
    const containerCode = container?.container_code || '未知箱件'

    // 判断是部分删除还是完全删除
    if (deleteQuantity < originalQuantity) {
      // 部分删除：更新数量
      const newQuantity = originalQuantity - deleteQuantity
      console.log(`[Drawer Delete] Partial delete: ${originalQuantity} -> ${newQuantity}`)

      // Pass skipRefresh=true to avoid overwriting local pending changes
      updateAssignmentQuantity(assignment, newQuantity, true)

      ElMessage.success(`已从箱件 ${containerCode} 中移除 ${deleteQuantity} 件 ${material.material_code}（剩余 ${newQuantity} 件）`)
      console.log('[Drawer Delete] Partial delete success')
    } else {
      // 完全删除：移除分配记录
      console.log('[Drawer Delete] Calling removeAssignment with skipRefresh=true')
      // Pass skipConfirm=true, showMessage=false, skipRefresh=true to avoid overwriting local pending changes
      await removeAssignment(assignment, true, false, true)

      ElMessage.success(`已从箱件 ${containerCode} 中完全移除物料 ${material.material_code}`)
      console.log('[Drawer Delete] Complete delete success')
    }

    // 更新容器的material_assignments
    if (container) {
      updateContainerAssignments(containerId)
      console.log('✅ [Drawer删除] 更新容器物料列表:', container.container_code)

      // 检查容器是否变空，如果变空则从展开列表中移除
      const updatedContainer = containers.value.find(c => c.id === containerId)
      if (updatedContainer && (!updatedContainer.material_assignments || updatedContainer.material_assignments.length === 0)) {
        if (expandedContainerIds.value.has(containerId)) {
          expandedContainerIds.value.delete(containerId)
          expandedContainerIds.value = new Set(expandedContainerIds.value) // 触发响应式更新
          console.log('📂 [Drawer删除] 容器已空，从展开列表中移除:', container.container_code)
        }
      }
    }

    // 刷新容器物料列表（如果当前选中的容器正好是被删除分配的容器）
    if (selectedContainer.value?.id === containerId) {
      await loadContainerMaterials(containerId)
      console.log('[Drawer Delete] Refreshed selected container materials')
    }

    // 本地更新物料数量，避免调用 loadPlanMaterials 导致覆盖待保存的本地更改
    // Update material quantities locally to avoid overwriting pending local changes
    const materialToUpdate = materialTreeData.value.find(m => m.id === material.id)
    if (materialToUpdate) {
      // 减少已分配数量
      materialToUpdate.allocated_quantity = Math.max(0, (materialToUpdate.allocated_quantity || 0) - deleteQuantity)
      materialToUpdate.assigned_quantity = materialToUpdate.allocated_quantity // 兼容字段
      // 增加剩余数量
      const totalQty = materialToUpdate.total_quantity || materialToUpdate.quantity || 0
      materialToUpdate.remaining_quantity = Math.max(0, totalQty - materialToUpdate.allocated_quantity)
      materialToUpdate.assignQuantity = materialToUpdate.remaining_quantity
      console.log('[Drawer Delete] Updated material quantities locally:', {
        material_code: materialToUpdate.material_code,
        allocated_quantity: materialToUpdate.allocated_quantity,
        remaining_quantity: materialToUpdate.remaining_quantity
      })
    }
    // 注意：不再调用 loadPlanMaterials，因为它会从后端API获取数据，覆盖本地待保存的更改
  } catch (error) {
    console.error('❌ [Drawer删除] 删除失败:', error)
    ElMessage.error('删除物料分配失败: ' + (error.message || '未知错误'))
  }
}

/**
 * 定位到指定箱子
 * @param {number} containerId - 箱子ID
 * @param {object} material - 物料对象（可选，用于全局高亮模式）
 */
const handleLocateContainer = async (containerId, material = null) => {
  console.log('📍 [定位] 开始定位:', {containerId, materialCode: material?.material_code})

  // 1. 使用虚拟滚动滚动到容器位置
  if (containersPanelRef.value) {
    const index = await containersPanelRef.value.scrollToContainerId(containerId)

    if (index === -1) {
      console.error('❌ [定位] 未找到容器:', containerId)
      return
    }

    console.log('✅ [定位] 虚拟滚动成功，等待DOM渲染...')
  } else {
    console.error('❌ [定位] containersPanelRef未初始化')
    return
  }

  // 2. 等待Vue更新DOM（虚拟滚动需要时间渲染新元素）
  await new Promise(resolve => setTimeout(resolve, 100))

  // 3. 设置箱子高亮（常驻）
  highlightedContainerId.value = containerId
  console.log(`✨ [定位] 设置箱子高亮（常驻）: container_id=${containerId}`)

  // 3.5. 如果提供了物料，设置物料高亮（常驻）
  if (material?.id) {
    highlightedMaterialId.value = material.id
    console.log(`✨ [定位] 设置物料高亮（常驻）: material_id=${material.id}, material_code=${material.material_code}`)
  }

  // 4. 设置箱子自动展开（常驻）
  const container = containers.value.find(c => c.id === containerId)
  if (container && container.material_assignments && container.material_assignments.length > 0) {
    const wasAlreadyExpanded = expandedContainerIds.value.has(containerId)

    if (!wasAlreadyExpanded) {
      expandedContainerIds.value.add(containerId)
      // 同时添加到展开队列
      if (!expandedOrderQueue.value.includes(containerId)) {
        expandedOrderQueue.value.push(containerId)
      }
      expandedContainerIds.value = new Set(expandedContainerIds.value) // 触发响应式更新
      console.log(`🔓 [定位] 设置箱子自动展开（常驻）: container_id=${containerId}`)
    } else {
      console.log(`✓ [定位] 箱子已处于展开状态，无需重复展开: container_id=${containerId}`)
    }

    // 5. 如果提供了物料，或者当前有高亮的物料，等待展开动画完成后定位到箱内物料
    const targetMaterialId = material?.id || highlightedMaterialId.value

    if (targetMaterialId) {
      // 只有在刚展开时才需要等待动画
      if (!wasAlreadyExpanded) {
        await new Promise(resolve => setTimeout(resolve, 250))
      }

      // 查找箱内对应的物料元素
      const materialElement = document.querySelector(
          `[data-container-id="${containerId}"] [data-material-id="${targetMaterialId}"]`
      )

      if (materialElement) {
        console.log('📍 [定位] 定位到箱内物料:', material?.material_code || `material_id=${targetMaterialId}`)
        materialElement.scrollIntoView({
          behavior: 'smooth',
          block: 'center',
          inline: 'nearest'
        })
      } else {
        console.warn('⚠️ [定位] 未找到箱内物料元素:', targetMaterialId)
        // 如果找不到物料元素，至少滚动到箱件
        const containerElement = document.querySelector(`[data-container-id="${containerId}"]`)
        if (containerElement) {
          containerElement.scrollIntoView({
            behavior: 'smooth',
            block: 'center',
            inline: 'nearest'
          })
        }
      }
    } else {
      // 没有指定物料也没有高亮物料，只滚动到箱件
      const containerElement = document.querySelector(`[data-container-id="${containerId}"]`)
      if (containerElement) {
        console.log('📜 [定位] 执行平滑滚动到箱件')
        containerElement.scrollIntoView({
          behavior: 'smooth',
          block: 'center',
          inline: 'nearest'
        })
      }
    }
  }

  // 6. 打印完成信息
  if (container) {
    console.log('✅ [定位] 定位完成:', {
      container_code: container.container_code,
      container_id: containerId,
      materials_count: container.material_assignments?.length || 0,
      located_material: material?.material_code || 'N/A'
    })
  }
}

/**
 * 处理箱子中物料的点击（反向定位：箱子物料 → 左侧物料列表）
 * @param {object} assignment - 物料分配对象
 * @param {object} container - 容器对象
 */
const handleContainerMaterialClick = async (assignment, container) => {
  console.log('🔄 [反向定位] 箱子物料点击:', {
    container_code: container.container_code,
    material_id: assignment.material_id,
    assignment
  })

  // 1. 查找对应的物料
  const materialId = assignment.material_id || assignment.material?.id
  if (!materialId) {
    console.error('❌ [反向定位] 无法获取物料ID:', assignment)
    return
  }

  // 2. 在物料列表中查找物料索引
  const materialIndex = materials.value.findIndex(m => m.id === materialId)
  console.log('🔍 [反向定位] 查找物料索引:', {materialId, index: materialIndex, totalMaterials: materials.value.length})

  if (materialIndex === -1) {
    console.warn('⚠️ [反向定位] 未在物料列表中找到物料:', materialId)
    return
  }

  // 3. 使用虚拟滚动滚动到物料位置
  if (materialsPanelRef.value) {
    await materialsPanelRef.value.scrollToMaterialId(materialId)
    console.log('✅ [反向定位] 虚拟滚动成功，等待DOM渲染...')
  } else {
    console.error('❌ [反向定位] materialsPanelRef未初始化')
    return
  }

  // 4. 等待Vue更新DOM
  await new Promise(resolve => setTimeout(resolve, 100))

  // 5. 设置物料列表高亮（常驻，不自动清除）
  highlightedMaterialInListId.value = materialId
  console.log(`✨ [反向定位] 设置物料列表高亮（常驻）: material_id=${materialId}`)

  console.log('✅ [反向定位] 定位完成')
}

// ========================================
// 升版和导出
// ========================================

const showUpgradeDialog = () => {
  if (!plan.value) {
    ElMessage.warning('方案数据未加载')
    return
  }

  if (!canUpgradePlan.value) {
    ElMessage.warning('您没有升版权限或当前方案状态不允许升版')
    return
  }

  console.log('[升版] 打开升版对话框', plan.value)
  upgradeData.value.remark = ''
  showUpgradeRemarkDialog.value = true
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
  upgradeData.value.remark = ''
}

const confirmUpgrade = async () => {
  if (!upgradeData.value.remark.trim()) {
    ElMessage.error('请输入升版备注')
    return
  }

  upgrading.value = true
  try {
    console.log('[升版] 开始升版', { planId: planId.value, remark: upgradeData.value.remark })

    await packingPlanApi.upgradePlan(planId.value, {
      remark: upgradeData.value.remark
    })

    ElMessage.success('版本升级成功')
    closeUpgradeDialog()

    // 重新加载方案数据
    await loadPlan(planId.value)
    console.log('[升版] 升版成功，已重新加载方案数据')

  } catch (error) {
    console.error('[升版] 升级版本失败:', error)
    ElMessage.error('升级版本失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    upgrading.value = false
  }
}

const handleExport = () => {
  if (!plan.value) return

  const projectName = plan.value.project_name || '未知项目'
  openExportDialog(plan.value, projectName)
}

const handleExportSuccess = () => {
  closeExportDialog()
}

// 变更历史相关方法
const showChangeHistoryDialog = () => {
  changeHistoryDialogVisible.value = true
  // 可选：刷新数据
  setTimeout(() => {
    changeHistoryRef.value?.loadChanges()
  }, 100)
}

// ========================================
// 箱号冻结设置
// ========================================

/**
 * 处理冻结箱号设置变更
 * @param {boolean} value - 新的冻结设置值
 */
const handleFreezeSettingChange = async (value) => {
  console.log('[PlanEditor] 冻结设置变更，新值:', value)
  console.log('[PlanEditor] 当前方案:', plan.value?.id, '当前冻结设置:', plan.value?.freeze_container_codes)

  // 如果方案数据未加载，静默忽略（可能是初始化期间的误触发）
  if (!plan.value) {
    console.log('[PlanEditor] 方案数据未加载，忽略冻结设置变更')
    return
  }

  // 如果值没有变化，忽略
  if (value === plan.value.freeze_container_codes) {
    console.log('[PlanEditor] 冻结设置值未变化，忽略')
    return
  }

  try {
    // 通过API更新方案冻结设置
    await packingPlanApi.updatePackingPlan(planId.value, {
      freeze_container_codes: value
    })

    // 更新本地状态
    plan.value.freeze_container_codes = value

    const statusText = value === true ? '已启用' : value === false ? '已禁用' : '继承全局设置'
    ElMessage.success(`箱号冻结设置已更新: ${statusText}`)
    console.log('[PlanEditor] 冻结设置更新成功:', value)
  } catch (error) {
    console.error('[PlanEditor] 冻结设置更新失败:', error)
    ElMessage.error('冻结设置更新失败: ' + (error.response?.data?.detail || error.message))
  }
}

// ========================================
// 自动保存功能
// ========================================
const autoSaveInterval = ref(5)  // 自动保存间隔（分钟），默认5分钟
const autoSaveTimer = ref(null)  // 自动保存定时器
const lastAutoSaveTime = ref(null)  // 上次自动保存时间
const isAutoSaving = ref(false)  // 是否正在自动保存
const autoSaveEnabled = ref(true)  // 是否启用自动保存

// 加载自动保存设置
const loadAutoSaveSettings = async () => {
  try {
    const response = await settingsApi.getSettings('system_config')
    const settings = response.data || []

    console.log('[AutoSave] Loaded settings count:', settings.length)
    console.log('[AutoSave] Settings keys:', settings.map(s => s.key))

    // 查找自动保存启用设置 (key: business.autoSaveEnabled)
    const autoSaveEnabledSetting = settings.find(s => s.key === 'business.autoSaveEnabled')
    console.log('[AutoSave] autoSaveEnabled setting:', autoSaveEnabledSetting)
    if (autoSaveEnabledSetting && autoSaveEnabledSetting.value) {
      try {
        const enabled = JSON.parse(autoSaveEnabledSetting.value)
        autoSaveEnabled.value = enabled === true
        console.log('[AutoSave] Auto-save enabled:', autoSaveEnabled.value)
      } catch (e) {
        console.warn('[AutoSave] Failed to parse autoSaveEnabled:', e)
      }
    }

    // 查找自动保存间隔设置 (key: business.autoSaveInterval)
    const autoSaveSetting = settings.find(s => s.key === 'business.autoSaveInterval')
    console.log('[AutoSave] autoSaveInterval setting:', autoSaveSetting)
    if (autoSaveSetting && autoSaveSetting.value) {
      try {
        const interval = JSON.parse(autoSaveSetting.value)
        if (!isNaN(interval) && interval > 0) {
          autoSaveInterval.value = interval
          console.log('[AutoSave] Loaded interval from settings:', interval, 'minutes')
        }
      } catch (e) {
        console.warn('[AutoSave] Failed to parse autoSaveInterval:', e)
      }
    } else {
      console.log('[AutoSave] No autoSaveInterval setting found, using default:', autoSaveInterval.value)
    }
  } catch (error) {
    console.warn('[AutoSave] Failed to load settings, using defaults:', error)
  }
}

// 执行自动保存
const performAutoSave = async () => {
  // 检查是否应该自动保存
  if (!autoSaveEnabled.value) {
    console.log('[AutoSave] Auto-save disabled')
    return
  }

  if (isReadonlyMode.value) {
    console.log('[AutoSave] Skipped - readonly mode')
    return
  }

  if (saving.value || isAutoSaving.value) {
    console.log('[AutoSave] Skipped - already saving')
    return
  }

  const pendingCount = getTotalPendingChanges()
  if (pendingCount === 0) {
    console.log('[AutoSave] Skipped - no pending changes')
    return
  }

  console.log('[AutoSave] Starting auto-save with', pendingCount, 'pending changes')
  isAutoSaving.value = true

  try {
    const success = await savePlan()
    if (success) {
      lastAutoSaveTime.value = new Date()
      console.log('[AutoSave] Completed successfully at', lastAutoSaveTime.value.toLocaleTimeString())
      ElMessage({
        message: '已自动保存!',
        type: 'success',
        duration: 2000,
        showClose: false
      })
    }
  } catch (error) {
    console.error('[AutoSave] Failed:', error)
    ElMessage.warning({
      message: '自动保存失败，请手动保存',
      duration: 3000
    })
  } finally {
    isAutoSaving.value = false
  }
}

// 启动自动保存定时器
const startAutoSaveTimer = () => {
  stopAutoSaveTimer() // 先清除已有的定时器

  if (!autoSaveEnabled.value || autoSaveInterval.value <= 0) {
    console.log('[AutoSave] Timer not started - disabled or invalid interval')
    return
  }

  const intervalMs = autoSaveInterval.value * 60 * 1000 // 转换为毫秒
  console.log('[AutoSave] Starting timer with interval:', autoSaveInterval.value, 'minutes')

  autoSaveTimer.value = setInterval(() => {
    performAutoSave()
  }, intervalMs)
}

// 停止自动保存定时器
const stopAutoSaveTimer = () => {
  if (autoSaveTimer.value) {
    clearInterval(autoSaveTimer.value)
    autoSaveTimer.value = null
    console.log('[AutoSave] Timer stopped')
  }
}

// ========================================
// 生命周期
// ========================================

onMounted(async () => {
  console.log('PlanEditorRefactored mounted')
  console.log('- Plan ID:', planId.value)

  // 等待 plan 加载完成后初始化数据
  if (planId.value) {
    await initializeData()

    // 加载自动保存设置并启动定时器（仅非只读模式）
    if (!isReadonlyMode.value) {
      await loadAutoSaveSettings()
      startAutoSaveTimer()
      console.log('[AutoSave] Initialized with interval:', autoSaveInterval.value, 'minutes')
    }
  }
})

onUnmounted(() => {
  // 停止自动保存定时器
  stopAutoSaveTimer()
})
</script>

<style scoped>
.plan-editor {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
}

.popup-mode {
  height: 100vh;
}

.readonly-mode {
  background: #fafafa;
}

.loading-state,
.error-state {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  padding: 40px;
}

.normal-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.editor-content {
  flex: 1;
  display: flex;
  gap: 0;
  padding: 0 16px 16px 16px;
  overflow: hidden;
}

.materials-panel-wrapper,
.containers-panel-wrapper {
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* Responsive */
@media (max-width: 1200px) {
  .editor-content {
    flex-direction: column;
    gap: 16px;
  }

  .materials-panel-wrapper,
  .containers-panel-wrapper {
    width: 100% !important;
    height: 400px;
  }

  /* Hide splitter on small screens */
  .panel-splitter {
    display: none;
  }
}

/* Quick Assign Dialog */
.quick-assign-dialog {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.quick-assign-dialog h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.material-info,
.assign-settings {
  padding: 16px;
  background: #f9fafc;
  border-radius: 8px;
}

/* Delete Material Dialog */
.delete-material-dialog {
  padding: 0 8px;
}

.delete-count-info {
  margin-bottom: 20px;
  font-size: 15px;
  color: #606266;
}

.delete-count-info strong {
  color: #409EFF;
  font-size: 18px;
}

.delete-options {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.delete-option-card {
  display: flex;
  flex-direction: column;
  padding: 16px;
  border: 2px solid #e4e7ed;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.delete-option-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.delete-option-card.option-safe {
  border-color: #b3e19d;
  background: linear-gradient(135deg, #f0f9eb 0%, #fff 100%);
}

.delete-option-card.option-safe:hover {
  border-color: #67C23A;
  background: linear-gradient(135deg, #e8f6df 0%, #fff 100%);
}

.delete-option-card.option-danger {
  border-color: #fab6b6;
  background: linear-gradient(135deg, #fef0f0 0%, #fff 100%);
}

.delete-option-card.option-danger:hover {
  border-color: #F56C6C;
  background: linear-gradient(135deg, #fde2e2 0%, #fff 100%);
}

.delete-option-card .option-icon {
  margin-bottom: 8px;
}

.delete-option-card .option-content {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.delete-option-card .option-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.delete-option-card .option-badge {
  padding: 2px 8px;
  font-size: 12px;
  border-radius: 4px;
  background: #67C23A;
  color: white;
}

.delete-option-card .option-badge.danger {
  background: #F56C6C;
}

.delete-option-card .option-desc {
  font-size: 13px;
  color: #909399;
  line-height: 1.5;
}
</style>