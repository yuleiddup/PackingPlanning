<template>
  <div class="container-code-rules">
    <div class="section-header">
      <div>
        <h3>箱件编码规则</h3>
        <p class="section-description">
          使用可视化拖拽编辑器创建箱件编码规则，支持大箱/小箱编号
        </p>
      </div>
      <el-button type="primary" @click="showCreateDialog = true">
        <el-icon><Plus /></el-icon>
        新建规则
      </el-button>
    </div>

    <!-- 规则列表 -->
    <div class="rules-list">
      <el-table :data="rules" stripe v-loading="loading">
        <el-table-column prop="name" label="规则名称" width="180" />
        <el-table-column label="编码格式" min-width="300">
          <template #default="scope">
            <div class="code-format-display">
              <code>{{ formatRulePattern(scope.row) }}</code>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="示例" width="220">
          <template #default="scope">
            <el-tag type="info" size="small">
              {{ generateRuleExample(scope.row) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述" />
        <el-table-column prop="is_default" label="默认规则" width="100" align="center">
          <template #default="scope">
            <el-tag :type="scope.row.is_default ? 'success' : 'info'" size="small">
              {{ scope.row.is_default ? '是' : '否' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="scope">
            <el-button size="small" @click="editRule(scope.row)">编辑</el-button>
            <el-button
              v-if="!scope.row.is_default"
              size="small"
              type="warning"
              @click="setDefault(scope.row)"
            >
              设为默认
            </el-button>
            <el-button
              size="small"
              type="danger"
              @click="deleteRule(scope.row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 可拖拽编辑对话框 -->
    <el-dialog
      :title="editingRule ? '编辑编码规则' : '新建编码规则'"
      v-model="showCreateDialog"
      width="1000px"
      :close-on-click-modal="false"
    >
      <el-form
        :model="formData"
        :rules="formRules"
        ref="formRef"
        label-width="100px"
      >
        <el-form-item label="规则名称" prop="name">
          <el-input v-model="formData.name" placeholder="请输入规则名称" style="width: 300px;" />
        </el-form-item>

        <!-- 拖拽编辑区 -->
        <el-form-item label="编码规则" required>
          <div class="drag-editor-container-rows">
            <!-- 第一行：可用变量 -->
            <div class="editor-row">
              <div class="row-header">
                <span class="row-title">变量</span>
                <span class="row-hint">拖拽变量到下方编辑区</span>
              </div>
              <div class="variables-row">
                <div
                  v-for="variable in availableVariables"
                  :key="variable.id"
                  class="variable-item"
                  draggable="true"
                  @dragstart="handleDragStart($event, variable, 'variable')"
                >
                  <span class="variable-label">{{ variable.label }}</span>
                  <el-tag size="small" type="info">{{ variable.example }}</el-tag>
                </div>
              </div>
            </div>

            <!-- 第二行：分隔符 -->
            <div class="editor-row">
              <div class="row-header">
                <span class="row-title">分隔符</span>
                <span class="row-hint">拖拽分隔符到下方编辑区</span>
              </div>
              <div class="separators-row">
                <div
                  v-for="separator in availableSeparators"
                  :key="separator.id"
                  class="separator-item"
                  draggable="true"
                  @dragstart="handleDragStart($event, separator, 'separator')"
                >
                  <span class="separator-label">{{ separator.label }}</span>
                  <code>{{ separator.value }}</code>
                </div>
              </div>
            </div>

            <!-- 第三行：编辑区 -->
            <div class="editor-row">
              <div class="row-header">
                <span class="row-title">编码规则构建</span>
                <el-button size="small" @click="clearPattern">清空</el-button>
              </div>
              <div
                class="drop-zone"
                @drop="handleDrop"
                @dragover="handleDragOver"
                @dragenter="handleDragEnter"
                @dragleave="handleDragLeave"
              >
                <div v-if="formData.pattern.length === 0" class="empty-hint">
                  将上方元素拖拽到此处
                </div>
                <div v-else class="pattern-items">
                  <div
                    v-for="(item, index) in formData.pattern"
                    :key="index"
                    class="pattern-item"
                    :class="{ 'is-variable': item.type === 'variable', 'is-separator': item.type === 'separator' }"
                    draggable="true"
                    @dragstart="handlePatternItemDragStart($event, index)"
                    @dragover="handlePatternItemDragOver($event, index)"
                    @dragleave="handlePatternItemDragLeave($event)"
                    @drop="handlePatternItemDrop($event, index)"
                    @dragend="handlePatternItemDragEnd"
                  >
                    <span class="drag-handle">⋮⋮</span>
                    <span class="item-content">
                      {{ item.type === 'variable' ? item.label : item.value }}
                    </span>
                    <el-icon class="delete-icon" @click="removePatternItem(index)">
                      <Close />
                    </el-icon>
                  </div>
                </div>
              </div>
            </div>

            <!-- 第四行：实时预览 -->
            <div class="editor-row">
              <div class="row-header">
                <span class="row-title">实时预览</span>
                <span class="row-hint">显示有无小箱两种情况的实际效果</span>
              </div>
              <div class="preview-content">
                <div class="preview-item">
                  <span class="preview-label">编码格式：</span>
                  <code class="preview-pattern">{{ generatePatternString() }}</code>
                </div>
                <div class="preview-item">
                  <span class="preview-label">有小箱示例：</span>
                  <el-tag type="success" size="large" class="preview-example">
                    {{ generatePreviewExample() }}
                  </el-tag>
                </div>
                <div class="preview-item">
                  <span class="preview-label">无小箱示例：</span>
                  <el-tag type="warning" size="large" class="preview-example">
                    {{ generatePreviewExampleWithoutSubBox() }}
                  </el-tag>
                </div>
              </div>
            </div>
          </div>
        </el-form-item>

        <el-form-item label="设为默认">
          <el-switch v-model="formData.is_default" />
        </el-form-item>

        <el-form-item label="描述">
          <el-input
            type="textarea"
            :rows="2"
            v-model="formData.description"
            placeholder="请输入规则描述（可选）"
            style="width: 500px;"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="submitForm" :loading="submitting">
          {{ editingRule ? '更新' : '创建' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Operation, Close } from '@element-plus/icons-vue'
import { settingsApi } from '@/api/settings'

// 可用变量定义
const availableVariables = ref([
  { id: 'prefix', label: '模块代码', example: 'YMJ', variable: '{prefix}' },
  { id: 'main_box_number', label: '大箱序号', example: '07', variable: '{main_box_number}' },
  { id: 'main_box_total', label: '大箱总数', example: '11', variable: '{main_box_total}' },
  { id: 'sub_box_number', label: '小箱序号', example: '1', variable: '{sub_box_number}' },
  { id: 'sub_box_total', label: '小箱总数', example: '2', variable: '{sub_box_total}' },
  { id: 'year', label: '年份', example: '2024', variable: '{year}' },
  { id: 'month', label: '月份', example: '03', variable: '{month}' }
])

// 可用分隔符定义
const availableSeparators = ref([
  { id: 'dash', label: '中划线', value: '-' },
  { id: 'slash', label: '斜杠', value: '/' },
  { id: 'underscore', label: '下划线', value: '_' },
  { id: 'dot', label: '点号', value: '.' },
  { id: 'space', label: '空格', value: ' ' }
])

// 响应式数据
const rules = ref([])
const loading = ref(false)
const submitting = ref(false)
const showCreateDialog = ref(false)
const editingRule = ref(null)
const formRef = ref()

// 表单数据
const formData = ref({
  name: '',
  pattern: [], // 拖拽生成的模式数组
  description: '',
  is_default: false
})

// 表单验证规则
const formRules = {
  name: [
    { required: true, message: '请输入规则名称', trigger: 'blur' }
  ]
}

// 拖拽相关状态
const draggedItem = ref(null)
const draggedType = ref(null)
const dropInsertIndex = ref(null) // 插入位置索引
const draggedItemIndex = ref(null) // 被拖动的构建区域内元素的索引（用于元素重新排序）

// 拖拽开始（从上方变量/分隔符区域）
const handleDragStart = (event, item, type) => {
  draggedItem.value = item
  draggedType.value = type
  draggedItemIndex.value = null // 清除内部元素拖动标记
  event.dataTransfer.effectAllowed = 'copy'
}

// 拖拽开始（构建区域内元素）
const handlePatternItemDragStart = (event, index) => {
  draggedItemIndex.value = index
  draggedItem.value = formData.value.pattern[index]
  draggedType.value = formData.value.pattern[index].type
  event.dataTransfer.effectAllowed = 'move'
  event.currentTarget.classList.add('dragging')
}

// 拖拽结束（构建区域内元素）
const handlePatternItemDragEnd = (event) => {
  event.currentTarget.classList.remove('dragging')
  draggedItemIndex.value = null
}

// 拖拽到目标区域（空白区域）
const handleDragOver = (event) => {
  event.preventDefault()
  event.dataTransfer.dropEffect = 'copy'
}

const handleDragEnter = (event) => {
  event.preventDefault()
  event.currentTarget.classList.add('drag-over')
}

const handleDragLeave = (event) => {
  event.currentTarget.classList.remove('drag-over')
}

// 拖拽到已有元素上
const handlePatternItemDragOver = (event, index) => {
  event.preventDefault()
  event.stopPropagation()

  // 如果是内部拖动，设置为 move 效果；否则为 copy 效果
  event.dataTransfer.dropEffect = draggedItemIndex.value !== null ? 'move' : 'copy'

  // 根据鼠标位置决定插入到前面还是后面
  const rect = event.currentTarget.getBoundingClientRect()
  const mouseX = event.clientX
  const itemCenterX = rect.left + rect.width / 2

  if (mouseX < itemCenterX) {
    // 插入到当前元素前面
    dropInsertIndex.value = index
    event.currentTarget.classList.add('drop-before')
    event.currentTarget.classList.remove('drop-after')
  } else {
    // 插入到当前元素后面
    dropInsertIndex.value = index + 1
    event.currentTarget.classList.add('drop-after')
    event.currentTarget.classList.remove('drop-before')
  }
}

const handlePatternItemDragLeave = (event) => {
  event.currentTarget.classList.remove('drop-before', 'drop-after')
}

// 在已有元素上放置
const handlePatternItemDrop = (event, index) => {
  event.preventDefault()
  event.stopPropagation()
  event.currentTarget.classList.remove('drop-before', 'drop-after')

  if (!draggedItem.value) return

  // 判断是内部拖动还是从上方拖入
  if (draggedItemIndex.value !== null) {
    // 内部拖动重新排序
    const fromIndex = draggedItemIndex.value
    let toIndex = dropInsertIndex.value !== null ? dropInsertIndex.value : index

    // 如果拖动到自己的位置，不做任何操作
    if (fromIndex === toIndex || fromIndex === toIndex - 1) {
      draggedItem.value = null
      draggedType.value = null
      dropInsertIndex.value = null
      draggedItemIndex.value = null
      return
    }

    // 移除原位置的元素
    const item = formData.value.pattern.splice(fromIndex, 1)[0]

    // 如果目标位置在原位置之后，需要调整索引
    if (toIndex > fromIndex) {
      toIndex--
    }

    // 插入到新位置
    formData.value.pattern.splice(toIndex, 0, item)
  } else {
    // 从上方拖入新元素
    const newItem = {
      type: draggedType.value,
      ...draggedItem.value
    }

    // 在指定位置插入
    if (dropInsertIndex.value !== null) {
      formData.value.pattern.splice(dropInsertIndex.value, 0, newItem)
    } else {
      formData.value.pattern.push(newItem)
    }
  }

  // 清理状态
  draggedItem.value = null
  draggedType.value = null
  dropInsertIndex.value = null
  draggedItemIndex.value = null
}

// 放置到空白区域
const handleDrop = (event) => {
  event.preventDefault()
  event.currentTarget.classList.remove('drag-over')

  if (!draggedItem.value) return

  const newItem = {
    type: draggedType.value,
    ...draggedItem.value
  }

  // 如果没有指定插入位置，就追加到末尾
  formData.value.pattern.push(newItem)

  draggedItem.value = null
  draggedType.value = null
  dropInsertIndex.value = null
}

// 清空模式
const clearPattern = () => {
  formData.value.pattern = []
}

// 删除模式项
const removePatternItem = (index) => {
  formData.value.pattern.splice(index, 1)
}

// 生成模式字符串
const generatePatternString = () => {
  if (formData.value.pattern.length === 0) {
    return '(空)'
  }

  return formData.value.pattern.map(item => {
    if (item.type === 'variable') {
      return item.label  // 显示中文标签，如"模块代码"、"大箱序号"
    } else {
      return item.value
    }
  }).join('')
}

// 生成预览示例（有小箱）
const generatePreviewExample = () => {
  if (formData.value.pattern.length === 0) {
    return '(无)'
  }

  return formData.value.pattern.map(item => {
    if (item.type === 'variable') {
      return item.example
    } else {
      return item.value
    }
  }).join('')
}

// 智能清理分隔符：移除尾部和连续的分隔符
const cleanupSeparators = (code) => {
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

// 生成预览示例（无小箱）
const generatePreviewExampleWithoutSubBox = () => {
  if (formData.value.pattern.length === 0) {
    return '(无)'
  }

  // 过滤掉小箱相关的变量，保留其他所有内容
  const codeParts = []
  for (const item of formData.value.pattern) {
    if (item.type === 'variable') {
      // 跳过小箱序号和小箱总数
      if (item.id === 'sub_box_number' || item.id === 'sub_box_total') {
        continue
      }
      codeParts.push(item.example)
    } else if (item.type === 'separator') {
      codeParts.push(item.value)
    }
  }

  const code = codeParts.join('')

  // 应用智能清理，移除可能多余的分隔符
  return cleanupSeparators(code)
}

// 格式化规则模式（用于表格显示）
const formatRulePattern = (rule) => {
  if (!rule.pattern_data || rule.pattern_data.length === 0) {
    return rule.prefix_pattern || '(旧格式)'
  }

  return rule.pattern_data.map(item => {
    if (item.type === 'variable') {
      return item.label  // 显示中文标签，如"模块代码"、"大箱序号"
    } else {
      return item.value
    }
  }).join('')
}

// 生成规则示例（用于表格显示）
const generateRuleExample = (rule) => {
  if (!rule.pattern_data || rule.pattern_data.length === 0) {
    // 兼容旧格式
    let example = rule.prefix_pattern || ''
    example = example
      .replace(/{project_code}/g, 'ABC123')
      .replace(/{category}/g, 'ZJ')
      .replace(/{year}/g, '2024')
      .replace(/{month}/g, '03')

    if (example && rule.separator) {
      example += rule.separator
    }

    if (rule.number_format) {
      const numberExample = rule.number_format.replace(/\d/g, '1')
      example += numberExample
    }

    return example || 'YMJ-07/11-1/2'
  }

  return rule.pattern_data.map(item => {
    if (item.type === 'variable') {
      return item.example
    } else {
      return item.value
    }
  }).join('')
}

// 加载规则列表
const loadRules = async () => {
  loading.value = true
  try {
    const response = await settingsApi.getContainerCodeRules()
    rules.value = response.data || []
  } catch (error) {
    console.error('加载编码规则失败:', error)
    ElMessage.error('加载编码规则失败')
  } finally {
    loading.value = false
  }
}

// 编辑规则
const editRule = (rule) => {
  editingRule.value = rule
  formData.value = {
    name: rule.name,
    pattern: rule.pattern_data ? JSON.parse(JSON.stringify(rule.pattern_data)) : [],
    description: rule.description || '',
    is_default: rule.is_default
  }
  showCreateDialog.value = true
}

// 重置表单
const resetForm = () => {
  editingRule.value = null
  formData.value = {
    name: '',
    pattern: [],
    description: '',
    is_default: false
  }
  if (formRef.value) {
    formRef.value.resetFields()
  }
}

// 提交表单
const submitForm = async () => {
  if (!formRef.value) return

  try {
    // 验证表单
    await formRef.value.validate()

    // 验证是否添加了编码元素
    if (formData.value.pattern.length === 0) {
      ElMessage.warning('请至少添加一个编码元素')
      return
    }

    submitting.value = true

    const submitData = {
      name: formData.value.name,
      pattern_data: formData.value.pattern,
      description: formData.value.description,
      is_default: formData.value.is_default
    }

    if (editingRule.value) {
      await settingsApi.updateContainerCodeRule(editingRule.value.id, submitData)
      ElMessage.success('编码规则更新成功')
    } else {
      await settingsApi.createContainerCodeRule(submitData)
      ElMessage.success('编码规则创建成功')
    }

    showCreateDialog.value = false
    resetForm()
    await loadRules()

  } catch (error) {
    console.error('提交失败:', error)

    // 表单验证失败
    if (error.errors) {
      ElMessage.error('请填写必填字段')
      return
    }

    // API 请求失败
    let errorMessage = '操作失败'
    if (error.response?.data?.detail) {
      // 后端返回的错误详情
      if (Array.isArray(error.response.data.detail)) {
        errorMessage = error.response.data.detail.map(err => err.msg || err).join('; ')
      } else {
        errorMessage = error.response.data.detail
      }
    } else if (error.message) {
      errorMessage = error.message
    } else if (typeof error === 'string') {
      errorMessage = error
    }

    ElMessage.error(errorMessage)
  } finally {
    submitting.value = false
  }
}

// 设置默认规则
const setDefault = async (rule) => {
  try {
    await settingsApi.setDefaultContainerCodeRule(rule.id)
    ElMessage.success(`已将"${rule.name}"设置为默认编码规则`)
    await loadRules()
  } catch (error) {
    console.error('设置默认规则失败:', error)

    let errorMessage = '设置默认规则失败'
    if (error.response?.data?.detail) {
      errorMessage = error.response.data.detail
    } else if (error.message) {
      errorMessage = error.message
    }

    ElMessage.error(errorMessage)
  }
}

// 删除规则
const deleteRule = async (rule) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除编码规则"${rule.name}"吗？`,
      '确认删除',
      {
        type: 'warning'
      }
    )

    await settingsApi.deleteContainerCodeRule(rule.id)
    ElMessage.success('编码规则删除成功')
    await loadRules()

  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除失败:', error)
      ElMessage.error('删除失败: ' + (error.response?.data?.detail || error.message))
    }
  }
}

// 监听对话框关闭
watch(showCreateDialog, (newVal) => {
  if (!newVal) {
    resetForm()
  }
})

// 初始化 - 添加默认的 YMJ 规则
const initDefaultRule = async () => {
  // 检查是否已存在默认规则
  if (rules.value.length > 0) return

  // 创建 YMJ-07/11-1/2 格式的默认规则
  const defaultPattern = [
    { type: 'variable', id: 'prefix', label: '模块代码', example: 'YMJ', variable: '{prefix}' },
    { type: 'separator', id: 'dash', label: '中划线', value: '-' },
    { type: 'variable', id: 'main_box_number', label: '大箱序号', example: '07', variable: '{main_box_number}' },
    { type: 'separator', id: 'slash', label: '斜杠', value: '/' },
    { type: 'variable', id: 'main_box_total', label: '大箱总数', example: '11', variable: '{main_box_total}' },
    { type: 'separator', id: 'dash', label: '中划线', value: '-' },
    { type: 'variable', id: 'sub_box_number', label: '小箱序号', example: '1', variable: '{sub_box_number}' },
    { type: 'separator', id: 'slash', label: '斜杠', value: '/' },
    { type: 'variable', id: 'sub_box_total', label: '小箱总数', example: '2', variable: '{sub_box_total}' }
  ]

  try {
    await settingsApi.createContainerCodeRule({
      name: '标准格式（大箱/小箱）',
      pattern_data: defaultPattern,
      description: '标准编码格式：模块代码-大箱序号/大箱总数-小箱序号/小箱总数 (示例: YMJ-07/11-1/2)',
      is_default: true
    })

    await loadRules()
  } catch (error) {
    console.error('创建默认规则失败:', error)
  }
}

// 初始化
onMounted(async () => {
  await loadRules()
  await initDefaultRule()
})
</script>

<style scoped>
.container-code-rules {
  max-width: 100%;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 24px;
}

.section-header h3 {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 8px 0;
}

.section-description {
  color: #606266;
  font-size: 14px;
  margin: 0;
}

.rules-list {
  background: white;
  border-radius: 6px;
}

.code-format-display {
  font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
  background: #f5f7f5;
  padding: 6px 10px;
  border-radius: 4px;
  font-size: 13px;
  color: #409eff;
}

/* 拖拽编辑器样式 - 4行垂直布局 */
.drag-editor-container-rows {
  display: flex;
  flex-direction: column;
  gap: 20px;
  border: 1px solid #dcdfe6;
  border-radius: 8px;
  padding: 20px;
  background: #fafafa;
}

/* 每一行的样式 */
.editor-row {
  background: white;
  border-radius: 6px;
  padding: 16px;
  border: 1px solid #e4e7ed;
}

.row-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 8px;
  border-bottom: 2px solid #e4e7ed;
}

.row-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.row-hint {
  font-size: 12px;
  color: #909399;
}

/* 变量行 */
.variables-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.variable-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  background: #f0f9ff;
  border: 1px solid #b3e5fc;
  border-radius: 4px;
  cursor: grab;
  transition: all 0.2s;
  font-size: 13px;
}

.variable-item:hover {
  background: #e1f5fe;
  transform: translateY(-2px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.variable-item:active {
  cursor: grabbing;
}

.variable-label {
  font-weight: 500;
  color: #303133;
}

/* 分隔符行 */
.separators-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.separator-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  background: #fff7e6;
  border: 1px solid #ffd591;
  border-radius: 4px;
  cursor: grab;
  transition: all 0.2s;
  font-size: 13px;
}

.separator-item:hover {
  background: #ffe7ba;
  transform: translateY(-2px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.separator-item:active {
  cursor: grabbing;
}

.separator-label {
  font-weight: 500;
  color: #303133;
}

.separator-item code {
  background: white;
  padding: 2px 8px;
  border-radius: 3px;
  font-size: 12px;
  color: #fa8c16;
  font-weight: 600;
}

/* 编辑区 */
.drop-zone {
  background: white;
  border: 2px dashed #c0c4cc;
  border-radius: 6px;
  padding: 20px;
  min-height: 120px;
  transition: all 0.3s;
}

.drop-zone.drag-over {
  border-color: #409eff;
  background: #ecf5ff;
}

.empty-hint {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #909399;
  font-size: 14px;
}

.pattern-items {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.pattern-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  border-radius: 4px;
  font-size: 14px;
  transition: all 0.2s;
  position: relative;
  cursor: grab;
}

.pattern-item:active {
  cursor: grabbing;
}

.pattern-item.dragging {
  opacity: 0.5;
  cursor: grabbing;
}

.drag-handle {
  color: #909399;
  font-size: 16px;
  cursor: grab;
  user-select: none;
  line-height: 1;
  padding-right: 4px;
}

.pattern-item:hover .drag-handle {
  color: #606266;
}

.pattern-item.is-variable {
  background: #e1f3d8;
  border: 1px solid #95d475;
  color: #529b2e;
}

.pattern-item.is-separator {
  background: #fef0f0;
  border: 1px solid #fab6b6;
  color: #f56c6c;
}

/* 插入指示器样式 */
.pattern-item.drop-before::before,
.pattern-item.drop-after::after {
  content: '';
  position: absolute;
  top: 0;
  bottom: 0;
  width: 3px;
  background: #409eff;
  animation: pulse 0.6s ease-in-out infinite;
}

.pattern-item.drop-before::before {
  left: -6px;
}

.pattern-item.drop-after::after {
  right: -6px;
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
    transform: scaleY(1);
  }
  50% {
    opacity: 0.7;
    transform: scaleY(0.9);
  }
}

.item-content {
  font-weight: 500;
}

.delete-icon {
  cursor: pointer;
  color: #909399;
  transition: color 0.2s;
}

.delete-icon:hover {
  color: #f56c6c;
}

/* 预览区 */
.preview-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.preview-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.preview-label {
  font-size: 13px;
  color: #606266;
  font-weight: 500;
  min-width: 100px;
  flex-shrink: 0;
}

.preview-pattern {
  flex: 1;
  background: #f5f7fa;
  padding: 10px 12px;
  border-radius: 4px;
  font-size: 13px;
  color: #409eff;
  font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
  word-break: break-all;
}

.preview-example {
  flex: 1;
  padding: 10px 16px;
  font-size: 14px;
  font-weight: 600;
  text-align: left;
  font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
  letter-spacing: 0.5px;
}
</style>
