<template>
  <el-dialog
    v-model="dialogVisible"
    title="未分配物料提醒"
    width="600px"
    :close-on-click-modal="false"
    destroy-on-close
  >
    <div class="unassigned-materials-dialog">
      <!-- 警告提示 -->
      <el-alert
        type="warning"
        :closable="false"
        show-icon
        class="alert-section"
      >
        <template #title>
          <div class="alert-title">
            <span>存在 <strong>{{ materialCount }}</strong> 个物料尚未分配到箱件</span>
          </div>
        </template>
        <div class="alert-description">
          方案无法发布，请按以下步骤操作：
          <ol style="margin-top: 8px; padding-left: 20px;">
            <li>进入装箱方案编辑页面</li>
            <li>将物料拖拽分配到相应的箱件</li>
            <li><strong style="color: #f56c6c;">点击"保存方案"按钮保存修改</strong></li>
            <li>返回列表页后即可发布</li>
          </ol>
        </div>
      </el-alert>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button type="primary" @click="handleGoToEdit">
          <el-icon><Edit /></el-icon>
          进入装箱方案编辑
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { Edit } from '@element-plus/icons-vue'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  planId: {
    type: Number,
    default: null
  },
  materialCount: {
    type: Number,
    default: 0
  }
})

const emit = defineEmits(['update:modelValue', 'close'])

const router = useRouter()

// 对话框显示状态
const dialogVisible = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value)
})

// 关闭对话框
const handleClose = () => {
  dialogVisible.value = false
  emit('close')
}

// 进入编辑页面
const handleGoToEdit = () => {
  // 关闭对话框
  dialogVisible.value = false

  // 检查planId是否有效
  if (!props.planId) {
    console.error('Plan ID is required for navigation')
    return
  }

  // 导航到装箱方案编辑页面
  router.push({
    path: `/packing-plans/${props.planId}/edit`,
    query: {
      // 可以传递查询参数，用于高亮未分配物料
      highlight: 'unassigned'
    }
  })
}
</script>

<style scoped lang="scss">
.unassigned-materials-dialog {
  .alert-section {
    .alert-title {
      font-size: 16px;
      margin-bottom: 8px;

      strong {
        color: var(--el-color-warning);
        font-size: 18px;
        padding: 0 4px;
      }
    }

    .alert-description {
      font-size: 14px;
      color: var(--el-text-color-regular);
      margin-top: 8px;
      line-height: 1.6;
    }
  }
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}
</style>
