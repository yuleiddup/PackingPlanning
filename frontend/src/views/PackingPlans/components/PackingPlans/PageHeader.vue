<template>
  <div class="page-header">
    <h1>{{ title }}</h1>
    <div class="header-actions">
      <el-tooltip
        v-for="action in actions"
        :key="action.key"
        :content="action.tooltip"
        :disabled="!action.tooltip"
        placement="bottom"
      >
        <button
          :class="['btn', action.type || 'btn-primary', action.class]"
          :style="action.style"
          :disabled="action.disabled"
          @click="$emit('action', action.key)"
        >
          {{ action.label }}
        </button>
      </el-tooltip>

      <!-- Debug info if provided -->
      <span
        v-if="debugInfo"
        class="debug-info"
      >
        {{ debugInfo }}
      </span>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  title: {
    type: String,
    default: '装箱方案'
  },
  actions: {
    type: Array,
    default: () => []
  },
  debugInfo: {
    type: String,
    default: ''
  }
})

const emit = defineEmits(['action'])
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid #ebeef5;
}

.page-header h1 {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.btn {
  padding: 8px 16px;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.2s;
  white-space: nowrap;
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-primary {
  background: #409eff;
  color: white;
}

.btn-primary:hover:not(:disabled) {
  background: #66b1ff;
}

.btn-success {
  background: #67c23a;
  color: white;
}

.btn-success:hover:not(:disabled) {
  background: #85ce61;
}

.btn-secondary {
  background: #909399;
  color: white;
}

.btn-secondary:hover:not(:disabled) {
  background: #a6a9ad;
}

.btn-warning {
  background: #e6a23c;
  color: white;
}

.btn-warning:hover:not(:disabled) {
  background: #ebb563;
}

.btn-info {
  background: #17a2b8;
  color: white;
}

.btn-info:hover:not(:disabled) {
  background: #138496;
}

.btn-danger {
  background: #f56c6c;
  color: white;
}

.btn-danger:hover:not(:disabled) {
  background: #f78989;
}

.debug-info {
  margin-left: 10px;
  padding: 5px;
  background: #f0f0f0;
  border-radius: 3px;
  font-size: 12px;
  color: #606266;
}
</style>