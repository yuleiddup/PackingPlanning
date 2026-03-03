<template>
  <div class="column-mapping-step">
    <el-alert
      title="智能列映射"
      type="info"
      :closable="false"
      class="step-alert"
    >
      <p>系统已自动识别大部分列，请确认或手动调整映射关系</p>
      <p class="mapping-stats">
        已映射: <strong>{{ mappedCount }}</strong> / {{ totalColumns }}
        | 必填字段: <strong :class="{ 'text-danger': missingRequiredCount > 0 }">
          {{ requiredFieldsMapped }} / {{ requiredFieldsTotal }}
        </strong>
      </p>
    </el-alert>

    <!-- 映射表格 -->
    <el-table
      :data="mappings"
      class="mapping-table"
      border
      max-height="500"
    >
      <el-table-column
        label="Excel列名"
        prop="excelColumn"
        width="180"
        fixed
      >
        <template #default="{ row }">
          <span class="excel-column-name">{{ row.excelColumn }}</span>
        </template>
      </el-table-column>

      <el-table-column
        label="示例数据"
        prop="sampleData"
        width="150"
      >
        <template #default="{ row }">
          <el-tooltip :content="getSampleDataTooltip(row)" placement="top">
            <span class="sample-data">{{ formatSampleData(row.sampleData) }}</span>
          </el-tooltip>
        </template>
      </el-table-column>

      <el-table-column
        label="映射到系统字段"
        width="250"
      >
        <template #default="{ row }">
          <el-select
            v-model="row.targetField"
            placeholder="选择字段"
            clearable
            filterable
            @change="handleMappingChange"
          >
            <el-option-group
              v-if="row.recommendedFields && row.recommendedFields.length > 0"
              label="推荐字段"
            >
              <el-option
                v-for="field in row.recommendedFields"
                :key="field.value"
                :label="field.label"
                :value="field.value"
              >
                <div class="field-option">
                  <span>{{ field.label }}</span>
                  <el-tag
                    size="small"
                    :type="getConfidenceType(field.confidence)"
                  >
                    {{ getConfidenceLabel(field.confidence) }}
                  </el-tag>
                </div>
              </el-option>
            </el-option-group>

            <el-option-group label="所有字段">
              <el-option
                v-for="field in availableFields"
                :key="field.value"
                :label="field.label"
                :value="field.value"
              />
            </el-option-group>
          </el-select>
        </template>
      </el-table-column>

      <el-table-column
        label="字段说明"
        width="200"
      >
        <template #default="{ row }">
          <span v-if="row.targetField" class="field-description">
            {{ getFieldDescription(row.targetField) }}
          </span>
        </template>
      </el-table-column>

      <el-table-column
        label="必填"
        width="80"
        align="center"
      >
        <template #default="{ row }">
          <el-tag
            v-if="isRequiredField(row.targetField)"
            type="danger"
            size="small"
          >
            必填
          </el-tag>
        </template>
      </el-table-column>

      <el-table-column
        label="状态"
        width="100"
        align="center"
      >
        <template #default="{ row }">
          <el-tag
            v-if="row.targetField"
            type="success"
            size="small"
          >
            已映射
          </el-tag>
          <el-tag
            v-else
            type="info"
            size="small"
          >
            未映射
          </el-tag>
        </template>
      </el-table-column>
    </el-table>

    <!-- 映射统计和快捷操作 -->
    <div class="mapping-actions">
      <div class="stats">
        <el-tag type="success">
          已映射字段: {{ mappedCount }}
        </el-tag>
        <el-tag v-if="missingRequiredCount > 0" type="danger">
          缺少必填字段: {{ missingRequiredCount }}
        </el-tag>
        <el-tag v-else type="success">
          所有必填字段已映射
        </el-tag>
      </div>

      <div class="actions">
        <el-button size="small" @click="autoMap">
          智能映射
        </el-button>
        <el-button size="small" @click="clearMappings">
          清除映射
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { smartColumnMapping, FIELD_DEFINITIONS } from '@/services/columnMappingService'

// Props
const props = defineProps({
  excelColumns: {
    type: Array,
    required: true
  },
  sampleData: {
    type: Array,
    default: () => []
  },
  importType: {
    type: String,
    default: 'packing_list'
  }
})

// Emits
const emit = defineEmits(['mapping-changed'])

// State
const mappings = ref([])

// Computed
const totalColumns = computed(() => props.excelColumns.length)

const mappedCount = computed(() => {
  return mappings.value.filter(m => m.targetField).length
})

const availableFields = computed(() => {
  // 根据导入类型返回可用字段
  const typeFields = {
    packing_list: [
      'container_code', 'material_code', 'material_name', 'quantity',
      'unit', 'weight', 'dimensions', 'remarks', 'category',
      'part_drawing', 'component_drawing', 'manufacturing_order'
    ],
    container_list: [
      'container_code', 'container_name', 'length', 'width', 'height',
      'net_weight', 'gross_weight', 'packaging_method', 'packaging_supplier',
      'packing_drawing', 'batch_number', 'remarks'
    ],
    materials_only: [
      'material_code', 'material_name', 'quantity', 'unit', 'weight',
      'dimensions', 'remarks', 'category', 'part_drawing', 'component_drawing'
    ]
  }

  const fields = typeFields[props.importType] || typeFields.packing_list

  return fields.map(fieldValue => ({
    value: fieldValue,
    label: FIELD_DEFINITIONS[fieldValue]?.label || fieldValue
  }))
})

const requiredFieldsTotal = computed(() => {
  return availableFields.value.filter(f =>
    FIELD_DEFINITIONS[f.value]?.required
  ).length
})

const requiredFieldsMapped = computed(() => {
  const requiredFields = availableFields.value
    .filter(f => FIELD_DEFINITIONS[f.value]?.required)
    .map(f => f.value)

  return mappings.value.filter(m =>
    m.targetField && requiredFields.includes(m.targetField)
  ).length
})

const missingRequiredCount = computed(() => {
  return requiredFieldsTotal.value - requiredFieldsMapped.value
})

// Methods
const isRequiredField = (fieldValue) => {
  return FIELD_DEFINITIONS[fieldValue]?.required || false
}

const getFieldDescription = (fieldValue) => {
  return FIELD_DEFINITIONS[fieldValue]?.description || ''
}

const formatSampleData = (data) => {
  if (!data || data.length === 0) return '(无)'
  const firstValue = data[0]
  if (firstValue === null || firstValue === undefined) return '(空)'
  const str = String(firstValue)
  return str.length > 20 ? str.substring(0, 20) + '...' : str
}

const getSampleDataTooltip = (row) => {
  if (!row.sampleData || row.sampleData.length === 0) return '无示例数据'
  return row.sampleData.slice(0, 5).join(', ')
}

const getConfidenceType = (confidence) => {
  const types = {
    high: 'success',
    medium: 'warning',
    low: 'info'
  }
  return types[confidence] || 'info'
}

const getConfidenceLabel = (confidence) => {
  const labels = {
    high: '高置信度',
    medium: '中等',
    low: '低'
  }
  return labels[confidence] || '未知'
}

const autoMap = () => {
  console.log('🔗 [列映射] 开始智能映射')

  // 使用智能映射服务
  const smartMappings = smartColumnMapping(
    props.excelColumns,
    props.sampleData,
    props.importType
  )

  mappings.value = smartMappings.map((mapping, index) => ({
    excelColumn: mapping.excelColumn,
    targetField: mapping.targetField,
    confidence: mapping.confidence,
    recommendedFields: mapping.recommendedFields || [],
    sampleData: props.sampleData.map(row => row[index]).filter(v => v != null)
  }))

  handleMappingChange()
}

const clearMappings = () => {
  console.log('🗑️ [列映射] 清除所有映射')

  mappings.value.forEach(m => {
    m.targetField = null
  })

  handleMappingChange()
}

const handleMappingChange = () => {
  console.log('🔄 [列映射] 映射已更改')

  // 构建映射对象
  const mappingObj = {}
  mappings.value.forEach(m => {
    if (m.targetField) {
      mappingObj[m.excelColumn] = m.targetField
    }
  })

  emit('mapping-changed', mappingObj)
}

// Lifecycle
onMounted(() => {
  console.log('📊 [列映射] 组件挂载，Excel列:', props.excelColumns.length)

  // 初始化映射
  mappings.value = props.excelColumns.map((col, index) => ({
    excelColumn: col,
    targetField: null,
    confidence: 'none',
    recommendedFields: [],
    sampleData: props.sampleData.map(row => row[index]).filter(v => v != null)
  }))

  // 自动执行智能映射
  autoMap()
})

// Watch for changes
watch(() => props.excelColumns, () => {
  console.log('📊 [列映射] Excel列已更改')
  autoMap()
}, { deep: true })
</script>

<style scoped>
.column-mapping-step {
  .step-alert {
    margin-bottom: 20px;

    .mapping-stats {
      margin-top: 8px;
      font-size: 14px;

      .text-danger {
        color: #f56c6c;
      }
    }
  }

  .mapping-table {
    margin-bottom: 20px;

    .excel-column-name {
      font-weight: 500;
      color: #303133;
    }

    .sample-data {
      font-size: 13px;
      color: #606266;
    }

    .field-option {
      display: flex;
      justify-content: space-between;
      align-items: center;
      width: 100%;
    }

    .field-description {
      font-size: 12px;
      color: #909399;
    }
  }

  .mapping-actions {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 16px;
    background: #f5f7fa;
    border-radius: 4px;

    .stats {
      display: flex;
      gap: 12px;
    }

    .actions {
      display: flex;
      gap: 8px;
    }
  }
}
</style>
