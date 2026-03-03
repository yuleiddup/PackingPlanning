<template>
  <el-dialog
    v-model="dialogVisible"
    title="批量分配物料到容器"
    width="700px"
    :before-close="handleClose"
  >
    <!-- Selected Materials Summary -->
    <div class="section">
      <h4 class="section-title">已选中物料 ({{ materials.length }} 个)</h4>
      <div class="materials-summary">
        <el-scrollbar max-height="200px">
          <div
            v-for="material in materials"
            :key="material.id"
            class="material-item"
          >
            <div class="material-info">
              <span class="material-code">{{ material.part_drawing || '-' }}</span>
              <span class="material-name">{{ material.description }}</span>
            </div>
            <div class="material-quantity">
              <span class="quantity-label">
                {{ getQuantityText(material) }}
              </span>
            </div>
          </div>
        </el-scrollbar>
      </div>
    </div>

    <!-- Target Container Selection -->
    <div class="section">
      <h4 class="section-title">目标容器</h4>
      <el-select
        v-model="selectedContainerId"
        placeholder="请选择容器（右侧箱件列表点击箱件可自动选中）"
        filterable
        style="width: 100%"
        size="large"
      >
        <el-option
          v-for="container in containers"
          :key="container.id"
          :label="`${container.container_code} - ${container.container_name || '无名称'}`"
          :value="container.id"
        >
          <div class="container-option">
            <span class="container-code">{{ container.container_code }}</span>
            <span class="container-name">{{ container.container_name }}</span>
          </div>
        </el-option>
      </el-select>
    </div>

    <!-- Quantity Strategy -->
    <div class="section">
      <h4 class="section-title">分配数量策略</h4>
      <el-select
        v-model="quantityStrategy"
        placeholder="请选择分配策略"
        style="width: 100%"
        size="large"
      >
        <el-option
          value="remaining"
          label="分配剩余数量（推荐）"
        >
          <div class="strategy-option">
            <span class="strategy-label">分配剩余数量</span>
            <el-tag size="small" type="success">推荐</el-tag>
          </div>
        </el-option>
        <el-option
          value="all"
          label="分配全部数量"
        />
        <el-option
          value="custom"
          label="自定义数量"
        />
      </el-select>

      <!-- Custom Quantity Input (if strategy is custom) -->
      <transition name="fade">
        <div v-if="quantityStrategy === 'custom'" class="custom-quantities">
          <div
            v-for="material in materials"
            :key="material.id"
            class="custom-quantity-item"
          >
            <span class="material-label">
              {{ material.part_drawing || '-' }} - {{ material.description }}
            </span>
            <el-input-number
              v-model="customQuantities[material.id]"
              :min="1"
              :max="getMaxQuantity(material)"
              size="small"
              style="width: 120px"
            />
          </div>
        </div>
      </transition>
    </div>

    <!-- Assignment Preview -->
    <div v-if="selectedContainerId" class="section">
      <h4 class="section-title">分配预览</h4>
      <div class="assignment-preview">
        <div class="preview-item">
          <span class="preview-label">目标容器:</span>
          <span class="preview-value">{{ selectedContainerName }}</span>
        </div>
        <div class="preview-item">
          <span class="preview-label">物料数量:</span>
          <span class="preview-value">{{ materials.length }} 个物料</span>
        </div>
        <div class="preview-item">
          <span class="preview-label">分配策略:</span>
          <span class="preview-value">{{ strategyText }}</span>
        </div>
      </div>
    </div>

    <!-- Dialog Footer -->
    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button
          type="primary"
          @click="handleConfirm"
          :disabled="!selectedContainerId"
          :loading="isSubmitting"
        >
          确认分配
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch, inject } from 'vue'
import { ElMessage } from 'element-plus'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  materials: {
    type: Array,
    default: () => []
  },
  preSelectedContainerId: {
    type: Number,
    default: null
  }
})

const emit = defineEmits(['update:modelValue', 'confirm'])

// Inject containers from parent
const containers = inject('containers', ref([]))

// Dialog state
const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
})

// Form state
const selectedContainerId = ref(null)
const quantityStrategy = ref('remaining') // 'remaining' | 'all' | 'custom'
const customQuantities = ref({})
const isSubmitting = ref(false)

// Computed
const selectedContainer = computed(() => {
  return containers.value.find(c => c.id === selectedContainerId.value)
})

const selectedContainerName = computed(() => {
  if (!selectedContainer.value) return ''
  return `${selectedContainer.value.container_code} - ${selectedContainer.value.container_name || '无名称'}`
})

const strategyText = computed(() => {
  switch (quantityStrategy.value) {
    case 'remaining': return '分配剩余数量'
    case 'all': return '分配全部数量'
    case 'custom': return '自定义数量'
    default: return ''
  }
})

// Methods
const getQuantityText = (material) => {
  const total = material.quantity || material.total_quantity || 0
  const assigned = material.assigned_quantity || 0
  const remaining = Math.max(0, total - assigned)

  return `总计: ${total}, 已分配: ${assigned}, 剩余: ${remaining}`
}

const getMaxQuantity = (material) => {
  const total = material.quantity || material.total_quantity || 0
  const assigned = material.assigned_quantity || 0
  return Math.max(1, total - assigned) // 至少返回1，确保可以输入
}

const handleClose = () => {
  dialogVisible.value = false
  resetForm()
}

const resetForm = () => {
  selectedContainerId.value = null
  quantityStrategy.value = 'remaining'
  customQuantities.value = {}
  isSubmitting.value = false
}

const handleConfirm = async () => {
  if (!selectedContainerId.value) {
    ElMessage.warning('请选择目标容器')
    return
  }

  // Prepare quantities based on strategy
  const quantities = []

  props.materials.forEach(material => {
    let quantity = 0

    switch (quantityStrategy.value) {
      case 'all':
        quantity = material.quantity || material.total_quantity || 0
        break
      case 'remaining':
        const total = material.quantity || material.total_quantity || 0
        const assigned = material.assigned_quantity || 0
        quantity = Math.max(0, total - assigned)
        break
      case 'custom':
        quantity = customQuantities.value[material.id] || 1
        break
    }

    quantities.push(quantity)
  })

  // Check if all quantities are valid
  const invalidQuantities = quantities.filter(q => q <= 0)
  if (invalidQuantities.length > 0) {
    ElMessage.warning('部分物料分配数量为0，将跳过这些物料')
  }

  isSubmitting.value = true

  try {
    // Emit confirm event with materials, container, and quantities
    emit('confirm', {
      materials: props.materials,
      containerId: selectedContainerId.value,
      quantities,
      strategy: quantityStrategy.value
    })

    ElMessage.success('批量分配请求已提交')
    handleClose()
  } catch (error) {
    console.error('批量分配失败:', error)
    ElMessage.error('批量分配失败: ' + (error.message || '未知错误'))
  } finally {
    isSubmitting.value = false
  }
}

// Initialize custom quantities when materials change
watch(
  () => props.materials,
  (newMaterials) => {
    if (newMaterials && newMaterials.length > 0) {
      const quantities = {}
      newMaterials.forEach(material => {
        const total = material.quantity || material.total_quantity || 0
        const assigned = material.assigned_quantity || 0
        quantities[material.id] = Math.max(1, total - assigned) // 使用剩余数量，至少为1
      })
      customQuantities.value = quantities
    }
  },
  { immediate: true }
)

// Auto-select container when dialog opens with preSelectedContainerId
watch(
  () => [props.modelValue, props.preSelectedContainerId],
  ([isOpen, preSelectedId]) => {
    if (isOpen && preSelectedId) {
      // Verify the container exists
      const containerExists = containers.value.some(c => c.id === preSelectedId)
      if (containerExists) {
        selectedContainerId.value = preSelectedId
        console.log('📦 [批量分配] 自动选中容器:', preSelectedId)
      }
    }
  },
  { immediate: true }
)
</script>

<style scoped>
/* Strategy Option */
.strategy-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.strategy-label {
  flex: 1;
}

.section {
  margin-bottom: 24px;
}

.section:last-child {
  margin-bottom: 0;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 12px 0;
}

/* Materials Summary */
.materials-summary {
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  padding: 8px;
  background: #fafafa;
}

.material-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background: white;
  border-radius: 4px;
  margin-bottom: 6px;
}

.material-item:last-child {
  margin-bottom: 0;
}

.material-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
  flex: 1;
}

.material-code {
  font-size: 13px;
  font-weight: 600;
  color: #303133;
}

.material-name {
  font-size: 12px;
  color: #606266;
}

.material-quantity {
  display: flex;
  align-items: center;
}

.quantity-label {
  font-size: 12px;
  color: #909399;
  background: #f4f4f5;
  padding: 4px 8px;
  border-radius: 3px;
}

/* Container Option */
.container-option {
  display: flex;
  gap: 12px;
  align-items: center;
}

.container-code {
  font-weight: 600;
  color: #303133;
}

.container-name {
  color: #606266;
  font-size: 13px;
}

/* Quantity Strategy */
.custom-quantities {
  margin-top: 16px;
  padding: 12px;
  background: #f9fafc;
  border-radius: 4px;
  border: 1px solid #e4e7ed;
}

.custom-quantity-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #ebeef5;
}

.custom-quantity-item:last-child {
  border-bottom: none;
  padding-bottom: 0;
}

.material-label {
  font-size: 13px;
  color: #606266;
  flex: 1;
}

/* Assignment Preview */
.assignment-preview {
  background: #ecf5ff;
  border: 1px solid #d9ecff;
  border-radius: 4px;
  padding: 16px;
}

.preview-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #d9ecff;
}

.preview-item:last-child {
  border-bottom: none;
  padding-bottom: 0;
}

.preview-label {
  font-size: 13px;
  color: #606266;
  font-weight: 500;
}

.preview-value {
  font-size: 13px;
  color: #303133;
  font-weight: 600;
}

/* Transitions */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease, max-height 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  max-height: 0;
}
</style>
