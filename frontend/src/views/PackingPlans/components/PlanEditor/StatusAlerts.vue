<template>
  <div class="header-warnings">
    <!-- Published Plan Alert -->
    <div v-if="showPublishedAlert" class="readonly-warning">
      <el-alert
        title="查看已发布方案"
        type="warning"
        :closable="true"
        @close="$emit('close-published-alert')"
        show-icon
        effect="light"
      >
        <template #default>
          <p>此方案已发布，处于只读状态。如需修改请点击<strong>"升版"</strong>按钮创建新版本。</p>
          <p>升版后您可以在新版本中进行编辑，原版本将保持不变。</p>
          <p style="margin-top: 8px; font-size: 12px; color: #909399;">
            <i>此提示将10秒后自动关闭</i>
          </p>
        </template>
      </el-alert>
    </div>
    
    <!-- Readonly Mode Alert -->
    <div v-if="showReadonlyAlert" class="readonly-warning">
      <el-alert
        title="只读模式"
        type="info"
        :closable="true"
        @close="$emit('close-readonly-alert')"
        show-icon
        effect="light"
      >
        <template #default>
          <p>当前处于只读模式，无法进行编辑操作。</p>
          <p style="margin-top: 8px; font-size: 12px; color: #909399;">
            <i>此提示将5秒后自动关闭</i>
          </p>
        </template>
      </el-alert>
    </div>

    <!-- Loading State -->
    <div v-if="showLoadingAlert" class="loading-warning">
      <el-alert
        title="正在加载"
        type="info"
        :closable="false"
        show-icon
        effect="light"
      >
        <template #default>
          <p>{{ loadingMessage }}</p>
        </template>
      </el-alert>
    </div>
    
    <!-- Permission Warning -->
    <div v-if="showPermissionWarning" class="permission-warning">
      <el-alert
        title="权限提醒"
        type="warning"
        :closable="true"
        @close="$emit('close-permission-warning')"
        show-icon
        effect="light"
      >
        <template #default>
          <p>{{ permissionMessage }}</p>
        </template>
      </el-alert>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  showPublishedAlert: {
    type: Boolean,
    default: false
  },
  showReadonlyAlert: {
    type: Boolean,
    default: false
  },
  showUnsavedWarning: {
    type: Boolean,
    default: false
  },
  showLoadingAlert: {
    type: Boolean,
    default: false
  },
  showPermissionWarning: {
    type: Boolean,
    default: false
  },
  pendingChangesCount: {
    type: Number,
    default: 0
  },
  loadingMessage: {
    type: String,
    default: '正在加载数据...'
  },
  permissionMessage: {
    type: String,
    default: '您没有权限执行此操作'
  }
})

const emit = defineEmits([
  'close-published-alert',
  'close-readonly-alert', 
  'close-unsaved-warning',
  'close-permission-warning',
  'save'
])
</script>

<style scoped>
.header-warnings {
  margin-bottom: 16px;
}

.readonly-warning,
.unsaved-warning,
.loading-warning,
.permission-warning {
  margin-bottom: 12px;
}

.readonly-warning :deep(.el-alert__content) {
  line-height: 1.5;
}

.unsaved-warning :deep(.el-alert__content) {
  line-height: 1.5;
}

.readonly-warning p,
.unsaved-warning p,
.loading-warning p,
.permission-warning p {
  margin: 0 0 8px 0;
}

.readonly-warning p:last-child,
.unsaved-warning p:last-child,
.loading-warning p:last-child,
.permission-warning p:last-child {
  margin-bottom: 0;
}
</style>