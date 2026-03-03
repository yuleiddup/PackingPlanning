<template>
  <el-dialog
    v-model="dialogVisible"
    title="变更详情"
    width="900px"
    :close-on-click-modal="false"
    destroy-on-close
  >
    <div v-loading="loading" class="change-detail">
      <template v-if="change">
        <!-- 基本信息 -->
        <el-descriptions :column="2" border>
          <el-descriptions-item label="变更ID">
            {{ change.id }}
          </el-descriptions-item>
          <el-descriptions-item label="变更类型">
            <el-tag :type="getChangeTypeTagType(change.change_type)" size="small">
              {{ getChangeTypeLabel(change.change_type) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="实体类型">
            {{ getEntityTypeLabel(change.entity_type) }}
          </el-descriptions-item>
          <el-descriptions-item label="实体ID">
            {{ change.entity_id || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="操作人">
            {{ change.created_by_name || change.created_by || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="变更时间">
            {{ formatDateTime(change.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="状态" :span="2">
            <el-tag v-if="change.is_archived === 1" type="info" size="small">已归档</el-tag>
            <el-tag v-else type="success" size="small">活动</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="变更描述" :span="2">
            <div style="white-space: pre-line; line-height: 1.6;">{{ change.description }}</div>
          </el-descriptions-item>
        </el-descriptions>

        <!-- 数据对比 - 已隐藏，后台仍记录用于后续Excel导出 -->
        <!--
        <el-divider content-position="left">数据变更对比</el-divider>

        <div class="data-comparison">
          <div class="comparison-section">
            <div class="section-header">
              <h4>变更前</h4>
              <el-tag v-if="!change.old_data" type="info" size="small">无数据（新建）</el-tag>
            </div>
            <div v-if="change.old_data" class="data-content">
              <el-scrollbar height="300px">
                <pre class="json-data">{{ formatJSON(change.old_data) }}</pre>
              </el-scrollbar>
            </div>
          </div>

          <div class="comparison-arrow">
            <el-icon :size="24"><Right /></el-icon>
          </div>

          <div class="comparison-section">
            <div class="section-header">
              <h4>变更后</h4>
              <el-tag v-if="!change.new_data" type="danger" size="small">已删除</el-tag>
            </div>
            <div v-if="change.new_data" class="data-content">
              <el-scrollbar height="300px">
                <pre class="json-data">{{ formatJSON(change.new_data) }}</pre>
              </el-scrollbar>
            </div>
          </div>
        </div>
        -->

        <!-- 差异高亮 - 已隐藏，后台仍记录用于后续Excel导出 -->
        <!--
        <template v-if="change.old_data && change.new_data">
          <el-divider content-position="left">字段差异</el-divider>
          <div class="field-diff">
            <el-table :data="fieldDifferences" stripe border size="small">
              <el-table-column prop="field" label="字段名" width="200" />
              <el-table-column prop="oldValue" label="变更前" min-width="200">
                <template #default="{ row }">
                  <span :class="{ 'diff-highlight': row.changed }">
                    {{ formatValue(row.oldValue) }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column prop="newValue" label="变更后" min-width="200">
                <template #default="{ row }">
                  <span :class="{ 'diff-highlight': row.changed }">
                    {{ formatValue(row.newValue) }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column label="变更状态" width="100" align="center">
                <template #default="{ row }">
                  <el-tag v-if="row.changed" type="warning" size="small">已变更</el-tag>
                  <el-tag v-else type="info" size="small">未变更</el-tag>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </template>
        -->
      </template>
    </div>

    <template #footer>
      <span class="dialog-footer">
        <el-button @click="dialogVisible = false">关闭</el-button>
      </span>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Right } from '@element-plus/icons-vue'
import draftChangesApi from '@/services/draft-changes'
import dayjs from 'dayjs'

// Props
const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  changeId: {
    type: [Number, String],  // 支持数字ID和字符串ID（如unsaved_1）
    default: null
  },
  changeData: {  // 新增：直接传递变更数据（用于未保存变更）
    type: Object,
    default: null
  }
})

// Emits
const emit = defineEmits(['update:modelValue'])

// 数据
const loading = ref(false)
const change = ref(null)

// 计算属性
const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
})

const fieldDifferences = computed(() => {
  if (!change.value?.old_data || !change.value?.new_data) {
    return []
  }

  const oldData = change.value.old_data
  const newData = change.value.new_data
  const allKeys = new Set([...Object.keys(oldData), ...Object.keys(newData)])

  const differences = []
  allKeys.forEach(key => {
    const oldValue = oldData[key]
    const newValue = newData[key]
    const changed = JSON.stringify(oldValue) !== JSON.stringify(newValue)

    differences.push({
      field: key,
      oldValue,
      newValue,
      changed
    })
  })

  // 先显示有变更的字段
  return differences.sort((a, b) => b.changed - a.changed)
})

// 监听器
watch(() => props.modelValue, (newVal) => {
  if (newVal) {
    // 如果提供了完整数据，直接使用
    if (props.changeData) {
      change.value = props.changeData
    } else if (props.changeId) {
      // 否则通过API加载
      loadChangeDetail()
    }
  } else {
    change.value = null
  }
})

watch(() => props.changeId, (newVal) => {
  if (newVal && props.modelValue && !props.changeData) {
    loadChangeDetail()
  }
})

watch(() => props.changeData, (newVal) => {
  if (newVal && props.modelValue) {
    change.value = newVal
  }
})

// 方法
const loadChangeDetail = async () => {
  if (!props.changeId) return

  try {
    loading.value = true
    const response = await draftChangesApi.getChangeDetail(props.changeId)
    change.value = response.data
  } catch (error) {
    console.error('Failed to load change detail:', error)
    ElMessage.error('加载变更详情失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    loading.value = false
  }
}

// 格式化方法
const formatDateTime = (datetime) => {
  return datetime ? dayjs(datetime).format('YYYY-MM-DD HH:mm:ss') : '-'
}

const formatJSON = (data) => {
  return JSON.stringify(data, null, 2)
}

const formatValue = (value) => {
  if (value === null || value === undefined) {
    return '-'
  }
  if (typeof value === 'object') {
    return JSON.stringify(value)
  }
  return String(value)
}

const getChangeTypeLabel = (type) => {
  const labels = {
    MATERIAL_CREATED: '物料-新增',
    MATERIAL_UPDATED: '物料-更新',
    MATERIAL_DELETED: '物料-删除',
    ASSIGNMENT_CREATED: '分配-创建',
    ASSIGNMENT_UPDATED: '分配-更新',
    ASSIGNMENT_DELETED: '分配-删除',
    ASSIGNMENT_MOVED: '分配-移动',
    CONTAINER_CREATED: '箱件-创建',
    CONTAINER_UPDATED: '箱件-更新',
    CONTAINER_DELETED: '箱件-删除',
    BATCH_IMPORT: '批量导入'
  }
  return labels[type] || type
}

const getChangeTypeTagType = (type) => {
  if (type.includes('CREATED')) return 'success'
  if (type.includes('UPDATED') || type.includes('MOVED')) return 'warning'
  if (type.includes('DELETED')) return 'danger'
  return 'info'
}

const getEntityTypeLabel = (type) => {
  const labels = {
    material: '物料',
    assignment: '分配关系',
    container: '箱件',
    batch: '批量操作'
  }
  return labels[type] || type
}
</script>

<style scoped lang="scss">
.change-detail {
  .data-comparison {
    display: flex;
    gap: 16px;
    align-items: flex-start;
    margin-top: 16px;

    .comparison-section {
      flex: 1;

      .section-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 12px;

        h4 {
          margin: 0;
          font-size: 14px;
          font-weight: 500;
          color: var(--el-text-color-primary);
        }
      }

      .data-content {
        background-color: var(--el-fill-color-light);
        border-radius: 4px;
        padding: 12px;

        .json-data {
          margin: 0;
          font-family: 'Courier New', monospace;
          font-size: 12px;
          line-height: 1.6;
          color: var(--el-text-color-regular);
          white-space: pre-wrap;
          word-break: break-all;
        }
      }
    }

    .comparison-arrow {
      display: flex;
      align-items: center;
      padding-top: 40px;
      color: var(--el-color-primary);
    }
  }

  .field-diff {
    margin-top: 16px;

    .diff-highlight {
      background-color: #fff3cd;
      padding: 2px 4px;
      border-radius: 2px;
      font-weight: 500;
    }
  }
}
</style>
