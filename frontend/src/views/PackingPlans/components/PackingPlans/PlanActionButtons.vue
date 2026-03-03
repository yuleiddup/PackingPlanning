<template>
  <div class="action-buttons" @click.stop>
    <el-button 
      size="small"
      @click="$emit('toggle-actions')"
      :class="{ 'is-expanded': isExpanded }"
      class="action-toggle"
    >
      <el-icon>
        <ArrowLeft v-if="isExpanded" />
        <ArrowRight v-else />
      </el-icon>
    </el-button>
    <div v-if="isExpanded" class="expanded-actions">
      <el-button size="small" @click="$emit('view-detail')">
        <el-icon><View /></el-icon>
        详情
      </el-button>
      <el-button
        v-if="canEditPlan"
        size="small"
        type="primary"
        @click="$emit('open-editor')"
      >
        <el-icon><EditPen /></el-icon>
        装箱编辑
      </el-button>
      <el-button 
        v-if="plan.status === 'published'"
        size="small"
        type="success" 
        @click="$emit('export')"
      >
        <el-icon><Download /></el-icon>
        导出
      </el-button>
      <el-button 
        v-if="canPublishPlan"
        size="small"
        type="warning" 
        @click="$emit('publish')"
      >
        <el-icon><Check /></el-icon>
        发布
      </el-button>
      <el-button 
        v-if="canUpgradePlan"
        size="small"
        type="info" 
        @click="$emit('upgrade')"
      >
        <el-icon><Top /></el-icon>
        升版
      </el-button>
      <el-button 
        v-if="canTransferOwnership"
        size="small"
        type="warning" 
        @click="$emit('transfer-ownership')"
      >
        <el-icon><Switch /></el-icon>
        转移所有权
      </el-button>
      <el-button 
        v-if="canDeletePlan"
        size="small"
        type="danger" 
        @click="$emit('delete')"
      >
        <el-icon><Delete /></el-icon>
        删除
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import {
  ArrowLeft, ArrowRight, View, EditPen, Download,
  Check, Top, Switch, Delete
} from '@element-plus/icons-vue'

const props = defineProps({
  plan: {
    type: Object,
    required: true
  },
  permissions: {
    type: Object,
    required: true
  },
  expandedActions: {
    type: [String, Number],
    default: null
  }
})

const emit = defineEmits([
  'toggle-actions',
  'view-detail',
  'open-editor',
  'export',
  'publish',
  'upgrade',
  'transfer-ownership',
  'delete'
])

const isExpanded = computed(() => props.expandedActions === props.plan.id)

// Permission checks
const canEditPlan = computed(() => {
  if (props.permissions.isAdmin) return true
  if (props.plan.status === 'published') return false
  return props.plan.created_by === props.permissions.currentUserId
})

const canPublishPlan = computed(() => {
  if (props.plan.status !== 'draft') return false
  return canEditPlan.value
})

const canUpgradePlan = computed(() => {
  if (props.plan.status !== 'published') return false
  return props.permissions.isAdmin || props.plan.created_by === props.permissions.currentUserId
})

const canTransferOwnership = computed(() => {
  return props.permissions.isAdmin || props.plan.created_by === props.permissions.currentUserId
})

const canDeletePlan = computed(() => {
  // 现在允许删除已发布的方案，但需要双重确认（由删除函数处理）
  return props.permissions.isAdmin || props.plan.created_by === props.permissions.currentUserId
})
</script>

<style scoped>
.action-buttons {
  display: flex;
  align-items: center;
  gap: 8px;
  position: relative;
}

.action-toggle {
  min-height: 32px;
}

.action-toggle.is-expanded {
  background: #409eff;
  border-color: #409eff;
}

.expanded-actions {
  position: absolute;
  top: 0;
  left: 50px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  z-index: 2000;
  background: white;
  padding: 8px;
  border-radius: 6px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.25);
  border: 1px solid #e4e7ed;
  min-width: 120px;
}

.expanded-actions .el-button {
  width: 100%;
  justify-content: flex-start;
  align-items: center;
  display: flex;
  height: 32px;
  margin: 0;
}

.expanded-actions .el-button .el-icon {
  margin-right: 6px;
}

.btn {
  padding: 4px 8px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  transition: all 0.2s;
  white-space: nowrap;
}

.btn-sm {
  padding: 2px 6px;
  font-size: 11px;
}

.btn-primary {
  background: #409eff;
  color: white;
}

.btn-primary:hover {
  background: #66b1ff;
}

.btn-secondary {
  background: #909399;
  color: white;
}

.btn-secondary:hover {
  background: #a6a9ad;
}

.btn-info {
  background: #17a2b8;
  color: white;
}

.btn-info:hover {
  background: #138496;
}

.btn-success {
  background: #67c23a;
  color: white;
}

.btn-success:hover {
  background: #85ce61;
}

.btn-warning {
  background: #e6a23c;
  color: white;
}

.btn-warning:hover {
  background: #ebb563;
}

.btn-danger {
  background: #f56c6c;
  color: white;
}

.btn-danger:hover {
  background: #f78989;
}

.btn-outline {
  background: white;
  color: #606266;
  border: 1px solid #dcdfe6;
}

.btn-outline:hover {
  border-color: #409eff;
  color: #409eff;
}
</style>