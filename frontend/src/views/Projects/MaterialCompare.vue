<template>
  <div class="material-compare-container">
    <el-card class="header-card">
      <div class="header-with-back">
        <el-button @click="goBackToList" class="back-button">
          <- 返回列表
        </el-button>
        <h2>项目物料对比</h2>
      </div>
      <el-form class="compare-form">
        <!-- 原始项目选择 -->
        <el-form-item label="原始项目（基准）">
          <el-select
            v-model="sourceId"
            placeholder="请选择原始项目"
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="project in projects"
              :key="project.id"
              :label="formatProjectLabel(project)"
              :value="project.id"
            />
          </el-select>
        </el-form-item>

        <!-- 目标项目选择 -->
        <el-form-item label="目标项目（待调整）">
          <el-select
            v-model="targetId"
            placeholder="请选择目标项目"
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="project in projects"
              :key="project.id"
              :label="formatProjectLabel(project)"
              :value="project.id"
            />
          </el-select>
        </el-form-item>

        <!-- 操作按钮行 -->
        <el-form-item>
          <div class="button-group">
            <el-button
              @click="swapProjects"
              :disabled="!sourceId && !targetId"
              title="对调原始项目和目标项目"
            >
              对调
            </el-button>
            <el-button
              type="primary"
              :loading="loading"
              :disabled="!sourceId || !targetId || sourceId === targetId"
              @click="loadComparison"
            >
              开始对比
            </el-button>
            <el-button
              :type="showOnlyDifferences ? 'warning' : 'primary'"
              @click="showOnlyDifferences = !showOnlyDifferences"
            >
              {{ showOnlyDifferences ? '显示全部' : '仅显示差异' }}
            </el-button>
          </div>
        </el-form-item>
      </el-form>
    </el-card>

    <div v-if="comparisonData" class="comparison-content">
      <!-- Summary -->
      <el-card class="summary-card">
        <h3>对比摘要</h3>
        <el-row :gutter="20">
          <el-col :span="6">
            <el-statistic title="仅原始项目" :value="summary.materials_removed">
              <template #suffix>
                <el-tag type="danger" size="small">可添加到目标</el-tag>
              </template>
            </el-statistic>
          </el-col>
          <el-col :span="6">
            <el-statistic title="仅目标项目" :value="summary.materials_added">
              <template #suffix>
                <el-tag type="success" size="small">可从目标删除</el-tag>
              </template>
            </el-statistic>
          </el-col>
          <el-col :span="6">
            <el-statistic title="属性不同" :value="summary.materials_modified">
              <template #suffix>
                <el-tag type="warning" size="small">可同步</el-tag>
              </template>
            </el-statistic>
          </el-col>
          <el-col :span="6">
            <el-statistic title="完全相同" :value="summary.materials_identical">
              <template #suffix>
                <el-tag type="info" size="small">无需操作</el-tag>
              </template>
            </el-statistic>
          </el-col>
        </el-row>
      </el-card>

      <!-- Project Info -->
      <el-row :gutter="20" class="project-info-row">
        <el-col :span="12">
          <el-card>
            <div class="project-card-header">
              <h4>原始项目（基准）</h4>
            </div>
            <el-descriptions :column="1" size="small">
              <el-descriptions-item label="项目编号">{{ sourceProject.project_code }}</el-descriptions-item>
              <el-descriptions-item label="项目名称">{{ sourceProject.project_name }}</el-descriptions-item>
              <el-descriptions-item label="物料数量">{{ sourceProject.material_count }}</el-descriptions-item>
            </el-descriptions>
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card>
            <div class="project-card-header">
              <h4>目标项目（待调整）</h4>
            </div>
            <el-descriptions :column="1" size="small">
              <el-descriptions-item label="项目编号">{{ targetProject.project_code }}</el-descriptions-item>
              <el-descriptions-item label="项目名称">{{ targetProject.project_name }}</el-descriptions-item>
              <el-descriptions-item label="物料数量">{{ targetProject.material_count }}</el-descriptions-item>
            </el-descriptions>
          </el-card>
        </el-col>
      </el-row>

      <!-- Material Differences -->
      <el-card class="differences-card">
        <div class="section-header">
          <div class="title-area">
            <h3>物料差异列表</h3>
            <div class="decision-stats" v-if="decisionStats.total > 0">
              <el-tag type="info" size="small">
                决策进度: {{ decisionStats.decided }}/{{ decisionStats.total }}
              </el-tag>
              <el-tag v-if="decisionStats.allDecided" type="success" size="small">已完成</el-tag>
            </div>
          </div>
          <div class="filter-area">
            <el-select
              v-model="selectedComponentDrawings"
              multiple
              collapse-tags
              collapse-tags-tooltip
              placeholder="筛选组件图号"
              clearable
              style="width: 300px"
            >
              <el-option
                v-for="drawing in componentDrawingOptions"
                :key="drawing"
                :label="drawing"
                :value="drawing"
              />
            </el-select>
          </div>
        </div>

        <!-- Grouped by component drawing with collapse -->
        <el-collapse v-model="expandedGroups">
          <el-collapse-item
            v-for="group in groupedMaterialDiffs"
            :key="group.name"
            :name="group.name"
          >
            <template #title>
              <div class="group-title">
                <span class="group-name">{{ group.name }}</span>
                <span class="group-stats">
                  <el-tag size="small" type="info">{{ group.items.length }} 项</el-tag>
                  <el-tag v-if="group.diffCount.removed > 0" size="small" type="danger">+{{ group.diffCount.removed }}</el-tag>
                  <el-tag v-if="group.diffCount.added > 0" size="small" type="success">-{{ group.diffCount.added }}</el-tag>
                  <el-tag v-if="group.diffCount.modified > 0" size="small" type="warning">~{{ group.diffCount.modified }}</el-tag>
                </span>
                <!-- 批量决策按钮 -->
                <div class="group-batch-actions" @click.stop>
                  <el-dropdown trigger="click" @command="(cmd) => handleGroupBatchDecision(group.name, cmd)">
                    <el-button size="small" type="primary" plain>
                      批量决策 <el-icon class="el-icon--right"><ArrowDown /></el-icon>
                    </el-button>
                    <template #dropdown>
                      <el-dropdown-menu>
                        <el-dropdown-item command="use_source">全部以原始项目为准</el-dropdown-item>
                        <el-dropdown-item command="use_target">全部以目标项目为准</el-dropdown-item>
                      </el-dropdown-menu>
                    </template>
                  </el-dropdown>
                </div>
              </div>
            </template>

            <el-table
              :data="group.items"
              border
              stripe
              size="small"
              :max-height="400"
            >
              <el-table-column label="状态" width="100">
                <template #default="{ row }">
                  <el-tag :type="getDiffType(row.difference_type)" size="small">{{ getDiffText(row.difference_type) }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="component_drawing" label="组件图号" width="140" show-overflow-tooltip>
                <template #default="{ row }">
                  {{ row.component_drawing || '-' }}
                </template>
              </el-table-column>
              <el-table-column label="零件图号" width="130">
                <template #default="{ row }">
                  {{ extractPartDrawing(row) }}
                </template>
              </el-table-column>
              <el-table-column prop="description" label="物料描述" min-width="200" show-overflow-tooltip />
              <el-table-column label="原始备注" width="120" show-overflow-tooltip>
                <template #default="{ row }">
                  <span :class="{ 'changed-field': row.changed_fields?.includes('notes') }">
                    {{ row.notes_source || '-' }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column label="目标备注" width="120" show-overflow-tooltip>
                <template #default="{ row }">
                  <span :class="{ 'changed-field': row.changed_fields?.includes('notes') }">
                    {{ row.notes_target || '-' }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column label="原始数量" width="90" align="center">
                <template #default="{ row }">
                  <span :class="{ 'changed-field': row.changed_fields?.includes('quantity') }">
                    {{ row.quantity_source ?? '-' }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column label="目标数量" width="90" align="center">
                <template #default="{ row }">
                  <span :class="{ 'changed-field': row.changed_fields?.includes('quantity') }">
                    {{ row.quantity_target ?? '-' }}
                  </span>
                </template>
              </el-table-column>
              <!-- Decision column -->
              <el-table-column label="决策" width="140" fixed="right">
                <template #default="{ row }">
                  <template v-if="row.difference_type !== 'identical'">
                    <div class="decision-radio-group">
                      <el-tooltip
                        :content="getDecisionTooltip(row, 'source')"
                        placement="top"
                        :show-after="500"
                      >
                        <div
                          class="decision-radio-item source-btn"
                          :class="{ 'is-active': isDecisionActive(row, 'source') }"
                          @click="setDecisionByType(row, 'source')"
                        >
                          原始
                        </div>
                      </el-tooltip>
                      <el-tooltip
                        :content="getDecisionTooltip(row, 'target')"
                        placement="top"
                        :show-after="500"
                      >
                        <div
                          class="decision-radio-item target-btn"
                          :class="{ 'is-active': isDecisionActive(row, 'target') }"
                          @click="setDecisionByType(row, 'target')"
                        >
                          目标
                        </div>
                      </el-tooltip>
                    </div>
                  </template>
                  <span v-else class="text-muted">-</span>
                </template>
              </el-table-column>
            </el-table>
          </el-collapse-item>
        </el-collapse>

        <!-- Show message when no data -->
        <el-empty v-if="groupedMaterialDiffs.length === 0" description="没有物料差异" />
      </el-card>

      <!-- Action Area -->
      <el-card class="action-section">
        <div class="action-area">
          <div class="action-summary">
            <span v-if="decisionStats.total > 0">
              决策进度: {{ decisionStats.decided }}/{{ decisionStats.total }}
              <el-tag v-if="!decisionStats.allDecided" type="warning" size="small">待完成</el-tag>
              <el-tag v-else type="success" size="small">已完成</el-tag>
            </span>
            <div class="changes-preview">
              <span v-if="syncPreview.toAdd > 0">
                <el-tag type="success" size="small">+{{ syncPreview.toAdd }}</el-tag> 将添加
              </span>
              <span v-if="syncPreview.toDelete > 0">
                <el-tag type="danger" size="small">-{{ syncPreview.toDelete }}</el-tag> 将删除
              </span>
              <span v-if="syncPreview.toModify > 0">
                <el-tag type="warning" size="small">~{{ syncPreview.toModify }}</el-tag> 将修改
              </span>
            </div>
          </div>
          <el-button
            type="primary"
            size="large"
            :disabled="!hasAnyDecision"
            :loading="applying"
            @click="handleApplySync"
          >
            应用同步到目标项目
          </el-button>
        </div>
      </el-card>
    </div>

    <el-empty v-else-if="!loading" description="请选择两个项目进行对比" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowDown } from '@element-plus/icons-vue'
import { projectApi } from '@/services/projects'
import { projectMaterialApi } from '@/services/project-materials'
import { settingsApi } from '@/services/settings'

const router = useRouter()

const loading = ref(false)
const applying = ref(false)
const sourceId = ref(null)
const targetId = ref(null)
const projects = ref([])
const comparisonData = ref(null)
const showOnlyDifferences = ref(true)

// 系统设置中的默认决策
const defaultDecision = ref('use_source')

// Decision tracking
const materialDecisions = ref({})

const sourceProject = computed(() => comparisonData.value?.source_project || {})
const targetProject = computed(() => comparisonData.value?.target_project || {})
const summary = computed(() => comparisonData.value?.summary || {})

// Component drawing filter
const selectedComponentDrawings = ref([])
const expandedGroups = ref([])

// Filter by difference type
const baseMaterialDiffs = computed(() => {
  if (!comparisonData.value) return []
  let diffs = comparisonData.value.differences || []

  if (showOnlyDifferences.value) {
    diffs = diffs.filter(d => d.difference_type !== 'identical')
  }

  return diffs
})

// Get unique component drawings
const componentDrawingOptions = computed(() => {
  const diffs = baseMaterialDiffs.value
  if (diffs.length === 0) return []

  const drawings = [...new Set(diffs.map(d => d.component_drawing || '(无组件图号)'))]
  return drawings.sort((a, b) => {
    if (a === '(无组件图号)') return 1
    if (b === '(无组件图号)') return -1
    return a.localeCompare(b)
  })
})

// Filter by component drawing
const filteredMaterialDiffs = computed(() => {
  let diffs = baseMaterialDiffs.value

  if (selectedComponentDrawings.value.length > 0) {
    diffs = diffs.filter(d => {
      const drawing = d.component_drawing || '(无组件图号)'
      return selectedComponentDrawings.value.includes(drawing)
    })
  }

  return diffs
})

// Group materials by component drawing
const groupedMaterialDiffs = computed(() => {
  const diffs = filteredMaterialDiffs.value
  const groups = {}

  for (const diff of diffs) {
    const key = diff.component_drawing || '(无组件图号)'
    if (!groups[key]) {
      groups[key] = []
    }
    groups[key].push(diff)
  }

  return Object.entries(groups).map(([name, items]) => ({
    name,
    items,
    diffCount: {
      added: items.filter(i => i.difference_type === 'added').length,
      removed: items.filter(i => i.difference_type === 'removed').length,
      modified: items.filter(i => i.difference_type === 'modified').length
    }
  })).sort((a, b) => {
    if (a.name === '(无组件图号)') return 1
    if (b.name === '(无组件图号)') return -1
    return a.name.localeCompare(b.name)
  })
})

// Decision stats
const decisionStats = computed(() => {
  if (!comparisonData.value) return { total: 0, decided: 0, pending: 0, allDecided: false }

  const diffs = comparisonData.value.differences || []
  const needDecision = diffs.filter(d => d.difference_type !== 'identical')
  const total = needDecision.length
  const decided = Object.values(materialDecisions.value).filter(d => d.decision !== '').length

  return {
    total,
    decided,
    pending: total - decided,
    allDecided: decided >= total && total > 0
  }
})

// Check if has any decision
const hasAnyDecision = computed(() => {
  return Object.values(materialDecisions.value).some(d => d.decision && d.decision !== 'use_target')
})

// Calculate preview of changes
const syncPreview = computed(() => {
  let toAdd = 0
  let toDelete = 0
  let toModify = 0

  for (const [code, decision] of Object.entries(materialDecisions.value)) {
    if (!decision.decision || decision.decision === 'use_target') continue

    if (decision.difference_type === 'removed' && decision.decision === 'use_source') {
      toAdd++
    } else if (decision.difference_type === 'added' && decision.decision === 'use_source') {
      toDelete++
    } else if (decision.difference_type === 'modified' && decision.decision === 'use_source') {
      toModify++
    }
  }

  return { toAdd, toDelete, toModify }
})

// Initialize decisions
const initializeDecisions = () => {
  const decisions = {}
  if (!comparisonData.value) return decisions

  const diffs = comparisonData.value.differences || []
  for (const diff of diffs) {
    if (diff.difference_type !== 'identical') {
      decisions[diff.material_code] = {
        decision: defaultDecision.value,  // 使用系统设置的默认决策
        difference_type: diff.difference_type,
        customQuantity: null
      }
    }
  }
  materialDecisions.value = decisions
}

// Get decision for a material
const getDecision = (materialCode) => {
  return materialDecisions.value[materialCode] || { decision: '', customQuantity: null }
}

// 从组合键中提取零件图号
// material_code 可能是组合格式: "零件图号|组件图号|品名|备注"
const extractPartDrawing = (row) => {
  // 优先使用 part_drawing 字段
  if (row.part_drawing && row.part_drawing.trim()) {
    return row.part_drawing
  }

  // 如果 material_code 包含管道符，说明是组合键，提取第一部分
  if (row.material_code && row.material_code.includes('|')) {
    const parts = row.material_code.split('|')
    // 第一部分是零件图号
    if (parts[0] && parts[0].trim()) {
      return parts[0]
    }
    // 如果第一部分为空，尝试返回第二部分（组件图号）
    if (parts[1] && parts[1].trim()) {
      return parts[1]
    }
  }

  // 如果不是组合键格式，且不是 AUTO_ 开头的自动生成码
  if (row.material_code && !row.material_code.startsWith('AUTO_')) {
    return row.material_code
  }

  return '-'
}

// Set decision
const setDecision = (materialCode, decision, differenceType) => {
  materialDecisions.value[materialCode] = {
    decision,
    difference_type: differenceType,
    customQuantity: null
  }
}

// Check if decision is active
const isDecisionActive = (row, type) => {
  const decision = materialDecisions.value[row.material_code]?.decision || ''

  if (type === 'source') {
    return decision === 'use_source'
  } else if (type === 'target') {
    return decision === 'use_target'
  }
  return false
}

// Set decision by type
const setDecisionByType = (row, type) => {
  let decision = ''
  if (type === 'source') {
    decision = 'use_source'
  } else if (type === 'target') {
    decision = 'use_target'
  }
  setDecision(row.material_code, decision, row.difference_type)
}

// Get decision tooltip
const getDecisionTooltip = (row, type) => {
  if (row.difference_type === 'removed') {
    if (type === 'source') {
      return '添加到目标项目'
    } else {
      return '不添加（保持目标项目不变）'
    }
  } else if (row.difference_type === 'added') {
    if (type === 'source') {
      return '从目标项目删除'
    } else {
      return '保留在目标项目'
    }
  } else if (row.difference_type === 'modified') {
    if (type === 'source') {
      return `使用原始项目数量（${row.quantity_source}）`
    } else {
      return `保留目标项目数量（${row.quantity_target}）`
    }
  }
  return ''
}

// Handle batch decision for group
const handleGroupBatchDecision = (groupName, decisionType) => {
  const group = groupedMaterialDiffs.value.find(g => g.name === groupName)
  if (!group) return

  let count = 0
  for (const item of group.items) {
    if (item.difference_type === 'identical') continue
    setDecision(item.material_code, decisionType, item.difference_type)
    count++
  }

  const typeText = decisionType === 'use_source' ? '以原始项目为准' : '以目标项目为准'
  ElMessage.success(`${groupName}: ${count} 项 - ${typeText}`)
}

// Load system config for default decision
const loadSystemConfig = async () => {
  try {
    const response = await settingsApi.getSettings('system_config')
    const settings = response.data || []

    // Find compare.defaultDecision setting
    const compareDefaultDecision = settings.find(s => s.key === 'compare.defaultDecision')
    if (compareDefaultDecision) {
      defaultDecision.value = JSON.parse(compareDefaultDecision.value)
    }
  } catch (error) {
    console.error('加载系统配置失败:', error)
    // Use default value on error
    defaultDecision.value = 'use_source'
  }
}

// Load projects
const loadProjects = async () => {
  try {
    const response = await projectApi.getProjects({ limit: 100 })
    projects.value = response.data.items || response.data || []
  } catch (error) {
    console.error('加载项目列表失败:', error)
    ElMessage.error('加载项目列表失败')
  }
}

// Load comparison
const loadComparison = async () => {
  if (!sourceId.value || !targetId.value) {
    ElMessage.warning('请选择两个项目')
    return
  }

  if (sourceId.value === targetId.value) {
    ElMessage.warning('不能对比相同的项目')
    return
  }

  loading.value = true
  try {
    const response = await projectMaterialApi.compareProjects(sourceId.value, targetId.value)
    comparisonData.value = response.data
    initializeDecisions()

    // 自动展开有差异的组
    const groupsWithDiffs = groupedMaterialDiffs.value
      .filter(g => g.diffCount.added + g.diffCount.removed + g.diffCount.modified > 0)
      .map(g => g.name)
    expandedGroups.value = groupsWithDiffs.slice(0, 3)  // 默认展开前3个

    ElMessage.success('对比完成')
  } catch (error) {
    console.error('对比失败:', error)
    const message = error.response?.data?.detail || error.message || '对比失败'
    ElMessage.error(message)
  } finally {
    loading.value = false
  }
}

// Apply sync
const handleApplySync = async () => {
  const preview = syncPreview.value
  if (preview.toAdd === 0 && preview.toDelete === 0 && preview.toModify === 0) {
    ElMessage.warning('没有需要同步的变更')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确认将以下变更应用到目标项目？\n添加: ${preview.toAdd} 个物料\n删除: ${preview.toDelete} 个物料\n修改: ${preview.toModify} 个物料`,
      '确认同步',
      {
        confirmButtonText: '确认',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    applying.value = true

    // Prepare decisions data
    const decisions = Object.entries(materialDecisions.value)
      .filter(([_, d]) => d.decision && d.decision !== 'skip' && d.decision !== 'use_target')
      .map(([code, d]) => ({
        material_code: code,
        difference_type: d.difference_type,
        decision: d.decision,
        custom_quantity: d.customQuantity
      }))

    const response = await projectMaterialApi.applySyncDecisions({
      source_project_id: sourceId.value,
      target_project_id: targetId.value,
      decisions
    })

    ElMessage.success(response.data.message || '同步成功')

    // 重新加载对比结果
    await loadComparison()
  } catch (error) {
    if (error === 'cancel') return
    console.error('同步失败:', error)
    const message = error.response?.data?.detail || error.message || '同步失败'
    ElMessage.error(message)
  } finally {
    applying.value = false
  }
}

// Swap projects
const swapProjects = () => {
  const temp = sourceId.value
  sourceId.value = targetId.value
  targetId.value = temp

  if (comparisonData.value) {
    comparisonData.value = null
    materialDecisions.value = {}
  }
}

// Go back
const goBackToList = () => {
  router.push('/projects')
}

// Format project label
const formatProjectLabel = (project) => {
  return `${project.project_name} (${project.project_code})`
}

// Get diff type
const getDiffType = (type) => {
  const typeMap = {
    added: 'success',
    removed: 'danger',
    modified: 'warning',
    identical: 'info'
  }
  return typeMap[type] || ''
}

// Get diff text
const getDiffText = (type) => {
  const textMap = {
    added: '仅目标项目',
    removed: '仅原始项目',
    modified: '属性不同',
    identical: '相同'
  }
  return textMap[type] || type
}

onMounted(() => {
  loadSystemConfig()
  loadProjects()
})
</script>

<style scoped>
.material-compare-container {
  padding: 20px;
}

.header-card {
  margin-bottom: 20px;
}

.header-with-back {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 12px;
}

.back-button {
  min-width: 100px;
}

.compare-form {
  margin-top: 20px;
}

.button-group {
  display: flex;
  gap: 10px;
}

.summary-card {
  margin-bottom: 20px;
}

.project-info-row {
  margin-bottom: 20px;
}

.project-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.project-card-header h4 {
  margin: 0;
}

.differences-card {
  margin-bottom: 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.title-area {
  display: flex;
  align-items: center;
  gap: 16px;
}

.title-area h3 {
  margin: 0;
}

.decision-stats {
  display: flex;
  gap: 8px;
}

.filter-area {
  display: flex;
  gap: 10px;
  align-items: center;
}

.group-title {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
}

.group-name {
  font-weight: 600;
  font-size: 14px;
}

.group-stats {
  display: flex;
  gap: 6px;
}

.group-batch-actions {
  margin-left: auto;
  padding-right: 20px;
  display: flex;
  align-items: center;
}

.changed-field {
  color: #e6a23c;
  font-weight: bold;
}

.text-muted {
  color: #909399;
}

/* Decision radio button styles */
.decision-radio-group {
  display: flex;
  gap: 6px;
}

.decision-radio-item {
  padding: 4px 10px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  transition: all 0.2s ease;
  user-select: none;
}

.decision-radio-item:hover {
  border-color: #909399;
}

/* Source button - red */
.decision-radio-item.source-btn {
  border-color: #f56c6c;
  color: #f56c6c;
}

.decision-radio-item.source-btn:hover {
  background-color: #fef0f0;
}

.decision-radio-item.source-btn.is-active {
  background-color: #f56c6c;
  border-color: #f56c6c;
  color: #fff;
}

/* Target button - green */
.decision-radio-item.target-btn {
  border-color: #67c23a;
  color: #67c23a;
}

.decision-radio-item.target-btn:hover {
  background-color: #f0f9eb;
}

.decision-radio-item.target-btn.is-active {
  background-color: #67c23a;
  border-color: #67c23a;
  color: #fff;
}

/* Action section */
.action-section {
  margin-top: 20px;
}

.action-area {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.action-summary {
  display: flex;
  align-items: center;
  gap: 16px;
}

.changes-preview {
  display: flex;
  gap: 12px;
}

.changes-preview span {
  display: flex;
  align-items: center;
  gap: 4px;
}

/* Collapse styles */
:deep(.el-collapse-item__header) {
  font-size: 14px;
  background-color: #f5f7fa;
}

:deep(.el-collapse-item__content) {
  padding: 12px 0;
}
</style>
