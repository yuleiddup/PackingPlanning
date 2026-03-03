<template>
  <el-dialog
    v-model="visible"
    :title="dialogTitle"
    width="600px"
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    :show-close="canClose"
  >
    <!-- 进度显示 -->
    <div class="progress-content">
      <!-- 状态图标 -->
      <div class="status-icon">
        <el-icon v-if="status === 'processing'" class="rotating" :size="60" color="#409eff">
          <Loading />
        </el-icon>
        <el-icon v-else-if="status === 'success'" :size="60" color="#67c23a">
          <SuccessFilled />
        </el-icon>
        <el-icon v-else-if="status === 'error'" :size="60" color="#f56c6c">
          <CircleCloseFilled />
        </el-icon>
        <el-icon v-else-if="status === 'cancelled'" :size="60" color="#909399">
          <CircleClose />
        </el-icon>
      </div>

      <!-- 进度条 -->
      <el-progress
        :percentage="progressPercentage"
        :status="progressStatus"
        :stroke-width="20"
        class="progress-bar"
      >
        <template #default="{ percentage }">
          <span class="progress-text">{{ percentage }}%</span>
        </template>
      </el-progress>

      <!-- 进度信息 -->
      <div class="progress-info">
        <div class="info-row">
          <span class="info-label">当前进度:</span>
          <span class="info-value">{{ currentRow }} / {{ totalRows }}</span>
        </div>
        <div v-if="status === 'processing'" class="info-row">
          <span class="info-label">正在处理:</span>
          <span class="info-value">{{ currentAction }}</span>
        </div>
        <div v-if="estimatedTime > 0" class="info-row">
          <span class="info-label">预计剩余:</span>
          <span class="info-value">{{ formattedEstimatedTime }}</span>
        </div>
      </div>

      <!-- 统计信息 -->
      <el-descriptions :column="2" border class="statistics">
        <el-descriptions-item label="成功">
          <el-tag type="success">{{ successCount }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="失败">
          <el-tag type="danger">{{ errorCount }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="跳过">
          <el-tag type="warning">{{ skippedCount }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="总计">
          <el-tag type="info">{{ totalRows }}</el-tag>
        </el-descriptions-item>
      </el-descriptions>

      <!-- 错误日志 -->
      <div v-if="errors.length > 0" class="error-log">
        <el-divider content-position="left">错误日志</el-divider>
        <el-scrollbar max-height="200px">
          <div
            v-for="(error, index) in errors"
            :key="index"
            class="error-item"
          >
            <el-tag type="danger" size="small">第 {{ error.row }} 行</el-tag>
            <span class="error-message">{{ error.message }}</span>
          </div>
        </el-scrollbar>
      </div>

      <!-- 完成消息 -->
      <el-alert
        v-if="status === 'success'"
        type="success"
        :closable="false"
        show-icon
        class="result-alert"
      >
        <template #default>
          导入完成！成功导入 {{ successCount }} 条数据
          <span v-if="errorCount > 0">，失败 {{ errorCount }} 条</span>
          <span v-if="skippedCount > 0">，跳过 {{ skippedCount }} 条</span>
        </template>
      </el-alert>

      <el-alert
        v-else-if="status === 'error'"
        type="error"
        :closable="false"
        show-icon
        class="result-alert"
      >
        <template #default>
          导入失败！{{ errorMessage }}
        </template>
      </el-alert>

      <el-alert
        v-else-if="status === 'cancelled'"
        type="warning"
        :closable="false"
        show-icon
        class="result-alert"
      >
        <template #default>
          导入已取消。已成功导入 {{ successCount }} 条数据。
        </template>
      </el-alert>
    </div>

    <!-- 操作按钮 -->
    <template #footer>
      <div class="dialog-footer">
        <el-button
          v-if="status === 'processing'"
          type="warning"
          @click="handleCancel"
        >
          <el-icon><CircleClose /></el-icon>
          取消导入
        </el-button>
        <el-button
          v-else-if="status === 'success'"
          type="primary"
          @click="handleClose"
        >
          <el-icon><Check /></el-icon>
          完成
        </el-button>
        <el-button
          v-else-if="status === 'error' || status === 'cancelled'"
          @click="handleRetry"
        >
          <el-icon><Refresh /></el-icon>
          重试
        </el-button>
        <el-button
          v-if="status !== 'processing'"
          @click="handleClose"
        >
          关闭
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed } from 'vue'
import { Loading, SuccessFilled, CircleCloseFilled, CircleClose, Check, Refresh } from '@element-plus/icons-vue'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue', 'cancel', 'retry', 'complete'])

// 显示状态
const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
})

// 导入状态
const status = ref('processing') // processing, success, error, cancelled
const currentRow = ref(0)
const totalRows = ref(0)
const currentAction = ref('准备导入...')
const successCount = ref(0)
const errorCount = ref(0)
const skippedCount = ref(0)
const errors = ref([])
const errorMessage = ref('')
const startTime = ref(0)
const estimatedTime = ref(0)

// 对话框标题
const dialogTitle = computed(() => {
  const titles = {
    processing: '正在导入...',
    success: '导入成功',
    error: '导入失败',
    cancelled: '导入已取消'
  }
  return titles[status.value] || '导入进度'
})

// 进度百分比
const progressPercentage = computed(() => {
  if (totalRows.value === 0) return 0
  return Math.round((currentRow.value / totalRows.value) * 100)
})

// 进度条状态
const progressStatus = computed(() => {
  if (status.value === 'success') return 'success'
  if (status.value === 'error') return 'exception'
  if (status.value === 'cancelled') return 'warning'
  return undefined
})

// 是否可以关闭
const canClose = computed(() => {
  return status.value !== 'processing'
})

// 格式化预计剩余时间
const formattedEstimatedTime = computed(() => {
  const seconds = Math.ceil(estimatedTime.value / 1000)
  if (seconds < 60) {
    return `${seconds} 秒`
  } else if (seconds < 3600) {
    const minutes = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${minutes} 分 ${secs} 秒`
  } else {
    const hours = Math.floor(seconds / 3600)
    const minutes = Math.floor((seconds % 3600) / 60)
    return `${hours} 小时 ${minutes} 分`
  }
})

// 开始导入
const startImport = (total) => {
  status.value = 'processing'
  currentRow.value = 0
  totalRows.value = total
  successCount.value = 0
  errorCount.value = 0
  skippedCount.value = 0
  errors.value = []
  errorMessage.value = ''
  startTime.value = Date.now()
  estimatedTime.value = 0
  currentAction.value = '准备导入...'
}

// 更新进度
const updateProgress = (row, action) => {
  currentRow.value = row
  currentAction.value = action || '处理中...'

  // 计算预计剩余时间
  if (row > 0) {
    const elapsed = Date.now() - startTime.value
    const avgTime = elapsed / row
    const remaining = totalRows.value - row
    estimatedTime.value = avgTime * remaining
  }
}

// 记录成功
const recordSuccess = () => {
  successCount.value++
}

// 记录错误
const recordError = (row, message) => {
  errorCount.value++
  errors.value.push({ row, message })
}

// 记录跳过
const recordSkipped = () => {
  skippedCount.value++
}

// 导入成功
const importSuccess = () => {
  status.value = 'success'
  currentRow.value = totalRows.value
  currentAction.value = '导入完成'
}

// 导入失败
const importError = (message) => {
  status.value = 'error'
  errorMessage.value = message
  currentAction.value = '导入失败'
}

// 处理取消
const handleCancel = () => {
  status.value = 'cancelled'
  currentAction.value = '导入已取消'
  emit('cancel')
}

// 处理重试
const handleRetry = () => {
  emit('retry')
}

// 处理关闭
const handleClose = () => {
  if (status.value === 'success') {
    emit('complete', {
      success: successCount.value,
      error: errorCount.value,
      skipped: skippedCount.value,
      total: totalRows.value
    })
  }
  visible.value = false
}

// 暴露方法给父组件
defineExpose({
  startImport,
  updateProgress,
  recordSuccess,
  recordError,
  recordSkipped,
  importSuccess,
  importError
})
</script>

<style scoped>
.progress-content {
  padding: 20px;
}

.status-icon {
  text-align: center;
  margin-bottom: 20px;
}

.rotating {
  animation: rotate 1.5s linear infinite;
}

@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.progress-bar {
  margin-bottom: 30px;
}

.progress-text {
  font-size: 14px;
  font-weight: 500;
}

.progress-info {
  margin-bottom: 20px;
}

.info-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  font-size: 14px;
}

.info-label {
  color: #606266;
  font-weight: 500;
}

.info-value {
  color: #303133;
}

.statistics {
  margin-bottom: 20px;
}

.error-log {
  margin-top: 20px;
}

.error-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px;
  border-bottom: 1px solid #ebeef5;
}

.error-item:last-child {
  border-bottom: none;
}

.error-message {
  flex: 1;
  font-size: 13px;
  color: #606266;
}

.result-alert {
  margin-top: 20px;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}
</style>
