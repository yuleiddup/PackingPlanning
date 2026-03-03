<template>
  <el-dialog
    v-model="visible"
    :title="dialogTitle"
    :width="currentStep === 'preview' ? '1200px' : '650px'"
    @close="handleClose"
  >
    <div class="import-content">
      <!-- Step 1: File Selection -->
      <template v-if="currentStep === 'select'">
        <!-- Instructions Button -->
        <div class="help-button-area">
          <el-button
            type="info"
            text
            @click="showInstructions = true"
          >
            <el-icon><QuestionFilled /></el-icon>
            导入说明
          </el-button>
        </div>

        <!-- Instructions Dialog -->
        <el-dialog
          v-model="showInstructions"
          title="导入说明"
          width="550px"
          :append-to-body="true"
        >
          <div class="instructions-content">
            <el-alert
              type="info"
              :closable="false"
              show-icon
            >
              <template #default>
                <p><strong>上传文件要求</strong></p>
                <p style="margin-left: 16px;">请分别上传两个Excel文件：</p>
                <p style="margin-left: 16px;">* <strong>装箱清单</strong>：包含物料信息和对应的箱号</p>
                <p style="margin-left: 16px;">* <strong>箱件清单</strong>：包含箱件信息（包装方式、尺寸、重量等）</p>
              </template>
            </el-alert>
          </div>
          <template #footer>
            <el-button type="primary" @click="showInstructions = false">知道了</el-button>
          </template>
        </el-dialog>

        <div class="upload-sections">
          <!-- Packing List Upload -->
          <div class="upload-section">
            <div class="upload-header">
              <span class="upload-label">1. 装箱清单 <span class="required">*</span></span>
              <span class="upload-tip">包含物料编号、描述、数量、箱号等信息</span>
            </div>
            <div class="upload-row">
              <el-upload
                ref="packingListUploadRef"
                :auto-upload="false"
                :show-file-list="false"
                :limit="1"
                accept=".xlsx,.xls"
                @change="handlePackingListSelect"
              >
                <el-button type="primary" :icon="Upload">选择装箱清单Excel</el-button>
              </el-upload>
              <div class="file-info" :class="{ 'has-file': selectedFiles.packingList }">
                <template v-if="selectedFiles.packingList">
                  <el-icon><Document /></el-icon>
                  <span class="file-name">{{ selectedFiles.packingList.name }}</span>
                  <el-button type="danger" link size="small" @click.stop="clearPackingList">
                    <el-icon><Close /></el-icon>
                  </el-button>
                </template>
                <span v-else class="no-file">未选择文件</span>
              </div>
            </div>
          </div>

          <!-- Container List Upload -->
          <div class="upload-section">
            <div class="upload-header">
              <span class="upload-label">2. 箱件清单 <span class="optional">(可选)</span></span>
              <span class="upload-tip">包含箱号、包装方式、尺寸、重量等信息</span>
            </div>
            <div class="upload-row">
              <el-upload
                ref="containerListUploadRef"
                :auto-upload="false"
                :show-file-list="false"
                :limit="1"
                accept=".xlsx,.xls"
                @change="handleContainerListSelect"
              >
                <el-button type="success" :icon="Upload">选择箱件清单Excel</el-button>
              </el-upload>
              <div class="file-info" :class="{ 'has-file': selectedFiles.containerList }">
                <template v-if="selectedFiles.containerList">
                  <el-icon><Document /></el-icon>
                  <span class="file-name">{{ selectedFiles.containerList.name }}</span>
                  <el-button type="danger" link size="small" @click.stop="clearContainerList">
                    <el-icon><Close /></el-icon>
                  </el-button>
                </template>
                <span v-else class="no-file">未选择文件</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Import Options -->
        <div class="import-options">
          <el-checkbox v-model="importOptions.ignoreStrikethrough">
            忽略删除线物料/箱件
            <el-tooltip content="勾选后，Excel中带有删除线格式的物料和箱件将被跳过不导入" placement="top">
              <el-icon style="margin-left: 4px; color: #909399;"><QuestionFilled /></el-icon>
            </el-tooltip>
          </el-checkbox>
        </div>

        <div v-if="previewProgress.show" class="import-progress">
          <el-progress
            :percentage="previewProgress.percentage"
            :status="previewProgress.status"
          />
          <p class="progress-text">{{ previewProgress.text }}</p>
        </div>
      </template>

      <!-- Step 2: Preview -->
      <template v-if="currentStep === 'preview'">
        <div class="preview-section">
          <!-- Summary -->
          <el-alert
            type="success"
            :closable="false"
            show-icon
            style="margin-bottom: 16px;"
          >
            <template #title>
              <span>数据预览</span>
            </template>
            <template #default>
              <div class="summary-content">
                <span>项目: <strong>{{ previewData.projects?.join(', ') || '-' }}</strong></span>
                <span style="margin-left: 24px;">箱件数量: <strong>{{ formatNumber(previewData.total_containers) }}</strong></span>
                <span style="margin-left: 24px;">
                  唯一物料:
                  <el-button
                    type="primary"
                    link
                    @click="showMaterialsDialog = true"
                    style="padding: 0; font-weight: bold;"
                  >
                    {{ formatNumber(previewData.unique_materials) }} 种
                    <el-icon style="margin-left: 2px;"><View /></el-icon>
                  </el-button>
                </span>
                <span style="margin-left: 24px;">分配记录: <strong>{{ formatNumber(previewData.total_materials) }}</strong> 条</span>
                <span v-if="previewData.strikethrough_filtered > 0" style="margin-left: 24px; color: #E6A23C;">
                  已过滤删除线: <strong>{{ formatNumber(previewData.strikethrough_filtered) }}</strong> 行
                </span>
                <span v-if="previewData.skipped_rows_no_order > 0" style="margin-left: 24px; color: #F56C6C;">
                  跳过无制造令: <strong>{{ formatNumber(previewData.skipped_rows_no_order) }}</strong> 行
                </span>
              </div>
            </template>
          </el-alert>

          <!-- Container Table -->
          <el-table
            :data="previewData.containers"
            stripe
            border
            max-height="400"
            style="width: 100%"
          >
            <el-table-column type="expand">
              <template #default="{ row }">
                <div class="material-expand">
                  <h4>箱内物料 ({{ row.material_count }} 项)</h4>
                  <el-table :data="row.materials" size="small" border>
                    <el-table-column prop="material_code" label="零件图号" width="140" />
                    <el-table-column prop="component_drawing" label="组件图号" width="140">
                      <template #default="{ row: material }">
                        {{ material.component_drawing || '-' }}
                      </template>
                    </el-table-column>
                    <el-table-column prop="description" label="品名规格" min-width="180" />
                    <el-table-column prop="quantity" label="数量" width="80" align="right" />
                  </el-table>
                </div>
              </template>
            </el-table-column>
            <el-table-column prop="sequence_number" label="序号" width="55" align="center" />
            <el-table-column prop="container_code" label="箱号" width="100" />
            <el-table-column prop="container_name" label="箱名称" min-width="120">
              <template #default="{ row }">
                {{ row.container_name || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="packing_drawing" label="装箱图图号" width="120">
              <template #default="{ row }">
                {{ row.packing_drawing || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="packaging_supplier" label="包装供方" width="100">
              <template #default="{ row }">
                {{ row.packaging_supplier || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="packaging_method" label="包装方式" width="90">
              <template #default="{ row }">
                {{ row.packaging_method || '-' }}
              </template>
            </el-table-column>
            <el-table-column label="尺寸(长*宽*高)cm" width="140">
              <template #default="{ row }">
                <span v-if="row.length || row.width || row.height">
                  {{ row.length || '-' }} x {{ row.width || '-' }} x {{ row.height || '-' }}
                </span>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column prop="net_weight" label="净重(kg)" width="85" align="right">
              <template #default="{ row }">
                {{ row.net_weight || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="gross_weight" label="毛重(kg)" width="85" align="right">
              <template #default="{ row }">
                {{ row.gross_weight || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="material_count" label="物料数" width="70" align="center">
              <template #default="{ row }">
                <el-tag type="primary" size="small">{{ row.material_count }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="total_quantity" label="总数量" width="75" align="right" />
          </el-table>
        </div>

        <div v-if="importProgress.show" class="import-progress">
          <el-progress
            :percentage="importProgress.percentage"
            :status="importProgress.status"
          />
          <p class="progress-text">{{ importProgress.text }}</p>
        </div>
      </template>

      <!-- Step 3: Result -->
      <template v-if="currentStep === 'result'">
        <div v-if="importResult" class="import-result">
          <el-alert
            :title="importResult.success ? '导入成功' : '导入失败'"
            :type="importResult.success ? 'success' : 'error'"
            :description="importResult.message"
            show-icon
            :closable="false"
          />

          <div v-if="importResult.errors && importResult.errors.length > 0" class="error-details">
            <h4>错误详情：</h4>
            <ul>
              <li v-for="(error, index) in importResult.errors" :key="index">
                {{ error }}
              </li>
            </ul>
          </div>
        </div>
      </template>
    </div>

    <template #footer>
      <span class="dialog-footer">
        <!-- Step 1: Select Files -->
        <template v-if="currentStep === 'select'">
          <el-button @click="handleClose">取消</el-button>
          <el-button
            type="primary"
            :loading="previewing"
            :disabled="!selectedFiles.packingList || previewing"
            @click="handlePreview"
          >
            {{ previewing ? '分析中...' : '预览导入' }}
          </el-button>
        </template>

        <!-- Step 2: Preview -->
        <template v-if="currentStep === 'preview'">
          <el-button @click="handleBackToSelect">返回</el-button>
          <el-button
            type="primary"
            :loading="importing"
            :disabled="importing"
            @click="handleConfirmImport"
          >
            {{ importing ? '导入中...' : '确认导入' }}
          </el-button>
        </template>

        <!-- Step 3: Result -->
        <template v-if="currentStep === 'result'">
          <template v-if="importResult && importResult.success">
            <el-button type="warning" @click="handleReUpload">重新上传</el-button>
            <el-button type="primary" @click="handleConfirm">确认</el-button>
          </template>
          <template v-else>
            <el-button @click="handleBackToSelect">返回选择</el-button>
            <el-button type="primary" @click="handleClose">关闭</el-button>
          </template>
        </template>
      </span>
    </template>
  </el-dialog>

  <!-- Unique Materials Dialog -->
  <el-dialog
    v-model="showMaterialsDialog"
    title="唯一物料列表"
    width="1000px"
    :append-to-body="true"
    destroy-on-close
  >
    <div class="materials-dialog-content">
      <!-- Search Bar -->
      <div class="materials-search-bar">
        <el-input
          v-model="materialSearchQuery"
          placeholder="搜索零件图号、组件图号、品名规格、备注..."
          clearable
          :prefix-icon="Search"
          style="width: 400px;"
          @clear="materialSearchQuery = ''"
        />
        <span class="materials-count">
          显示 {{ filteredMaterialsList.length }} / {{ previewData.unique_materials_list?.length || 0 }} 个物料
        </span>
      </div>

      <!-- Materials Table -->
      <el-table
        :data="filteredMaterialsList"
        stripe
        border
        max-height="500"
        style="width: 100%"
      >
        <el-table-column type="index" label="序号" width="60" align="center" />
        <el-table-column prop="part_drawing" label="零件图号" width="140">
          <template #default="{ row }">
            <span :class="{ 'empty-value': !row.part_drawing }">
              {{ row.part_drawing || '-' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="component_drawing" label="组件图号" width="150">
          <template #default="{ row }">
            <span :class="{ 'empty-value': !row.component_drawing }">
              {{ row.component_drawing || '-' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="品名规格" min-width="200">
          <template #default="{ row }">
            <span :class="{ 'empty-value': !row.description }">
              {{ row.description || '-' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="notes" label="备注" min-width="180">
          <template #default="{ row }">
            <span :class="{ 'empty-value': !row.notes, 'notes-highlight': row.notes }">
              {{ row.notes || '-' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="total_quantity" label="总数量" width="90" align="right">
          <template #default="{ row }">
            <span class="quantity-value">{{ formatNumber(row.total_quantity) }}</span>
          </template>
        </el-table-column>
      </el-table>

      <!-- Info Alert -->
      <el-alert
        type="info"
        :closable="false"
        show-icon
        style="margin-top: 16px;"
      >
        <template #default>
          物料唯一性规则: 零件图号 + 组件图号 + 品名规格 + 备注 组合。相同零件图号和组件图号但品名规格或备注不同的物料会被视为不同物料。
        </template>
      </el-alert>
    </div>

    <template #footer>
      <el-button :icon="Download" @click="handleExportMaterials">导出Excel</el-button>
      <el-button :icon="CopyDocument" @click="handleCopyUniqueKeys">复制唯一标识</el-button>
      <el-button type="primary" @click="showMaterialsDialog = false">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Upload, QuestionFilled, Document, Close, Search, View, Download, CopyDocument } from '@element-plus/icons-vue'
import { packingPlanApi } from '@/services/packing-plans'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue', 'success'])

// Reactive state
const packingListUploadRef = ref()
const containerListUploadRef = ref()
const selectedFiles = ref({
  packingList: null,
  containerList: null
})
const currentStep = ref('select') // select | preview | result
const previewing = ref(false)
const importing = ref(false)
const previewProgress = ref({
  show: false,
  percentage: 0,
  status: '',
  text: ''
})
const importProgress = ref({
  show: false,
  percentage: 0,
  status: '',
  text: ''
})
const previewData = ref({
  containers: [],
  total_containers: 0,
  total_materials: 0,
  projects: [],
  debug_info: null
})
const importResult = ref(null)
const showInstructions = ref(false)
const importOptions = ref({
  ignoreStrikethrough: true  // 默认忽略删除线物料
})

// Unique materials dialog state
const showMaterialsDialog = ref(false)
const materialSearchQuery = ref('')

const visible = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value)
})

const dialogTitle = computed(() => {
  switch (currentStep.value) {
    case 'select':
      return '导入装箱方案 - 选择文件'
    case 'preview':
      return '导入装箱方案 - 数据预览'
    case 'result':
      return '导入装箱方案 - 导入结果'
    default:
      return '导入装箱方案'
  }
})

// Filtered materials list for search
const filteredMaterialsList = computed(() => {
  const list = previewData.value.unique_materials_list || []
  if (!materialSearchQuery.value) return list
  const query = materialSearchQuery.value.toLowerCase()
  return list.filter(m =>
    (m.part_drawing && m.part_drawing.toLowerCase().includes(query)) ||
    (m.component_drawing && m.component_drawing.toLowerCase().includes(query)) ||
    (m.description && m.description.toLowerCase().includes(query)) ||
    (m.notes && m.notes.toLowerCase().includes(query))
  )
})

// Format number with locale separators
const formatNumber = (num) => {
  if (num === null || num === undefined) return '0'
  return num.toLocaleString('zh-CN')
}

// Export unique materials to Excel (CSV format)
const handleExportMaterials = () => {
  const list = previewData.value.unique_materials_list || []
  if (list.length === 0) {
    ElMessage.warning('没有可导出的物料数据')
    return
  }

  // Create CSV content with BOM for Excel UTF-8 compatibility
  const BOM = '\uFEFF'
  const headers = ['序号', '零件图号', '组件图号', '品名规格', '备注', '总数量', '唯一标识']

  const rows = list.map((m, index) => {
    // Generate unique key: 组件图号-零件图号-品名规格-备注内容
    // 与复制功能格式保持一致，空字段保留分隔符
    const uniqueKey = [
      m.component_drawing || '',
      m.part_drawing || '',
      m.description || '',
      m.notes || ''
    ].join('-')

    return [
      index + 1,
      escapeCsvField(m.part_drawing || ''),
      escapeCsvField(m.component_drawing || ''),
      escapeCsvField(m.description || ''),
      escapeCsvField(m.notes || ''),
      m.total_quantity || 0,
      escapeCsvField(uniqueKey)
    ].join(',')
  })

  const csvContent = BOM + headers.join(',') + '\n' + rows.join('\n')

  // Create and download file
  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8' })
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `唯一物料清单_${new Date().toISOString().slice(0, 10)}.csv`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  window.URL.revokeObjectURL(url)

  ElMessage.success(`已导出 ${list.length} 个物料`)
}

// Escape CSV field to handle special characters
const escapeCsvField = (value) => {
  if (value === null || value === undefined) return ''
  const str = String(value)
  // If contains comma, quote, or newline, wrap in quotes and escape quotes
  if (str.includes(',') || str.includes('"') || str.includes('\n') || str.includes('\r')) {
    return '"' + str.replace(/"/g, '""') + '"'
  }
  return str
}

// Copy unique material keys to clipboard for matching with Excel
const handleCopyUniqueKeys = async () => {
  const list = previewData.value.unique_materials_list || []
  if (list.length === 0) {
    ElMessage.warning('没有可复制的物料数据')
    return
  }

  // Generate concatenated strings: 组件图号-零件图号-品名规格-备注内容
  // Format matches Excel formula result
  const lines = list.map(m => {
    const parts = [
      m.component_drawing || '',
      m.part_drawing || '',
      m.description || '',
      m.notes || ''
    ]
    return parts.join('-')
  })

  const content = lines.join('\n')

  try {
    await navigator.clipboard.writeText(content)
    ElMessage.success(`已复制 ${list.length} 个物料的唯一标识到剪贴板`)
  } catch (err) {
    // Fallback for older browsers
    const textArea = document.createElement('textarea')
    textArea.value = content
    textArea.style.position = 'fixed'
    textArea.style.left = '-9999px'
    document.body.appendChild(textArea)
    textArea.select()
    try {
      document.execCommand('copy')
      ElMessage.success(`已复制 ${list.length} 个物料的唯一标识到剪贴板`)
    } catch (e) {
      ElMessage.error('复制失败，请手动复制')
      console.error('Copy failed:', e)
    }
    document.body.removeChild(textArea)
  }
}

// Show box code matching info as a popup dialog
const showBoxCodeMatchingInfo = (debugInfo) => {
  if (!debugInfo) return

  // Check if container list was provided (has box codes)
  const hasContainerList = debugInfo.container_list_box_codes?.length > 0
  if (!hasContainerList) return

  // Check if no matches at all - show warning
  if (debugInfo.matched_count === 0) {
    const packingSamples = debugInfo.packing_list_box_codes?.slice(0, 3).join(', ') || '-'
    const containerSamples = debugInfo.container_list_box_codes?.slice(0, 3).join(', ') || '-'

    ElMessageBox.alert(
      `<div style="line-height: 1.8;">
        <p style="margin: 0 0 12px 0; color: #E6A23C; font-weight: 600;">装箱清单和箱件清单的箱号不匹配，箱件属性无法关联！</p>
        <p style="margin: 0 0 4px 0; font-size: 13px; color: #606266;">装箱清单箱号(示例): <span style="color: #409EFF;">${packingSamples}</span></p>
        <p style="margin: 0; font-size: 13px; color: #606266;">箱件清单箱号(示例): <span style="color: #409EFF;">${containerSamples}</span></p>
      </div>`,
      '箱号匹配警告',
      {
        dangerouslyUseHTMLString: true,
        type: 'warning',
        confirmButtonText: '知道了'
      }
    )
  } else if (debugInfo.matched_count > 0) {
    // Show info about matching results
    let message = `<div style="line-height: 1.8;">
      <p style="margin: 0 0 8px 0; font-size: 14px;">
        <span style="color: #67C23A; font-weight: 600;">${debugInfo.matched_count}</span> 个箱号成功匹配
      </p>`

    if (debugInfo.unmatched_packing_count > 0) {
      message += `<p style="margin: 0; font-size: 13px; color: #E6A23C;">
        ${debugInfo.unmatched_packing_count} 个箱号未找到箱件信息
      </p>`
    }

    message += `</div>`

    ElMessageBox.alert(
      message,
      '箱号匹配结果',
      {
        dangerouslyUseHTMLString: true,
        type: 'info',
        confirmButtonText: '确定'
      }
    )
  }
}

// Methods
const handlePackingListSelect = (file) => {
  selectedFiles.value.packingList = file.raw
  importResult.value = null
}

const handleContainerListSelect = (file) => {
  selectedFiles.value.containerList = file.raw
  importResult.value = null
}

const clearPackingList = () => {
  selectedFiles.value.packingList = null
  if (packingListUploadRef.value) {
    packingListUploadRef.value.clearFiles()
  }
}

const clearContainerList = () => {
  selectedFiles.value.containerList = null
  if (containerListUploadRef.value) {
    containerListUploadRef.value.clearFiles()
  }
}

const resetDialog = () => {
  selectedFiles.value = {
    packingList: null,
    containerList: null
  }
  currentStep.value = 'select'
  previewing.value = false
  importing.value = false
  previewProgress.value = {
    show: false,
    percentage: 0,
    status: '',
    text: ''
  }
  importProgress.value = {
    show: false,
    percentage: 0,
    status: '',
    text: ''
  }
  previewData.value = {
    containers: [],
    total_containers: 0,
    total_materials: 0,
    projects: [],
    debug_info: null
  }
  importResult.value = null
  showInstructions.value = false
  importOptions.value = {
    ignoreStrikethrough: true
  }
  // Reset materials dialog state
  showMaterialsDialog.value = false
  materialSearchQuery.value = ''
  if (packingListUploadRef.value) {
    packingListUploadRef.value.clearFiles()
  }
  if (containerListUploadRef.value) {
    containerListUploadRef.value.clearFiles()
  }
}

const handleClose = () => {
  visible.value = false
  resetDialog()
}

const handleConfirm = () => {
  visible.value = false
  resetDialog()
}

const handleReUpload = () => {
  resetDialog()
}

const handleBackToSelect = () => {
  currentStep.value = 'select'
  previewProgress.value = { show: false, percentage: 0, status: '', text: '' }
  importProgress.value = { show: false, percentage: 0, status: '', text: '' }
}

// Preview Excel files
const handlePreview = async () => {
  if (!selectedFiles.value.packingList) {
    ElMessage.warning('请先选择装箱清单Excel文件')
    return
  }

  previewing.value = true
  previewProgress.value = {
    show: true,
    percentage: 0,
    status: '',
    text: '正在上传文件...'
  }

  try {
    // Simulate progress
    const progressInterval = setInterval(() => {
      if (previewProgress.value.percentage < 90) {
        previewProgress.value.percentage += 10
      }
    }, 100)

    const formData = new FormData()
    formData.append('packing_list_file', selectedFiles.value.packingList)

    if (selectedFiles.value.containerList) {
      formData.append('container_list_file', selectedFiles.value.containerList)
      previewProgress.value.text = '正在分析装箱清单和箱件清单...'
    } else {
      previewProgress.value.text = '正在分析装箱清单...'
    }

    // 添加忽略删除线选项
    formData.append('ignore_strikethrough', importOptions.value.ignoreStrikethrough ? 'true' : 'false')

    const response = await packingPlanApi.previewPackingPlan(formData)

    clearInterval(progressInterval)
    previewProgress.value.percentage = 100
    previewProgress.value.status = 'success'
    previewProgress.value.text = '分析完成'

    // Store preview data and switch to preview step
    setTimeout(() => {
      previewData.value = response.data
      currentStep.value = 'preview'
      previewProgress.value.show = false

      // Show box code matching info as a popup dialog
      nextTick(() => {
        showBoxCodeMatchingInfo(response.data.debug_info)
      })
    }, 500)

  } catch (error) {
    console.error('预览失败:', error)

    previewProgress.value.percentage = 100
    previewProgress.value.status = 'exception'
    previewProgress.value.text = '预览失败'

    setTimeout(() => {
      let errorMessage = '预览失败'
      if (error.response?.status === 400) {
        errorMessage = error.response.data?.detail || 'Excel文件格式无效'
      } else if (error.response?.status === 500) {
        errorMessage = '服务器预览处理错误'
      } else {
        errorMessage = error.response?.data?.detail || error.message || '未知错误'
      }
      ElMessage.error(errorMessage)
      previewProgress.value.show = false
    }, 500)
  } finally {
    previewing.value = false
  }
}

// Confirm and execute import
const handleConfirmImport = async () => {
  const importStartTime = Date.now() // Record start time

  importing.value = true
  importProgress.value = {
    show: true,
    percentage: 0,
    status: '',
    text: '开始导入...'
  }

  try {
    // Simulate progress
    const progressInterval = setInterval(() => {
      if (importProgress.value.percentage < 90) {
        importProgress.value.percentage += 10
      }
    }, 100)

    const formData = new FormData()
    formData.append('packing_list_file', selectedFiles.value.packingList)

    if (selectedFiles.value.containerList) {
      formData.append('container_list_file', selectedFiles.value.containerList)
      importProgress.value.text = '正在导入装箱清单和箱件清单...'
    } else {
      importProgress.value.text = '正在导入装箱清单...'
    }

    // 添加忽略删除线选项
    formData.append('ignore_strikethrough', importOptions.value.ignoreStrikethrough ? 'true' : 'false')

    const response = await packingPlanApi.importPackingPlan(formData)

    clearInterval(progressInterval)
    importProgress.value.percentage = 100
    importProgress.value.status = 'success'
    importProgress.value.text = '导入完成'

    // Show result
    setTimeout(() => {
      const elapsedTime = ((Date.now() - importStartTime) / 1000).toFixed(1) // Calculate elapsed time in seconds

      const successCount = response.data.success_count || response.data.success || 0
      const failedCount = response.data.failed_count || response.data.failed || 0
      const containerCount = response.data.container_count || 0
      const materialCount = response.data.material_count || 0
      const containerUpdatedCount = response.data.container_updated_count || 0
      const uniqueMaterials = response.data.unique_materials || 0
      const assignmentsCreated = response.data.assignments_created || 0

      // 获取预览时的数据用于对比
      const previewUniqueMaterials = previewData.value.unique_materials || 0
      const previewAssignments = previewData.value.total_materials || 0

      let message = `成功导入装箱方案 (用时 ${elapsedTime}s)`
      if (uniqueMaterials > 0) {
        message += `，唯一物料 ${uniqueMaterials} 种`
      }
      if (assignmentsCreated > 0) {
        message += `，分配记录 ${assignmentsCreated} 条`
      }
      if (containerCount > 0) {
        message += `，新建箱件 ${containerCount} 个`
      }
      if (containerUpdatedCount > 0) {
        message += `，更新箱件属性 ${containerUpdatedCount} 个`
      }
      if (failedCount > 0) {
        message += `，失败 ${failedCount} 条`
      }

      // 数据对比验证
      const comparisonErrors = []
      if (previewUniqueMaterials > 0 && uniqueMaterials !== previewUniqueMaterials) {
        comparisonErrors.push(`[数据对比] 唯一物料: 预览 ${previewUniqueMaterials} 种, 导入 ${uniqueMaterials} 种`)
      }
      if (previewAssignments > 0 && assignmentsCreated !== previewAssignments) {
        comparisonErrors.push(`[数据对比] 分配记录: 预览 ${previewAssignments} 条, 导入 ${assignmentsCreated} 条`)
      }

      importResult.value = {
        success: true,
        message: message,
        errors: comparisonErrors.length > 0 ? comparisonErrors : (response.data.errors || []),
        hasDataMismatch: comparisonErrors.length > 0
      }

      currentStep.value = 'result'

      if (successCount > 0 || materialCount > 0 || containerCount > 0 || assignmentsCreated > 0) {
        emit('success')
      }
    }, 500)

  } catch (error) {
    console.error('导入失败:', error)

    importProgress.value.percentage = 100
    importProgress.value.status = 'exception'
    importProgress.value.text = '导入失败'

    setTimeout(() => {
      let errorMessage = '导入失败'
      let errorDetails = []

      if (error.response?.status === 400) {
        errorMessage = `导入失败: ${error.response.status}: ${error.response.data?.detail || '无效的Excel文件格式或缺少必要列'}`
        errorDetails = [
          '常见原因：',
          '* Excel文件格式不正确',
          '* 文件包含无效的数据',
          '* 数据库连接问题',
          '* 服务器处理超时',
          '请检查Excel文件格式和数据的完整性。'
        ]
      } else if (error.response?.status === 500) {
        errorMessage = '服务器内部错误'
        errorDetails = [
          '服务器处理请求时发生错误',
          '请联系系统管理员或稍后重试'
        ]
      } else {
        errorMessage = error.response?.data?.detail || error.message || '未知错误'
        errorDetails = error.response?.data?.errors || []
      }

      importResult.value = {
        success: false,
        message: errorMessage,
        errors: errorDetails
      }

      currentStep.value = 'result'
    }, 500)
  } finally {
    importing.value = false
  }
}

// Watch for dialog visibility changes
watch(() => props.modelValue, (newValue) => {
  if (!newValue) {
    resetDialog()
  }
})
</script>

<style scoped>
.import-content {
  padding: 20px 0;
}

.help-button-area {
  margin-bottom: 16px;
  text-align: left;
}

.instructions-content {
  line-height: 1.6;
}

.instructions-content p {
  margin: 6px 0;
}

.upload-sections {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin-bottom: 20px;
}

.upload-section {
  padding: 16px;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  background: #fafafa;
}

.upload-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.upload-label {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.upload-tip {
  font-size: 12px;
  color: #909399;
}

.upload-row {
  display: flex;
  align-items: center;
  gap: 16px;
}

.required {
  color: #f56c6c;
  font-weight: normal;
}

.optional {
  color: #909399;
  font-weight: normal;
}

.file-info {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #f5f7fa;
  border: 1px dashed #dcdfe6;
  border-radius: 4px;
  color: #909399;
  font-size: 13px;
  min-height: 32px;
}

.file-info.has-file {
  background: #f0f9ff;
  border: 1px solid #b3e5fc;
  color: #0277bd;
}

.file-info .file-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-info .no-file {
  color: #c0c4cc;
}

.import-progress {
  margin: 20px 0;
}

.progress-text {
  text-align: center;
  margin-top: 10px;
  font-size: 14px;
  color: #606266;
}

/* Preview section */
.preview-section {
  margin-bottom: 20px;
}

.summary-content {
  font-size: 14px;
}

.material-expand {
  padding: 16px;
  background: #f5f7fa;
}

.material-expand h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #606266;
}

/* Result section */
.import-result {
  margin-top: 20px;
}

.error-details {
  margin-top: 15px;
  padding: 15px;
  background: #fef0f0;
  border-radius: 6px;
}

.error-details h4 {
  margin: 0 0 10px 0;
  color: #f56c6c;
  font-size: 14px;
}

.error-details ul {
  margin: 0;
  padding-left: 20px;
}

.error-details li {
  color: #f56c6c;
  font-size: 13px;
  margin-bottom: 5px;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

/* Unique Materials Dialog */
.materials-dialog-content {
  padding: 0;
}

.materials-search-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #ebeef5;
}

.materials-count {
  font-size: 13px;
  color: #606266;
}

.empty-value {
  color: #c0c4cc;
}

.notes-highlight {
  color: #e6a23c;
  font-weight: 500;
}

.quantity-value {
  font-weight: 600;
  color: #409eff;
}
</style>
