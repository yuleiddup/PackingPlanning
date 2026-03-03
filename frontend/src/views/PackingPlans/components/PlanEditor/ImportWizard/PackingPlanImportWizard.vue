<template>
  <el-dialog
    v-model="visible"
    :title="dialogTitle"
    width="1000px"
    :close-on-click-modal="false"
    @close="handleClose"
    class="import-wizard-dialog"
  >
    <!-- 步骤指示器 -->
    <el-steps :active="currentStep" finish-status="success" class="import-steps">
      <el-step title="选择文件" />
      <el-step title="列映射" />
      <el-step title="数据验证" />
      <el-step title="配置导入" />
    </el-steps>

    <!-- 步骤内容 -->
    <div class="step-content">
      <!-- 步骤1: 文件上传和导入类型选择 -->
      <div v-if="currentStep === 0" class="upload-step">
        <!-- 导入类型选择 -->
        <el-alert
          title="请选择导入类型"
          type="info"
          :closable="false"
          class="step-alert"
        />

        <el-radio-group v-model="importType" class="import-type-selector">
          <el-radio value="packing_list" class="type-option">
            <div class="type-content">
              <div class="type-header">
                <strong>📋 装箱清单</strong>
                <el-tag size="small" type="success">推荐</el-tag>
              </div>
              <span class="type-desc">创建完整装箱方案（项目、方案、容器、物料、分配）</span>
            </div>
          </el-radio>

          <el-radio value="container_list" class="type-option">
            <div class="type-content">
              <div class="type-header">
                <strong>📦 箱件清单</strong>
              </div>
              <span class="type-desc">更新容器详细属性（尺寸、重量、包装方式）</span>
            </div>
          </el-radio>

          <el-radio value="materials_only" class="type-option">
            <div class="type-content">
              <div class="type-header">
                <strong>🎯 物料清单</strong>
              </div>
              <span class="type-desc">只导入物料信息（不创建容器和分配）</span>
            </div>
          </el-radio>

          <el-radio value="full_import" class="type-option">
            <div class="type-content">
              <div class="type-header">
                <strong>🔗 完整导入</strong>
              </div>
              <span class="type-desc">装箱清单 + 箱件清单组合导入（两个文件）</span>
            </div>
          </el-radio>
        </el-radio-group>

        <!-- 文件上传 -->
        <div class="file-upload-section">
          <el-upload
            v-if="importType !== 'full_import'"
            drag
            :auto-upload="false"
            :on-change="handleFileSelect"
            :file-list="fileList"
            accept=".xlsx,.xls"
            :limit="1"
            class="upload-area"
          >
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div class="el-upload__text">
              拖拽Excel文件到此处，或<em>点击上传</em>
            </div>
            <template #tip>
              <div class="el-upload__tip">
                支持 .xlsx 和 .xls 格式，建议文件大小不超过10MB
              </div>
            </template>
          </el-upload>

          <!-- 完整导入需要两个文件 -->
          <div v-else class="dual-upload">
            <div class="upload-item">
              <label class="upload-label">
                装箱清单
                <el-tag type="danger" size="small">必需</el-tag>
              </label>
              <el-upload
                :auto-upload="false"
                :on-change="(file) => handleFileSelect(file, 'packing')"
                :file-list="packingFileList"
                accept=".xlsx,.xls"
                :limit="1"
              >
                <el-button type="primary" :icon="Upload">选择文件</el-button>
              </el-upload>
            </div>

            <div class="upload-item">
              <label class="upload-label">
                箱件清单
                <el-tag type="info" size="small">可选</el-tag>
              </label>
              <el-upload
                :auto-upload="false"
                :on-change="(file) => handleFileSelect(file, 'container')"
                :file-list="containerFileList"
                accept=".xlsx,.xls"
                :limit="1"
              >
                <el-button :icon="Upload">选择文件</el-button>
              </el-upload>
            </div>
          </div>
        </div>

        <!-- 文件检测结果 -->
        <div v-if="fileDetected" class="file-detection">
          <el-alert :type="detectionStatus" :closable="false">
            <template #title>
              <div class="detection-result">
                <span><strong>检测到:</strong> {{ detectionResult.type_label }}</span>
                <span><strong>总行数:</strong> {{ detectionResult.total_rows }}</span>
                <span v-if="detectionResult.sheet_count"><strong>Sheet数量:</strong> {{ detectionResult.sheet_count }}</span>
              </div>
            </template>
          </el-alert>
        </div>

        <!-- 模板下载 -->
        <div class="template-download">
          <el-divider />
          <div class="template-links">
            <span class="template-hint">没有Excel文件？</span>
            <el-link
              type="primary"
              :icon="Download"
              @click="handleDownloadTemplate('packing_list')"
            >
              下载装箱清单模板
            </el-link>
            <el-link
              type="primary"
              :icon="Download"
              @click="handleDownloadTemplate('container_list')"
            >
              下载箱件清单模板
            </el-link>
          </div>
        </div>
      </div>

      <!-- 步骤2: 列映射 -->
      <div v-if="currentStep === 1" class="mapping-step">
        <ColumnMappingStep
          :excel-columns="excelColumns"
          :sample-data="sampleData"
          :import-type="importType"
          @update:mappings="handleMappingChanged"
        />
      </div>

      <!-- 步骤3: 数据验证 -->
      <div v-if="currentStep === 2" class="validation-step">
        <DataValidationStep
          :validation-data="validationData"
          :import-type="importType"
          @update:can-proceed="handleValidationCanProceed"
        />
      </div>

      <!-- 步骤4: 配置导入 -->
      <div v-if="currentStep === 3" class="config-step">
        <ImportConfigStep
          :import-type="importType"
          :data-count="validationData.length"
          @update:config="handleConfigChanged"
          @update:is-valid="handleConfigValid"
        />
      </div>
    </div>

    <!-- 对话框底部按钮 -->
    <template #footer>
      <div class="dialog-footer">
        <div class="step-navigation">
          <el-button
            v-if="currentStep > 0"
            @click="prevStep"
            :icon="ArrowLeft"
          >
            上一步
          </el-button>
          <el-button
            v-if="currentStep < 3"
            type="primary"
            @click="nextStep"
            :disabled="!canProceed"
            :icon="ArrowRight"
          >
            下一步
          </el-button>
          <el-button
            v-if="currentStep === 3"
            type="primary"
            @click="confirmImport"
            :loading="importing"
            :disabled="!canImport"
            :icon="Upload"
          >
            开始导入
          </el-button>
        </div>
        <el-button @click="handleClose">取消</el-button>
      </div>
    </template>

    <!-- 导入进度对话框 -->
    <ImportProgressDialog
      v-model:visible="showProgressDialog"
      :progress="importProgress"
      :current-row="currentRow"
      :total-rows="totalRows"
      :status="importStatus"
      :error-message="importErrorMessage"
      @cancel="cancelImport"
    />
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  UploadFilled,
  Upload,
  Download,
  ArrowLeft,
  ArrowRight
} from '@element-plus/icons-vue'
import ColumnMappingStep from './ColumnMappingStep.vue'
import DataValidationStep from './DataValidationStep.vue'
import ImportConfigStep from './ImportConfigStep.vue'
import ImportProgressDialog from './ImportProgressDialog.vue'
import { parseExcelFile, validateExcelFile, downloadTemplate } from '@/services/excelService'
import { smartColumnMapping } from '@/services/columnMappingService'
import { executeImport } from '@/services/packingPlanImportService'

// Props
const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  }
})

// Emits
const emit = defineEmits(['update:modelValue', 'import-success'])

// Reactive state
const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
})

// 步骤控制
const currentStep = ref(0)

// 导入类型
const importType = ref('packing_list')

// 文件状态
const fileList = ref([])
const packingFileList = ref([])
const containerFileList = ref([])
const fileDetected = ref(false)
const detectionResult = ref({})
const detectionStatus = ref('info')

// Excel数据
const excelColumns = ref([])
const sampleData = ref([])
const validationData = ref([])

// 列映射
const columnMappings = ref({})

// 数据验证
const canProceedValidation = ref(false)

// 导入配置
const importConfig = ref({})
const configValid = ref(false)

// 导入进度
const importing = ref(false)
const showProgressDialog = ref(false)
const importProgress = ref(0)
const currentRow = ref(0)
const totalRows = ref(0)
const importStatus = ref('processing')
const importErrorMessage = ref('')

// Computed
const dialogTitle = computed(() => {
  const titles = [
    '导入装箱方案 - 步骤1: 选择文件',
    '导入装箱方案 - 步骤2: 列映射',
    '导入装箱方案 - 步骤3: 数据验证',
    '导入装箱方案 - 步骤4: 配置导入'
  ]
  return titles[currentStep.value] || '导入装箱方案'
})

const canProceed = computed(() => {
  switch (currentStep.value) {
    case 0:
      // 步骤1: 需要有文件
      if (importType.value === 'full_import') {
        return packingFileList.value.length > 0
      }
      return fileList.value.length > 0

    case 1:
      // 步骤2: 需要完成列映射
      return Object.keys(columnMappings.value).length > 0

    case 2:
      // 步骤3: 数据验证通过
      return canProceedValidation.value

    default:
      return true
  }
})

const canImport = computed(() => {
  if (importing.value) return false

  // 需要配置有效
  return configValid.value && validationData.value.length > 0
})

// Methods
const handleFileSelect = async (file, type = 'single') => {
  console.log('📁 [导入向导] 文件选择:', file.name, type)

  // 验证文件
  const validation = validateExcelFile(file.raw)
  if (!validation.valid) {
    ElMessage.error(validation.message)
    return
  }

  if (type === 'single') {
    fileList.value = [file]
  } else if (type === 'packing') {
    packingFileList.value = [file]
  } else if (type === 'container') {
    containerFileList.value = [file]
  }

  // 解析并检测文件
  try {
    const { columns, data, totalRows } = await parseExcelFile(file.raw)

    detectionResult.value = {
      type_label: importType.value,
      total_rows: totalRows,
      sheet_count: 1,
      success: true
    }
    fileDetected.value = true
    detectionStatus.value = 'success'

    ElMessage.success({
      message: `文件解析成功: ${totalRows} 行数据`,
      duration: 2000
    })
  } catch (error) {
    console.error('文件解析失败:', error)
    ElMessage.error('文件解析失败: ' + error.message)
    fileDetected.value = false
  }
}

const handleDownloadTemplate = (type) => {
  console.log('📥 [导入向导] 下载模板:', type)
  const fileNames = {
    packing_list: '装箱清单模板.xlsx',
    container_list: '箱件清单模板.xlsx'
  }
  downloadTemplate(type, fileNames[type] || '模板.xlsx')
}

const nextStep = async () => {
  console.log(`➡️ [导入向导] 前进到步骤 ${currentStep.value + 1}`)

  if (currentStep.value === 0) {
    // 从步骤1到步骤2: 解析Excel文件
    await parseExcelForMapping()
  } else if (currentStep.value === 1) {
    // 从步骤2到步骤3: 验证数据
    await validateData()
  }

  currentStep.value++
}

const prevStep = () => {
  console.log(`⬅️ [导入向导] 返回到步骤 ${currentStep.value - 1}`)
  currentStep.value--
}

const parseExcelForMapping = async () => {
  try {
    const file = fileList.value[0] || packingFileList.value[0]
    if (!file) return

    console.log('📊 [导入向导] 解析Excel文件用于列映射')

    const { columns, data } = await parseExcelFile(file.raw)

    excelColumns.value = columns
    sampleData.value = data.slice(0, 5) // 取前5行作为示例

    // 执行智能列映射
    const mappings = smartColumnMapping(columns, sampleData.value, importType.value)
    columnMappings.value = mappings

    ElMessage.success('文件解析成功')
  } catch (error) {
    console.error('Excel解析失败:', error)
    ElMessage.error('Excel解析失败: ' + error.message)
  }
}

const validateData = async () => {
  console.log('✅ [导入向导] 开始数据验证')

  try {
    const file = fileList.value[0] || packingFileList.value[0]
    if (!file) return

    // 重新解析完整数据
    const { data } = await parseExcelFile(file.raw)

    // 使用 transformData 和 validateImportData 服务
    const { validateImportData } = await import('@/services/packingPlanImportService')

    // 转换映射格式
    const mappingsObj = {}
    columnMappings.value.forEach(mapping => {
      if (mapping.targetField) {
        mappingsObj[mapping.excelColumn] = mapping.targetField
      }
    })

    // 转换数据
    const transformedData = data.map((row, index) => {
      const transformedRow = { __rowIndex: index + 2 }
      Object.entries(mappingsObj).forEach(([excelColumn, targetField]) => {
        transformedRow[targetField] = row[excelColumn]
      })
      return transformedRow
    })

    // 验证数据
    const validationResult = await validateImportData(
      transformedData,
      importType.value,
      { options: ['validate_quantity'] }
    )

    validationData.value = validationResult.validatedData
    canProceedValidation.value = validationResult.valid

    if (!validationResult.valid) {
      ElMessage.warning(`发现 ${validationResult.errors.length} 个错误，请检查`)
    } else if (validationResult.warnings.length > 0) {
      ElMessage.info(`发现 ${validationResult.warnings.length} 个警告`)
    } else {
      ElMessage.success('数据验证通过')
    }
  } catch (error) {
    console.error('数据验证失败:', error)
    ElMessage.error('数据验证失败: ' + error.message)
    canProceedValidation.value = false
  }
}

const handleMappingChanged = (mappings) => {
  console.log('🔗 [导入向导] 列映射已更新:', mappings)
  columnMappings.value = mappings
}

const handleValidationCanProceed = (canProceed) => {
  console.log('✅ [导入向导] 验证状态更新:', canProceed)
  canProceedValidation.value = canProceed
}

const handleConfigChanged = (config) => {
  console.log('⚙️ [导入向导] 配置已更改:', config)
  importConfig.value = config
}

const handleConfigValid = (isValid) => {
  console.log('⚙️ [导入向导] 配置有效性:', isValid)
  configValid.value = isValid
}

const confirmImport = async () => {
  console.log('🚀 [导入向导] 开始导入')

  try {
    importing.value = true
    showProgressDialog.value = true
    importStatus.value = 'processing'

    // 获取文件
    const file = fileList.value[0] || packingFileList.value[0]
    if (!file) {
      throw new Error('未选择文件')
    }

    // 转换映射格式为对象
    const mappingsObj = {}
    columnMappings.value.forEach(mapping => {
      if (mapping.targetField) {
        mappingsObj[mapping.excelColumn] = mapping.targetField
      }
    })

    // 调用导入服务
    const result = await executeImport({
      file: file.raw,
      importType: importType.value,
      columnMappings: mappingsObj,
      config: importConfig.value,
      onProgress: (progress) => {
        if (progress.step === 'processing') {
          importProgress.value = Math.round((progress.current / progress.total) * 100)
          currentRow.value = progress.current
          totalRows.value = progress.total
        }
      }
    })

    // 导入成功
    importStatus.value = 'success'
    ElMessage.success({
      message: '导入成功！',
      duration: 3000
    })

    setTimeout(() => {
      showProgressDialog.value = false
      visible.value = false
      emit('import-success', result)
      resetState()
    }, 2000)

  } catch (error) {
    console.error('❌ [导入向导] 导入失败:', error)
    importStatus.value = 'error'
    importErrorMessage.value = error.message || '导入失败，请检查数据'
    ElMessage.error('导入失败: ' + error.message)
  } finally {
    importing.value = false
  }
}

const cancelImport = () => {
  console.log('⛔ [导入向导] 取消导入')
  showProgressDialog.value = false
  importing.value = false
}

const handleClose = () => {
  if (importing.value) {
    ElMessageBox.confirm(
      '导入正在进行中，确定要取消吗？',
      '提示',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    ).then(() => {
      visible.value = false
      resetState()
    }).catch(() => {})
  } else {
    visible.value = false
    resetState()
  }
}

const resetState = () => {
  currentStep.value = 0
  importType.value = 'packing_list'
  fileList.value = []
  packingFileList.value = []
  containerFileList.value = []
  fileDetected.value = false
  excelColumns.value = []
  sampleData.value = []
  validationData.value = []
  columnMappings.value = {}
  canProceedValidation.value = false
  importConfig.value = {}
  configValid.value = false
  importing.value = false
  showProgressDialog.value = false
  importProgress.value = 0
  currentRow.value = 0
  totalRows.value = 0
}

// Watch for import type changes
watch(importType, (newType) => {
  console.log('🔄 [导入向导] 导入类型更改:', newType)
  // 清除文件列表
  fileList.value = []
  packingFileList.value = []
  containerFileList.value = []
  fileDetected.value = false
})
</script>

<style scoped>
.import-wizard-dialog {
  .import-steps {
    margin-bottom: 30px;
  }

  .step-content {
    min-height: 400px;
    padding: 20px 0;
  }

  .step-alert {
    margin-bottom: 20px;
  }
}

/* 导入类型选择器 */
.import-type-selector {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin: 20px 0;

  .type-option {
    width: 100%;
    padding: 16px;
    border: 1px solid #dcdfe6;
    border-radius: 8px;
    transition: all 0.3s;
    cursor: pointer;

    &:hover {
      border-color: #409eff;
      background: #f5f7fa;
    }

    &.is-checked {
      border-color: #409eff;
      background: #ecf5ff;
    }
  }

  .type-content {
    display: flex;
    flex-direction: column;
    gap: 6px;

    .type-header {
      display: flex;
      align-items: center;
      gap: 8px;

      strong {
        font-size: 15px;
      }
    }

    .type-desc {
      font-size: 13px;
      color: #606266;
      padding-left: 2px;
    }
  }
}

/* 文件上传 */
.file-upload-section {
  margin: 20px 0;

  .upload-area {
    :deep(.el-upload-dragger) {
      padding: 40px;
    }

    .el-icon--upload {
      font-size: 48px;
      color: #409eff;
      margin-bottom: 16px;
    }
  }
}

.dual-upload {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;

  .upload-item {
    .upload-label {
      display: block;
      margin-bottom: 12px;
      font-weight: 500;
      font-size: 14px;
    }
  }
}

/* 文件检测结果 */
.file-detection {
  margin: 20px 0;

  .detection-result {
    display: flex;
    gap: 24px;
    font-size: 14px;

    span {
      strong {
        margin-right: 4px;
      }
    }
  }
}

/* 模板下载 */
.template-download {
  margin-top: 20px;

  .template-links {
    display: flex;
    align-items: center;
    gap: 16px;

    .template-hint {
      color: #606266;
      font-size: 14px;
    }
  }
}

/* 对话框底部 */
.dialog-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;

  .step-navigation {
    display: flex;
    gap: 12px;
  }
}
</style>
