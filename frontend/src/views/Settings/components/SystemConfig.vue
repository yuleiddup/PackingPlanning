<template>
  <div class="system-config">
    <div class="section-header">
      <div>
        <h3>系统配置</h3>
        <p class="section-description">
          配置系统的基本参数和功能开关
        </p>
      </div>
    </div>

    <!-- 配置项列表 -->
    <div class="config-sections">

      <!-- 导出设置 -->
      <el-card class="config-card">
        <template #header>
          <div class="card-header">
            <span>导出设置</span>
          </div>
        </template>

        <div class="config-items">
          <div class="config-item">
            <div class="item-info">
              <h4>默认导出格式</h4>
              <p>设置导出装箱方案时的默认格式选择</p>
            </div>
            <div class="item-control">
              <el-select v-model="exportConfig.defaultFormat" @change="updateConfig">
                <el-option label="装箱清单" value="packing" />
                <el-option label="箱件清单" value="container" />
                <el-option label="两者都有" value="both" />
              </el-select>
            </div>
          </div>

          <!-- 文件名格式 - 简洁显示 + 弹窗编辑 -->
          <div class="config-item">
            <div class="item-info">
              <h4>文件名格式</h4>
              <p>自定义导出文件的命名规则</p>
            </div>
            <div class="item-control filename-control">
              <el-tag type="success" class="filename-preview">
                {{ generateFilenamePreview() }}.xlsx
              </el-tag>
              <el-button type="primary" size="small" @click="showFilenameEditor = true">
                <el-icon><Edit /></el-icon>
                编辑
              </el-button>
            </div>
          </div>
        </div>
      </el-card>

      <!-- 界面设置 -->
      <el-card class="config-card">
        <template #header>
          <div class="card-header">
            <span>界面设置</span>
          </div>
        </template>

        <div class="config-items">
          <div class="config-item">
            <div class="item-info">
              <h4>侧边栏默认状态</h4>
              <p>设置侧边栏的默认展开状态</p>
            </div>
            <div class="item-control">
              <el-switch
                v-model="uiConfig.sidebarCollapsed"
                active-text="收起"
                inactive-text="展开"
                @change="updateConfig"
              />
            </div>
          </div>

          <div class="config-item">
            <div class="item-info">
              <h4>每页显示数量</h4>
              <p>列表页面每页显示的记录数量</p>
            </div>
            <div class="item-control">
              <el-select v-model="uiConfig.pageSize" @change="updateConfig">
                <el-option label="10条/页" :value="10" />
                <el-option label="20条/页" :value="20" />
                <el-option label="50条/页" :value="50" />
                <el-option label="100条/页" :value="100" />
              </el-select>
            </div>
          </div>
        </div>
      </el-card>

      <!-- 业务设置 -->
      <el-card class="config-card">
        <template #header>
          <div class="card-header">
            <span>业务设置</span>
          </div>
        </template>

        <div class="config-items">
          <div class="config-item">
            <div class="item-info">
              <h4>启用自动保存</h4>
              <p>是否在编辑装箱方案时自动保存</p>
            </div>
            <div class="item-control">
              <el-switch
                v-model="businessConfig.autoSaveEnabled"
                active-text="开启"
                inactive-text="关闭"
                @change="updateConfig"
              />
            </div>
          </div>

          <div class="config-item">
            <div class="item-info">
              <h4>自动保存间隔</h4>
              <p>编辑器自动保存的时间间隔（分钟）</p>
            </div>
            <div class="item-control">
              <el-input-number
                v-model="businessConfig.autoSaveInterval"
                :min="1"
                :max="60"
                :disabled="!businessConfig.autoSaveEnabled"
                @change="updateConfig"
              />
            </div>
          </div>

          <div class="config-item">
            <div class="item-info">
              <h4>升版时保留历史数据</h4>
              <p>升版时是否在导出表格中保留被删除的数据</p>
            </div>
            <div class="item-control">
              <el-switch
                v-model="businessConfig.keepHistoryOnUpgrade"
                @change="updateConfig"
              />
            </div>
          </div>

          <div class="config-item">
            <div class="item-info">
              <h4>回收站保留天数</h4>
              <p>删除的数据在回收站中保留的天数</p>
            </div>
            <div class="item-control">
              <el-input-number
                v-model="businessConfig.recycleBinRetentionDays"
                :min="1"
                :max="365"
                @change="updateConfig"
              />
            </div>
          </div>
        </div>
      </el-card>

      <!-- 物料对比设置 -->
      <el-card class="config-card">
        <template #header>
          <div class="card-header">
            <span>物料对比设置</span>
          </div>
        </template>

        <div class="config-items">
          <div class="config-item">
            <div class="item-info">
              <h4>默认决策</h4>
              <p>物料对比时的默认决策选项</p>
            </div>
            <div class="item-control">
              <el-select v-model="compareConfig.defaultDecision" @change="updateConfig">
                <el-option label="以原始项目为准" value="use_source" />
                <el-option label="以目标项目为准" value="use_target" />
              </el-select>
            </div>
          </div>
        </div>
      </el-card>

    </div>

    <div class="save-section">
      <el-button type="primary" size="large" @click="saveAllConfig" :loading="saving">
        <el-icon><DocumentChecked /></el-icon>
        保存所有设置
      </el-button>
      <el-button size="large" @click="resetToDefaults">
        <el-icon><RefreshRight /></el-icon>
        恢复默认设置
      </el-button>
    </div>

    <!-- 文件名格式编辑弹窗 -->
    <el-dialog
      title="编辑文件名格式"
      v-model="showFilenameEditor"
      width="900px"
      :close-on-click-modal="false"
    >
      <div class="filename-editor">
        <!-- 可用变量 -->
        <div class="editor-row">
          <div class="row-header">
            <span class="row-title">可用变量</span>
            <span class="row-hint">拖拽变量到下方编辑区</span>
          </div>
          <div class="variables-row">
            <div
              v-for="variable in filenameVariables"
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

        <!-- 分隔符 -->
        <div class="editor-row">
          <div class="row-header">
            <span class="row-title">分隔符</span>
            <span class="row-hint">拖拽分隔符到下方编辑区</span>
          </div>
          <div class="separators-row">
            <div
              v-for="separator in filenameSeparators"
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

        <!-- 编辑区 -->
        <div class="editor-row">
          <div class="row-header">
            <span class="row-title">文件名规则构建</span>
            <el-button size="small" @click="clearFilenamePattern">清空</el-button>
          </div>
          <div
            class="drop-zone"
            @drop="handleDrop"
            @dragover="handleDragOver"
            @dragenter="handleDragEnter"
            @dragleave="handleDragLeave"
          >
            <div v-if="filenamePatternItems.length === 0" class="empty-hint">
              将上方元素拖拽到此处
            </div>
            <div v-else class="pattern-items">
              <div
                v-for="(item, index) in filenamePatternItems"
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
                <span class="drag-handle">||</span>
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

        <!-- 实时预览 -->
        <div class="editor-row">
          <div class="row-header">
            <span class="row-title">实时预览</span>
          </div>
          <div class="preview-content">
            <div class="preview-item">
              <span class="preview-label">文件名格式:</span>
              <code class="preview-pattern">{{ generateFilenamePatternString() }}</code>
            </div>
            <div class="preview-item">
              <span class="preview-label">示例文件名:</span>
              <el-tag type="success" size="large" class="preview-example">
                {{ generateFilenamePreview() }}.xlsx
              </el-tag>
            </div>
          </div>
        </div>
      </div>

      <template #footer>
        <el-button @click="showFilenameEditor = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Document, RefreshRight, DocumentChecked, Close, Edit } from '@element-plus/icons-vue'
import { settingsApi } from '@/api/settings'

// 响应式数据
const saving = ref(false)
const showFilenameEditor = ref(false)

// 配置数据
const exportConfig = ref({
  defaultFormat: 'both',
  filenamePattern: [] // Changed to array for drag-drop editor
})

const uiConfig = ref({
  sidebarCollapsed: false,
  pageSize: 20
})

const businessConfig = ref({
  autoSaveEnabled: true,
  autoSaveInterval: 5,
  keepHistoryOnUpgrade: true,
  recycleBinRetentionDays: 30
})

// 物料对比配置
const compareConfig = ref({
  defaultDecision: 'use_source'  // 默认以原始项目为准
})

// 文件名变量定义
const filenameVariables = ref([
  { id: 'project', label: '项目名称', example: 'ABC项目', variable: '{project}' },
  { id: 'project_code', label: '制造令', example: '202403001', variable: '{project_code}' },
  { id: 'plan', label: '方案名称', example: '装箱方案1', variable: '{plan}' },
  { id: 'version', label: '版本号', example: 'v01', variable: '{version}' },
  { id: 'type', label: '清单类型', example: '装箱清单', variable: '{type}' },
  { id: 'date', label: '日期', example: '20241217', variable: '{date}' },
  { id: 'datetime', label: '日期时间', example: '20241217_143052', variable: '{datetime}' }
])

// 文件名分隔符定义
const filenameSeparators = ref([
  { id: 'underscore', label: '下划线', value: '_' },
  { id: 'dash', label: '中划线', value: '-' },
  { id: 'dot', label: '点号', value: '.' },
  { id: 'space', label: '空格', value: ' ' }
])

// 文件名模式项（拖拽编辑结果）
const filenamePatternItems = ref([])

// 拖拽相关状态
const draggedItem = ref(null)
const draggedType = ref(null)
const dropInsertIndex = ref(null)
const draggedItemIndex = ref(null)

// 默认文件名模式
const defaultFilenamePattern = [
  { type: 'variable', id: 'project', label: '项目名称', example: 'ABC项目', variable: '{project}' },
  { type: 'separator', id: 'underscore', label: '下划线', value: '_' },
  { type: 'variable', id: 'plan', label: '方案名称', example: '装箱方案1', variable: '{plan}' },
  { type: 'separator', id: 'underscore', label: '下划线', value: '_' },
  { type: 'variable', id: 'version', label: '版本号', example: 'v01', variable: '{version}' },
  { type: 'separator', id: 'underscore', label: '下划线', value: '_' },
  { type: 'variable', id: 'type', label: '清单类型', example: '装箱清单', variable: '{type}' }
]

// 默认配置
const defaultConfigs = {
  export: {
    defaultFormat: 'both',
    filenamePattern: JSON.parse(JSON.stringify(defaultFilenamePattern))
  },
  ui: {
    sidebarCollapsed: false,
    pageSize: 20
  },
  business: {
    autoSaveEnabled: true,
    autoSaveInterval: 5,
    keepHistoryOnUpgrade: true,
    recycleBinRetentionDays: 30
  },
  compare: {
    defaultDecision: 'use_source'
  }
}

// 拖拽开始（从上方变量/分隔符区域）
const handleDragStart = (event, item, type) => {
  draggedItem.value = item
  draggedType.value = type
  draggedItemIndex.value = null
  event.dataTransfer.effectAllowed = 'copy'
}

// 拖拽开始（编辑区域内元素）
const handlePatternItemDragStart = (event, index) => {
  draggedItemIndex.value = index
  draggedItem.value = filenamePatternItems.value[index]
  draggedType.value = filenamePatternItems.value[index].type
  event.dataTransfer.effectAllowed = 'move'
  event.currentTarget.classList.add('dragging')
}

// 拖拽结束
const handlePatternItemDragEnd = (event) => {
  event.currentTarget.classList.remove('dragging')
  draggedItemIndex.value = null
}

// 拖拽到目标区域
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
  event.dataTransfer.dropEffect = draggedItemIndex.value !== null ? 'move' : 'copy'

  const rect = event.currentTarget.getBoundingClientRect()
  const mouseX = event.clientX
  const itemCenterX = rect.left + rect.width / 2

  if (mouseX < itemCenterX) {
    dropInsertIndex.value = index
    event.currentTarget.classList.add('drop-before')
    event.currentTarget.classList.remove('drop-after')
  } else {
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

  if (draggedItemIndex.value !== null) {
    // 内部拖动重新排序
    const fromIndex = draggedItemIndex.value
    let toIndex = dropInsertIndex.value !== null ? dropInsertIndex.value : index

    if (fromIndex === toIndex || fromIndex === toIndex - 1) {
      draggedItem.value = null
      draggedType.value = null
      dropInsertIndex.value = null
      draggedItemIndex.value = null
      return
    }

    const item = filenamePatternItems.value.splice(fromIndex, 1)[0]
    if (toIndex > fromIndex) {
      toIndex--
    }
    filenamePatternItems.value.splice(toIndex, 0, item)
  } else {
    // 从上方拖入新元素
    const newItem = {
      type: draggedType.value,
      ...draggedItem.value
    }

    if (dropInsertIndex.value !== null) {
      filenamePatternItems.value.splice(dropInsertIndex.value, 0, newItem)
    } else {
      filenamePatternItems.value.push(newItem)
    }
  }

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

  filenamePatternItems.value.push(newItem)

  draggedItem.value = null
  draggedType.value = null
  dropInsertIndex.value = null
}

// 清空模式
const clearFilenamePattern = () => {
  filenamePatternItems.value = []
}

// 删除模式项
const removePatternItem = (index) => {
  filenamePatternItems.value.splice(index, 1)
}

// 生成文件名格式字符串（用于显示）
const generateFilenamePatternString = () => {
  if (filenamePatternItems.value.length === 0) {
    return '(空)'
  }

  return filenamePatternItems.value.map(item => {
    if (item.type === 'variable') {
      return item.variable
    } else {
      return item.value
    }
  }).join('')
}

// 生成文件名预览
const generateFilenamePreview = () => {
  if (filenamePatternItems.value.length === 0) {
    return '(无)'
  }

  return filenamePatternItems.value.map(item => {
    if (item.type === 'variable') {
      return item.example
    } else {
      return item.value
    }
  }).join('')
}

// 方法
const loadConfig = async () => {
  try {
    const response = await settingsApi.getSettings('system_config')
    const settings = response.data || []

    // 解析设置到对应的配置对象
    settings.forEach(setting => {
      const [category, key] = setting.key.split('.')
      const value = JSON.parse(setting.value)

      switch (category) {
        case 'export':
          if (key === 'filenamePattern') {
            // Handle filenamePattern as array
            if (Array.isArray(value)) {
              filenamePatternItems.value = value
            } else if (typeof value === 'string') {
              // Legacy string format - convert to default pattern
              filenamePatternItems.value = JSON.parse(JSON.stringify(defaultFilenamePattern))
            }
          } else if (exportConfig.value.hasOwnProperty(key)) {
            exportConfig.value[key] = value
          }
          break
        case 'ui':
          if (uiConfig.value.hasOwnProperty(key)) {
            uiConfig.value[key] = value
          }
          break
        case 'business':
          if (businessConfig.value.hasOwnProperty(key)) {
            businessConfig.value[key] = value
          }
          break
        case 'compare':
          if (compareConfig.value.hasOwnProperty(key)) {
            compareConfig.value[key] = value
          }
          break
      }
    })

    // If no filename pattern was loaded, use default
    if (filenamePatternItems.value.length === 0) {
      filenamePatternItems.value = JSON.parse(JSON.stringify(defaultFilenamePattern))
    }

  } catch (error) {
    console.error('加载系统配置失败:', error)
    ElMessage.error('加载系统配置失败')
    // Use default pattern on error
    filenamePatternItems.value = JSON.parse(JSON.stringify(defaultFilenamePattern))
  }
}

const updateConfig = () => {
  console.log('配置已更新')
}

const saveAllConfig = async () => {
  saving.value = true

  try {
    const configItems = []

    // 导出配置
    configItems.push({
      key: 'export.defaultFormat',
      value: JSON.stringify(exportConfig.value.defaultFormat),
      description: getConfigDescription('export', 'defaultFormat'),
      setting_type: 'system_config'
    })

    // 文件名模式（保存为数组）
    configItems.push({
      key: 'export.filenamePattern',
      value: JSON.stringify(filenamePatternItems.value),
      description: getConfigDescription('export', 'filenamePattern'),
      setting_type: 'system_config'
    })

    // 界面配置
    Object.entries(uiConfig.value).forEach(([key, value]) => {
      configItems.push({
        key: `ui.${key}`,
        value: JSON.stringify(value),
        description: getConfigDescription('ui', key),
        setting_type: 'system_config'
      })
    })

    // 业务配置
    Object.entries(businessConfig.value).forEach(([key, value]) => {
      configItems.push({
        key: `business.${key}`,
        value: JSON.stringify(value),
        description: getConfigDescription('business', key),
        setting_type: 'system_config'
      })
    })

    // 物料对比配置
    Object.entries(compareConfig.value).forEach(([key, value]) => {
      configItems.push({
        key: `compare.${key}`,
        value: JSON.stringify(value),
        description: getConfigDescription('compare', key),
        setting_type: 'system_config'
      })
    })

    // 保存配置项
    for (const item of configItems) {
      try {
        await settingsApi.upsertSetting(item)
      } catch (error) {
        console.error(`保存配置项 ${item.key} 失败:`, error)
      }
    }

    ElMessage.success('系统配置保存成功')

  } catch (error) {
    console.error('保存系统配置失败:', error)
    ElMessage.error('保存系统配置失败')
  } finally {
    saving.value = false
  }
}

const resetToDefaults = () => {
  exportConfig.value = { ...defaultConfigs.export }
  uiConfig.value = { ...defaultConfigs.ui }
  businessConfig.value = { ...defaultConfigs.business }
  compareConfig.value = { ...defaultConfigs.compare }
  filenamePatternItems.value = JSON.parse(JSON.stringify(defaultFilenamePattern))

  ElMessage.success('已恢复默认设置')
}

const getConfigDescription = (category, key) => {
  const descriptions = {
    export: {
      defaultFormat: '默认导出格式设置',
      filenamePattern: '导出文件命名规则（拖拽编辑器）'
    },
    ui: {
      sidebarCollapsed: '侧边栏默认状态',
      pageSize: '每页显示数量'
    },
    business: {
      autoSaveEnabled: '启用自动保存功能',
      autoSaveInterval: '自动保存间隔时间',
      keepHistoryOnUpgrade: '升版时保留历史数据',
      recycleBinRetentionDays: '回收站数据保留天数'
    },
    compare: {
      defaultDecision: '物料对比默认决策'
    }
  }

  return descriptions[category]?.[key] || ''
}

// 初始化
onMounted(() => {
  loadConfig()
})
</script>

<style scoped>
.system-config {
  max-width: 1000px;
}

.section-header {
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

.config-sections {
  display: flex;
  flex-direction: column;
  gap: 20px;
  margin-bottom: 32px;
}

.config-card {
  border-radius: 8px;
}

.card-header {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.config-items {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.config-item {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: 16px 0;
  border-bottom: 1px solid #f0f0f0;
}

.config-item:last-child {
  border-bottom: none;
}

.config-item-full {
  flex-direction: column;
}

.config-item-full .item-info {
  margin-bottom: 16px;
}

.item-info {
  flex: 1;
  margin-right: 20px;
}

.item-info h4 {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 4px 0;
}

.item-info p {
  font-size: 13px;
  color: #606266;
  margin: 0;
  line-height: 1.4;
}

.item-control {
  flex: 0 0 200px;
  display: flex;
  justify-content: flex-end;
}

.filename-control {
  flex: 0 0 auto;
  gap: 12px;
  align-items: center;
}

.filename-preview {
  font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
  font-size: 13px;
  max-width: 300px;
  overflow: hidden;
  text-overflow: ellipsis;
}

.save-section {
  display: flex;
  justify-content: center;
  gap: 16px;
  padding: 24px;
  background: #f8f9fa;
  border-radius: 8px;
  border: 1px solid #e9ecef;
}

/* 文件名拖拽编辑器样式 */
.filename-editor {
  display: flex;
  flex-direction: column;
  gap: 16px;
  border: 1px solid #dcdfe6;
  border-radius: 8px;
  padding: 16px;
  background: #fafafa;
}

.editor-row {
  background: white;
  border-radius: 6px;
  padding: 12px;
  border: 1px solid #e4e7ed;
}

.row-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
  padding-bottom: 6px;
  border-bottom: 2px solid #e4e7ed;
}

.row-title {
  font-size: 13px;
  font-weight: 600;
  color: #303133;
}

.row-hint {
  font-size: 12px;
  color: #909399;
}

.variables-row,
.separators-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.variable-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  background: #f0f9ff;
  border: 1px solid #b3e5fc;
  border-radius: 4px;
  cursor: grab;
  transition: all 0.2s;
  font-size: 12px;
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

.separator-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  background: #fff7e6;
  border: 1px solid #ffd591;
  border-radius: 4px;
  cursor: grab;
  transition: all 0.2s;
  font-size: 12px;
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
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 11px;
  color: #fa8c16;
  font-weight: 600;
}

.drop-zone {
  background: white;
  border: 2px dashed #c0c4cc;
  border-radius: 6px;
  padding: 16px;
  min-height: 60px;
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
  font-size: 13px;
}

.pattern-items {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}

.pattern-item {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px 10px;
  border-radius: 4px;
  font-size: 12px;
  transition: all 0.2s;
  position: relative;
  cursor: grab;
}

.pattern-item:active {
  cursor: grabbing;
}

.pattern-item.dragging {
  opacity: 0.5;
}

.drag-handle {
  color: #909399;
  font-size: 12px;
  cursor: grab;
  user-select: none;
  line-height: 1;
  padding-right: 2px;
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
  left: -5px;
}

.pattern-item.drop-after::after {
  right: -5px;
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
  font-size: 12px;
}

.delete-icon:hover {
  color: #f56c6c;
}

.preview-content {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.preview-item {
  display: flex;
  align-items: center;
  gap: 10px;
}

.preview-label {
  font-size: 12px;
  color: #606266;
  font-weight: 500;
  min-width: 80px;
  flex-shrink: 0;
}

.preview-pattern {
  flex: 1;
  background: #f5f7fa;
  padding: 8px 10px;
  border-radius: 4px;
  font-size: 12px;
  color: #409eff;
  font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
  word-break: break-all;
}

.preview-example {
  flex: 1;
  padding: 8px 12px;
  font-size: 13px;
  font-weight: 600;
  text-align: left;
  font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
  letter-spacing: 0.5px;
}
</style>
