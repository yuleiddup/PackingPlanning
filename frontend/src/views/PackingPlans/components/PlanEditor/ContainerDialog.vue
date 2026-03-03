<template>
  <el-dialog
    v-model="dialogVisible"
    :title="isEditMode ? '编辑容器' : '新建容器'"
    width="900px"
    :before-close="handleClose"
  >
    <el-form
      ref="formRef"
      :model="formData"
      :rules="formRules"
      label-width="120px"
      size="default"
    >
      <!-- Basic Information Section -->
      <el-divider content-position="left">基本信息</el-divider>

      <el-form-item label="容器编号" prop="container_code" required>
        <el-input
          v-model="formData.container_code"
          placeholder="例如: YMJ-01/10"
          clearable
          :disabled="isEditMode"
        />
        <div class="form-hint">格式: 模块代码-序号/总数 (如 YMJ-01/10)</div>
      </el-form-item>

      <el-form-item label="容器名称" prop="container_name">
        <el-input
          v-model="formData.container_name"
          placeholder="将根据容器编号自动生成"
          clearable
        >
          <template #append>
            <el-button @click="autoGenerateName" :icon="Refresh">
              自动生成
            </el-button>
          </template>
        </el-input>
      </el-form-item>

      <!-- Packaging Information Section -->
      <el-divider content-position="left">包装信息</el-divider>

      <el-row :gutter="16">
        <el-col :span="12">
          <el-form-item label="包装方式" prop="packaging_method">
            <el-select
              v-model="formData.packaging_method"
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
          <el-form-item label="包装供应商" prop="packaging_supplier">
            <el-select
              v-model="formData.packaging_supplier"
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

      <el-form-item label="装箱图图号" prop="packing_drawing">
        <el-input
          v-model="formData.packing_drawing"
          placeholder="请输入装箱图图号"
          clearable
        />
      </el-form-item>

      <!-- Dimensions Section -->
      <el-divider content-position="left">尺寸与重量</el-divider>

      <el-form-item label="尺寸单位">
        <el-select
          v-model="formData.dimension_unit"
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
          <el-form-item label="长度" prop="length">
            <el-input
              v-model="formData.length"
              type="number"
              :controls="false"
              placeholder="请输入长度"
              clearable
              style="width: 100%"
            >
              <template #append>{{ formData.dimension_unit }}</template>
            </el-input>
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="宽度" prop="width">
            <el-input
              v-model="formData.width"
              type="number"
              :controls="false"
              placeholder="请输入宽度"
              clearable
              style="width: 100%"
            >
              <template #append>{{ formData.dimension_unit }}</template>
            </el-input>
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="高度" prop="height">
            <el-input
              v-model="formData.height"
              type="number"
              :controls="false"
              placeholder="请输入高度"
              clearable
              style="width: 100%"
            >
              <template #append>{{ formData.dimension_unit }}</template>
            </el-input>
          </el-form-item>
        </el-col>
      </el-row>

      <el-form-item label="重量单位">
        <el-select
          v-model="formData.weight_unit"
          placeholder="请选择单位"
          style="width: 120px"
        >
          <el-option label="kg (千克)" value="kg" />
          <el-option label="t (吨)" value="t" />
        </el-select>
      </el-form-item>

      <el-row :gutter="16">
        <el-col :span="12">
          <el-form-item label="净重" prop="net_weight">
            <el-input
              v-model="formData.net_weight"
              type="number"
              :controls="false"
              placeholder="请输入净重"
              clearable
              style="width: 100%"
            >
              <template #append>{{ formData.weight_unit }}</template>
            </el-input>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="毛重" prop="gross_weight">
            <el-input
              v-model="formData.gross_weight"
              type="number"
              :controls="false"
              placeholder="请输入毛重"
              clearable
              style="width: 100%"
            >
              <template #append>{{ formData.weight_unit }}</template>
            </el-input>
          </el-form-item>
        </el-col>
      </el-row>

      <!-- Notes Section -->
      <el-divider content-position="left">备注信息</el-divider>

      <el-form-item label="备注" prop="notes">
        <el-input
          v-model="formData.notes"
          type="textarea"
          :rows="3"
          placeholder="请输入备注信息"
          maxlength="500"
          show-word-limit
        />
      </el-form-item>
    </el-form>

    <!-- Dialog Footer -->
    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button
          type="primary"
          @click="handleConfirm"
          :loading="isSubmitting"
        >
          {{ isEditMode ? '保存' : '创建' }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch, inject } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  container: {
    type: Object,
    default: null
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

const isEditMode = computed(() => !!props.container)

// Form state
const formRef = ref(null)
const isSubmitting = ref(false)

const defaultFormData = {
  container_code: '',
  container_name: '',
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

const formData = ref({ ...defaultFormData })

// Form validation rules
const formRules = {
  container_code: [
    { required: true, message: '请输入容器编号', trigger: 'blur' },
    {
      pattern: /^[A-Z]+-\d+\/\d+(-\d+\/\d+)?$/,
      message: '容器编号格式不正确 (例如: YMJ-01/10)',
      trigger: 'blur'
    }
  ]
}

// Container name mapping (same as in useContainers)
const PREFIX_NAMES = {
  'YMJ': '预埋件',
  'ZJ': '主机',
  'PTJ': '配套件',
  'BS': '备件',
  'FS': '工具',
  'WJ': '文件',
  'GH': '消耗材料',
  'ZCX': '主出线',
  'RE': '补发',
  'LCJ': '励磁机',
  'JDH': '集电环',
  'YXT': '油系统',
  'SXT': '水系统',
  'QXT': '氢系统',
  'QGD': '氢油水管道',
  'QYM': '氢油水预埋件',
  'LC': '励磁系统'
}

// Methods
const generateContainerName = (code) => {
  const match = code.match(/^([A-Z]+)-(\d+)\/(\d+)(-(\d+)\/(\d+))?$/)

  if (!match) {
    return '箱件'
  }

  const [, prefix, bigBoxSeq] = match
  const prefixName = PREFIX_NAMES[prefix] || prefix

  return `${prefixName}-${bigBoxSeq.padStart(2, '0')}`
}

const autoGenerateName = () => {
  if (!formData.value.container_code) {
    ElMessage.warning('请先输入容器编号')
    return
  }

  formData.value.container_name = generateContainerName(formData.value.container_code)
  ElMessage.success('容器名称已自动生成')
}

const resetForm = () => {
  formData.value = { ...defaultFormData }
  if (formRef.value) {
    formRef.value.clearValidate()
  }
}

const handleClose = () => {
  dialogVisible.value = false
  resetForm()
}

const handleConfirm = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
  } catch (error) {
    ElMessage.warning('请填写必填项')
    return
  }

  isSubmitting.value = true

  try {
    // Auto-generate name if empty
    if (!formData.value.container_name && formData.value.container_code) {
      formData.value.container_name = generateContainerName(formData.value.container_code)
    }

    // 准备提交数据，确保数值类型正确
    const submitData = {
      ...formData.value,
      length: formData.value.length ? Number(formData.value.length) : null,
      width: formData.value.width ? Number(formData.value.width) : null,
      height: formData.value.height ? Number(formData.value.height) : null,
      net_weight: formData.value.net_weight ? Number(formData.value.net_weight) : null,
      gross_weight: formData.value.gross_weight ? Number(formData.value.gross_weight) : null,
      dimension_unit: formData.value.dimension_unit || 'cm',
      weight_unit: formData.value.weight_unit || 'kg',
      id: props.container?.id // Include ID for edit mode
    }

    // Emit confirm event
    emit('confirm', submitData)

    ElMessage.success(isEditMode.value ? '容器更新成功' : '容器创建成功')
    handleClose()
  } catch (error) {
    console.error('提交失败:', error)
    ElMessage.error('操作失败: ' + (error.message || '未知错误'))
  } finally {
    isSubmitting.value = false
  }
}

// Watch container prop to populate form in edit mode
watch(
  () => props.container,
  (newContainer) => {
    if (newContainer) {
      formData.value = {
        container_code: newContainer.container_code || '',
        container_name: newContainer.container_name || '',
        packaging_method: newContainer.packaging_method || '',
        packaging_supplier: newContainer.packaging_supplier || '',
        packing_drawing: newContainer.packing_drawing || '',
        length: newContainer.length || null,
        width: newContainer.width || null,
        height: newContainer.height || null,
        dimension_unit: 'cm', // 始终默认cm，忽略旧数据中的单位
        net_weight: newContainer.net_weight || null,
        gross_weight: newContainer.gross_weight || null,
        weight_unit: 'kg', // 始终默认kg
        notes: newContainer.notes || ''
      }
    } else {
      resetForm()
    }
  },
  { immediate: true }
)
</script>

<style scoped>
.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

.form-hint {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

:deep(.el-divider__text) {
  font-weight: 600;
  color: #303133;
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
