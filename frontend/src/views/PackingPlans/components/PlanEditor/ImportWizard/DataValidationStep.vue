<template>
  <div class="data-validation-step">
    <!-- 验证统计 -->
    <el-alert
      :title="validationSummary"
      :type="validationAlertType"
      :closable="false"
      show-icon
      class="validation-summary"
    >
      <template #default>
        <div class="validation-stats">
          <span class="stat-item valid">
            <el-icon><SuccessFilled /></el-icon>
            有效: {{ validCount }}
          </span>
          <span class="stat-item warning">
            <el-icon><WarningFilled /></el-icon>
            警告: {{ warningCount }}
          </span>
          <span class="stat-item error">
            <el-icon><CircleCloseFilled /></el-icon>
            错误: {{ errorCount }}
          </span>
          <span class="stat-item total">
            总计: {{ totalCount }}
          </span>
        </div>
      </template>
    </el-alert>

    <!-- 筛选工具栏 -->
    <div class="filter-toolbar">
      <el-radio-group v-model="filterType" size="small">
        <el-radio-button value="all">全部 ({{ totalCount }})</el-radio-button>
        <el-radio-button value="valid">有效 ({{ validCount }})</el-radio-button>
        <el-radio-button value="warning">警告 ({{ warningCount }})</el-radio-button>
        <el-radio-button value="error">错误 ({{ errorCount }})</el-radio-button>
      </el-radio-group>

      <div class="toolbar-right">
        <el-input
          v-model="searchText"
          placeholder="搜索..."
          clearable
          size="small"
          style="width: 200px"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
      </div>
    </div>

    <!-- 数据预览表格 -->
    <el-table
      :data="filteredData"
      border
      stripe
      height="400"
      :row-class-name="getRowClassName"
      class="validation-table"
    >
      <!-- 行号 -->
      <el-table-column type="index" label="#" width="60" fixed />

      <!-- 验证状态 -->
      <el-table-column label="状态" width="80" fixed>
        <template #default="{ row }">
          <el-tag v-if="row.validationStatus === 'valid'" type="success" size="small">
            <el-icon><SuccessFilled /></el-icon>
          </el-tag>
          <el-tag v-else-if="row.validationStatus === 'warning'" type="warning" size="small">
            <el-icon><WarningFilled /></el-icon>
          </el-tag>
          <el-tag v-else type="danger" size="small">
            <el-icon><CircleCloseFilled /></el-icon>
          </el-tag>
        </template>
      </el-table-column>

      <!-- 验证消息 -->
      <el-table-column label="验证信息" width="250">
        <template #default="{ row }">
          <div v-if="row.validationMessages && row.validationMessages.length > 0" class="validation-messages">
            <div
              v-for="(msg, index) in row.validationMessages"
              :key="index"
              :class="['validation-message', msg.type]"
            >
              <el-icon v-if="msg.type === 'error'"><CircleCloseFilled /></el-icon>
              <el-icon v-else><WarningFilled /></el-icon>
              <span>{{ msg.message }}</span>
            </div>
          </div>
          <span v-else class="no-issues">无问题</span>
        </template>
      </el-table-column>

      <!-- 动态字段列 -->
      <el-table-column
        v-for="field in displayFields"
        :key="field.key"
        :label="field.label"
        :prop="field.key"
        :width="field.width || 120"
        show-overflow-tooltip
      >
        <template #default="{ row }">
          <span :class="{ 'field-error': hasFieldError(row, field.key) }">
            {{ row[field.key] }}
          </span>
        </template>
      </el-table-column>
    </el-table>

    <!-- 验证详情展开面板 -->
    <el-collapse v-if="errorCount > 0" v-model="activeCollapse" class="error-details">
      <el-collapse-item title="错误详情" name="errors">
        <el-descriptions :column="1" border>
          <el-descriptions-item
            v-for="(error, index) in errorDetails"
            :key="index"
            :label="`第 ${error.rowIndex} 行`"
          >
            <el-tag type="danger" size="small">{{ error.field }}</el-tag>
            {{ error.message }}
          </el-descriptions-item>
        </el-descriptions>
      </el-collapse-item>
    </el-collapse>

    <!-- 操作提示 -->
    <div v-if="canProceed" class="proceed-hint">
      <el-alert type="success" :closable="false">
        <template #default>
          <el-icon><SuccessFilled /></el-icon>
          数据验证通过，可以继续下一步
        </template>
      </el-alert>
    </div>
    <div v-else-if="warningCount > 0 && errorCount === 0" class="proceed-hint">
      <el-alert type="warning" :closable="false">
        <template #default>
          <el-icon><WarningFilled /></el-icon>
          存在警告信息，建议检查后再继续
        </template>
      </el-alert>
    </div>
    <div v-else class="proceed-hint">
      <el-alert type="error" :closable="false">
        <template #default>
          <el-icon><CircleCloseFilled /></el-icon>
          存在错误，必须修复后才能继续
        </template>
      </el-alert>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { SuccessFilled, WarningFilled, CircleCloseFilled, Search } from '@element-plus/icons-vue'

const props = defineProps({
  validationData: {
    type: Array,
    default: () => []
  },
  importType: {
    type: String,
    required: true
  }
})

const emit = defineEmits(['update:can-proceed'])

// 筛选和搜索状态
const filterType = ref('all')
const searchText = ref('')
const activeCollapse = ref(['errors'])

// 验证统计
const validCount = computed(() => {
  return props.validationData.filter(row => row.validationStatus === 'valid').length
})

const warningCount = computed(() => {
  return props.validationData.filter(row => row.validationStatus === 'warning').length
})

const errorCount = computed(() => {
  return props.validationData.filter(row => row.validationStatus === 'error').length
})

const totalCount = computed(() => {
  return props.validationData.length
})

// 是否可以继续
const canProceed = computed(() => {
  return errorCount.value === 0 && totalCount.value > 0
})

// 监听是否可以继续，通知父组件
watch(canProceed, (value) => {
  emit('update:can-proceed', value)
}, { immediate: true })

// 验证汇总信息
const validationSummary = computed(() => {
  if (errorCount.value > 0) {
    return `发现 ${errorCount.value} 个错误，必须修复后才能继续`
  } else if (warningCount.value > 0) {
    return `发现 ${warningCount.value} 个警告，建议检查后再继续`
  } else if (validCount.value > 0) {
    return `所有数据验证通过，共 ${validCount.value} 条记录`
  } else {
    return '无数据'
  }
})

// 验证提示框类型
const validationAlertType = computed(() => {
  if (errorCount.value > 0) return 'error'
  if (warningCount.value > 0) return 'warning'
  if (validCount.value > 0) return 'success'
  return 'info'
})

// 筛选后的数据
const filteredData = computed(() => {
  let data = props.validationData

  // 按类型筛选
  if (filterType.value !== 'all') {
    data = data.filter(row => row.validationStatus === filterType.value)
  }

  // 搜索过滤
  if (searchText.value) {
    const search = searchText.value.toLowerCase()
    data = data.filter(row => {
      return Object.values(row).some(value => {
        return String(value).toLowerCase().includes(search)
      })
    })
  }

  return data
})

// 显示字段（根据导入类型动态调整）
const displayFields = computed(() => {
  const baseFields = [
    { key: 'container_code', label: '箱号', width: 150 },
    { key: 'material_code', label: '物料号', width: 150 },
    { key: 'description', label: '物料描述', width: 200 },
    { key: 'quantity', label: '数量', width: 100 }
  ]

  if (props.importType === 'container_list') {
    return [
      { key: 'container_code', label: '箱号', width: 150 },
      { key: 'container_name', label: '箱名称', width: 200 },
      { key: 'length', label: '长(cm)', width: 100 },
      { key: 'width', label: '宽(cm)', width: 100 },
      { key: 'height', label: '高(cm)', width: 100 },
      { key: 'gross_weight', label: '毛重(kg)', width: 100 }
    ]
  } else if (props.importType === 'materials_only') {
    return [
      { key: 'material_code', label: '物料号', width: 150 },
      { key: 'description', label: '物料描述', width: 200 },
      { key: 'quantity', label: '数量', width: 100 },
      { key: 'unit', label: '单位', width: 80 },
      { key: 'weight', label: '重量', width: 100 }
    ]
  }

  return baseFields
})

// 错误详情列表
const errorDetails = computed(() => {
  const details = []
  props.validationData.forEach((row, rowIndex) => {
    if (row.validationMessages) {
      row.validationMessages.forEach(msg => {
        if (msg.type === 'error') {
          details.push({
            rowIndex: rowIndex + 1,
            field: msg.field || '未知字段',
            message: msg.message
          })
        }
      })
    }
  })
  return details
})

// 表格行样式
const getRowClassName = ({ row }) => {
  if (row.validationStatus === 'error') return 'row-error'
  if (row.validationStatus === 'warning') return 'row-warning'
  return 'row-valid'
}

// 检查字段是否有错误
const hasFieldError = (row, fieldKey) => {
  if (!row.validationMessages) return false
  return row.validationMessages.some(
    msg => msg.type === 'error' && msg.field === fieldKey
  )
}
</script>

<style scoped>
.data-validation-step {
  padding: 20px 0;
}

.validation-summary {
  margin-bottom: 20px;
}

.validation-stats {
  display: flex;
  gap: 20px;
  align-items: center;
  font-size: 14px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.stat-item.valid {
  color: #67c23a;
}

.stat-item.warning {
  color: #e6a23c;
}

.stat-item.error {
  color: #f56c6c;
}

.stat-item.total {
  color: #606266;
  font-weight: 500;
}

.filter-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.toolbar-right {
  display: flex;
  gap: 10px;
  align-items: center;
}

.validation-table {
  margin-bottom: 20px;
}

.validation-table :deep(.row-error) {
  background-color: #fef0f0;
}

.validation-table :deep(.row-warning) {
  background-color: #fdf6ec;
}

.validation-table :deep(.row-valid) {
  background-color: #f0f9ff;
}

.validation-messages {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.validation-message {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
}

.validation-message.error {
  color: #f56c6c;
}

.validation-message.warning {
  color: #e6a23c;
}

.no-issues {
  color: #67c23a;
  font-size: 12px;
}

.field-error {
  color: #f56c6c;
  font-weight: 500;
}

.error-details {
  margin-bottom: 20px;
}

.proceed-hint {
  margin-top: 15px;
}
</style>
