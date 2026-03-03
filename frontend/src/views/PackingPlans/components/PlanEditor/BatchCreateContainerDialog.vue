<template>
  <el-dialog
    v-model="dialogVisible"
    title="批量创建容器"
    width="900px"
    :before-close="handleClose"
  >
    <div class="batch-create-container">
      <!-- Box Code Generation Section -->
      <el-divider content-position="left">箱号生成</el-divider>

      <BoxCodeSelector
        ref="boxCodeSelectorRef"
        :show-batch-generation="true"
        :plan-id="planId"
        :existing-containers="existingContainers"
        :has-sub-boxes="hasSubBoxes"
        @change="handleSingleCodeChange"
        @batch-generated="handleBatchCodesGenerated"
        @blur="handleBoxCodesBlur"
      />

      <div v-if="generatedBoxCodes.length > 0" class="box-codes-preview">
        <div class="preview-header">
          <span class="preview-title">生成的箱号列表 (共 {{ generatedBoxCodes.length }} 个):</span>
          <el-button size="small" text @click="showAllCodes = !showAllCodes">
            {{ showAllCodes ? '收起' : '展开全部' }}
          </el-button>
        </div>
        <div class="box-codes-list" :class="{ 'collapsed': !showAllCodes }">
          <el-tag
            v-for="(code, index) in generatedBoxCodes"
            :key="index"
            size="small"
            class="code-tag"
          >
            {{ code }}
          </el-tag>
        </div>
      </div>

      <!-- Common Packaging Information Section -->
      <el-divider content-position="left">包装信息</el-divider>

      <el-form
        ref="formRef"
        :model="packagingInfo"
        label-width="120px"
        size="default"
      >
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="包装方式">
              <el-select
                v-model="packagingInfo.packaging_method"
                placeholder="请选择包装方式"
                clearable
                filterable
                style="width: 100%"
              >
                <el-option
                  v-for="method in packagingMethods"
                  :key="method"
                  :label="method"
                  :value="method"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="包装供应商">
              <el-select
                v-model="packagingInfo.packaging_supplier"
                placeholder="请选择包装供应商"
                clearable
                filterable
                style="width: 100%"
              >
                <el-option
                  v-for="supplier in packagingSuppliers"
                  :key="supplier"
                  :label="supplier"
                  :value="supplier"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="装箱图图号">
          <el-input
            v-model="packagingInfo.packing_drawing"
            placeholder="请输入装箱图图号"
            clearable
          />
        </el-form-item>

        <!-- Dimensions Section -->
        <el-divider content-position="left">尺寸与重量</el-divider>

        <el-form-item label="尺寸单位">
          <el-select
            v-model="packagingInfo.dimension_unit"
            placeholder="请选择单位"
            style="width: 120px"
          >
            <el-option label="mm (毫米)" value="mm" />
            <el-option label="cm (厘米)" value="cm" />
            <el-option label="m (米)" value="m" />
          </el-select>
        </el-form-item>

        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="长度">
              <el-input
                v-model="packagingInfo.length"
                type="number"
                :controls="false"
                placeholder="请输入长度"
                clearable
                style="width: 100%"
              >
                <template #append>{{ packagingInfo.dimension_unit }}</template>
              </el-input>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="宽度">
              <el-input
                v-model="packagingInfo.width"
                type="number"
                :controls="false"
                placeholder="请输入宽度"
                clearable
                style="width: 100%"
              >
                <template #append>{{ packagingInfo.dimension_unit }}</template>
              </el-input>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="高度">
              <el-input
                v-model="packagingInfo.height"
                type="number"
                :controls="false"
                placeholder="请输入高度"
                clearable
                style="width: 100%"
              >
                <template #append>{{ packagingInfo.dimension_unit }}</template>
              </el-input>
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="重量单位">
          <el-select
            v-model="packagingInfo.weight_unit"
            placeholder="请选择单位"
            style="width: 120px"
          >
            <el-option label="kg (千克)" value="kg" />
            <el-option label="t (吨)" value="t" />
          </el-select>
        </el-form-item>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="净重">
              <el-input
                v-model="packagingInfo.net_weight"
                type="number"
                :controls="false"
                placeholder="请输入净重"
                clearable
                style="width: 100%"
              >
                <template #append>{{ packagingInfo.weight_unit }}</template>
              </el-input>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="毛重">
              <el-input
                v-model="packagingInfo.gross_weight"
                type="number"
                :controls="false"
                placeholder="请输入毛重"
                clearable
                style="width: 100%"
              >
                <template #append>{{ packagingInfo.weight_unit }}</template>
              </el-input>
            </el-form-item>
          </el-col>
        </el-row>

        <!-- Notes Section -->
        <el-divider content-position="left">备注信息</el-divider>

        <el-form-item label="备注">
          <el-input
            v-model="packagingInfo.notes"
            type="textarea"
            :rows="3"
            placeholder="请输入备注信息（所有容器共享）"
            maxlength="500"
            show-word-limit
          />
        </el-form-item>
      </el-form>
    </div>

    <!-- Dialog Footer -->
    <template #footer>
      <div class="dialog-footer">
        <div class="footer-info">
          <span v-if="generatedBoxCodes.length > 0" class="info-text">
            将创建 {{ generatedBoxCodes.length }} 个容器
          </span>
        </div>
        <div class="footer-actions">
          <el-button @click="handleClose">取消</el-button>
          <el-button
            type="primary"
            @click="handleConfirm"
            :disabled="generatedBoxCodes.length === 0"
            :loading="isSubmitting"
          >
            批量创建
          </el-button>
        </div>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, inject } from 'vue'
import { ElMessage } from 'element-plus'
import BoxCodeSelector from '@/components/BoxCodeSelector.vue'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  planId: {
    type: [String, Number],
    default: null
  },
  existingContainers: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['update:modelValue', 'confirm'])

// Inject packaging options
const packagingMethods = inject('packagingMethods', ref([]))
const packagingSuppliers = inject('packagingSuppliers', ref([]))

// Dialog state
const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
})

// Refs
const boxCodeSelectorRef = ref(null)
const formRef = ref(null)

// State
const generatedBoxCodes = ref([])
const showAllCodes = ref(false)
const isSubmitting = ref(false)
const hasSubBoxes = ref(false) // 是否有小箱
const lastReceivedCode = ref('') // 防止重复处理相同的箱号
const isProcessingCodeChange = ref(false) // 防止并发处理

const packagingInfo = ref({
  packaging_method: '',
  packaging_supplier: '',
  packing_drawing: '',
  length: null,
  width: null,
  height: null,
  dimension_unit: 'cm', // 默认单位 cm
  net_weight: null,
  gross_weight: null,
  weight_unit: 'kg', // 默认单位 kg
  notes: ''
})

// Methods
const handleSingleCodeChange = (code) => {
  // 防止重复处理：如果是相同的箱号或正在处理中，直接返回
  if (!code || typeof code !== 'string') {
    return
  }

  if (isProcessingCodeChange.value) {
    console.log('⏸️ [批量创建] 跳过重复处理')
    return
  }

  if (code === lastReceivedCode.value) {
    console.log('⏸️ [批量创建] 箱号未变化，跳过更新:', code)
    return
  }

  // 设置标志位和记录当前箱号
  isProcessingCodeChange.value = true
  lastReceivedCode.value = code

  try {
    // 单个箱号生成时，清空数组（用户可能在单个模式下操作）
    console.log('📦 [批量创建] 单个箱号生成:', code)
    generatedBoxCodes.value = [code]
  } finally {
    // 使用 setTimeout 延迟重置标志位，避免快速连续触发
    setTimeout(() => {
      isProcessingCodeChange.value = false
    }, 100)
  }
}

const handleBatchCodesGenerated = (codes) => {
  // 批量箱号生成时，保存整个数组
  console.log('📦 [批量创建] 批量箱号生成:', codes?.length, '个')
  generatedBoxCodes.value = codes || []
}

const handleBoxCodesBlur = () => {
  // Can be used for validation if needed
}

const resetForm = () => {
  generatedBoxCodes.value = []
  showAllCodes.value = false
  lastReceivedCode.value = '' // 重置上次接收的箱号
  isProcessingCodeChange.value = false // 重置处理标志
  packagingInfo.value = {
    packaging_method: '',
    packaging_supplier: '',
    packing_drawing: '',
    length: null,
    width: null,
    height: null,
    dimension_unit: 'cm', // 默认单位 cm
    net_weight: null,
    gross_weight: null,
    weight_unit: 'kg', // 默认单位 kg
    notes: ''
  }
  if (formRef.value) {
    formRef.value.clearValidate()
  }
}

const handleClose = () => {
  dialogVisible.value = false
  resetForm()
}

const handleConfirm = async () => {
  if (generatedBoxCodes.value.length === 0) {
    ElMessage.warning('请先生成箱号')
    return
  }

  isSubmitting.value = true

  try {
    // 准备提交数据，确保数值类型正确
    const processedPackagingInfo = {
      ...packagingInfo.value,
      length: packagingInfo.value.length ? Number(packagingInfo.value.length) : null,
      width: packagingInfo.value.width ? Number(packagingInfo.value.width) : null,
      height: packagingInfo.value.height ? Number(packagingInfo.value.height) : null,
      net_weight: packagingInfo.value.net_weight ? Number(packagingInfo.value.net_weight) : null,
      gross_weight: packagingInfo.value.gross_weight ? Number(packagingInfo.value.gross_weight) : null,
      dimension_unit: packagingInfo.value.dimension_unit || 'cm',
      weight_unit: packagingInfo.value.weight_unit || 'kg'
    }

    emit('confirm', {
      boxCodes: generatedBoxCodes.value,
      packagingInfo: processedPackagingInfo
    })

    ElMessage.success(`批量创建 ${generatedBoxCodes.value.length} 个容器成功`)
    handleClose()
  } catch (error) {
    console.error('批量创建失败:', error)
    ElMessage.error('批量创建失败: ' + (error.message || '未知错误'))
  } finally {
    isSubmitting.value = false
  }
}
</script>

<style scoped>
.batch-create-container {
  padding: 0 8px;
}

:deep(.el-divider__text) {
  font-weight: 600;
  color: #303133;
}

.box-codes-preview {
  margin-top: 16px;
  margin-bottom: 24px;
  padding: 16px;
  background: #f9fafc;
  border-radius: 4px;
  border: 1px solid #e4e7ed;
}

.preview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.preview-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.box-codes-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  max-height: 200px;
  overflow-y: auto;
  transition: max-height 0.3s ease;
}

.box-codes-list.collapsed {
  max-height: 80px;
}

.code-tag {
  font-family: 'Monaco', 'Courier New', monospace;
  font-size: 12px;
}

.dialog-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.footer-info {
  flex: 1;
}

.info-text {
  font-size: 14px;
  color: #409eff;
  font-weight: 600;
}

.footer-actions {
  display: flex;
  gap: 12px;
}

/* 隐藏 number 输入框的上下箭头 */
:deep(input[type="number"]::-webkit-inner-spin-button),
:deep(input[type="number"]::-webkit-outer-spin-button) {
  -webkit-appearance: none;
  margin: 0;
}

:deep(input[type="number"]) {
  -moz-appearance: textfield;
}
</style>
