<template>
  <div class="editor-header">
    <div class="header-top-row">
      <h2 class="plan-title">
        {{ planTitle }}
        <el-tag v-if="isReadonly" :type="statusTagType" size="small" style="margin-left: 8px;">
          {{ statusTagText }}
        </el-tag>
        <el-tag v-if="isReadonly" type="info" size="small" style="margin-left: 8px;">
          只读
        </el-tag>
      </h2>
      <div class="header-actions">
        <el-button
          v-if="canUpgrade"
          type="warning"
          size="small"
          @click="$emit('upgrade')"
          :disabled="saving"
        >
          <el-icon><Refresh /></el-icon>
          升版
        </el-button>
        <el-dropdown
          v-if="canEdit"
          trigger="click"
          @command="handleImportCommand"
        >
          <el-button type="primary" size="small">
            <el-icon><Plus /></el-icon>
            导入物料
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="fromProject">
                <el-icon><Collection /></el-icon>
                从项目物料选择
              </el-dropdown-item>
              <el-dropdown-item command="fromExcel">
                <el-icon><Upload /></el-icon>
                从Excel导入
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <el-button
          v-if="canEdit"
          :type="saveButtonType"
          size="small"
          @click="$emit('save')"
          :loading="saving"
          :disabled="saving"
        >
          <el-icon><DocumentCopy /></el-icon>
          {{ saveButtonText }}
          <el-badge
            v-if="pendingChangesCount > 0"
            :value="pendingChangesCount"
            :max="9999"
            class="save-badge"
          />
        </el-button>
        <el-button
          v-if="canEdit && hasUnsavedChanges"
          type="warning"
          size="small"
          @click="$emit('restore')"
          :disabled="saving || !hasUnsavedChanges"
        >
          <el-icon><RefreshLeft /></el-icon>
          恢复
        </el-button>
        <el-button
          type="success"
          size="small"
          @click="$emit('export')"
          :loading="exporting"
          :disabled="saving || exporting"
        >
          <el-icon><Download /></el-icon>
          {{ exporting ? '导出中...' : '导出方案' }}
        </el-button>
        <el-button
          type="info"
          size="small"
          @click="$emit('show-history')"
          :disabled="saving"
        >
          <el-icon><Clock /></el-icon>
          变更历史
        </el-button>
        <el-button
          type="info"
          size="small"
          @click="$emit('close')"
          :disabled="saving"
        >
          <el-icon><Close /></el-icon>
          关闭
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Refresh, RefreshLeft, DocumentCopy, Download, Clock, Close, Plus, Collection, Upload } from '@element-plus/icons-vue'

const props = defineProps({
  plan: {
    type: Object,
    default: null
  },
  isReadonly: {
    type: Boolean,
    default: false
  },
  canEdit: {
    type: Boolean,
    default: false
  },
  canUpgrade: {
    type: Boolean,
    default: false
  },
  saving: {
    type: Boolean,
    default: false
  },
  exporting: {
    type: Boolean,
    default: false
  },
  hasUnsavedChanges: {
    type: Boolean,
    default: false
  },
  hasEverSaved: {
    type: Boolean,
    default: true
  },
  justSaved: {
    type: Boolean,
    default: false
  },
  pendingChangesCount: {
    type: Number,
    default: 0
  }
})

const emit = defineEmits(['upgrade', 'save', 'restore', 'export', 'show-history', 'close', 'import-from-project', 'import-from-excel'])

const handleImportCommand = (command) => {
  if (command === 'fromProject') {
    emit('import-from-project')
  } else if (command === 'fromExcel') {
    emit('import-from-excel')
  }
}

const planTitle = computed(() => {
  if (!props.plan) return ''
  return `${props.plan.plan_name}${props.plan.version ? `-v${props.plan.version}` : ''}`
})

const statusTagType = computed(() => {
  if (!props.plan) return 'info'
  switch (props.plan.status) {
    case 'published': return 'success'
    case 'draft': return 'warning'
    case 'archived': return 'info'
    default: return 'info'
  }
})

const statusTagText = computed(() => {
  if (!props.plan) return ''
  switch (props.plan.status) {
    case 'published': return '已发布'
    case 'draft': return '草稿'
    case 'archived': return '已归档'
    default: return '未知状态'
  }
})

const saveButtonType = computed(() => {
  if (props.justSaved) return 'success'
  if (!props.hasEverSaved) return 'danger'
  if (props.hasUnsavedChanges) return 'warning'
  return 'primary'
})

const saveButtonText = computed(() => {
  if (props.saving) return '保存中...'
  if (props.justSaved) return '已保存'
  if (!props.hasEverSaved) return '需要保存'
  if (props.hasUnsavedChanges) return '有未保存更改'
  return '保存方案'
})
</script>

<style scoped>
.editor-header {
  background: white;
  padding: 16px 24px;
  border-bottom: 1px solid #ebeef5;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.header-top-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.plan-title {
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  margin: 0;
  display: flex;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 3px;
  align-items: center;
}

.header-actions .el-dropdown {
  margin: 0;
  display: inline-flex;
  align-items: center;
}

.save-badge {
  margin-left: 8px;
}

.save-badge :deep(.el-badge__content) {
  background-color: #f56c6c;
  border-color: #f56c6c;
}
</style>