<template>
  <div class="packing-plans-table">
    <table>
      <thead>
        <tr>
          <th style="width: 60px">
            <el-checkbox
              :model-value="isAllSelected"
              @change="$emit('select-all')"
            />
          </th>
          <th style="width: 16%">方案名称</th>
          <th style="width: 13%">项目</th>
          <th style="width: 7%">版本</th>
          <th style="width: 7%">箱数</th>
          <th style="width: 7%">物料</th>
          <th style="width: 7%">状态</th>
          <th style="width: 10%">所有者</th>
          <th style="width: 11%">最后保存时间</th>
          <th style="width: 11%">创建时间</th>
          <th style="width: 11%">操作</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="plan in plans"
          :key="plan.id"
          :class="{
            'selected-row': selectedPlanId === plan.id || isSelected(plan.id),
            'multi-selected-row': isSelected(plan.id)
          }"
          @click="$emit('select', plan)"
        >
          <td @click.stop>
            <el-checkbox
              :model-value="isSelected(plan.id)"
              @change="$emit('toggle-selection', plan.id)"
            />
          </td>
          <td>{{ plan.plan_name }}</td>
          <td>{{ getProjectName(plan.project_id) }}</td>
          <td>
            <span class="version-badge clickable" @click="$emit('version-history', plan)">
              {{ formatVersion(plan.version) }}
              <el-icon class="version-icon"><Document /></el-icon>
            </span>
          </td>
          <td>{{ plan.container_count || 0 }}</td>
          <td>{{ plan.material_count || 0 }}</td>
          <td>
            <span :class="getStatusClass(plan.status)">
              {{ getStatusText(plan.status) }}
            </span>
          </td>
          <td>{{ getUserName(plan.created_by) }}</td>
          <td>{{ formatDate(plan.updated_at) }}</td>
          <td>{{ formatDate(plan.created_at) }}</td>
          <td>
            <PlanActionButtons
              :plan="plan"
              :permissions="permissions"
              :expanded-actions="expandedActions"
              @toggle-actions="$emit('toggle-actions', plan.id)"
              @view-detail="$emit('view-detail', plan.id)"
              @open-editor="$emit('open-editor', plan.id)"
              @export="$emit('export', plan)"
              @publish="$emit('publish', plan)"
              @delete="$emit('delete', plan.id)"
              @transfer-ownership="$emit('transfer-ownership', plan)"
              @upgrade="$emit('upgrade', plan)"
            />
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Document } from '@element-plus/icons-vue'
import PlanActionButtons from './PlanActionButtons.vue'

const props = defineProps({
  plans: {
    type: Array,
    required: true
  },
  selectedPlanId: {
    type: [String, Number],
    default: null
  },
  expandedActions: {
    type: [String, Number],
    default: null
  },
  permissions: {
    type: Object,
    required: true
  },
  projects: {
    type: Array,
    default: () => []
  },
  users: {
    type: Object,
    default: () => ({})
  },
  selectedPlans: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits([
  'select',
  'toggle-actions',
  'view-detail',
  'open-editor',
  'export',
  'publish',
  'delete',
  'transfer-ownership',
  'upgrade',
  'version-history',
  'toggle-selection',
  'select-all'
])

// Selection helpers
const isSelected = (planId) => {
  return props.selectedPlans.includes(planId)
}

const isAllSelected = computed(() => {
  if (props.plans.length === 0) return false
  return props.plans.every(plan => props.selectedPlans.includes(plan.id))
})

// Utility functions
const getProjectName = (projectId) => {
  const project = props.projects.find(p => p.id === projectId)
  if (!project) return '未知项目'
  
  // 显示项目编号，去除Z-1307等前缀
  let projectCode = project.project_code || project.project_name || '未知项目'
  
  // 如果包含Z-1307等格式，去除这部分，只保留后面的编号
  const match = projectCode.match(/^[A-Z]+-\d+(.*)$/)
  if (match && match[1]) {
    projectCode = match[1].replace(/^-/, '') // 去除开头的连字符
  }
  
  return projectCode || project.project_code || '未知项目'
}

const getUserName = (userId) => {
  return props.users[userId] || '未知用户'
}

const formatVersion = (version) => {
  return version ? `v${version}` : 'v1'
}

const getStatusClass = (status) => {
  const statusMap = {
    'draft': 'status-draft',
    'published': 'status-published',
    'archived': 'status-archived'
  }
  return statusMap[status] || 'status-unknown'
}

const getStatusText = (status) => {
  const statusTextMap = {
    'draft': '草稿',
    'published': '已发布',
    'archived': '已归档'
  }
  return statusTextMap[status] || '未知状态'
}

const formatDate = (dateString) => {
  if (!dateString) return ''
  return new Date(dateString).toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}
</script>

<style scoped>
.packing-plans-table {
  width: 100%;
  border-collapse: collapse;
  overflow: visible;
}

.packing-plans-table table {
  width: 100%;
  border-collapse: collapse;
  background: white;
  border-radius: 8px;
  overflow: visible;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.packing-plans-table th,
.packing-plans-table td {
  padding: 12px;
  text-align: left;
  border-bottom: 1px solid #ebeef5;
}

.packing-plans-table td:last-child {
  position: relative;
  overflow: visible;
}

.packing-plans-table th {
  background-color: #f5f7fa;
  font-weight: 600;
  color: #303133;
}

.packing-plans-table tr:hover {
  background-color: #f5f7fa;
}

.selected-row {
  background-color: #ecf5ff !important;
}

.multi-selected-row {
  background-color: #e3f2fd !important;
  border-left: 4px solid #2196f3;
}

.version-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 6px;
  background: #e1f3ff;
  border-radius: 4px;
  font-size: 12px;
  color: #409eff;
}

.version-badge.clickable {
  cursor: pointer;
  transition: background-color 0.2s;
}

.version-badge.clickable:hover {
  background: #d4e8fc;
}

.version-icon {
  font-size: 12px;
}

.status-draft {
  color: #e6a23c;
  background: #fdf6ec;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.status-published {
  color: #67c23a;
  background: #f0f9ff;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.status-archived {
  color: #909399;
  background: #f4f4f5;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.status-unknown {
  color: #f56c6c;
  background: #fef0f0;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
}
</style>