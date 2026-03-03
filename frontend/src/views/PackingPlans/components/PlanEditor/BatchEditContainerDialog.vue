<template>
  <el-dialog
    :model-value="modelValue"
    title="批量编辑箱件"
    width="600px"
    @update:model-value="$emit('update:modelValue', $event)"
    @close="handleCancel"
  >
    <div class="batch-edit-dialog">
      <el-alert
        title="提示"
        type="info"
        :closable="false"
        style="margin-bottom: 20px;"
      >
        将对选中的 <strong>{{ containers.length }} 个箱件</strong> 应用相同的配置。只勾选需要更新的字段。
      </el-alert>

      <el-form :model="formData" label-width="120px">
        <el-form-item>
          <template #label>
            <el-checkbox v-model="enablePackagingMethod">包装方式</el-checkbox>
          </template>
          <el-select
            v-model="formData.packaging_method"
            :disabled="!enablePackagingMethod"
            placeholder="请选择包装方式"
            clearable
            filterable
            allow-create
          >
            <el-option
              v-for="method in packagingMethods"
              :key="method"
              :label="method"
              :value="method"
            />
          </el-select>
        </el-form-item>

        <el-form-item>
          <template #label>
            <el-checkbox v-model="enablePackagingSupplier">包装供应商</el-checkbox>
          </template>
          <el-select
            v-model="formData.packaging_supplier"
            :disabled="!enablePackagingSupplier"
            placeholder="请选择供应商"
            clearable
            filterable
            allow-create
          >
            <el-option
              v-for="supplier in packagingSuppliers"
              :key="supplier"
              :label="supplier"
              :value="supplier"
            />
          </el-select>
        </el-form-item>

        <el-divider>尺寸 (cm)</el-divider>

        <el-form-item>
          <template #label>
            <el-checkbox v-model="enableLength">长度</el-checkbox>
          </template>
          <el-input
            v-model.number="formData.length"
            :disabled="!enableLength"
            type="number"
            placeholder="0"
            clearable
          />
        </el-form-item>

        <el-form-item>
          <template #label>
            <el-checkbox v-model="enableWidth">宽度</el-checkbox>
          </template>
          <el-input
            v-model.number="formData.width"
            :disabled="!enableWidth"
            type="number"
            placeholder="0"
            clearable
          />
        </el-form-item>

        <el-form-item>
          <template #label>
            <el-checkbox v-model="enableHeight">高度</el-checkbox>
          </template>
          <el-input
            v-model.number="formData.height"
            :disabled="!enableHeight"
            type="number"
            placeholder="0"
            clearable
          />
        </el-form-item>

        <el-divider>重量 (kg)</el-divider>

        <el-form-item>
          <template #label>
            <el-checkbox v-model="enableNetWeight">净重</el-checkbox>
          </template>
          <el-input
            v-model.number="formData.net_weight"
            :disabled="!enableNetWeight"
            type="number"
            placeholder="0"
            clearable
          />
        </el-form-item>

        <el-form-item>
          <template #label>
            <el-checkbox v-model="enableGrossWeight">毛重</el-checkbox>
          </template>
          <el-input
            v-model.number="formData.gross_weight"
            :disabled="!enableGrossWeight"
            type="number"
            placeholder="0"
            clearable
          />
        </el-form-item>

        <el-form-item>
          <template #label>
            <el-checkbox v-model="enableNotes">备注</el-checkbox>
          </template>
          <el-input
            v-model="formData.notes"
            :disabled="!enableNotes"
            type="textarea"
            :rows="3"
            placeholder="请输入备注"
            clearable
          />
        </el-form-item>
      </el-form>
    </div>

    <template #footer>
      <el-button @click="handleCancel">取消</el-button>
      <el-button type="primary" @click="handleConfirm" :disabled="!hasEnabledFields">
        应用到 {{ containers.length }} 个箱件
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch, inject } from 'vue'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  containers: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['update:modelValue', 'confirm'])

// Inject packaging options from parent
const packagingMethods = inject('packagingMethods', ref([]))
const packagingSuppliers = inject('packagingSuppliers', ref([]))

// Form data
const formData = ref({
  packaging_method: '',
  packaging_supplier: '',
  length: null,
  width: null,
  height: null,
  net_weight: null,
  gross_weight: null,
  notes: ''
})

// Field enable flags
const enablePackagingMethod = ref(false)
const enablePackagingSupplier = ref(false)
const enableLength = ref(false)
const enableWidth = ref(false)
const enableHeight = ref(false)
const enableNetWeight = ref(false)
const enableGrossWeight = ref(false)
const enableNotes = ref(false)

const hasEnabledFields = computed(() => {
  return enablePackagingMethod.value ||
         enablePackagingSupplier.value ||
         enableLength.value ||
         enableWidth.value ||
         enableHeight.value ||
         enableNetWeight.value ||
         enableGrossWeight.value ||
         enableNotes.value
})

// Reset form when dialog opens
watch(() => props.modelValue, (newVal) => {
  if (newVal) {
    resetForm()
  }
})

const resetForm = () => {
  formData.value = {
    packaging_method: '',
    packaging_supplier: '',
    length: null,
    width: null,
    height: null,
    net_weight: null,
    gross_weight: null,
    notes: ''
  }

  enablePackagingMethod.value = false
  enablePackagingSupplier.value = false
  enableLength.value = false
  enableWidth.value = false
  enableHeight.value = false
  enableNetWeight.value = false
  enableGrossWeight.value = false
  enableNotes.value = false
}

const handleCancel = () => {
  emit('update:modelValue', false)
}

const handleConfirm = () => {
  // Build update object with only enabled fields
  const updates = {}

  if (enablePackagingMethod.value) {
    updates.packaging_method = formData.value.packaging_method
  }
  if (enablePackagingSupplier.value) {
    updates.packaging_supplier = formData.value.packaging_supplier
  }
  if (enableLength.value) {
    updates.length = formData.value.length
  }
  if (enableWidth.value) {
    updates.width = formData.value.width
  }
  if (enableHeight.value) {
    updates.height = formData.value.height
  }
  if (enableNetWeight.value) {
    updates.net_weight = formData.value.net_weight
  }
  if (enableGrossWeight.value) {
    updates.gross_weight = formData.value.gross_weight
  }
  if (enableNotes.value) {
    updates.notes = formData.value.notes
  }

  emit('confirm', updates)
  emit('update:modelValue', false)
}
</script>

<style scoped>
.batch-edit-dialog {
  max-height: 500px;
  overflow-y: auto;
}

:deep(.el-form-item__label) {
  display: flex;
  align-items: center;
}

:deep(.el-divider) {
  margin: 16px 0;
}
</style>
