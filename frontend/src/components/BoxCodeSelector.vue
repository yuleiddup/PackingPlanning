<template>
  <div class="box-code-selector">
    <div class="box-code-input-group">
      <div class="prefix-selector">
        <label>模块代码</label>

        <!-- 主下拉框 - 使用修复后的Element Plus -->
        <div style="margin-bottom: 10px;">
          <el-select
            v-model="selectedPrefix"
            placeholder="请选择模块代码"
            @change="onPrefixChange"
            @blur="handleBlur"
            :disabled="disabled"
            filterable
            clearable
            style="width: 100%"
            :teleported="false"
            popper-class="prefix-dropdown"
          >
            <el-option
              v-for="prefix in availablePrefixes"
              :key="prefix.prefix_code"
              :label="`${prefix.prefix_code} - ${prefix.rule_name}`"
              :value="prefix.prefix_code"
            />
          </el-select>
        </div>
        
      </div>

      <div class="sequence-info" v-if="selectedPrefix">
        <div class="sequence-row">
          <div class="sequence-input">
            <label>起始大箱序号</label>
            <el-input-number
              v-model="sequence"
              :min="1"
              :max="999"
              :disabled="autoNumber"
              @change="onSequenceChange"
              @blur="handleBlur"
            />
          </div>
        </div>

        <div class="totals-row">
          <div class="total-input">
            <label>大箱总数</label>
            <el-input-number
              v-model="total"
              :min="1"
              :max="999"
              @change="onTotalChange"
              @blur="handleBlur"
            />
          </div>

          <div class="sub-box-control" v-if="supportsCount && showBatchGeneration">
            <el-checkbox v-model="hasSubBoxesInternal" @change="onHasSubBoxesChange">
              有小箱
            </el-checkbox>
          </div>

          <div class="count-input" v-if="supportsCount">
            <label>每大箱小箱数</label>
            <el-input-number
              v-model="count"
              :min="1"
              :max="99"
              :disabled="!hasSubBoxesInternal"
              @change="onCountChange"
              @blur="handleBlur"
            />
          </div>
        </div>
      </div>

      <div class="auto-number-control" v-if="selectedPrefix">
        <el-checkbox v-model="autoNumber" @change="onAutoNumberChange">
          自动取号
        </el-checkbox>
      </div>
    </div>

    <div class="generated-code" v-if="generatedCode">
      <label>生成的箱号:</label>
      <el-input
        v-model="generatedCode"
        readonly
        :class="{ 'valid-code': isValidCode, 'invalid-code': !isValidCode }"
        @blur="handleBlur"
        @focus="() => emit('focus', generatedCode)"
      >
        <template #append>
          <el-button @click="copyToClipboard">复制</el-button>
        </template>
      </el-input>
    </div>

    <div class="validation-result" v-if="validationMessage">
      <el-alert
        :title="validationMessage"
        :type="isValidCode ? 'success' : 'error'"
        :closable="false"
        show-icon
      />
    </div>

    <div class="batch-generation" v-if="selectedPrefix">
      <div class="batch-info" v-if="showBatchGeneration">
        <el-alert
          :title="hasSubBoxesInternal ?
            `将生成 ${total} 个大箱，每箱 ${count} 个小箱，共计 ${total * count} 个箱号` :
            `将生成 ${total} 个箱号`"
          type="info"
          :closable="false"
          show-icon
        />
      </div>
      <div class="generation-buttons">
        <el-button v-if="showBatchGeneration" type="primary" @click="generateBatch" :loading="generating">
          <el-icon><Lightning /></el-icon>
          批量生成 {{ hasSubBoxesInternal ? total * count : total }} 个箱号
        </el-button>
        <el-button type="warning" @click="refreshPrefixes" :loading="generating">
          <el-icon><Refresh /></el-icon>
          刷新模块代码
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { QuestionFilled, Lightning, Refresh } from '@element-plus/icons-vue'
import { boxCodeApi } from '@/services/box-codes'
import { containerPrefixApi } from '@/api/container-prefixes'
import { settingsApi } from '@/api/settings'

const props = defineProps({
  modelValue: {
    type: String,
    default: ''
  },
  disabled: {
    type: Boolean,
    default: false
  },
  showBatchGeneration: {
    type: Boolean,
    default: false
  },
  planId: {
    type: [String, Number],
    default: null
  },
  existingContainers: {
    type: Array,
    default: () => []
  },
  hasSubBoxes: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue', 'batch-generated', 'prefix-changed', 'blur', 'focus', 'change'])

// 新增props用于接收包装信息
const packagingInfo = defineModel('packagingInfo', {
  type: Object,
  default: () => ({})
})

// 响应式数据
const availablePrefixes = ref([])
const selectedPrefix = ref('')
const sequence = ref(1)
const total = ref(1)
const count = ref(1)
const autoNumber = ref(true)
const generatedCode = ref('')
const validationMessage = ref('')
const isValidCode = ref(false)
const generating = ref(false)
const hasSubBoxesInternal = ref(false) // 内部状态，控制是否有小箱
const defaultCodeRule = ref(null) // 存储默认编码规则
const isUpdatingCode = ref(false) // 防止无限循环的标志位
const isAnalyzing = ref(false) // 防止重复分析的标志位
let analyzeDebounceTimer = null // 防抖定时器

const supportsCount = computed(() => {
  const prefix = availablePrefixes.value.find(p => p.prefix_code === selectedPrefix.value)
  return prefix && (prefix.pattern && (prefix.pattern.includes('{sub_box_count}') || prefix.pattern.includes('{count}')))
})

// 监听器
watch(() => props.modelValue, (newValue) => {
  if (newValue && newValue !== generatedCode.value) {
    parseBoxCode(newValue)
  } else if (!newValue && generatedCode.value) {
    // 处理表单重置的情况
    generatedCode.value = ''
    selectedPrefix.value = ''
    sequence.value = 1
    total.value = 1
    count.value = 1
    validationMessage.value = ''
    isValidCode.value = false
  }
})

watch(() => props.hasSubBoxes, (newValue) => {
  hasSubBoxesInternal.value = newValue
})

watch([selectedPrefix, sequence, total, count, hasSubBoxesInternal], () => {
  // 防止无限循环：如果正在更新代码，则不触发
  if (isUpdatingCode.value) {
    return
  }

  if (selectedPrefix.value) {
    generateSingleCode()
  }
}, { deep: true })

// 监听已有容器变化，重新分析编号（使用防抖避免重复触发）
watch(() => props.existingContainers, () => {
  if (selectedPrefix.value && autoNumber.value) {
    // 使用防抖，避免短时间内多次触发
    if (analyzeDebounceTimer) {
      clearTimeout(analyzeDebounceTimer)
    }
    analyzeDebounceTimer = setTimeout(() => {
      getNextSequenceNumber(false) // 传入 false 表示不显示提示
    }, 300)
  }
}, { deep: true })

// 方法
const handleBlur = () => {
  // 触发 Element Plus 表单验证的 blur 事件
  emit('blur', generatedCode.value)
}

// 智能清理分隔符：移除尾部和连续的分隔符
const cleanupSeparators = (code) => {
  // 常见分隔符字符
  const separators = ['-', '/', '_', '.', ' ']

  // 移除尾部的分隔符
  let cleaned = code
  let changed = true
  while (changed) {
    changed = false
    for (const sep of separators) {
      if (cleaned.endsWith(sep)) {
        cleaned = cleaned.slice(0, -1)
        changed = true
      }
    }
  }

  // 移除连续的相同分隔符（例如：-- 或 //）
  for (const sep of separators) {
    const doubleSep = sep + sep
    while (cleaned.includes(doubleSep)) {
      cleaned = cleaned.replace(doubleSep, sep)
    }
  }

  return cleaned
}

const loadDefaultCodeRule = async () => {
  try {
    // 获取所有编码规则
    const response = await settingsApi.getContainerCodeRules()

    if (response.data && Array.isArray(response.data)) {
      // 找到默认规则
      const defaultRule = response.data.find(rule => rule.is_default === true)

      if (defaultRule && defaultRule.pattern_data) {
        defaultCodeRule.value = defaultRule
        return true
      }
    }
    return false
  } catch (error) {
    console.error('加载默认编码规则失败:', error)
    return false
  }
}

const loadAvailablePrefixes = async () => {
  try {
    // 使用container prefixes API加载用户维护的模块代码数据
    const response = await containerPrefixApi.getContainerPrefixes()

    // 检查响应数据
    if (response.data && Array.isArray(response.data)) {
      // 转换数据格式：从容器前缀格式转换为箱号选择器需要的格式
      const transformedPrefixes = response.data.map(prefix => ({
        id: prefix.id,
        prefix_code: prefix.prefix,  // prefix -> prefix_code
        rule_name: prefix.name,      // name -> rule_name
        description: prefix.description,
        sort_order: prefix.sort_order,
        pattern: `{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}` // 默认编码模式，包含小箱信息
      }))

      // 按照sort_order排序
      transformedPrefixes.sort((a, b) => a.sort_order - b.sort_order)

      // 设置数据
      availablePrefixes.value = transformedPrefixes

      return true
    }
    return false
  } catch (error) {
    console.error('加载模块代码失败:', error)
    return false
  }
}

const onPrefixChange = async () => {
  emit('prefix-changed', selectedPrefix.value)

  // 设置标志位，防止触发 watch 导致无限循环
  isUpdatingCode.value = true

  if (autoNumber.value) {
    await getNextSequenceNumber()
  }

  // 根据TC三期编码规范调整默认值
  const prefix = availablePrefixes.value.find(p => p.prefix_code === selectedPrefix.value)
  if (prefix) {
    // 新格式：模块-大箱序号/大箱总数-小箱序号/小箱总数
    if (!supportsCount.value) {
      count.value = 1  // 默认每个大箱1个小箱
    }

    // 如果启用了批量生成模式，设置更合理的默认值
    if (props.showBatchGeneration) {
      if (total.value === 1 && count.value === 1) {
        total.value = 3  // 默认生成3个大箱
        ElMessage.info('批量生成模式：已设置默认值为3个大箱，您可以根据需要调整')
      }
    }
  }

  // 使用 nextTick 确保所有更新完成后再重置标志位并生成代码
  await nextTick()
  isUpdatingCode.value = false

  // 手动触发一次代码生成
  if (selectedPrefix.value) {
    generateSingleCode()
  }
}

const onSequenceChange = () => {
  if (autoNumber.value) {
    autoNumber.value = false
  }
}

const onTotalChange = () => {
  // 修复bug：总数变化时不应该修改起始序号
  // 起始序号应该基于现有箱件的最大序号来确定，而不是基于总数
  // 只有当用户手动修改序号或启用自动取号时才应该改变序号
  
  // 如果启用了自动取号，重新获取序号（基于现有箱件分析）
  if (autoNumber.value && selectedPrefix.value) {
    getNextSequenceNumber()
  }
  
  // 总数变化时重新生成箱号以更新显示
  if (selectedPrefix.value) {
    generateSingleCode()
  }
}


const onCountChange = () => {
  // 数量变化时重新生成箱号
}

const onHasSubBoxesChange = () => {
  // 当切换是否有小箱时，重新生成箱号
  if (!hasSubBoxesInternal.value) {
    // 如果取消勾选"有小箱"，将count设为1
    count.value = 1
  }
  generateSingleCode()
}

const onAutoNumberChange = async () => {
  if (autoNumber.value && selectedPrefix.value) {
    await getNextSequenceNumber()
  }
}

// 只读的箱号解析函数（不修改组件状态）
const parseBoxCodeReadOnly = (code) => {
  if (!code) return null

  // 定义可能的箱号格式模式（与parseBoxCode使用相同的模式）
  const patterns = [
    /^([A-Z]+)-(\d+)\/(\d+)-(\d+)\/(\d+)$/,  // 格式: PREFIX-01/03-1/2
    /^([A-Z]+)-(\d+)-(\d+)$/,                 // 格式: PREFIX-01-02
    /^([A-Z]+)\.(\d+)_(\d+)$/,                // 格式: PREFIX.01_02
    /^([A-Z]+)-(\d+)\/(\d+)$/,                // 格式: PREFIX-01/03 (无小箱)
    /^([A-Z]+)-(\d+)$/                         // 格式: PREFIX-01 (简单格式)
  ]

  for (const pattern of patterns) {
    const match = code.match(pattern)
    if (match) {
      return {
        prefix: match[1],
        sequence: parseInt(match[2]),
        total: match[3] ? parseInt(match[3]) : parseInt(match[2]),
        subBoxSequence: match[4] ? parseInt(match[4]) : 1,
        subBoxCount: match[5] ? parseInt(match[5]) : 1
      }
    }
  }

  return null
}

// 分析方案内已有箱件的编号情况
const analyzePlanContainers = () => {
  const result = {
    maxSequence: 0,
    totalContainers: 0,
    existingCodes: []
  }

  if (!props.existingContainers || !Array.isArray(props.existingContainers)) {
    return result
  }

  // 过滤出相同模块代码且属于当前方案的箱件
  const samePrefix = props.existingContainers.filter(container => {
    // 必须有箱号编码
    if (!container.container_code) return false

    // 使用只读解析函数，不修改组件状态
    const parsed = parseBoxCodeReadOnly(container.container_code)
    if (!parsed || parsed.prefix !== selectedPrefix.value) {
      return false
    }

    // 必须属于当前方案（如果提供了plan_id）
    if (props.planId && container.plan_id && container.plan_id.toString() !== props.planId.toString()) {
      return false
    }

    return true
  })

  if (samePrefix.length === 0) {
    return result
  }

  // 解析箱号获取序号信息
  const sequences = []
  const totalCounts = []

  samePrefix.forEach(container => {
    const code = container.container_code
    result.existingCodes.push(code)

    // 使用只读解析函数，不修改组件状态
    const parsed = parseBoxCodeReadOnly(code)
    if (parsed && parsed.sequence) {
      sequences.push(parsed.sequence)
      if (parsed.total) {
        totalCounts.push(parsed.total)
      }
    }
  })

  if (sequences.length > 0) {
    result.maxSequence = Math.max(...sequences)
    result.totalContainers = Math.max(...totalCounts)
  }

  // 只在开发环境输出简化的日志
  if (import.meta.env.DEV) {
    console.log(`[BoxCode] 分析结果: 模块=${selectedPrefix.value}, 同模块箱件=${samePrefix.length}, 最大序号=${result.maxSequence}`)
  }

  return result
}

const getNextSequenceNumber = async (showMessage = true) => {
  if (!selectedPrefix.value) return

  // 防止重复分析
  if (isAnalyzing.value) {
    return
  }
  isAnalyzing.value = true

  try {
    // 首先分析方案内已有的箱件
    const planContainers = analyzePlanContainers()

    if (planContainers.maxSequence > 0) {
      // 如果方案内已有箱件，基于方案内的箱件编号
      const nextSequence = planContainers.maxSequence + 1

      // 只有在自动取号时才更新起始序号
      if (autoNumber.value) {
        sequence.value = nextSequence
      }

      // 只在自动取号且 showMessage 为 true 时给出提示
      if (autoNumber.value && showMessage) {
        ElMessage.info(`已设置起始序号为 ${nextSequence}（基于现有箱件）`)
      }
      return
    }

    // 如果方案内没有箱件，从1开始生成
    sequence.value = 1
  } catch (error) {
    console.error('获取下一个序号失败:', error)
    if (showMessage) {
      ElMessage.error('获取下一个序号失败')
    }
  } finally {
    isAnalyzing.value = false
  }
}

const generateSingleCode = async () => {
  if (!selectedPrefix.value) return

  try {
    // 如果没有勾选"有小箱"，直接使用本地生成（避免后端API添加不必要的后缀）
    if (!hasSubBoxesInternal.value) {
      console.log('没有勾选"有小箱"，使用本地生成（不带小箱后缀）')
      const localCode = generateCodeLocally()
      if (localCode) {
        generatedCode.value = localCode
        emit('update:modelValue', generatedCode.value)
        emit('change', generatedCode.value)
        isValidCode.value = true
        validationMessage.value = '箱号生成成功（本地生成）'
      }
      return
    }

    // 有小箱时，尝试使用后端API生成
    try {
      const effectiveSubBoxCount = count.value

      // 计算正确的总箱数（基于现有箱件分析）
      const planContainers = analyzePlanContainers()
      let actualTotalCount
      if (planContainers.maxSequence > 0) {
        const minTotalForExisting = planContainers.maxSequence
        const minTotalForNew = sequence.value + total.value - 1
        actualTotalCount = Math.max(minTotalForExisting, minTotalForNew, total.value)
      } else {
        actualTotalCount = sequence.value + total.value - 1
      }

      console.log('单个箱号生成参数（有小箱）:', {
        sequence: sequence.value,
        total: total.value,
        actualTotalCount: actualTotalCount,
        effectiveSubBoxCount: effectiveSubBoxCount
      })

      const response = await boxCodeApi.generateBoxCode({
        prefix_code: selectedPrefix.value,
        total_count: 1,
        sub_box_count: effectiveSubBoxCount,
        custom_params: {
          big_box_sequence: sequence.value,
          total_big_boxes: actualTotalCount,
          sub_box_sequence: 1,
          sub_box_count: effectiveSubBoxCount
        }
      })

      // 检查API响应格式
      if (response.data && response.data.success && response.data.data && response.data.data.box_codes) {
        const boxCodes = response.data.data.box_codes
        if (boxCodes.length > 0) {
          generatedCode.value = boxCodes[0]
          emit('update:modelValue', generatedCode.value)
          emit('change', generatedCode.value)
          await validateCode()
          return
        }
      }
    } catch (apiError) {
      console.warn('后端API生成失败，使用本地生成:', apiError)
    }

    // 如果后端API失败，使用本地生成
    const localCode = generateCodeLocally()
    if (localCode) {
      generatedCode.value = localCode
      emit('update:modelValue', generatedCode.value)
      emit('change', generatedCode.value)
      isValidCode.value = true
      validationMessage.value = '箱号生成成功（本地生成）'
    }
  } catch (error) {
    console.error('生成箱号失败:', error)
    ElMessage.error('生成箱号失败')
  }
}

// 本地生成箱号的方法
const generateCodeLocally = (bigBoxSeq = null, subBoxSeq = null) => {
  if (!selectedPrefix.value) return null

  const prefix = availablePrefixes.value.find(p => p.prefix_code === selectedPrefix.value)
  if (!prefix) return null

  // 使用传入的序号或默认值
  const actualBigBoxSeq = bigBoxSeq !== null ? bigBoxSeq : sequence.value
  const actualSubBoxSeq = subBoxSeq !== null ? subBoxSeq : 1
  const actualSubBoxCount = count.value

  // 计算正确的总箱数：基于方案内现有箱件分析
  const planContainers = analyzePlanContainers()
  let actualTotalCount

  if (planContainers.maxSequence > 0) {
    // 如果有现有箱件，总箱数应该是：现有最大序号 和 (当前序号 + 要生成的数量 - 1) 的较大值
    // 这样确保总箱数能够容纳所有箱件（现有的 + 新生成的）
    const minTotalForExisting = planContainers.maxSequence
    const minTotalForNew = actualBigBoxSeq + total.value - 1
    actualTotalCount = Math.max(minTotalForExisting, minTotalForNew, total.value)
  } else {
    // 如果没有现有箱件，使用用户设置的total.value
    actualTotalCount = total.value
  }

  // 检查是否有默认编码规则
  if (defaultCodeRule.value && defaultCodeRule.value.pattern_data && Array.isArray(defaultCodeRule.value.pattern_data)) {
    // 使用 pattern_data 动态生成箱号
    const codeParts = []

    for (const item of defaultCodeRule.value.pattern_data) {
      if (item.type === 'variable') {
        const varId = item.id

        if (varId === 'prefix') {
          codeParts.push(selectedPrefix.value)
        } else if (varId === 'main_box_number') {
          codeParts.push(actualBigBoxSeq.toString().padStart(2, '0'))
        } else if (varId === 'main_box_total') {
          codeParts.push(actualTotalCount.toString().padStart(2, '0'))
        } else if (varId === 'sub_box_number') {
          if (supportsCount.value && hasSubBoxesInternal.value) {
            codeParts.push(actualSubBoxSeq.toString())
          }
        } else if (varId === 'sub_box_total') {
          if (supportsCount.value && hasSubBoxesInternal.value) {
            codeParts.push(actualSubBoxCount.toString())
          }
        } else if (varId === 'year') {
          codeParts.push(new Date().getFullYear().toString())
        } else if (varId === 'month') {
          codeParts.push((new Date().getMonth() + 1).toString().padStart(2, '0'))
        }
      } else if (item.type === 'separator') {
        codeParts.push(item.value)
      }
    }

    let code = codeParts.join('')

    // 智能清理：移除尾部的分隔符和连续的分隔符
    code = cleanupSeparators(code)

    return code
  }

  // 如果没有默认规则，使用原来的硬编码格式（向后兼容）
  // 使用原编码模式：{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}
  const paddedSequence = actualBigBoxSeq.toString().padStart(2, '0')
  const paddedTotal = actualTotalCount.toString().padStart(2, '0')

  let code = `${selectedPrefix.value}-${paddedSequence}/${paddedTotal}`

  // 只有在启用了小箱功能时才添加分箱信息
  if (supportsCount.value && hasSubBoxesInternal.value) {
    code += `-${actualSubBoxSeq}/${actualSubBoxCount}`
  }

  return code
}

// 带参数的本地生成箱号方法（用于批量生成）
const generateCodeLocallyWithParams = (bigBoxSeq, totalBoxCount, subBoxSeq = 1) => {
  if (!selectedPrefix.value) return null

  const prefix = availablePrefixes.value.find(p => p.prefix_code === selectedPrefix.value)
  if (!prefix) return null

  // 检查是否有默认编码规则
  if (defaultCodeRule.value && defaultCodeRule.value.pattern_data && Array.isArray(defaultCodeRule.value.pattern_data)) {
    // 使用 pattern_data 动态生成箱号
    const codeParts = []

    for (const item of defaultCodeRule.value.pattern_data) {
      if (item.type === 'variable') {
        const varId = item.id

        if (varId === 'prefix') {
          codeParts.push(selectedPrefix.value)
        } else if (varId === 'main_box_number') {
          codeParts.push(bigBoxSeq.toString().padStart(2, '0'))
        } else if (varId === 'main_box_total') {
          codeParts.push(totalBoxCount.toString().padStart(2, '0'))
        } else if (varId === 'sub_box_number') {
          if (supportsCount.value && hasSubBoxesInternal.value) {
            codeParts.push(subBoxSeq.toString())
          }
        } else if (varId === 'sub_box_total') {
          if (supportsCount.value && hasSubBoxesInternal.value) {
            codeParts.push(count.value.toString())
          }
        } else if (varId === 'year') {
          codeParts.push(new Date().getFullYear().toString())
        } else if (varId === 'month') {
          codeParts.push((new Date().getMonth() + 1).toString().padStart(2, '0'))
        }
      } else if (item.type === 'separator') {
        codeParts.push(item.value)
      }
    }

    let code = codeParts.join('')

    // 智能清理：移除尾部的分隔符和连续的分隔符
    code = cleanupSeparators(code)

    return code
  }

  // 如果没有默认规则，使用原来的硬编码格式（向后兼容）
  // 使用新的编码模式：{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}
  const paddedSequence = bigBoxSeq.toString().padStart(2, '0')
  const paddedTotal = totalBoxCount.toString().padStart(2, '0')

  let code = `${selectedPrefix.value}-${paddedSequence}/${paddedTotal}`

  // 只有在启用了小箱功能时才添加分箱信息
  if (supportsCount.value && hasSubBoxesInternal.value) {
    code += `-${subBoxSeq}/${count.value}`
  }

  return code
}

const generateBatch = async () => {
  if (!selectedPrefix.value) return

  // 防止重复调用
  if (generating.value) {
    return
  }

  generating.value = true
  try {
    // 使用当前显示的起始序号（不重新分析，因为用户可能手动修改了）
    const startSequence = sequence.value
    const actualTotalCount = startSequence + total.value - 1
    const batchCodes = []

    if (hasSubBoxesInternal.value) {
      // 有小箱：为每个大箱生成多个小箱箱号
      for (let bigBox = 1; bigBox <= total.value; bigBox++) {
        for (let subBox = 1; subBox <= count.value; subBox++) {
          const actualBigBoxSeq = startSequence + bigBox - 1
          const code = generateCodeLocallyWithParams(actualBigBoxSeq, actualTotalCount, subBox)
          if (code) {
            batchCodes.push(code)
          }
        }
      }
    } else {
      // 没有小箱：只生成大箱箱号
      for (let bigBox = 1; bigBox <= total.value; bigBox++) {
        const actualBigBoxSeq = startSequence + bigBox - 1
        const code = generateCodeLocallyWithParams(actualBigBoxSeq, actualTotalCount, 1)
        if (code) {
          batchCodes.push(code)
        }
      }
    }

    if (batchCodes.length > 0) {
      emit('batch-generated', batchCodes, packagingInfo.value)
      ElMessage.success(`成功生成 ${batchCodes.length} 个箱号`)
    } else {
      ElMessage.error('批量生成箱号失败')
    }
  } catch (error) {
    console.error('批量生成箱号失败:', error)
    ElMessage.error('批量生成箱号失败')
  } finally {
    generating.value = false
  }
}

const validateCode = async () => {
  if (!generatedCode.value) return
  
  try {
    const response = await boxCodeApi.validateBoxCode({
      box_code: generatedCode.value
    })
    
    if (response.data) {
      isValidCode.value = response.data.valid
      validationMessage.value = response.data.message
    }
  } catch (error) {
    console.error('验证箱号失败:', error)
    isValidCode.value = false
    validationMessage.value = '箱号验证失败'
  }
}

const parseBoxCode = (code) => {
  // 解析现有箱号，提取模块代码、序号等信息
  // 支持多种格式：
  // 新格式: YMJ.01_10_1.2 (有小箱), YMJ.01_10 (无小箱)
  // 旧格式: YMJ-01/10-1/2 (有小箱), YMJ-01/10 (无小箱) - 向后兼容
  const patterns = [
    /^([A-Z]+)\.(\d+)_(\d+)_(\d+)\.(\d+)$/,  // 新格式：YMJ.01_10_1.2 (有小箱)
    /^([A-Z]+)\.(\d+)_(\d+)$/,               // 新格式：YMJ.01_10 (无小箱)
    /^([A-Z]+)-(\d+)\/(\d+)-(\d+)\/(\d+)$/,  // 旧格式：YMJ-01/10-1/2 (有小箱)
    /^([A-Z]+)-(\d+)\/(\d+)$/,               // 旧格式：YMJ-01/10 (无小箱)
  ]

  for (const pattern of patterns) {
    const match = code.match(pattern)
    if (match) {
      selectedPrefix.value = match[1]
      sequence.value = parseInt(match[2])  // 大箱序号
      total.value = parseInt(match[3])     // 大箱总数
      if (match[4]) {
        // 第4个是小箱序号，第5个是小箱总数
        count.value = parseInt(match[5]) || 1
      }
      generatedCode.value = code
      // 触发验证事件，确保 Element Plus 知道值已经设置
      emit('change', code)
      emit('blur', code)
      break
    }
  }
}

const copyToClipboard = async () => {
  try {
    await navigator.clipboard.writeText(generatedCode.value)
    ElMessage.success('箱号已复制到剪贴板')
  } catch (error) {
    console.error('复制失败:', error)
    ElMessage.error('复制失败')
  }
}

const generateNext = async () => {
  if (!selectedPrefix.value) {
    ElMessage.warning('请先选择模块代码')
    return
  }
  
  generating.value = true
  try {
    // 基于方案内箱件分析下一个序号
    const planContainers = analyzePlanContainers()
    
    if (planContainers.maxSequence > 0) {
      // 基于方案内现有箱件继续生成
      sequence.value = planContainers.maxSequence + 1
      total.value = sequence.value  // 总箱数更新为当前序号
      
      ElMessage.info(`基于方案内箱件继续生成，当前最大序号: ${planContainers.maxSequence}，新箱号序号: ${sequence.value}`)
    } else {
      // 如果方案内没有箱件，尝试从API获取
      try {
        const response = await boxCodeApi.getNextSequenceNumber(selectedPrefix.value)
        const currentTotalBigBoxes = response.data.current_total_big_boxes || 0
        sequence.value = currentTotalBigBoxes + 1
        total.value = currentTotalBigBoxes + 1
      } catch (apiError) {
        sequence.value = 1
        total.value = 1
      }
    }
    
    // 生成单个箱号（不是批量）
    await generateSingleCode()
    // 触发表单验证
    emit('blur', generatedCode.value)
    ElMessage.success(`成功生成箱号: ${generatedCode.value}`)
  } catch (error) {
    console.error('继续生成失败:', error)
    ElMessage.error('继续生成失败')
  } finally {
    generating.value = false
  }
}

const refreshPrefixes = async () => {
  generating.value = true
  try {
    await loadAvailablePrefixes()

    // 重新加载默认编码规则
    await loadDefaultCodeRule()

    // 如果有选中的模块代码且开启了自动取号，重新获取序号
    if (selectedPrefix.value && autoNumber.value) {
      await getNextSequenceNumber()
    }

    ElMessage.success('模块代码数据和编码规则刷新成功')
  } catch (error) {
    console.error('刷新模块代码失败:', error)
    ElMessage.error('刷新模块代码失败')
  } finally {
    generating.value = false
  }
}


// 监听器
// 生命周期
onMounted(async () => {
  // 首先设置发电机组件的默认模块代码数据，确保总是有内容
  availablePrefixes.value = [
    { id: 1, prefix_code: 'YMJ', rule_name: '预埋件', sort_order: 1, pattern: '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}' },
    { id: 2, prefix_code: 'ZJ', rule_name: '主机', sort_order: 2, pattern: '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}' },
    { id: 3, prefix_code: 'PTJ', rule_name: '配套件', sort_order: 3, pattern: '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}' },
    { id: 4, prefix_code: 'BS', rule_name: '备件', sort_order: 4, pattern: '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}' },
    { id: 5, prefix_code: 'LCJ', rule_name: '励磁机', sort_order: 10, pattern: '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}' },
    { id: 6, prefix_code: 'QXT', rule_name: '氢系统', sort_order: 14, pattern: '{prefix}-{big_box_sequence:02d}/{total_big_boxes:02d}-{sub_box_sequence}/{sub_box_count}' }
  ]

  // 然后尝试从数据库加载用户维护的前缀数据（静默加载，不显示提示）
  await loadAvailablePrefixes()

  // 加载默认编码规则（静默加载，不显示提示）
  await loadDefaultCodeRule()

  // 如果有初始值，解析它
  if (props.modelValue) {
    parseBoxCode(props.modelValue)
  }
})

// 暴露方法
defineExpose({
  loadAvailablePrefixes,
  generateSingleCode,
  generateBatch,
  validateCode,
  refreshSequenceNumbers: getNextSequenceNumber,
  refreshPrefixes
})
</script>

<style scoped>
.box-code-selector {
  width: 100%;
  padding: 16px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  background-color: #fafafa;
}

.box-code-input-group {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.prefix-selector {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.prefix-selector label {
  font-weight: bold;
  color: #606266;
}

.sequence-info {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.sequence-row {
  display: flex;
  gap: 16px;
}

.totals-row {
  display: flex;
  gap: 16px;
  align-items: flex-end;
}

.sequence-input,
.total-input,
.batch-input,
.count-input,
.sub-box-control {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.total-input {
  flex: 1;
}

.sub-box-control {
  flex: 0 0 auto;
  justify-content: flex-end;
  padding-bottom: 8px;
  min-width: 100px;
}

.count-input {
  flex: 1;
}

.sequence-input label,
.total-input label,
.batch-input label,
.count-input label {
  font-weight: bold;
  color: #606266;
  font-size: 12px;
}

.auto-number-control {
  display: flex;
  align-items: center;
  gap: 8px;
}

.generated-code {
  margin-top: 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.generated-code label {
  font-weight: bold;
  color: #606266;
}

.valid-code {
  --el-input-border-color: #67c23a;
}

.invalid-code {
  --el-input-border-color: #f56c6c;
}

.validation-result {
  margin-top: 8px;
}

.batch-generation {
  margin-top: 16px;
  text-align: center;
}

.batch-info {
  margin-bottom: 12px;
}

.generation-buttons {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.generation-buttons .el-button {
  flex: 1;
  min-width: 120px;
}


/* 修复element-plus下拉框显示问题 */
.prefix-dropdown {
  z-index: 10000 !important;
}

/* 全局下拉选项样式修复 */
.el-select-dropdown {
  z-index: 10000 !important;
}

.el-select-dropdown__item {
  display: block !important;
  visibility: visible !important;
  opacity: 1 !important;
}

/* 确保teleported=false时的下拉框样式 */
.box-code-selector .el-select-dropdown {
  position: absolute !important;
  top: 100% !important;
  left: 0 !important;
  min-width: 100% !important;
  z-index: 10000 !important;
}
</style>