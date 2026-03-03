<template>
  <el-dialog
    v-model="dialogVisible"
    title="变更汇总预览"
    width="700px"
    :close-on-click-modal="false"
    destroy-on-close
  >
    <div v-loading="loading" class="changelog-preview">
      <template v-if="changelog">
        <!-- 统计卡片 -->
        <div class="summary-cards">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <div class="stat-icon material-icon">
                <el-icon><Box /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-label">物料变更</div>
                <div class="stat-value">{{ getTotalChanges(changelog.summary.materials) }}</div>
                <div class="stat-details">
                  <span class="detail-item success">
                    +{{ changelog.summary.materials.added || 0 }}
                  </span>
                  <span class="detail-item warning">
                    ~{{ changelog.summary.materials.updated || 0 }}
                  </span>
                  <span class="detail-item danger">
                    -{{ changelog.summary.materials.deleted || 0 }}
                  </span>
                </div>
              </div>
            </div>
          </el-card>

          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <div class="stat-icon container-icon">
                <el-icon><Folder /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-label">箱件变更</div>
                <div class="stat-value">{{ getTotalChanges(changelog.summary.containers) }}</div>
                <div class="stat-details">
                  <span class="detail-item success">
                    +{{ changelog.summary.containers.added || 0 }}
                  </span>
                  <span class="detail-item warning">
                    ~{{ changelog.summary.containers.updated || 0 }}
                  </span>
                  <span class="detail-item danger">
                    -{{ changelog.summary.containers.deleted || 0 }}
                  </span>
                </div>
              </div>
            </div>
          </el-card>

          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <div class="stat-icon assignment-icon">
                <el-icon><Connection /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-label">分配变更</div>
                <div class="stat-value">{{ getTotalChanges(changelog.summary.assignments) }}</div>
                <div class="stat-details">
                  <span class="detail-item success">
                    +{{ changelog.summary.assignments.created || 0 }}
                  </span>
                  <span class="detail-item warning">
                    ~{{ changelog.summary.assignments.updated || 0 }}
                  </span>
                  <span class="detail-item info">
                    ↔{{ changelog.summary.assignments.moved || 0 }}
                  </span>
                  <span class="detail-item danger">
                    -{{ changelog.summary.assignments.deleted || 0 }}
                  </span>
                </div>
              </div>
            </div>
          </el-card>
        </div>

        <!-- 总变更数 -->
        <el-alert
          :title="`总计 ${changelog.summary.total_changes} 项变更`"
          type="info"
          :closable="false"
          style="margin: 16px 0"
        />

        <!-- 变更亮点 -->
        <el-divider content-position="left">变更亮点</el-divider>
        <div v-if="changelog.summary.highlights && changelog.summary.highlights.length > 0" class="highlights-section">
          <ul class="highlights-list">
            <li v-for="(highlight, index) in changelog.summary.highlights" :key="index" class="highlight-item">
              <el-icon class="highlight-icon"><CircleCheck /></el-icon>
              <span>{{ highlight }}</span>
            </li>
          </ul>
        </div>
        <el-empty v-else description="暂无变更亮点" :image-size="100" />

        <!-- 生成时间 -->
        <div class="meta-info">
          <el-text type="info" size="small">
            生成时间: {{ formatDateTime(changelog.generated_at) }}
          </el-text>
        </div>
      </template>

      <el-empty v-else-if="!loading" description="暂无变更记录" />
    </div>

    <template #footer>
      <span class="dialog-footer">
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button v-if="showConfirm" type="primary" @click="handleConfirm">
          确认发布
        </el-button>
      </span>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Box, Folder, Connection, CircleCheck } from '@element-plus/icons-vue'
import draftChangesApi from '@/services/draft-changes'
import dayjs from 'dayjs'

// Props
const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  planId: {
    type: Number,
    default: null
  },
  showConfirm: {
    type: Boolean,
    default: false
  }
})

// Emits
const emit = defineEmits(['update:modelValue', 'confirm'])

// 数据
const loading = ref(false)
const changelog = ref(null)

// 计算属性
const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
})

// 监听器
watch(() => props.planId, (newVal) => {
  if (newVal && props.modelValue) {
    loadChangelog()
  }
})

watch(() => props.modelValue, (newVal) => {
  if (newVal && props.planId) {
    loadChangelog()
  } else if (!newVal) {
    changelog.value = null
  }
})

// 方法
const loadChangelog = async () => {
  if (!props.planId) return

  try {
    loading.value = true
    const response = await draftChangesApi.getChangelogPreview(props.planId)
    changelog.value = response.data
  } catch (error) {
    console.error('Failed to load changelog:', error)
    ElMessage.error('加载变更汇总失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    loading.value = false
  }
}

const getTotalChanges = (category) => {
  if (!category) return 0
  return Object.values(category).reduce((sum, val) => sum + (val || 0), 0)
}

const formatDateTime = (datetime) => {
  return datetime ? dayjs(datetime).format('YYYY-MM-DD HH:mm:ss') : '-'
}

const handleConfirm = () => {
  emit('confirm', changelog.value)
}

// 暴露方法
defineExpose({
  loadChangelog
})
</script>

<style scoped lang="scss">
.changelog-preview {
  .summary-cards {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 16px;
    margin-bottom: 16px;

    .stat-card {
      :deep(.el-card__body) {
        padding: 16px;
      }

      .stat-content {
        display: flex;
        align-items: center;
        gap: 12px;

        .stat-icon {
          width: 48px;
          height: 48px;
          border-radius: 8px;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 24px;

          &.material-icon {
            background-color: #e3f2fd;
            color: #1976d2;
          }

          &.container-icon {
            background-color: #f3e5f5;
            color: #7b1fa2;
          }

          &.assignment-icon {
            background-color: #e8f5e9;
            color: #388e3c;
          }
        }

        .stat-info {
          flex: 1;

          .stat-label {
            font-size: 12px;
            color: var(--el-text-color-secondary);
            margin-bottom: 4px;
          }

          .stat-value {
            font-size: 24px;
            font-weight: 600;
            color: var(--el-text-color-primary);
            margin-bottom: 4px;
          }

          .stat-details {
            display: flex;
            gap: 8px;
            font-size: 12px;

            .detail-item {
              &.success {
                color: var(--el-color-success);
              }
              &.warning {
                color: var(--el-color-warning);
              }
              &.danger {
                color: var(--el-color-danger);
              }
              &.info {
                color: var(--el-color-info);
              }
            }
          }
        }
      }
    }
  }

  .highlights-section {
    .highlights-list {
      list-style: none;
      padding: 0;
      margin: 0;

      .highlight-item {
        display: flex;
        align-items: flex-start;
        gap: 8px;
        padding: 8px 0;
        border-bottom: 1px solid var(--el-border-color-lighter);

        &:last-child {
          border-bottom: none;
        }

        .highlight-icon {
          color: var(--el-color-success);
          font-size: 16px;
          margin-top: 2px;
          flex-shrink: 0;
        }

        span {
          flex: 1;
          color: var(--el-text-color-regular);
          line-height: 1.6;
        }
      }
    }
  }

  .meta-info {
    margin-top: 16px;
    text-align: right;
  }
}
</style>
