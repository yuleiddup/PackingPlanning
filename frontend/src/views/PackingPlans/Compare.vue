<template>
  <div class="plan-compare-container">
    <el-card class="header-card">
      <div class="header-with-back">
        <el-button @click="goBackToList" class="back-button">
          ← 返回列表
        </el-button>
        <h2>装箱方案对比</h2>
      </div>
      <el-form class="compare-form">
        <!-- 原始方案选择 -->
        <el-form-item label="原始方案">
          <el-select
            v-model="sourceId"
            placeholder="请选择原始方案"
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="plan in plans"
              :key="plan.id"
              :label="formatPlanLabel(plan)"
              :value="plan.id"
            />
          </el-select>
        </el-form-item>

        <!-- 目标方案选择 -->
        <el-form-item label="目标方案">
          <el-select
            v-model="targetId"
            placeholder="请选择目标方案"
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="plan in plans"
              :key="plan.id"
              :label="formatPlanLabel(plan)"
              :value="plan.id"
            />
          </el-select>
        </el-form-item>

        <!-- 操作按钮行 -->
        <el-form-item>
          <div class="button-group">
            <el-button
              @click="swapPlans"
              :disabled="!sourceId && !targetId"
              title="对调原始方案和目标方案"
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
          <el-col :span="8">
            <el-descriptions title="物料差异" :column="2" size="small">
              <el-descriptions-item label="新增">
                <el-tag type="success">{{ summary.materials_added }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="删除">
                <el-tag type="danger">{{ summary.materials_removed }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="修改">
                <el-tag type="warning">{{ summary.materials_modified }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="相同">
                <el-tag type="info">{{ summary.materials_identical }}</el-tag>
              </el-descriptions-item>
            </el-descriptions>
          </el-col>
          <el-col :span="8">
            <el-descriptions title="箱件差异" :column="2" size="small">
              <el-descriptions-item label="新增">
                <el-tag type="success">{{ summary.containers_added }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="删除">
                <el-tag type="danger">{{ summary.containers_removed }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="修改">
                <el-tag type="warning">{{ summary.containers_modified }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="相同">
                <el-tag type="info">{{ summary.containers_identical }}</el-tag>
              </el-descriptions-item>
            </el-descriptions>
          </el-col>
          <el-col :span="8">
            <el-descriptions title="分箱逻辑差异" :column="2" size="small">
              <el-descriptions-item label="新增">
                <el-tag type="success">{{ summary.assignments_added || 0 }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="删除">
                <el-tag type="danger">{{ summary.assignments_removed || 0 }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="修改">
                <el-tag type="warning">{{ summary.assignments_modified || 0 }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="相同">
                <el-tag type="info">{{ summary.assignments_identical || 0 }}</el-tag>
              </el-descriptions-item>
            </el-descriptions>
          </el-col>
        </el-row>
      </el-card>

      <!-- Plan Info -->
      <el-row :gutter="20" class="plan-info-row">
        <el-col :span="12">
          <el-card>
            <div class="plan-card-header">
              <h4>原始方案</h4>
              <el-button
                type="primary"
                link
                @click="openPlanDetail(sourcePlan.id)"
                :disabled="!sourcePlan.id"
              >
                查看详情 →
              </el-button>
            </div>
            <el-descriptions :column="1" size="small">
              <el-descriptions-item label="方案编号">{{ sourcePlan.plan_code }}</el-descriptions-item>
              <el-descriptions-item label="方案名称">{{ sourcePlan.plan_name }}</el-descriptions-item>
              <el-descriptions-item label="版本">{{ sourcePlan.version }}</el-descriptions-item>
              <el-descriptions-item label="状态">
                <el-tag :type="getStatusType(sourcePlan.status)">{{ getStatusText(sourcePlan.status) }}</el-tag>
              </el-descriptions-item>
            </el-descriptions>
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card>
            <div class="plan-card-header">
              <h4>目标方案</h4>
              <el-button
                type="primary"
                link
                @click="openPlanDetail(targetPlan.id)"
                :disabled="!targetPlan.id"
              >
                查看详情 →
              </el-button>
            </div>
            <el-descriptions :column="1" size="small">
              <el-descriptions-item label="方案编号">{{ targetPlan.plan_code }}</el-descriptions-item>
              <el-descriptions-item label="方案名称">{{ targetPlan.plan_name }}</el-descriptions-item>
              <el-descriptions-item label="版本">{{ targetPlan.version }}</el-descriptions-item>
              <el-descriptions-item label="状态">
                <el-tag :type="getStatusType(targetPlan.status)">{{ getStatusText(targetPlan.status) }}</el-tag>
              </el-descriptions-item>
            </el-descriptions>
          </el-card>
        </el-col>
      </el-row>

      <!-- Main Comparison Sections - Collapsible -->
      <el-collapse v-model="expandedSections" class="main-sections-collapse">
        <!-- Materials Comparison -->
        <el-collapse-item name="materials" class="comparison-section-item">
          <template #title>
            <div class="section-collapse-title">
              <h3>物料对比</h3>
              <div class="section-summary-tags">
                <el-tag size="small" type="success" v-if="summary.materials_added">+{{ summary.materials_added }}</el-tag>
                <el-tag size="small" type="danger" v-if="summary.materials_removed">-{{ summary.materials_removed }}</el-tag>
                <el-tag size="small" type="warning" v-if="summary.materials_modified">~{{ summary.materials_modified }}</el-tag>
                <el-tag size="small" type="info">{{ summary.materials_identical || 0 }} 相同</el-tag>
              </div>
            </div>
          </template>

          <div class="section-content">
            <div class="section-header">
              <div class="title-area">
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
            <el-collapse v-model="expandedGroups" @change="handleGroupCollapseChange">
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
                      <el-tag v-if="group.diffCount.added > 0" size="small" type="success">+{{ group.diffCount.added }}</el-tag>
                      <el-tag v-if="group.diffCount.removed > 0" size="small" type="danger">-{{ group.diffCount.removed }}</el-tag>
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
                            <el-dropdown-item command="use_source">全部以原始为准</el-dropdown-item>
                            <el-dropdown-item command="use_target">全部以目标为准</el-dropdown-item>
                          </el-dropdown-menu>
                        </template>
                      </el-dropdown>
                    </div>
                  </div>
                </template>
                <!-- 使用v-show替代v-if，避免动画闪烁 -->
                <div class="group-table-wrapper" :class="{ 'is-collapsed': !expandedGroups.includes(group.name) }">
                  <el-table
                    :data="group.items"
                    border
                    stripe
                    size="small"
                    :max-height="400"
                  >
                    <el-table-column label="状态" width="110">
                      <template #default="{ row }">
                        <el-tag :type="getDiffType(row.difference_type)" size="small">{{ getDiffText(row.difference_type) }}</el-tag>
                      </template>
                    </el-table-column>
                    <el-table-column prop="component_drawing" label="组件图号" width="150" />
                    <el-table-column prop="part_drawing" label="零件图号" width="150" />
                    <el-table-column prop="description" label="物料描述" min-width="180" show-overflow-tooltip />
                    <el-table-column label="原始备注" width="120" show-overflow-tooltip>
                      <template #default="{ row }">
                        <span :class="{ 'changed-field': row.changed_fields?.includes('remark') }">
                          {{ row.remark_source || '-' }}
                        </span>
                      </template>
                    </el-table-column>
                    <el-table-column label="目标备注" width="120" show-overflow-tooltip>
                      <template #default="{ row }">
                        <span :class="{ 'changed-field': row.changed_fields?.includes('remark') }">
                          {{ row.remark_target || '-' }}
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
                    <!-- Decision column - 改为radio形式 -->
                    <el-table-column label="决策" width="180">
                      <template #default="{ row }">
                        <template v-if="row.difference_type !== 'identical'">
                          <div class="decision-radio-group">
                            <el-tooltip
                              :content="getDecisionTooltip(row, 'source')"
                              placement="top"
                              :show-after="2000"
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
                              :show-after="2000"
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
                </div>
              </el-collapse-item>
            </el-collapse>

            <!-- Show message when no data -->
            <el-empty v-if="groupedMaterialDiffs.length === 0" description="没有物料差异" />
          </div>
        </el-collapse-item>

        <!-- Containers Comparison -->
        <el-collapse-item name="containers" class="comparison-section-item">
          <template #title>
            <div class="section-collapse-title">
              <h3>箱件对比</h3>
              <div class="section-summary-tags">
                <el-tag size="small" type="success" v-if="summary.containers_added">+{{ summary.containers_added }}</el-tag>
                <el-tag size="small" type="danger" v-if="summary.containers_removed">-{{ summary.containers_removed }}</el-tag>
                <el-tag size="small" type="warning" v-if="summary.containers_modified">~{{ summary.containers_modified }}</el-tag>
                <el-tag size="small" type="info">{{ summary.containers_identical || 0 }} 相同</el-tag>
              </div>
            </div>
          </template>

          <div class="section-content">
            <el-table :data="filteredContainerDiffs" border stripe>
              <el-table-column label="状态" width="110">
                <template #default="{ row }">
                  <el-tag :type="getDiffType(row.difference_type)">{{ getDiffText(row.difference_type) }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="container_code" label="箱号" width="150" />
              <el-table-column prop="container_name" label="箱名称" min-width="200" />
              <el-table-column label="原始方案尺寸" width="150">
                <template #default="{ row }">
                  <span :class="{ 'changed-field': row.changed_fields?.includes('dimensions') }">
                    {{ row.dimensions_source || '-' }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column label="目标方案尺寸" width="150">
                <template #default="{ row }">
                  <span :class="{ 'changed-field': row.changed_fields?.includes('dimensions') }">
                    {{ row.dimensions_target || '-' }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column label="原始方案重量" width="120">
                <template #default="{ row }">
                  <span :class="{ 'changed-field': row.changed_fields?.includes('weight') }">
                    {{ row.weight_source ?? '-' }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column label="目标方案重量" width="120">
                <template #default="{ row }">
                  <span :class="{ 'changed-field': row.changed_fields?.includes('weight') }">
                    {{ row.weight_target ?? '-' }}
                  </span>
                </template>
              </el-table-column>
            </el-table>
            <el-empty v-if="filteredContainerDiffs.length === 0" description="没有箱件差异" />
          </div>
        </el-collapse-item>

        <!-- Packing Logic Comparison (Material Assignments) -->
        <el-collapse-item name="assignments" class="comparison-section-item">
          <template #title>
            <div class="section-collapse-title">
              <h3>分箱逻辑对比</h3>
              <div class="section-summary-tags">
                <el-tag size="small" type="success" v-if="summary.assignments_added">+{{ summary.assignments_added }}</el-tag>
                <el-tag size="small" type="danger" v-if="summary.assignments_removed">-{{ summary.assignments_removed }}</el-tag>
                <el-tag size="small" type="warning" v-if="summary.assignments_modified">~{{ summary.assignments_modified }}</el-tag>
                <el-tag size="small" type="info">{{ summary.assignments_identical || 0 }} 相同</el-tag>
              </div>
            </div>
          </template>

          <div class="section-content">
            <el-table :data="filteredAssignmentDiffs" border stripe>
              <el-table-column label="状态" width="110">
                <template #default="{ row }">
                  <el-tag :type="getDiffType(row.difference_type)">{{ getAssignmentDiffText(row.difference_type) }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="component_drawing" label="组件图号" width="150">
                <template #default="{ row }">
                  {{ row.component_drawing || '-' }}
                </template>
              </el-table-column>
              <el-table-column prop="material_code" label="零件图号" width="150">
                <template #default="{ row }">
                  {{ row.part_drawing || '-' }}
                </template>
              </el-table-column>
              <el-table-column prop="material_description" label="物料描述" min-width="200" />
              <el-table-column label="原始方案-箱号" width="200">
                <template #default="{ row }">
                  <div v-if="row.source_containers && row.source_containers.length > 0" :class="{ 'changed-field': row.changed_fields?.includes('containers') }">
                    <div v-for="(container, index) in row.source_containers" :key="index" class="container-item">
                      {{ container.container_code }}
                    </div>
                  </div>
                  <span v-else>-</span>
                </template>
              </el-table-column>
              <el-table-column label="原始方案-数量" width="120">
                <template #default="{ row }">
                  <div v-if="row.source_containers && row.source_containers.length > 0" :class="{ 'changed-field': row.changed_fields?.includes('containers') }">
                    <div v-for="(container, index) in row.source_containers" :key="index" class="container-item">
                      {{ container.quantity }}
                    </div>
                  </div>
                  <span v-else>-</span>
                </template>
              </el-table-column>
              <el-table-column label="目标方案-箱号" width="200">
                <template #default="{ row }">
                  <div v-if="row.target_containers && row.target_containers.length > 0" :class="{ 'changed-field': row.changed_fields?.includes('containers') }">
                    <div v-for="(container, index) in row.target_containers" :key="index" class="container-item">
                      {{ container.container_code }}
                    </div>
                  </div>
                  <span v-else>-</span>
                </template>
              </el-table-column>
              <el-table-column label="目标方案-数量" width="120">
                <template #default="{ row }">
                  <div v-if="row.target_containers && row.target_containers.length > 0" :class="{ 'changed-field': row.changed_fields?.includes('containers') }">
                    <div v-for="(container, index) in row.target_containers" :key="index" class="container-item">
                      {{ container.quantity }}
                    </div>
                  </div>
                  <span v-else>-</span>
                </template>
              </el-table-column>
            </el-table>
            <el-empty v-if="filteredAssignmentDiffs.length === 0" description="没有分箱逻辑差异" />
          </div>
        </el-collapse-item>
      </el-collapse>

      <!-- Save As Action Area -->
      <el-card class="action-section">
        <div class="action-area">
          <div class="action-summary">
            <span v-if="decisionStats.total > 0">
              决策进度: {{ decisionStats.decided }}/{{ decisionStats.total }}
              <el-tag v-if="!decisionStats.allDecided" type="warning" size="small">待完成</el-tag>
              <el-tag v-else type="success" size="small">已完成</el-tag>
            </span>
          </div>
          <el-button
            type="primary"
            size="large"
            :disabled="!decisionStats.allDecided || decisionStats.total === 0"
            @click="showSaveAsDialog = true"
          >
            另存为新方案
          </el-button>
        </div>
      </el-card>
    </div>

    <el-empty v-else-if="!loading" description="请选择两个方案进行对比" />

    <!-- Save As Dialog -->
    <el-dialog
      v-model="showSaveAsDialog"
      title="另存为新装箱方案"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form :model="saveAsForm" label-width="120px">
        <el-form-item label="新方案名称" required>
          <el-input v-model="saveAsForm.planName" placeholder="请输入新方案名称" />
        </el-form-item>
        <el-form-item label="基于方案">
          <div class="plan-info-text">{{ targetPlan.plan_name }} (目标方案)</div>
        </el-form-item>
        <el-divider />
        <el-form-item label="变更预览">
          <div class="changes-preview">
            <div v-if="saveAsPreview.toAdd > 0" class="change-item">
              <el-tag type="success" size="small">+{{ saveAsPreview.toAdd }}</el-tag>
              <span>个物料将被添加</span>
            </div>
            <div v-if="saveAsPreview.toDelete > 0" class="change-item">
              <el-tag type="danger" size="small">-{{ saveAsPreview.toDelete }}</el-tag>
              <span>个物料将被删除</span>
            </div>
            <div v-if="saveAsPreview.toModify > 0" class="change-item">
              <el-tag type="warning" size="small">~{{ saveAsPreview.toModify }}</el-tag>
              <span>个物料数量将被修改</span>
            </div>
            <div v-if="saveAsPreview.toAdd === 0 && saveAsPreview.toDelete === 0 && saveAsPreview.toModify === 0" class="change-item">
              <el-tag type="info" size="small">无变更</el-tag>
            </div>
          </div>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showSaveAsDialog = false">取消</el-button>
        <el-button
          type="primary"
          :disabled="!saveAsForm.planName"
          :loading="savingAs"
          @click="handleSaveAs"
        >
          保存
        </el-button>
      </template>
    </el-dialog>

    <!-- Version Selection Dialog -->
    <el-dialog
      v-model="showVersionDialog"
      title="选择对比版本"
      width="600px"
      :close-on-click-modal="false"
    >
      <el-form label-width="120px">
        <el-form-item label="原始方案">
          <div class="plan-info-text">{{ getSelectedPlanName(sourceId) }}</div>
        </el-form-item>
        <el-form-item label="原始方案版本">
          <el-select v-model="selectedSourceVersion" placeholder="请选择版本" style="width: 100%">
            <el-option
              v-for="version in sourceVersions"
              :key="version.version"
              :label="formatVersionLabel(version)"
              :value="version.version"
            />
          </el-select>
        </el-form-item>

        <el-divider />

        <div style="text-align: center; margin: 10px 0;">
          <el-button
            @click="swapVersions"
            :disabled="!selectedSourceVersion && !selectedTargetVersion"
            type="primary"
            plain
            title="对调原始方案和目标方案的版本选择"
          >
            对调方案和版本
          </el-button>
        </div>

        <el-divider />

        <el-form-item label="目标方案">
          <div class="plan-info-text">{{ getSelectedPlanName(targetId) }}</div>
        </el-form-item>
        <el-form-item label="目标方案版本">
          <el-select v-model="selectedTargetVersion" placeholder="请选择版本" style="width: 100%">
            <el-option
              v-for="version in targetVersions"
              :key="version.version"
              :label="formatVersionLabel(version)"
              :value="version.version"
            />
          </el-select>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showVersionDialog = false">取消</el-button>
        <el-button
          type="primary"
          :disabled="!selectedSourceVersion || !selectedTargetVersion"
          :loading="loading"
          @click="confirmVersionSelection"
        >
          确认对比
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, reactive, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowDown } from '@element-plus/icons-vue'
import { packingPlanApi } from '@/services/packing-plans'
import { settingsApi } from '@/api/settings'

const route = useRoute()
const router = useRouter()

const loading = ref(false)
const sourceId = ref(null)
const targetId = ref(null)
const plans = ref([])
const comparisonData = ref(null)
const showOnlyDifferences = ref(true)  // 默认只显示有区别的项目

// Default decision settings from system config
const defaultDecisionSettings = reactive({
  added: 'use_target',
  removed: 'use_target',
  modified: 'use_target_qty'
})

// Version selection
const showVersionDialog = ref(false)
const sourceVersions = ref([])
const targetVersions = ref([])
const selectedSourceVersion = ref(null)
const selectedTargetVersion = ref(null)

const sourcePlan = computed(() => comparisonData.value?.source_plan || {})
const targetPlan = computed(() => comparisonData.value?.target_plan || {})
const summary = computed(() => comparisonData.value?.summary || {})

// Phase 3: Component drawing filter
const selectedComponentDrawings = ref([])

// 基础过滤后的物料（仅根据"显示差异"过滤，不含组件图号过滤）
const baseMaterialDiffs = computed(() => {
  if (!comparisonData.value) return []
  let diffs = comparisonData.value.material_differences || []

  // Filter by difference type only
  if (showOnlyDifferences.value) {
    diffs = diffs.filter(d => d.difference_type !== 'identical')
  }

  return diffs
})

// Get unique component drawings for filter options (based on current display mode)
const componentDrawingOptions = computed(() => {
  const diffs = baseMaterialDiffs.value
  if (diffs.length === 0) return []

  const drawings = [...new Set(diffs.map(d => d.component_drawing || '无组件图号物料'))]
  return drawings.sort((a, b) => {
    // 将"无组件图号物料"排在最后
    if (a === '无组件图号物料') return 1
    if (b === '无组件图号物料') return -1
    return a.localeCompare(b)
  })
})

// 最终过滤后的物料（包含组件图号过滤）
const filteredMaterialDiffs = computed(() => {
  let diffs = baseMaterialDiffs.value

  // Filter by component drawing
  if (selectedComponentDrawings.value.length > 0) {
    diffs = diffs.filter(d => {
      const drawing = d.component_drawing || '无组件图号物料'
      return selectedComponentDrawings.value.includes(drawing)
    })
  }

  return diffs
})

// Phase 2: Group materials by component drawing
const expandedGroups = ref([])

// Main sections collapse control - initially empty, will be set based on differences
const expandedSections = ref([])

// Update expanded sections based on differences (only expand sections with differences)
const updateExpandedSections = () => {
  if (!comparisonData.value) {
    expandedSections.value = []
    return
  }

  const s = comparisonData.value.summary || {}
  const sections = []

  // Expand materials section if there are any material differences
  if ((s.materials_added || 0) + (s.materials_removed || 0) + (s.materials_modified || 0) > 0) {
    sections.push('materials')
  }

  // Expand containers section if there are any container differences
  if ((s.containers_added || 0) + (s.containers_removed || 0) + (s.containers_modified || 0) > 0) {
    sections.push('containers')
  }

  // Expand assignments section if there are any assignment differences
  if ((s.assignments_added || 0) + (s.assignments_removed || 0) + (s.assignments_modified || 0) > 0) {
    sections.push('assignments')
  }

  expandedSections.value = sections
}
const groupedMaterialDiffs = computed(() => {
  const diffs = filteredMaterialDiffs.value
  const groups = {}

  for (const diff of diffs) {
    const key = diff.component_drawing || '无组件图号物料'
    if (!groups[key]) {
      groups[key] = []
    }
    groups[key].push(diff)
  }

  // Convert to array format for el-collapse
  return Object.entries(groups).map(([name, items]) => ({
    name,
    items,
    diffCount: {
      added: items.filter(i => i.difference_type === 'added').length,
      removed: items.filter(i => i.difference_type === 'removed').length,
      modified: items.filter(i => i.difference_type === 'modified').length
    }
  })).sort((a, b) => {
    // 将"无组件图号物料"排在最后
    if (a.name === '无组件图号物料') return 1
    if (b.name === '无组件图号物料') return -1
    return a.name.localeCompare(b.name)
  })
})

// Phase 4: User decision mechanism
// Decision types:
// - 'use_target': Use target plan's state (keep/ignore depending on scenario)
// - 'use_source': Use source plan's state (add/delete depending on scenario)
// - 'use_source_qty': Use source quantity (for modified items)
// - 'use_target_qty': Use target quantity (for modified items)
// - 'custom_qty': Use custom quantity
const materialDecisions = ref({})

// Initialize decisions when comparison data changes
const initializeDecisions = () => {
  const decisions = {}
  if (!comparisonData.value) return decisions

  const diffs = comparisonData.value.material_differences || []
  for (const diff of diffs) {
    if (diff.difference_type !== 'identical') {
      // Use default decision from system settings based on difference type
      let defaultDecision = 'use_target'
      if (diff.difference_type === 'added') {
        defaultDecision = defaultDecisionSettings.added
      } else if (diff.difference_type === 'removed') {
        defaultDecision = defaultDecisionSettings.removed
      } else if (diff.difference_type === 'modified') {
        defaultDecision = defaultDecisionSettings.modified
      }
      decisions[diff.material_code] = {
        decision: defaultDecision,
        customQuantity: null
      }
    }
  }
  materialDecisions.value = decisions
}

// Get decision for a material
const getDecision = (materialCode) => {
  return materialDecisions.value[materialCode] || { decision: 'use_target', customQuantity: null }
}

// Set decision for a material
const setDecision = (materialCode, decision, customQuantity = null) => {
  materialDecisions.value[materialCode] = {
    decision,
    customQuantity
  }
}

// Decision statistics
const decisionStats = computed(() => {
  if (!comparisonData.value) return { total: 0, decided: 0, pending: 0 }

  const diffs = comparisonData.value.material_differences || []
  const needDecision = diffs.filter(d => d.difference_type !== 'identical')
  const total = needDecision.length
  const decided = Object.keys(materialDecisions.value).length

  return {
    total,
    decided,
    pending: total - decided,
    allDecided: decided >= total && total > 0
  }
})

// Get decision options based on difference type
const getDecisionOptions = (diff) => {
  if (diff.difference_type === 'removed') {
    // Source has, target doesn't
    return [
      { value: 'use_target', label: '以目标为准（不添加）' },
      { value: 'use_source', label: '以原始为准（添加到目标）' }
    ]
  } else if (diff.difference_type === 'added') {
    // Target has, source doesn't
    return [
      { value: 'use_target', label: '以目标为准（保留）' },
      { value: 'use_source', label: '以原始为准（从目标删除）' }
    ]
  } else if (diff.difference_type === 'modified') {
    // Both have, quantity mismatch
    return [
      { value: 'use_target_qty', label: `目标数量 (${diff.quantity_target})` },
      { value: 'use_source_qty', label: `原始数量 (${diff.quantity_source})` },
      { value: 'custom_qty', label: '自定义数量' }
    ]
  }
  return []
}

// Pre-computed decision options by type (avoid recalculating per row for performance)
const decisionOptionsMap = {
  added: [
    { value: 'use_target', label: '以目标为准（保留）' },
    { value: 'use_source', label: '以原始为准（从目标删除）' }
  ],
  removed: [
    { value: 'use_target', label: '以目标为准（不添加）' },
    { value: 'use_source', label: '以原始为准（添加到目标）' }
  ],
  modified: [
    { value: 'use_target_qty', label: '以目标数量为准' },
    { value: 'use_source_qty', label: '以原始数量为准' },
    { value: 'custom_qty', label: '自定义数量' }
  ]
}

// Get default decision for a row (performance: avoid repeated function calls in template)
const getDefaultDecision = (row) => {
  if (row.difference_type === 'added') return defaultDecisionSettings.added
  if (row.difference_type === 'removed') return defaultDecisionSettings.removed
  if (row.difference_type === 'modified') return defaultDecisionSettings.modified
  return 'use_target'
}

// Handle collapse change for smooth animation
const handleGroupCollapseChange = (activeNames) => {
  // Just update the expandedGroups ref, CSS handles animation
  expandedGroups.value = activeNames
}

// Get tooltip text for decision option
const getDecisionTooltip = (row, type) => {
  if (row.difference_type === 'removed') {
    // Source has, target doesn't (仅原始方案)
    if (type === 'source') {
      return '以原始为准（添加到目标）'
    } else {
      return '以目标为准（不添加）'
    }
  } else if (row.difference_type === 'added') {
    // Target has, source doesn't (仅目标方案)
    if (type === 'source') {
      return '以原始为准（从目标删除）'
    } else {
      return '以目标为准（保留）'
    }
  } else if (row.difference_type === 'modified') {
    // Both have, quantity mismatch (数量不同)
    if (type === 'source') {
      return `以原始数量为准（${row.quantity_source}）`
    } else {
      return `以目标数量为准（${row.quantity_target}）`
    }
  }
  return ''
}

// Check if a decision type is active
const isDecisionActive = (row, type) => {
  const decision = materialDecisions.value[row.material_code]?.decision || getDefaultDecision(row)

  if (type === 'source') {
    return decision === 'use_source' || decision === 'use_source_qty'
  } else {
    return decision === 'use_target' || decision === 'use_target_qty'
  }
}

// Set decision by source/target type
const setDecisionByType = (row, type) => {
  let decision = ''

  if (row.difference_type === 'modified') {
    // For modified items, use quantity-specific decisions
    decision = type === 'source' ? 'use_source_qty' : 'use_target_qty'
  } else {
    // For added/removed items
    decision = type === 'source' ? 'use_source' : 'use_target'
  }

  setDecision(row.material_code, decision)
}

// Handle batch decision for all items in a component group
const handleGroupBatchDecision = (groupName, decisionType) => {
  // Find all items in this group
  const group = groupedMaterialDiffs.value.find(g => g.name === groupName)
  if (!group) return

  let count = 0
  for (const item of group.items) {
    if (item.difference_type === 'identical') continue

    let decision = ''
    if (item.difference_type === 'modified') {
      decision = decisionType === 'use_source' ? 'use_source_qty' : 'use_target_qty'
    } else {
      decision = decisionType
    }

    setDecision(item.material_code, decision)
    count++
  }

  const typeText = decisionType === 'use_source' ? '以原始为准' : '以目标为准'
  ElMessage.success(`${groupName}: ${count} 项 - ${typeText}`)
}

// Phase 5: Save As functionality
const showSaveAsDialog = ref(false)
const savingAs = ref(false)
const saveAsForm = ref({
  planName: ''
})

// Calculate preview of changes based on decisions
const saveAsPreview = computed(() => {
  let toAdd = 0
  let toDelete = 0
  let toModify = 0

  if (!comparisonData.value) return { toAdd, toDelete, toModify }

  const diffs = comparisonData.value.material_differences || []
  for (const diff of diffs) {
    if (diff.difference_type === 'identical') continue

    const decision = materialDecisions.value[diff.material_code]
    if (!decision) continue

    if (diff.difference_type === 'removed') {
      // Source has, target doesn't
      if (decision.decision === 'use_source') {
        toAdd++  // Will add to target
      }
    } else if (diff.difference_type === 'added') {
      // Target has, source doesn't
      if (decision.decision === 'use_source') {
        toDelete++  // Will delete from target
      }
    } else if (diff.difference_type === 'modified') {
      // Both have, quantity mismatch
      if (decision.decision === 'use_source_qty' || decision.decision === 'custom_qty') {
        toModify++  // Will modify quantity
      }
    }
  }

  return { toAdd, toDelete, toModify }
})

// Prepare decisions data for API
const prepareDecisionsData = () => {
  const decisions = []

  if (!comparisonData.value) return decisions

  const diffs = comparisonData.value.material_differences || []
  for (const diff of diffs) {
    if (diff.difference_type === 'identical') continue

    const decision = materialDecisions.value[diff.material_code]
    if (!decision) continue

    decisions.push({
      material_code: diff.material_code,
      material_id: diff.material_id,
      difference_type: diff.difference_type,
      decision: decision.decision,
      custom_quantity: decision.customQuantity,
      quantity_source: diff.quantity_source,
      quantity_target: diff.quantity_target
    })
  }

  return decisions
}

// Handle Save As action
const handleSaveAs = async () => {
  if (!saveAsForm.value.planName) {
    ElMessage.warning('Please enter a plan name')
    return
  }

  savingAs.value = true
  try {
    const decisionsData = prepareDecisionsData()

    const response = await packingPlanApi.saveComparisonAsNewPlan({
      source_plan_id: sourceId.value,
      target_plan_id: targetId.value,
      new_plan_name: saveAsForm.value.planName,
      decisions: decisionsData
    })

    ElMessage.success('New plan created successfully')
    showSaveAsDialog.value = false

    // Navigate to the new plan
    if (response.data && response.data.id) {
      router.push(`/packing-plans/${response.data.id}`)
    }
  } catch (error) {
    console.error('Save as failed:', error)
    const message = error.response?.data?.detail || error.message || 'Failed to save'
    ElMessage.error(message)
  } finally {
    savingAs.value = false
  }
}

const filteredContainerDiffs = computed(() => {
  if (!comparisonData.value) return []
  const diffs = comparisonData.value.container_differences || []
  if (showOnlyDifferences.value) {
    return diffs.filter(d => d.difference_type !== 'identical')
  }
  return diffs
})

const filteredAssignmentDiffs = computed(() => {
  if (!comparisonData.value) return []
  const diffs = comparisonData.value.assignment_differences || []
  if (showOnlyDifferences.value) {
    return diffs.filter(d => d.difference_type !== 'identical')
  }
  return diffs
})

// Load default decision settings from system config
const loadDefaultDecisionSettings = async () => {
  try {
    const response = await settingsApi.getSettings('packing_plan_config')
    const data = response.data || []

    for (const item of data) {
      if (item.key === 'compare_default_decision_added') {
        defaultDecisionSettings.added = item.value
      } else if (item.key === 'compare_default_decision_removed') {
        defaultDecisionSettings.removed = item.value
      } else if (item.key === 'compare_default_decision_modified') {
        defaultDecisionSettings.modified = item.value
      }
    }
    console.log('Loaded default decision settings:', defaultDecisionSettings)
  } catch (error) {
    console.warn('Failed to load default decision settings, using defaults:', error)
  }
}

onMounted(async () => {
  // Load settings and plans in parallel
  await Promise.all([
    loadDefaultDecisionSettings(),
    loadPlans()
  ])

  // Auto-load from query parameters
  const { source, target } = route.query
  if (source && target) {
    sourceId.value = parseInt(source)
    targetId.value = parseInt(target)

    // Auto-trigger comparison if both IDs are valid
    if (sourceId.value && targetId.value) {
      await loadComparison()
    }
  }
})

const goBackToList = () => {
  router.push('/packing-plans')
}

const loadPlans = async () => {
  try {
    const response = await packingPlanApi.getPlans({ limit: 100 })  // Reduced from 1000 to 100
    plans.value = response.data.items || []
  } catch (error) {
    console.error('Failed to load plans:', error)
    ElMessage.error('加载方案列表失败')
  }
}

const loadComparison = async () => {
  if (!sourceId.value || !targetId.value) {
    ElMessage.warning('请选择两个方案')
    return
  }

  if (sourceId.value === targetId.value) {
    ElMessage.warning('不能对比相同的方案')
    return
  }

  // Load versions for both plans
  loading.value = true
  try {
    // Load source plan versions
    const sourceVersionsResponse = await packingPlanApi.getVersionHistory(sourceId.value)
    sourceVersions.value = sourceVersionsResponse.data.versions || []

    // Load target plan versions
    const targetVersionsResponse = await packingPlanApi.getVersionHistory(targetId.value)
    targetVersions.value = targetVersionsResponse.data.versions || []

    // Auto-select latest version (first in list as they are ordered by desc)
    selectedSourceVersion.value = sourceVersions.value[0]?.version || null
    selectedTargetVersion.value = targetVersions.value[0]?.version || null

    // Show version selection dialog
    showVersionDialog.value = true
  } catch (error) {
    console.error('Failed to load versions:', error)
    ElMessage.error('加载版本列表失败')
  } finally {
    loading.value = false
  }
}

const confirmVersionSelection = async () => {
  loading.value = true
  showVersionDialog.value = false

  try {
    const response = await packingPlanApi.comparePlans(sourceId.value, targetId.value)
    comparisonData.value = response.data

    // Initialize user decisions for all difference items
    initializeDecisions()

    // Update expanded sections based on differences (collapse sections with no differences)
    updateExpandedSections()

    ElMessage.success('对比完成')
  } catch (error) {
    console.error('Comparison failed:', error)
    const message = error.response?.data?.detail || error.message || '对比失败'
    ElMessage.error(message)
  } finally {
    loading.value = false
  }
}

const getDiffType = (type) => {
  const typeMap = {
    added: 'success',
    removed: 'danger',
    modified: 'warning',
    identical: 'info'
  }
  return typeMap[type] || ''
}

// 物料对比的状态文本
const getDiffText = (type) => {
  const textMap = {
    added: '仅目标方案',
    removed: '仅原始方案',
    modified: '数量不同',
    identical: '相同'
  }
  return textMap[type] || type
}

// 分箱逻辑对比的状态文本
const getAssignmentDiffText = (type) => {
  const textMap = {
    added: '仅目标方案',
    removed: '仅原始方案',
    modified: '分箱不同',
    identical: '相同'
  }
  return textMap[type] || type
}

const getStatusType = (status) => {
  const typeMap = {
    draft: 'info',
    published: 'success',
    archived: 'danger'
  }
  return typeMap[status] || ''
}

const getStatusText = (status) => {
  const textMap = {
    draft: '草稿',
    published: '已发布',
    archived: '已归档'
  }
  return textMap[status] || status
}

const formatPlanLabel = (plan) => {
  const projectName = plan.project?.project_name || '未知项目'
  const projectCode = plan.project?.project_code || ''
  const version = plan.version || '00'
  // Format: 方案名称-项目名称-项目编号-版本
  return `${plan.plan_name} - ${projectName} - ${projectCode} - v${version}`
}

const getSelectedPlanName = (planId) => {
  const plan = plans.value.find(p => p.id === planId)
  return plan ? plan.plan_name : ''
}

const formatVersionLabel = (version) => {
  const statusText = version.status === 'published' ? '已发布' :
                     version.status === 'draft' ? '草稿' : '未知'
  const currentTag = version.is_current ? ' (当前)' : ''
  return `v${version.version} - ${statusText}${currentTag}`
}

// 对调源方案和目标方案
const swapPlans = () => {
  const temp = sourceId.value
  sourceId.value = targetId.value
  targetId.value = temp

  // 如果已经有对比数据，清空以便重新对比
  if (comparisonData.value) {
    comparisonData.value = null
  }
}

// 对调方案和版本（在版本选择对话框中）
const swapVersions = () => {
  // 对调方案ID
  const tempId = sourceId.value
  sourceId.value = targetId.value
  targetId.value = tempId

  // 对调版本数组
  const tempVersions = sourceVersions.value
  sourceVersions.value = targetVersions.value
  targetVersions.value = tempVersions

  // 对调选中的版本
  const tempVersion = selectedSourceVersion.value
  selectedSourceVersion.value = selectedTargetVersion.value
  selectedTargetVersion.value = tempVersion
}

// 打开装箱方案编辑页面
const openPlanDetail = (planId) => {
  if (!planId) return
  // Open plan editor page in new tab
  const routeData = router.resolve({
    name: 'PlanEditor',
    params: { id: planId }
  })
  window.open(routeData.href, '_blank')
}
</script>

<style scoped>
.plan-compare-container {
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

.summary-card {
  margin-bottom: 20px;
}

.plan-info-row {
  margin-bottom: 20px;
}

.comparison-section {
  margin-bottom: 20px;
}

.changed-field {
  color: #e6a23c;
  font-weight: bold;
}

.plan-info-text {
  font-size: 14px;
  color: #606266;
  padding: 8px 0;
}

.button-group {
  display: flex;
  gap: 10px;
}

.container-item {
  padding: 2px 0;
  line-height: 1.5;
}

.container-item:not(:last-child) {
  border-bottom: 1px dashed #e4e7ed;
}

.plan-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.plan-card-header h4 {
  margin: 0;
}

/* Phase 2 & 3: Grouping and filtering styles */
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.section-header h3 {
  margin: 0;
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

.group-stats .el-tag {
  margin-left: 4px;
}

:deep(.el-collapse-item__header) {
  font-size: 14px;
  background-color: #f5f7fa;
}

:deep(.el-collapse-item__content) {
  padding: 12px 0;
}

/* Phase 4: Decision mechanism styles */
.title-area {
  display: flex;
  align-items: center;
  gap: 16px;
}

.decision-stats {
  display: flex;
  gap: 8px;
}

.decision-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* Phase 5: Save As styles */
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
  gap: 12px;
}

.changes-preview {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.change-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* Main sections collapsible styles */
.main-sections-collapse {
  margin-top: 20px;
}

.comparison-section-item {
  margin-bottom: 16px;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  overflow: hidden;
}

.section-collapse-title {
  display: flex;
  align-items: center;
  gap: 16px;
  width: 100%;
  padding: 8px 0;
}

.section-collapse-title h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.section-summary-tags {
  display: flex;
  gap: 8px;
  align-items: center;
}

.section-content {
  padding: 16px;
  background-color: #fff;
}

:deep(.main-sections-collapse .el-collapse-item__header) {
  font-size: 16px;
  background-color: #f5f7fa;
  padding: 0 16px;
  height: 54px;
  line-height: 54px;
}

:deep(.main-sections-collapse .el-collapse-item__content) {
  padding: 0;
}

:deep(.main-sections-collapse .el-collapse-item__wrap) {
  border-bottom: none;
}

/* Improve nested collapse styles */
:deep(.section-content .el-collapse-item__header) {
  font-size: 14px;
  background-color: #fafafa;
  padding: 0 12px;
  height: 44px;
  line-height: 44px;
}

:deep(.section-content .el-collapse-item__content) {
  padding: 12px 0;
}

/* Lazy loading placeholder */
.lazy-placeholder {
  padding: 20px;
  text-align: center;
  color: #909399;
  background-color: #f5f7fa;
  border-radius: 4px;
  font-size: 14px;
}

.text-muted {
  color: #909399;
}

/* Decision radio button styles */
.decision-radio-group {
  display: flex;
  gap: 8px;
}

.decision-radio-item {
  padding: 4px 12px;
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

/* 原始按钮 - 红色系 (与"仅原始方案"状态标签一致) */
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

/* 目标按钮 - 绿色系 (与"仅目标方案"状态标签一致) */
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

/* Group batch actions */
.group-batch-actions {
  margin-left: auto;
  padding-right: 20px;
  display: flex;
  align-items: center;
}

/* Table wrapper for smooth animation */
.group-table-wrapper {
  overflow: hidden;
  transition: max-height 0.3s ease-out, opacity 0.2s ease;
  max-height: 2000px;
  opacity: 1;
}

.group-table-wrapper.is-collapsed {
  max-height: 0;
  opacity: 0;
  pointer-events: none;
}

/* Improve collapse animation */
:deep(.el-collapse-item__wrap) {
  will-change: height;
  transition: height 0.3s ease;
}

:deep(.el-collapse-item__content) {
  padding-bottom: 0 !important;
}
</style>
