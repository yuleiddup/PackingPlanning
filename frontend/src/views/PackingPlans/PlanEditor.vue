<!--
  ==========================================
  ⚠️ 旧版本文件 - OLD VERSION - DO NOT MODIFY
  ==========================================
  此文件已被 PlanEditorRefactored.vue 替代
  请勿修改此文件，所有更改应在 PlanEditorRefactored.vue 中进行
  This file has been replaced by PlanEditorRefactored.vue
  Do not modify this file, all changes should be made in PlanEditorRefactored.vue
  ==========================================
-->
<template>
  <div class="plan-editor" :class="{ 'popup-mode': isPopupMode, 'readonly-mode': isReadonlyMode }">
    <!-- 加载状态 -->
    <div v-if="loading" class="loading-state" v-loading="loading" element-loading-text="正在加载装箱方案...">
      <div style="height: 400px; display: flex; align-items: center; justify-content: center;">
        <p>正在加载装箱方案...</p>
      </div>
    </div>

    <!-- 错误状态 -->
    <div v-else-if="error" class="error-state">
      <el-alert
        title="加载失败"
        type="error"
        :description="error"
        show-icon
        :closable="false"
      />
      <el-button @click="handleRetry" style="margin-top: 16px;">重试</el-button>
    </div>
    
    <!-- 正常内容 -->
    <div v-else class="normal-content">
      <!-- 顶部操作栏 -->
      <div class="editor-header">
        <div class="header-top-row">
          <h2 v-if="plan" class="plan-title">
            {{ plan.plan_name }}-{{ projectNumber }}-{{ plan.version ? `v${plan.version}` : 'v00' }}-{{ getStatusTagText() }}
          </h2>
          <div class="header-actions">
          <el-button
            v-if="canUpgradePlan"
            type="warning"
            size="small"
            @click="showUpgradeDialog"
            :disabled="saving"
          >
            <el-icon><Refresh /></el-icon>
            升版
          </el-button>
          <!-- 导入物料下拉按钮 -->
          <el-dropdown
            v-if="!isReadonlyMode"
            trigger="click"
            @command="handleMaterialImportCommand"
          >
            <el-button type="primary" size="small">
              <el-icon><Plus /></el-icon>
              导入物料
              <el-icon class="el-icon--right"><ArrowDown /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="fromProject">
                  <el-icon><Document /></el-icon>
                  从项目物料选择
                </el-dropdown-item>
                <el-dropdown-item command="fromExcel">
                  <el-icon><Upload /></el-icon>
                  从Excel导入
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
          <el-button
            v-if="canEditPlan"
            :type="justSaved ? 'success' : (!hasEverSaved ? 'danger' : (hasUnsavedChanges ? 'warning' : 'primary'))"
            size="small"
            @click="savePlan"
            :loading="saving"
            :disabled="saving"
          >
            <el-icon><DocumentCopy /></el-icon>
            {{ saving ? '保存中...' : (justSaved ? '已保存' : (!hasEverSaved ? '需要保存' : (hasUnsavedChanges ? '有未保存更改' : '保存方案'))) }}
            <el-badge 
              v-if="getTotalPendingChanges() > 0" 
              :value="getTotalPendingChanges()" 
              :max="99"
              class="save-badge"
            />
          </el-button>
          <!-- Auto-save status indicator -->
          <div v-if="!isReadonlyMode && autoSaveEnabled" class="auto-save-status">
            <el-tooltip
              :content="isAutoSaving ? '正在自动保存...' : (formatLastAutoSaveTime ? `上次自动保存: ${formatLastAutoSaveTime}` : `自动保存间隔: ${autoSaveInterval}分钟`)"
              placement="bottom"
            >
              <span class="auto-save-indicator" :class="{ 'saving': isAutoSaving }">
                <el-icon v-if="isAutoSaving" class="is-loading"><Refresh /></el-icon>
                <el-icon v-else><Timer /></el-icon>
                <span class="auto-save-text">{{ isAutoSaving ? '自动保存中' : (formatLastAutoSaveTime || '自动保存') }}</span>
              </span>
            </el-tooltip>
          </div>
          <el-button
            type="success"
            size="small"
            @click="exportPlan"
            :loading="exporting"
            :disabled="saving || exporting"
          >
            <el-icon><Download /></el-icon>
            {{ exporting ? '导出中...' : '导出方案' }}
          </el-button>
          <el-button
            type="info"
            size="small"
            @click="showChangeHistory"
            :disabled="saving"
          >
            <el-icon><Clock /></el-icon>
            变更历史
          </el-button>
          <el-button
            type="info"
            size="small"
            @click="closePlanEditor"
            :disabled="saving"
          >
            <el-icon><Close /></el-icon>
            关闭
          </el-button>
        </div>
        </div>
        <!-- 警告提示区域 -->
        <div class="header-warnings">
          <div v-if="isReadonlyMode && plan?.status === 'published' && showPublishedAlert" class="readonly-warning">
            <el-alert
              title="查看已发布方案"
              type="warning"
              :closable="true"
              @close="showPublishedAlert = false"
              show-icon
              effect="light"
            >
              <template #default>
                <p>此方案已发布，处于只读状态。如需修改请点击<strong>"升版"</strong>按钮创建新版本。</p>
                <p>升版后您可以在新版本中进行编辑，原版本将保持不变。</p>
                <p style="margin-top: 8px; font-size: 12px; color: #909399;"><i>此提示将10秒后自动关闭</i></p>
              </template>
            </el-alert>
          </div>
          <div v-if="isReadonlyMode && route.query.readonly === 'true' && showReadonlyAlert" class="readonly-warning">
            <el-alert
              title="只读模式"
              type="info"
              :closable="true"
              @close="showReadonlyAlert = false"
              show-icon
              effect="light"
            >
              <template #default>
                <p>当前以只读模式查看此装箱方案，无法进行编辑操作。</p>
                <p style="margin-top: 8px; font-size: 12px; color: #909399;"><i>此提示将10秒后自动关闭</i></p>
              </template>
            </el-alert>
          </div>
          <div v-if="!hasEverSaved && hasUnsavedChanges" class="save-warning">
            <el-alert
              title="提醒：您还未保存过此装箱方案，请及时保存以免丢失数据！"
              type="warning"
              :closable="false"
              show-icon
              effect="light"
            />
          </div>
          <div v-if="plan?.upgrade_remark" class="upgrade-remark">
            <el-alert
              :title="`升版备注：${plan.upgrade_remark}`"
              type="info"
              :closable="false"
              show-icon
              effect="light"
            />
          </div>
        </div>
      </div>

    <div class="editor-content">
      <!-- 左侧：物料BOM -->
      <div class="left-panel">
        <el-card class="material-bom">
          <template #header>
            <div class="card-header">
              <span>装箱物料</span>
              <div class="header-controls">
                <div class="material-filters">
                  <el-input
                    v-model="materialFilters.search"
                    placeholder="综合搜索"
                    size="small"
                    style="width: 110px"
                    clearable
                  >
                    <template #prefix>
                      <el-icon><Search /></el-icon>
                    </template>
                  </el-input>
                  <el-input
                    v-model="materialFilters.componentDrawing"
                    placeholder="组件图号"
                    size="small"
                    style="width: 110px"
                    clearable
                  />
                  <el-input
                    v-model="materialFilters.partDrawing"
                    placeholder="零件图号"
                    size="small"
                    style="width: 110px"
                    clearable
                  />
                  <el-select
                    v-model="materialFilters.allocationStatus"
                    placeholder="分配状态"
                    size="small"
                    style="width: 90px"
                    clearable
                    popper-class="allocation-status-dropdown"
                    :teleported="false"
                  >
                    <el-option label="未分配" value="unallocated" />
                    <el-option label="部分分配" value="partial" />
                    <el-option label="已全部分配" value="allocated" />
                  </el-select>
                </div>
                <div class="assignment-actions">
                  <!-- 分配物料按钮 -->
                  <el-button
                    v-if="!isReadonlyMode"
                    type="success"
                    size="default"
                    :disabled="selectedMaterials.length === 0"
                    @click="showMaterialAssignmentDialog"
                  >
                    <el-icon><Box /></el-icon>
                    分配 ({{ selectedMaterials.length }})
                  </el-button>
                </div>
              </div>
            </div>
          </template>
          
          <div class="material-table">
            <div v-if="materialTreeData.length === 0" class="empty-materials">
              <el-empty description="该装箱方案暂无物料">
                <template #description>
                  <p>该装箱方案尚未添加任何物料</p>
                  <p>请点击"添加物料"按钮从项目中选择物料</p>
                </template>
              </el-empty>
            </div>
            <el-table
              v-else
              :data="filteredMaterialData"
              style="width: 100%"
              height="500"
              @selection-change="onMaterialSelectionChange"
              :row-class-name="getMaterialRowClassName"
              ref="materialTableRef"
            >
              <el-table-column 
                v-if="!isReadonlyMode"
                type="selection" 
                width="25" 
              />
              <el-table-column prop="component_drawing" label="组件图号" width="120" sortable />
              <el-table-column prop="part_drawing" label="零件图号" width="120" sortable />
              <el-table-column prop="description" label="名称" min-width="150" show-overflow-tooltip />
<!--              <el-table-column prop="specification" label="规格" width="150" show-overflow-tooltip />-->
              <el-table-column label="分配情况" width="100" sortable align="center">
                <template #default="{ row }">
                  <span :style="{
                    color: row.remaining_quantity === 0 ? '#67c23a' :
                           row.allocated_quantity > 0 ? '#e6a23c' : '#909399',
                    fontWeight: 'bold'
                  }">
                    {{ row.allocated_quantity || 0 }}/{{ row.total_quantity || 0 }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column prop="unit" label="单位" width="60" />
              <el-table-column label="分配状态" width="80" align="center">
                <template #default="{ row }">
                  <el-tag 
                    :type="getAllocationStatusTag(row).type" 
                    size="default"
                    :style="{
                      backgroundColor: getAllocationStatusTag(row).color + '20',
                      borderColor: getAllocationStatusTag(row).color,
                      color: getAllocationStatusTag(row).color,
                      fontWeight: 'bold',
                      fontSize: '12px',
                      padding: '2px 8px'
                    }"
                  >
                    {{ getAllocationStatusTag(row).text }}
                  </el-tag>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-card>
      </div>

      <!-- 右侧：箱件管理 -->
      <div class="right-panel">
        <el-card class="container-tree-management">
          <template #header>
            <div class="card-header">
              <div class="header-title">
                <div class="title-row">
                  <span class="title-text">箱件管理</span>
                  <div v-if="selectedMaterials.length > 0 || selectedContainer" class="target-info">
                    <el-tag v-if="selectedMaterials.length > 0" type="success" size="small">
                      已选择 {{ selectedMaterials.length }} 项物料
                    </el-tag>
                    <el-tag v-if="selectedContainer" type="primary" size="small">
                      目标箱件: {{ selectedContainer.container_code }}
                    </el-tag>
                  </div>
                </div>
              </div>
              <div class="header-actions">
                <!-- Freeze Toggle -->
                <div v-if="!isReadonlyMode" class="freeze-setting">
                  <div class="freeze-control">
                    <el-tooltip :content="getFreezeTooltip()" placement="top">
                      <span class="freeze-label">冻结箱号:</span>
                    </el-tooltip>
                    <el-switch
                      v-model="planFreezeValue"
                      size="small"
                      @change="handleFreezeSettingChange"
                    />
                    <span v-if="plan?.freeze_container_codes === null" class="inherit-indicator">(继承)</span>
                  </div>
                </div>
                <div v-else-if="plan?.status === 'published'" class="freeze-status">
                  <el-tag type="warning" size="small">
                    <el-icon style="vertical-align: middle;"><Lock /></el-icon>
                    箱号已冻结
                  </el-tag>
                </div>
                <!-- 主要操作 -->
                <el-button
                  v-if="!isReadonlyMode"
                  type="primary"
                  size="small"
                  @click="showCreateContainerDialog"
                >
                  <el-icon><Plus /></el-icon>
                  新建箱件
                </el-button>
                <el-button
                  v-if="!isReadonlyMode"
                  type="success"
                  size="small"
                  @click="showImportDialog"
                >
                  <el-icon><Upload /></el-icon>
                  导入Excel
                </el-button>

                <!-- 视图操作 -->
                <el-button type="default" size="small" @click="expandAllContainers">
                  <el-icon><Expand /></el-icon>
                  全部展开
                </el-button>
                <el-button type="default" size="small" @click="collapseAllContainers">
                  <el-icon><Fold /></el-icon>
                  全部折叠
                </el-button>
                <el-button type="info" size="small" @click="refreshContainers" :loading="loading">
                  <el-icon><Refresh /></el-icon>
                  刷新
                </el-button>

                <!-- 更多操作下拉菜单 -->
                <el-dropdown
                  v-if="!isReadonlyMode && containers.length > 0"
                  @command="handleContainerOperation"
                  trigger="click"
                >
                  <el-button size="small" type="default">
                    更多操作<el-icon class="el-icon--right"><ArrowDown /></el-icon>
                  </el-button>
                  <template #dropdown>
                    <el-dropdown-menu>
                      <el-dropdown-item command="renumber" :disabled="renumbering">
                        <el-icon><Sort /></el-icon>
                        批量重编号
                      </el-dropdown-item>
                      <el-dropdown-item command="batchDelete" divided :disabled="deletingAllContainers">
                        <el-icon><Delete /></el-icon>
                        删除全部箱件
                      </el-dropdown-item>
                      <el-dropdown-item command="clearAll" divided>
                        <el-icon style="color: var(--el-color-danger)"><DeleteFilled /></el-icon>
                        <span style="color: var(--el-color-danger)">清空所有数据</span>
                      </el-dropdown-item>
                    </el-dropdown-menu>
                  </template>
                </el-dropdown>
              </div>
            </div>
          </template>

          <div v-if="containers.length === 0 && !loading" class="empty-state">
            <el-empty description="暂无容器数据">
              <template #description>
                <p>当前方案没有容器数据</p>
                <p>您可以点击“新建箱件”或“刷新”按钮</p>
              </template>
            </el-empty>
          </div>
          
          <div v-else-if="loading" class="loading-container" v-loading="loading" element-loading-text="加载中...">
            <div style="height: 200px;"></div>
          </div>
          
          <div v-else class="container-tree">
            <el-table
              ref="containerTableRef"
              :data="containerTreeData"
              style="width: 100%"
              height="500"
              row-key="id"
              :tree-props="{ children: 'materials', hasChildren: 'hasMaterials' }"
              @row-click="onContainerRowClick"
              @row-contextmenu="handleRowContextMenu"
              :highlight-current-row="true"
              :row-class-name="getContainerRowClassName"
            >
              <el-table-column prop="container_code" label="编号" width="180" sortable>
                <template #default="{ row }">
                  <span
                    v-if="row.isContainer"
                    @contextmenu="(event) => handleRowContextMenu(row, null, event)"
                    class="container-code-cell"
                  >
                    {{ row.container_code }}
                    <el-tooltip v-if="isContainerFrozen(row)" content="此箱号已冻结，重编号时不会被更新" placement="top">
                      <el-icon class="frozen-lock-icon"><Lock /></el-icon>
                    </el-tooltip>
                  </span>
                  <span v-else class="material-code">{{ getMaterialCode(row) }}</span>
                </template>
              </el-table-column>
              <el-table-column label="名称" min-width="150" show-overflow-tooltip>
                <template #default="{ row }">
                  <span 
                    v-if="row.isContainer"
                    @contextmenu="(event) => handleRowContextMenu(row, null, event)"
                  >
                    {{ row.container_name || getContainerNameByCode(row.container_code) }}
                  </span>
                  <span v-else class="material-description">{{ getMaterialDescription(row) }}</span>
                </template>
              </el-table-column>
              <el-table-column label="数量" width="60">
                <template #default="{ row }">
                  <span
                    v-if="row.isContainer"
                    @contextmenu="(event) => handleRowContextMenu(row, null, event)"
                  >
                    {{ getContainerMaterialCount(row.id) }} 项
                  </span>
                  <span v-else>{{ row.packed_quantity || 0 }}</span>
                </template>
              </el-table-column>
              <el-table-column label="分配状态" width="140" align="center">
                <template #default="{ row }">
                  <el-tag
                    v-if="!row.isContainer && row.material"
                    :type="getMaterialAssignmentStatus(row.material).type"
                    effect="dark"
                    size="small"
                  >
                    {{ getMaterialAssignmentStatus(row.material).text }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                v-if="!isReadonlyMode"
                label="操作"
                width="100"
                fixed="right"
              >
                <template #default="{ row }">
                  <div v-if="!row.isContainer" class="material-actions">
                    <el-button 
                      type="primary" 
                      size="small" 
                      @click.stop="showPartialRemoveDialog(row)"
                      :icon="Delete"
                      circle
                      title="部分删除"
                      style="margin-right: 5px;"
                    />
                    <el-button 
                      type="danger" 
                      size="small" 
                      @click.stop="removeMaterialFromContainer(row)"
                      :icon="Delete"
                      circle
                      title="全部移除"
                    />
                  </div>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-card>
      </div>
    </div>


    <!-- 右键菜单 -->
    <div 
      v-if="showContextMenu" 
      class="context-menu"
      :style="{ left: contextMenuPosition.x + 'px', top: contextMenuPosition.y + 'px' }"
      @click.stop
    >
      <template v-if="!isReadonlyMode">
        <div class="context-menu-item" @click="handleContextMenuCommand('edit')">
          <el-icon><Edit /></el-icon>
          <span>编辑箱件</span>
        </div>
        <div class="context-menu-item warning" @click="handleContextMenuCommand('clearMaterials')">
          <el-icon><Delete /></el-icon>
          <span>清空箱件</span>
        </div>
        <div class="context-menu-divider"></div>
        <div class="context-menu-item danger" @click="handleContextMenuCommand('delete')">
          <el-icon><Delete /></el-icon>
          <span>删除箱件</span>
        </div>
      </template>
      <div v-else class="context-menu-item disabled">
        <el-icon><Document /></el-icon>
        <span>只读模式</span>
      </div>
    </div>

    <!-- 右键菜单遮罩 -->
    <div 
      v-if="showContextMenu" 
      class="context-menu-mask"
      @click="hideContextMenu"
      @contextmenu.prevent="hideContextMenu"
    ></div>

    <!-- 添加物料对话框 -->
    <el-dialog
      v-model="showAddMaterialDialogRef"
      title="从项目中添加物料"
      width="80%"
    >
      <div class="add-material-content">
        <!-- 筛选控制栏 -->
        <div class="material-filter-bar">
          <el-radio-group v-model="projectMaterialFilter" size="default">
            <el-radio-button value="all">
              全部 ({{ projectMaterials.length }})
            </el-radio-button>
            <el-radio-button value="canAdd">
              <el-icon style="color: #67c23a; margin-right: 4px;"><Plus /></el-icon>
              可添加 ({{ projectMaterials.filter(m => !existingMaterialIds.has(m.id)).length }})
            </el-radio-button>
            <el-radio-button value="exists">
              <el-icon style="color: #909399; margin-right: 4px;"><Check /></el-icon>
              已存在 ({{ projectMaterials.filter(m => existingMaterialIds.has(m.id)).length }})
            </el-radio-button>
          </el-radio-group>
          <span class="filter-hint">
            <el-icon><InfoFilled /></el-icon>
            提示: 已存在的物料无法重复添加
          </span>
        </div>
        <div class="material-selection">
          <el-table
            :data="filteredProjectMaterials"
            style="width: 100%"
            height="400"
            @selection-change="onProjectMaterialSelectionChange"
            :row-class-name="getProjectMaterialRowClassName"
          >
            <el-table-column
              type="selection"
              width="55"
              :selectable="(row) => !row.existsInPlan"
            />
            <el-table-column label="状态" width="90" align="center">
              <template #default="{ row }">
                <el-tag
                  :type="row.existsInPlan ? 'info' : 'success'"
                  size="small"
                  effect="light"
                >
                  {{ row.existsInPlan ? '已存在' : '可添加' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="material_code" label="组件图号" width="150" sortable />
            <el-table-column prop="part_number" label="零件图号" width="150" sortable>
              <template #default="{ row }">
                {{ row.part_number || row.drawing_number || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="description" label="名称" min-width="200" show-overflow-tooltip />
            <el-table-column prop="specification" label="规格" width="150" show-overflow-tooltip />
            <el-table-column prop="total_quantity" label="数量" width="80" sortable />
            <el-table-column prop="unit" label="单位" width="80" />
            <el-table-column prop="category" label="类别" width="100" />
          </el-table>
        </div>
      </div>

      <template #footer>
        <el-button @click="showAddMaterialDialogRef = false">取消</el-button>
        <el-button
          type="primary"
          @click="confirmAddMaterials"
          :disabled="selectedProjectMaterials.length === 0"
        >
          添加 {{ selectedProjectMaterials.length }} 项物料
        </el-button>
      </template>
    </el-dialog>

    <!-- Excel导入物料对话框 -->
    <el-dialog
      v-model="excelImportDialogVisible"
      title="从Excel导入物料"
      width="600px"
      :close-on-click-modal="false"
    >
      <el-upload
        ref="excelUploadRef"
        :auto-upload="false"
        :on-change="handleExcelFileChange"
        :limit="1"
        drag
        accept=".xlsx,.xls"
      >
        <el-icon class="el-icon--upload"><Upload /></el-icon>
        <div class="el-upload__text">
          将Excel文件拖到此处，或<em>点击上传</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">
            支持.xlsx和.xls格式，物料将自动分配到当前项目 ({{ projectName }})
          </div>
        </template>
      </el-upload>

      <template #footer>
        <el-button @click="excelImportDialogVisible = false">取消</el-button>
        <el-button
          type="primary"
          @click="confirmExcelImportMaterials"
          :loading="excelImporting"
          :disabled="!excelImportFile"
        >
          {{ excelImporting ? '导入中...' : '确认导入' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 容器详情浮动对话框 -->
    <el-dialog
      v-model="containerDetailDialogVisible"
      :title="`物料清单 - ${selectedContainerForDetail?.container_code || ''}`"
      width="90%"
      top="5vh"
      :before-close="handleContainerDetailClose"
      class="container-detail-dialog"
      :z-index="2000"
      :append-to-body="true"
    >
      <template #header="{ close, titleId, titleClass }">
        <div class="dialog-header">
          <h4 :id="titleId" :class="titleClass">物料清单 - {{ selectedContainerForDetail?.container_code || '' }}</h4>
          <el-button @click="close" size="small" circle>
            <el-icon><Close /></el-icon>
          </el-button>
        </div>
      </template>
      <div class="container-detail-content" v-if="selectedContainerForDetail">
        <div class="container-info-section">
          <h3>容器信息</h3>
          <el-row :gutter="16">
            <el-col :span="8">
              <div class="info-item">
                <label>容器编码:</label>
                <span>{{ selectedContainerForDetail.container_code }}</span>
              </div>
            </el-col>
            <el-col :span="8">
              <div class="info-item">
                <label>容器名称:</label>
                <span>{{ selectedContainerForDetail.container_name || getContainerNameByCode(selectedContainerForDetail.container_code) }}</span>
              </div>
            </el-col>
            <el-col :span="8">
              <div class="info-item">
                <label>包装方式:</label>
                <span>{{ selectedContainerForDetail.packaging_method || '未设置' }}</span>
              </div>
            </el-col>
          </el-row>
          <el-row :gutter="16">
            <el-col :span="6">
              <div class="info-item">
                <label>长(cm):</label>
                <span>{{ selectedContainerForDetail.length || '-' }}</span>
              </div>
            </el-col>
            <el-col :span="6">
              <div class="info-item">
                <label>宽(cm):</label>
                <span>{{ selectedContainerForDetail.width || '-' }}</span>
              </div>
            </el-col>
            <el-col :span="6">
              <div class="info-item">
                <label>高(cm):</label>
                <span>{{ selectedContainerForDetail.height || '-' }}</span>
              </div>
            </el-col>
            <el-col :span="6">
              <div class="info-item">
                <label>毛重(kg):</label>
                <span>{{ selectedContainerForDetail.gross_weight || '-' }}</span>
              </div>
            </el-col>
          </el-row>
        </div>

        <div class="container-materials-section">
          <h3>物料清单</h3>
          <el-table
            :data="containerDetailMaterials"
            size="small"
            height="400"
            border
            :row-class-name="getContainerMaterialRowClassName"
          >
            <el-table-column prop="material.material_code" label="物料编码" width="120" />
            <el-table-column prop="material.description" label="物料名称" min-width="200" />
<!--            <el-table-column prop="material.specification" label="规格" width="150" />-->
            <el-table-column prop="packed_quantity" label="分箱数量" width="100">
              <template #default="{ row }">
                <el-input-number
                  v-model="row.packed_quantity"
                  :min="0"
                  size="small"
                  @change="updateMaterialQuantity(row)"
                />
              </template>
            </el-table-column>
            <el-table-column prop="material.unit" label="单位" width="80" />
            <el-table-column prop="material.category" label="类别" width="100" />
            <el-table-column label="操作" width="80">
              <template #default="{ row, $index }">
                <el-button
                  type="primary"
                  size="small"
                  :icon="Delete"
                  circle
                  @click="showPartialRemoveDialog(row)"
                  title="部分删除"
                  style="margin-right: 5px;"
                />
                <el-button
                  type="danger"
                  size="small"
                  :icon="Delete"
                  circle
                  @click="removeMaterialFromContainer(row, $index)"
                  title="全部移除"
                />
              </template>
            </el-table-column>
          </el-table>
        </div>
      </div>
      
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="handleContainerDetailClose">关闭</el-button>
          <el-button type="primary" @click="saveContainerDetail">保存</el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 新建/编辑箱件对话框 -->
    <el-dialog
      v-model="containerDialogVisible"
      :title="containerDialogMode === 'create' ? '新建箱件' : '编辑箱件'"
      width="600px"
    >
      <el-form
        ref="containerFormRef"
        :model="containerForm"
        :rules="containerFormRules"
        label-width="100px"
      >
        <el-form-item v-if="containerDialogMode === 'create'" label="箱号生成" prop="container_code">
          <BoxCodeSelector
            v-model="containerForm.container_code"
            v-model:packaging-info="containerForm"
            :plan-id="planId"
            :existing-containers="containers"
            :show-batch-generation="true"
            @prefix-changed="onBoxCodePrefixChanged"
            @batch-generated="onBatchGenerated"
          />
        </el-form-item>
        <el-form-item v-else label="箱号" prop="container_code">
          <el-input 
            v-model="containerForm.container_code" 
            placeholder="箱号" 
            disabled
          />
        </el-form-item>
        <el-form-item v-if="containerDialogMode === 'edit'" label="箱名称" prop="container_name">
          <el-input 
            v-model="containerForm.container_name" 
            placeholder="请输入箱名称" 
          />
          <div class="form-help-text">
            箱名称可以手动修改，创建时会根据箱号自动生成默认名称
          </div>
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="包装方式">
              <el-select
                v-model="containerForm.packaging_method"
                placeholder="请选择包装方式"
                clearable
                filterable
                allow-create
                default-first-option
                style="width: 100%"
                :loading="packagingOptionsLoading"
                popper-class="packaging-select-dropdown"
                :teleported="false"
                @focus="() => console.log('[FOCUS] packaging_method - length:', packagingMethods.length, 'isArray:', Array.isArray(packagingMethods), 'data:', JSON.parse(JSON.stringify(packagingMethods)))"
                @visible-change="(visible) => console.log('[DEBUG] packaging_method dropdown visible-change:', visible, 'options count:', packagingMethods.length, 'data:', packagingMethods)"
              >
                <el-option
                  v-for="(method, index) in packagingMethods"
                  :key="method.id || method.key || `method-${index}`"
                  :label="method.value"
                  :value="method.value"
                >
                  <span>{{ method.value }}</span>
                </el-option>
              </el-select>
              <div style="font-size: 12px; color: #909399; margin-top: 4px;">
                选项数量: {{ packagingMethods.length }}, 加载中: {{ packagingOptionsLoading }}
              </div>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="包装供方">
              <el-select
                v-model="containerForm.packaging_supplier"
                placeholder="请选择包装供方"
                clearable
                filterable
                allow-create
                default-first-option
                style="width: 100%"
                :loading="packagingOptionsLoading"
                popper-class="packaging-select-dropdown"
                :teleported="false"
                @focus="() => console.log('[FOCUS] packaging_supplier - length:', packagingSuppliers.length, 'isArray:', Array.isArray(packagingSuppliers), 'data:', JSON.parse(JSON.stringify(packagingSuppliers)))"
                @visible-change="(visible) => console.log('[DEBUG] packaging_supplier dropdown visible-change:', visible, 'options count:', packagingSuppliers.length, 'data:', packagingSuppliers)"
              >
                <el-option
                  v-for="(supplier, index) in packagingSuppliers"
                  :key="supplier.id || supplier.key || `supplier-${index}`"
                  :label="supplier.value"
                  :value="supplier.value"
                >
                  <span>{{ supplier.value }}</span>
                </el-option>
              </el-select>
              <div style="font-size: 12px; color: #909399; margin-top: 4px;">
                选项数量: {{ packagingSuppliers.length }}, 加载中: {{ packagingOptionsLoading }}
              </div>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="长(cm)">
              <el-input v-model="containerForm.length" placeholder="请输入长度" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="宽(cm)">
              <el-input v-model="containerForm.width" placeholder="请输入宽度" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="高(cm)">
              <el-input v-model="containerForm.height" placeholder="请输入高度" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="净重(kg)">
              <el-input v-model="containerForm.net_weight" placeholder="请输入净重" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="毛重(kg)">
              <el-input v-model="containerForm.gross_weight" placeholder="请输入毛重" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注">
          <el-input
            v-model="containerForm.notes"
            type="textarea"
            :rows="3"
            placeholder="请输入备注信息"
          />
        </el-form-item>
      </el-form>
      <template #footer v-if="containerDialogMode === 'edit'">
        <el-button @click="containerDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveContainer" :loading="saving">确定</el-button>
      </template>
      <template #footer v-else>
        <el-button @click="containerDialogVisible = false">取消</el-button>
      </template>
    </el-dialog>


    <!-- Excel导入对话框 -->
    <el-dialog v-model="importDialogVisible" title="Excel导入" width="500px">
      <el-upload
        ref="uploadRef"
        :auto-upload="false"
        :on-change="handleFileChange"
        :before-upload="beforeUpload"
        drag
        accept=".xlsx,.xls"
      >
        <el-icon class="el-icon--upload"><Upload /></el-icon>
        <div class="el-upload__text">
          将Excel文件拖到此处，或<em>点击上传</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">
            支持装箱清单和箱件清单Excel文件，仅支持.xlsx和.xls格式
          </div>
        </template>
      </el-upload>
      <template #footer>
        <el-button @click="importDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="uploadFile" :loading="uploading">导入</el-button>
      </template>
    </el-dialog>

    <!-- 物料分配浮动面板 -->
    <div v-if="showAssignmentDialog" class="assignment-floating-panel">
      <el-card class="assignment-card">
        <template #header>
          <div class="assignment-panel-header">
            <span>分配物料到箱件</span>
            <el-button @click="showAssignmentDialog = false" size="small" circle>
              <el-icon><Close /></el-icon>
            </el-button>
          </div>
        </template>
        
        <div class="assignment-content">
          <div class="assignment-summary">
            <el-row :gutter="16">
              <el-col :span="12">
                <el-statistic title="选中物料" :value="selectedMaterials.length" suffix="项" />
              </el-col>
              <el-col :span="12">
                <div class="target-container">
                  <label>目标箱件:</label>
                  <el-tag v-if="selectedContainer" type="primary" size="large">
                    {{ selectedContainer.container_code }}
                  </el-tag>
                  <el-tag v-else type="danger" size="large">未选择</el-tag>
                </div>
              </el-col>
            </el-row>
          </div>
          
          <div class="material-assignment-list">
            <el-table :data="selectedMaterials" max-height="200" size="small">
              <el-table-column prop="material_code" label="物料编号" width="120" />
              <el-table-column prop="description" label="描述" show-overflow-tooltip />
              <el-table-column prop="total_quantity" label="总数" width="60" />
              <el-table-column prop="allocated_quantity" label="已分配" width="80" />
              <el-table-column prop="remaining_quantity" label="剩余" width="60" />
              <el-table-column label="分配数量" width="120">
                <template #default="{ row, $index }">
                  <el-input-number
                    v-model="row.assignQuantity"
                    :min="1"
                    :max="Math.max(1, row.remaining_quantity || 999)"
                    size="small"
                    style="width: 100%"
                  />
                </template>
              </el-table-column>
            </el-table>
          </div>
          
          <div class="assignment-actions">
            <el-button @click="showAssignmentDialog = false">取消</el-button>
            <el-button 
              type="primary" 
              @click="confirmAssignment"
              :loading="loading"
              :disabled="!selectedContainer || selectedMaterials.length === 0"
            >
              确认分配
            </el-button>
          </div>
        </div>
      </el-card>
    </div>
    </div>

    <!-- 部分删除对话框 -->
    <el-dialog
      v-model="partialRemoveDialogVisible"
      title="部分删除物料"
      width="400px"
      :close-on-click-modal="false"
    >
      <div v-if="currentRemoveMaterial">
        <div class="partial-remove-info">
          <p><strong>物料编号：</strong>{{ currentRemoveMaterial.material_code }}</p>
          <p><strong>物料描述：</strong>{{ currentRemoveMaterial.description }}</p>
          <p><strong>当前数量：</strong>{{ currentRemoveMaterial.packed_quantity }}</p>
        </div>
        
        <div class="partial-remove-input">
          <label>删除数量：</label>
          <el-input-number
            v-model="removeQuantity"
            :min="1"
            :max="currentRemoveMaterial.packed_quantity"
            size="default"
            style="width: 200px;"
          />
        </div>
      </div>
      
      <template #footer>
        <el-button @click="partialRemoveDialogVisible = false">取消</el-button>
        <el-button 
          type="danger" 
          @click="confirmPartialRemove"
          :disabled="!removeQuantity || removeQuantity <= 0"
        >
          确认删除
        </el-button>
      </template>
    </el-dialog>

    <!-- 升版对话框 -->
    <el-dialog
      v-model="upgradeDialogVisible"
      title="装箱方案升版"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form
        ref="upgradeFormRef"
        :model="upgradeForm"
        :rules="upgradeFormRules"
        label-width="100px"
      >
        <el-form-item label="当前版本">
          <el-input :value="plan?.version || 'v1.0'" disabled />
        </el-form-item>
        <el-form-item label="升级版本">
          <el-input :value="getNextVersion(plan?.version || 'v1.0')" disabled />
        </el-form-item>
        <el-form-item label="修改备注" prop="upgradeRemark">
          <el-input
            v-model="upgradeForm.upgradeRemark"
            type="textarea"
            :rows="4"
            placeholder="请输入本次升版的修改内容和原因"
            maxlength="500"
            show-word-limit
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="upgradeDialogVisible = false">取消</el-button>
        <el-button 
          type="primary" 
          @click="confirmUpgrade"
          :loading="upgrading"
        >
          确认升版
        </el-button>
      </template>
    </el-dialog>

    <!-- 变更历史对话框 -->
    <el-dialog
      v-model="changeHistoryDialogVisible"
      title="变更历史"
      width="90%"
      top="5vh"
      :close-on-click-modal="false"
      destroy-on-close
    >
      <change-history :plan-id="planId" ref="changeHistoryRef" />
    </el-dialog>

    <!-- 导出对话框 -->
    <ExportDialog
      v-model="exportDialogVisible"
      :plan="plan"
      :project-name="projectName"
      @success="handleExportSuccess"
    />

    <!-- Changelog 预览对话框 -->
    <changelog-preview
      v-model="changelogPreviewDialogVisible"
      :plan-id="planId"
      :show-confirm="true"
      @confirm="handlePublishConfirm"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, onBeforeUnmount, computed, watch, nextTick, reactive } from 'vue'
import { ElMessage, ElMessageBox, ElLoading } from 'element-plus'
import {
  Document, Download, Refresh, Search, Plus, Upload, Box,
  Edit, Delete, Expand, Fold, ArrowDown, ArrowRight, Setting, Close,
  DocumentCopy, Sort, DeleteFilled, Clock, Timer, Check, InfoFilled, Lock
} from '@element-plus/icons-vue'
import BoxCodeSelector from '@/components/BoxCodeSelector.vue'
import ExportDialog from './components/PackingPlans/ExportDialog.vue'
import ChangeHistory from './components/ChangeHistory.vue'
import ChangelogPreview from './components/ChangelogPreview.vue'
import { projectApi } from '@/services/projects'
import { materialApi } from '@/services/materials'
import { packingPlanApi } from '@/services/packing-plans'
import { containerApi } from '@/services/containers'
import { materialAssignmentApi } from '@/services/material-assignments'
import { settingsApi } from '@/api/settings'
import { containerPrefixApi } from '@/api/container-prefixes'
import { useRoute, useRouter } from 'vue-router'

// 路由
const route = useRoute()
const router = useRouter()
const planId = ref(route.params.id)
const versionToView = ref(route.query.version || null)

// 检测是否为弹出窗口模式
const isPopupMode = computed(() => {
  return route.meta?.isPopup || window.opener !== null
})

// 检测是否为只读模式
const isReadonlyMode = computed(() => {
  // 如果URL参数明确指定只读模式
  if (route.query.readonly === 'true') return true
  
  // 如果查看历史版本，自动进入只读模式
  if (versionToView.value) return true
  
  // 如果方案状态为已发布，自动进入只读模式
  if (plan.value && plan.value.status === 'published') return true
  
  return false
})

// 检查路由参数
if (!planId.value) {
  ElMessage.error('缺少方案ID参数')
  router.push('/packing-plans')
}

// 响应式数据
const plan = ref(null)
const globalFreezeDefault = ref(true) // 全局冻结设置默认值

// 计算有效的冻结值（plan值优先，否则使用全局默认值）
const effectiveFreezeValue = computed(() => {
  if (plan.value?.freeze_container_codes !== null && plan.value?.freeze_container_codes !== undefined) {
    return plan.value.freeze_container_codes
  }
  return globalFreezeDefault.value
})

// 可写的冻结值（用于v-model绑定）
const planFreezeValue = computed({
  get() {
    return effectiveFreezeValue.value
  },
  set(value) {
    console.log('[Freeze] planFreezeValue setter called with:', value)
    if (plan.value) {
      plan.value.freeze_container_codes = value
    }
  }
})
const projects = ref([])
const selectedProjectId = ref('')
const materialSearchText = ref('')
const materialFilters = reactive({
  search: '',
  componentDrawing: '',
  partDrawing: '',
  allocationStatus: ''
})

// 监听分配状态变化
const stopAllocationStatusWatch = watch(() => materialFilters.allocationStatus, (newValue, oldValue) => {
  // 过滤逻辑可以在此处添加
})

const materialTreeData = ref([])
const containers = ref([])
const containerTreeData = ref([])
const allMaterialAssignments = ref([])
const selectedContainerId = ref('')
const selectedContainer = ref(null)
const containerMaterials = ref([])
const saving = ref(false)
const uploading = ref(false)
const leftPanelCollapsed = ref(false)
const loading = ref(false)
const error = ref('')
// 计算是否有未保存的更改
const hasUnsavedChanges = computed(() => {
  return getTotalPendingChanges() > 0
})
const exporting = ref(false)  // 跟踪导出状态
const justSaved = ref(false)  // 跟踪是否刚刚保存过
const hasEverSaved = ref(false)  // 跟踪是否曾经手动保存过
const renumbering = ref(false)  // 跟踪重新排号状态
const deletingAllContainers = ref(false)  // 跟踪删除全部箱件状态

// 自动保存相关
const autoSaveInterval = ref(5)  // 自动保存间隔（分钟），默认5分钟
const autoSaveTimer = ref(null)  // 自动保存定时器
const lastAutoSaveTime = ref(null)  // 上次自动保存时间
const isAutoSaving = ref(false)  // 是否正在自动保存
const autoSaveEnabled = ref(true)  // 是否启用自动保存

// 加载全局冻结设置
const loadGlobalFreezeSettings = async () => {
  try {
    const response = await settingsApi.getSettings('PACKING_PLAN_CONFIG')
    const settings = response.data || []

    const freezeSetting = settings.find(s => s.key === 'freeze_published_container_codes')
    if (freezeSetting && freezeSetting.value) {
      globalFreezeDefault.value = freezeSetting.value === 'true'
      console.log('[Freeze] Loaded global freeze setting:', globalFreezeDefault.value)
    }
  } catch (error) {
    console.warn('[Freeze] Failed to load global freeze settings, using default:', error)
    globalFreezeDefault.value = true
  }
}

// 加载自动保存设置
const loadAutoSaveSettings = async () => {
  try {
    const response = await settingsApi.getSettings('system_config')
    const settings = response.data || []

    console.log('[AutoSave] Loaded settings count:', settings.length)
    console.log('[AutoSave] Settings keys:', settings.map(s => s.key))

    // 查找自动保存启用设置 (key: business.autoSaveEnabled)
    const autoSaveEnabledSetting = settings.find(s => s.key === 'business.autoSaveEnabled')
    console.log('[AutoSave] autoSaveEnabled setting:', autoSaveEnabledSetting)
    if (autoSaveEnabledSetting && autoSaveEnabledSetting.value) {
      try {
        const enabled = JSON.parse(autoSaveEnabledSetting.value)
        autoSaveEnabled.value = enabled === true
        console.log('[AutoSave] Auto-save enabled:', autoSaveEnabled.value)
      } catch (e) {
        console.warn('[AutoSave] Failed to parse autoSaveEnabled:', e)
      }
    }

    // 查找自动保存间隔设置 (key: business.autoSaveInterval)
    const autoSaveSetting = settings.find(s => s.key === 'business.autoSaveInterval')
    console.log('[AutoSave] autoSaveInterval setting:', autoSaveSetting)
    if (autoSaveSetting && autoSaveSetting.value) {
      try {
        const interval = JSON.parse(autoSaveSetting.value)
        if (!isNaN(interval) && interval > 0) {
          autoSaveInterval.value = interval
          console.log('[AutoSave] Loaded interval from settings:', interval, 'minutes')
        }
      } catch (e) {
        console.warn('[AutoSave] Failed to parse autoSaveInterval:', e)
      }
    } else {
      console.log('[AutoSave] No autoSaveInterval setting found, using default:', autoSaveInterval.value)
    }
  } catch (error) {
    console.warn('[AutoSave] Failed to load settings, using defaults:', error)
  }
}

// 执行自动保存
const performAutoSave = async () => {
  // 检查是否应该自动保存
  if (!autoSaveEnabled.value) {
    console.log('[AutoSave] Auto-save disabled')
    return
  }

  if (isReadonlyMode.value) {
    console.log('[AutoSave] Skipped - readonly mode')
    return
  }

  if (saving.value || isAutoSaving.value) {
    console.log('[AutoSave] Skipped - already saving')
    return
  }

  const pendingCount = getTotalPendingChanges()
  if (pendingCount === 0) {
    console.log('[AutoSave] Skipped - no pending changes')
    return
  }

  console.log('[AutoSave] Starting auto-save with', pendingCount, 'pending changes')
  isAutoSaving.value = true

  try {
    const success = await savePlan()
    if (success) {
      lastAutoSaveTime.value = new Date()
      console.log('[AutoSave] Completed successfully at', lastAutoSaveTime.value.toLocaleTimeString())
      ElMessage({
        message: '已自动保存!',
        type: 'success',
        duration: 2000,
        showClose: false
      })
    }
  } catch (error) {
    console.error('[AutoSave] Failed:', error)
    ElMessage.warning({
      message: '自动保存失败，请手动保存',
      duration: 3000
    })
  } finally {
    isAutoSaving.value = false
  }
}

// 启动自动保存定时器
const startAutoSaveTimer = () => {
  stopAutoSaveTimer() // 先清除已有的定时器

  if (!autoSaveEnabled.value || autoSaveInterval.value <= 0) {
    console.log('[AutoSave] Timer not started - disabled or invalid interval')
    return
  }

  const intervalMs = autoSaveInterval.value * 60 * 1000 // 转换为毫秒
  console.log('[AutoSave] Starting timer with interval:', autoSaveInterval.value, 'minutes')

  autoSaveTimer.value = setInterval(() => {
    performAutoSave()
  }, intervalMs)
}

// 停止自动保存定时器
const stopAutoSaveTimer = () => {
  if (autoSaveTimer.value) {
    clearInterval(autoSaveTimer.value)
    autoSaveTimer.value = null
    console.log('[AutoSave] Timer stopped')
  }
}

// 格式化上次自动保存时间
const formatLastAutoSaveTime = computed(() => {
  if (!lastAutoSaveTime.value) return null
  return lastAutoSaveTime.value.toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit'
  })
})

// 控制只读模式提示框的显示
const showPublishedAlert = ref(true)  // 控制已发布方案提示框
const showReadonlyAlert = ref(true)   // 控制只读模式提示框

// 暂存的修改数据
const pendingChanges = ref({
  containers: {
    created: [],    // 待创建的容器
    updated: [],    // 待更新的容器
    deleted: []     // 待删除的容器
  },
  materialAssignments: {
    created: [],    // 待创建的物料分配
    updated: [],    // 待更新的物料分配
    deleted: []     // 待删除的物料分配
  }
})

// 原始数据备份（用于取消修改时恢复）
const originalData = ref({
  containers: [],
  materialAssignments: []
})

// 权限管理
const currentUser = ref(null)
const loadCurrentUser = async () => {
  try {
    // 这里应该调用获取当前用户信息的API
    // const response = await userApi.getCurrentUser()
    // currentUser.value = response.data
    
    // 临时模拟用户数据
    currentUser.value = {
      id: 1,
      username: 'admin',
      name: '管理员',
      role: 'admin'  // 添加角色字段
    }
  } catch (error) {
  }
}

// 权限检查函数
const canEditPlan = computed(() => {
  if (!plan.value || !currentUser.value) return false
  
  // 只读模式下无法编辑
  if (isReadonlyMode.value) return false
  
  // 已发布的方案不能直接编辑，需要升版
  if (plan.value.status === 'published') return false
  
  // 管理员有所有方案的所有权限（但已发布的仍需升版）
  if (currentUser.value.role === 'admin') return true
  
  // 对于created_by为空的旧记录，只有管理员可以操作
  if (plan.value.created_by === null || plan.value.created_by === undefined) return false
  
  // 创建者可以编辑自己的方案（仅草稿状态）
  return plan.value.created_by === currentUser.value.id
})

const canDeletePlan = computed(() => {
  if (!plan.value || !currentUser.value) return false
  // 临时允许所有用户删除，后续可以根据实际需求调整
  // TODO: 当后端支持 created_by 字段时，改为：return plan.value.created_by === currentUser.value.id
  return true
})

const canUpgradePlan = computed(() => {
  if (!plan.value || !currentUser.value) {
    return false
  }
  
  // 只有已发布的方案才能升版
  if (plan.value.status !== 'published') {
    return false
  }
  
  // 管理员可以升版任何已发布的方案
  if (currentUser.value.role === 'admin') {
    return true
  }
  
  // 方案创建者可以升版自己的已发布方案
  const canUpgrade = plan.value.created_by === currentUser.value.id
  return canUpgrade
})

const canPublishPlan = computed(() => {
  if (!plan.value || !currentUser.value) return false
  // 临时允许所有用户发布，后续可以根据实际需求调整
  // TODO: 当后端支持 created_by 字段时，改为：return plan.value.created_by === currentUser.value.id
  return true
})

// 项目名称计算属性
const projectName = computed(() => {
  // 直接使用plan的project_id查找项目
  if (!plan.value?.project_id) {
    return '未知项目'
  }

  // 确保projects.value是数组
  if (!Array.isArray(projects.value) || projects.value.length === 0) {
    return '未知项目'
  }

  const project = projects.value.find(p => p.id === plan.value.project_id)
  return project?.project_name || '未知项目'
})

// 项目编号计算属性
const projectNumber = computed(() => {
  console.log('[DEBUG] projectNumber computed - plan.value:', plan.value)
  console.log('[DEBUG] projectNumber computed - plan.value.project_id:', plan.value?.project_id)
  console.log('[DEBUG] projectNumber computed - projects.value:', projects.value)
  console.log('[DEBUG] projectNumber computed - projects.value type:', Array.isArray(projects.value) ? 'Array' : typeof projects.value)
  console.log('[DEBUG] projectNumber computed - projects.value.length:', projects.value?.length)

  // 直接使用plan的project_id查找项目
  if (!plan.value?.project_id) {
    console.warn('[WARN] projectNumber - plan.value.project_id is null/undefined')
    return '未知项目'
  }

  // 确保projects.value是数组
  if (!Array.isArray(projects.value) || projects.value.length === 0) {
    console.warn('[WARN] projectNumber - projects.value is not an array or is empty')
    return '未知项目'
  }

  const project = projects.value.find(p => p.id === plan.value.project_id)
  console.log('[DEBUG] projectNumber computed - found project:', project)
  console.log('[DEBUG] projectNumber computed - project.project_code:', project?.project_code)

  return project?.project_code || '未知项目'
})

// 状态标签相关方法
const getStatusTagType = () => {
  if (!plan.value) return 'info'
  
  // 历史版本显示为特殊颜色
  if (versionToView.value) return 'warning'
  
  switch (plan.value.status) {
    case 'published':
      return 'success'
    case 'draft':
      return 'info'
    default:
      return 'info'
  }
}

const getStatusTagText = () => {
  if (!plan.value) return '只读模式'

  if (versionToView.value) {
    return `历史版本 v${versionToView.value}`
  }

  if (route.query.readonly === 'true') {
    return '只读模式'
  }

  switch (plan.value.status) {
    case 'published':
      return '已发布'
    case 'draft':
      return '草稿'
    default:
      return '只读模式'
  }
}

// 部分删除相关
const partialRemoveDialogVisible = ref(false)
const currentRemoveMaterial = ref(null)
const removeQuantity = ref(1)

// 升版相关
const upgradeDialogVisible = ref(false)
const upgrading = ref(false)
const upgradeFormRef = ref(null)
const upgradeForm = reactive({
  upgradeRemark: ''
})
const upgradeFormRules = {
  upgradeRemark: [
    { required: true, message: '请输入修改备注', trigger: 'blur' }
  ]
}

// 变更历史相关
const changeHistoryDialogVisible = ref(false)
const changeHistoryRef = ref(null)
const changelogPreviewDialogVisible = ref(false)
const pendingPublishCallback = ref(null) // 存储待发布后的回调

// 物料分配相关
const selectedMaterials = ref([])
const multiSelectedMaterials = ref([])
const showAssignmentDialog = ref(false)
const materialTableRef = ref()
const containerTableRef = ref()

// 右键菜单相关
const showContextMenu = ref(false)
const contextMenuPosition = ref({ x: 0, y: 0 })
const currentContextRow = ref(null)

// 添加物料对话框相关
const showAddMaterialDialogRef = ref(false)
const projectMaterials = ref([])
const selectedProjectMaterials = ref([])
const projectMaterialFilter = ref('all') // 'all' | 'canAdd' | 'exists'

// 计算已存在于装箱方案中的物料ID集合
const existingMaterialIds = computed(() => {
  const ids = new Set()
  // 从materialTreeData中获取已存在的物料ID
  materialTreeData.value.forEach(material => {
    if (material.id) {
      ids.add(material.id)
    }
  })
  return ids
})

// 过滤后的项目物料列表
const filteredProjectMaterials = computed(() => {
  if (!projectMaterials.value || projectMaterials.value.length === 0) {
    return []
  }

  // 为每个物料添加是否已存在的标记
  const materialsWithStatus = projectMaterials.value.map(material => ({
    ...material,
    existsInPlan: existingMaterialIds.value.has(material.id)
  }))

  // 根据筛选条件过滤
  switch (projectMaterialFilter.value) {
    case 'canAdd':
      return materialsWithStatus.filter(m => !m.existsInPlan)
    case 'exists':
      return materialsWithStatus.filter(m => m.existsInPlan)
    case 'all':
    default:
      return materialsWithStatus
  }
})

// Excel导入物料对话框相关
const excelImportDialogVisible = ref(false)
const excelImportFile = ref(null)
const excelImporting = ref(false)

// 容器详情对话框相关
const containerDetailDialogVisible = ref(false)
const selectedContainerForDetail = ref(null)
const containerDetailMaterials = ref([])

// 对话框状态
const containerDialogVisible = ref(false)
const containerDialogMode = ref('create')
const importDialogVisible = ref(false)
const exportDialogVisible = ref(false)


// 包装选项数据
const packagingMethods = ref([])
const packagingSuppliers = ref([])
const packagingOptionsLoading = ref(false)
const packagingOptionsLoaded = ref(false)

// 表单数据
const containerForm = ref({
  container_code: '',
  container_name: '',
  packaging_method: '',
  packaging_supplier: '',
  length: null,
  width: null,
  height: null,
  net_weight: null,
  gross_weight: null,
  notes: ''
})

const containerFormRules = {
  container_code: [
    { required: true, message: '请输入箱号', trigger: 'blur' }
  ],
  container_name: [
    { required: true, message: '请输入箱名称', trigger: 'blur' }
  ]
}

// 树形组件配置
const treeProps = {
  children: 'children',
  label: 'description'
}

const containerTreeProps = {
  children: 'children',
  label: 'label'
}

// 引用
const materialTreeRef = ref()
const containerTreeRef = ref()
const containerFormRef = ref()
const uploadRef = ref()

// 计算属性

// 监听搜索文本变化
const stopSearchWatch = watch(materialSearchText, (val) => {
  if (materialTreeRef.value && typeof materialTreeRef.value.filter === 'function') {
    materialTreeRef.value.filter(val)
  }
})

// 更新组件卸载时的清理逻辑
onBeforeUnmount(() => {
  if (stopAllocationStatusWatch) {
    stopAllocationStatusWatch()
  }
  if (stopSearchWatch) {
    stopSearchWatch()
  }
})

// 方法
const loadProjects = async () => {
  console.log('[DEBUG] loadProjects - START')
  try {
    const response = await projectApi.getProjects()
    console.log('[DEBUG] loadProjects - response:', response)
    console.log('[DEBUG] loadProjects - response.data:', response.data)

    // 处理分页响应：如果返回的是分页对象，提取items数组
    if (response.data && response.data.items && Array.isArray(response.data.items)) {
      projects.value = response.data.items
      console.log('[DEBUG] loadProjects - extracted items array from paginated response')
    } else if (Array.isArray(response.data)) {
      projects.value = response.data
      console.log('[DEBUG] loadProjects - response.data is already an array')
    } else {
      projects.value = []
      console.warn('[WARN] loadProjects - unexpected response format')
    }

    console.log('[DEBUG] loadProjects - projects.value after assignment:', projects.value)
    console.log('[DEBUG] loadProjects - projects.value.length:', projects.value.length)
    if (projects.value.length > 0) {
      console.log('[DEBUG] loadProjects - first project:', projects.value[0])
    }
  } catch (error) {
    console.error('[ERROR] loadProjects - error:', error)
    ElMessage.error('加载项目列表失败')
  }
  console.log('[DEBUG] loadProjects - END')
}

// 加载包装选项
const loadPackagingOptions = async () => {
  console.log('[DEBUG] loadPackagingOptions START')
  console.log('[DEBUG] loadPackagingOptions - packagingOptionsLoaded:', packagingOptionsLoaded.value)
  console.log('[DEBUG] loadPackagingOptions - packagingMethods.length:', packagingMethods.value.length)
  console.log('[DEBUG] loadPackagingOptions - packagingSuppliers.length:', packagingSuppliers.value.length)

  // 如果已经加载过且有数据，不需要重复加载
  if (packagingOptionsLoaded.value && packagingMethods.value.length > 0 && packagingSuppliers.value.length > 0) {
    console.log('[DEBUG] loadPackagingOptions - already loaded, skipping')
    return
  }

  packagingOptionsLoading.value = true
  console.log('[DEBUG] loadPackagingOptions - set loading to true')

  try {
    console.log('[DEBUG] loadPackagingOptions - calling API...')
    const [methodsResponse, suppliersResponse] = await Promise.all([
      settingsApi.getPackagingMethods(),
      settingsApi.getPackagingSuppliers()
    ])

    console.log('[DEBUG] loadPackagingOptions - API responses received')
    console.log('[DEBUG] loadPackagingOptions - methodsResponse:', methodsResponse)
    console.log('[DEBUG] loadPackagingOptions - suppliersResponse:', suppliersResponse)

    // 这些API有内置的fallback机制，所以总是会返回数据
    packagingMethods.value = methodsResponse.data || []
    packagingSuppliers.value = suppliersResponse.data || []
    packagingOptionsLoaded.value = true

    console.log('[DEBUG] loadPackagingOptions - data assigned')
    console.log('[DEBUG] loadPackagingOptions - packagingMethods.value:', packagingMethods.value)
    console.log('[DEBUG] loadPackagingOptions - packagingSuppliers.value:', packagingSuppliers.value)
    console.log('[DEBUG] loadPackagingOptions - packagingOptionsLoaded.value:', packagingOptionsLoaded.value)

  } catch (error) {
    console.error('[DEBUG] loadPackagingOptions - ERROR:', error)
    // API内部有fallback机制，理论上不会到这里，但为了保险提供备用数据
    packagingMethods.value = [
      { id: 'backup_1', value: '木箱', setting_type: 'packaging_method' },
      { id: 'backup_2', value: '铁木箱', setting_type: 'packaging_method' },
      { id: 'backup_3', value: '纸箱', setting_type: 'packaging_method' }
    ]
    packagingSuppliers.value = [
      { id: 'backup_1', value: '封闭装箱', setting_type: 'packaging_supplier' },
      { id: 'backup_2', value: '厂内装箱', setting_type: 'packaging_supplier' }
    ]
    packagingOptionsLoaded.value = true
    console.log('[DEBUG] loadPackagingOptions - fallback data assigned')
  } finally {
    packagingOptionsLoading.value = false
    console.log('[DEBUG] loadPackagingOptions - set loading to false')
    console.log('[DEBUG] loadPackagingOptions END')
  }
}

// 加载装箱方案中的物料（从物料分配表中获取）
const loadPlanMaterials = async (planIdParam) => {
  try {
    
    if (!planIdParam) {
      return
    }

    // 先获取该装箱方案的所有物料分配
    const assignmentsResponse = await materialAssignmentApi.getMaterialAssignments({ plan_id: planIdParam })
    
    let assignments = []
    if (assignmentsResponse.data) {
      if (Array.isArray(assignmentsResponse.data)) {
        assignments = assignmentsResponse.data
      } else if (assignmentsResponse.data.items && Array.isArray(assignmentsResponse.data.items)) {
        assignments = assignmentsResponse.data.items
      }
    }

    // 从分配记录中提取所有物料ID
    const materialIds = [...new Set(assignments.map(assignment => assignment.material_id).filter(id => id))]
    
    if (materialIds.length === 0) {
      materialTreeData.value = []
      return
    }

    // 现在从assignments中直接获取材料信息，避免额外的API调用
    // 构建一个Map来避免重复的物料
    const materialsMap = new Map()
    
    assignments.forEach(assignment => {
      if (assignment.material_id && !materialsMap.has(assignment.material_id)) {
        const material = assignment.material || {}
        
        // 计算该物料在所有分配中的已分配数量（包含暂存的修改）
        const materialAssignments = assignments.filter(a => a.material_id === assignment.material_id)
        
        // 计算实际的分配数量，考虑暂存的修改
        let totalAllocatedQuantity = 0
        
        materialAssignments.forEach(a => {
          const assignmentId = a.assignment_id || a.id
          
          // 检查是否在暂存的删除列表中
          const isDeleted = pendingChanges.value.materialAssignments.deleted.some(
            del => (del.assignment_id || del.id) === assignmentId
          )
          
          if (!isDeleted) {
            // 检查是否有暂存的更新
            const pendingUpdate = pendingChanges.value.materialAssignments.updated.find(
              upd => (upd.assignment_id || upd.id) === assignmentId
            )
            
            if (pendingUpdate) {
              // 使用暂存的更新数量
              totalAllocatedQuantity += pendingUpdate.packed_quantity || 0
            } else {
              // 使用原始数量
              totalAllocatedQuantity += a.packed_quantity || 0
            }
          }
        })
        
        // 添加暂存的新建分配
        const pendingCreated = pendingChanges.value.materialAssignments.created.filter(
          created => created.material_id === assignment.material_id
        )
        totalAllocatedQuantity += pendingCreated.reduce((sum, created) => sum + (created.packed_quantity || 0), 0)
        
        // 使用物料的原始数量信息，而不是分配记录中的 planned_quantity
        const totalQuantity = material.total_quantity || material.quantity || assignment.planned_quantity || 0
        
        
        materialsMap.set(assignment.material_id, {
          id: assignment.material_id,
          material_code: material.material_code || `MAT-${assignment.material_id}`,
          component_drawing: material.component_drawing || material.material_code || '-',
          part_drawing: material.part_drawing || '-',
          description: material.description || material.name || '物料信息缺失',
          specification: material.specification || '-',
          category: material.category || '未知',
          unit: material.unit || '个',
          total_quantity: totalQuantity, // 使用物料的原始数量
          allocated_quantity: totalAllocatedQuantity, // 已分配数量
          remaining_quantity: Math.max(0, totalQuantity - totalAllocatedQuantity), // 剩余数量
          assignQuantity: Math.max(0, totalQuantity - totalAllocatedQuantity), // 默认分配数量为剩余数量
          children: []
        })
      }
    })
    
    // 处理仅在暂存创建列表中的新物料（没有现有分配记录的物料）
    pendingChanges.value.materialAssignments.created.forEach(created => {
      if (created.material_id && !materialsMap.has(created.material_id)) {
        const material = created.material || {}
        
        // 计算该物料在暂存创建中的分配数量
        const pendingCreatedForMaterial = pendingChanges.value.materialAssignments.created.filter(
          c => c.material_id === created.material_id
        )
        const totalPendingQuantity = pendingCreatedForMaterial.reduce((sum, c) => sum + (c.packed_quantity || 0), 0)
        
        const totalQuantity = material.total_quantity || material.quantity || 0
        
        
        materialsMap.set(created.material_id, {
          id: created.material_id,
          material_code: material.material_code || `MAT-${created.material_id}`,
          component_drawing: material.component_drawing || material.material_code || '-',
          part_drawing: material.part_drawing || '-',
          description: material.description || material.name || '物料信息缺失',
          specification: material.specification || '-',
          category: material.category || '未知',
          unit: material.unit || '个',
          total_quantity: totalQuantity,
          allocated_quantity: totalPendingQuantity, // 暂存的分配数量
          remaining_quantity: Math.max(0, totalQuantity - totalPendingQuantity),
          assignQuantity: Math.max(0, totalQuantity - totalPendingQuantity),
          children: []
        })
      }
    })
    
    materialTreeData.value = Array.from(materialsMap.values())
    
  } catch (error) {
    const errorMessage = error.response?.data?.detail || error.response?.data?.message || error.message || '加载装箱方案物料数据失败'
    ElMessage.error(`加载装箱方案物料数据失败: ${errorMessage}`)
  }
}

// 保留原有的项目物料加载函数，用于其他场景
const loadMaterials = async (projectId) => {
  try {
    const response = await materialApi.getMaterials({ project_id: projectId })
    
    // 检查响应数据格式
    let materials = []
    if (response.data) {
      if (Array.isArray(response.data)) {
        materials = response.data
      } else if (response.data.items && Array.isArray(response.data.items)) {
        materials = response.data.items
      } else if (response.data.data && Array.isArray(response.data.data)) {
        materials = response.data.data
      }
    }
    
    // 构建树形结构
    const projectMaterialTreeData = materials.map(material => ({
      id: material.id,
      material_code: material.material_code || material.code,
      part_number: material.part_number || material.drawing_number,
      description: material.description || material.name,
      specification: material.specification,
      category: material.category,
      unit: material.unit,
      total_quantity: material.total_quantity || material.quantity,
      assignQuantity: material.remaining_quantity || material.total_quantity || 1,
      children: []
    }))
    
    return projectMaterialTreeData
  } catch (error) {
    const errorMessage = error.response?.data?.detail || error.response?.data?.message || error.message || '加载项目物料数据失败'
    ElMessage.error(`加载项目物料数据失败: ${errorMessage}`)
    return []
  }
}

const loadContainers = async (planIdParam) => {
  try {
    
    // 检查参数是否有效
    if (!planIdParam) {
      ElMessage.error('缺少方案ID参数')
      return
    }
    
    
    const response = await containerApi.getContainers({ plan_id: planIdParam })
    
    // 检查响应数据格式
    let containerList = []
    if (response.data) {
      if (Array.isArray(response.data)) {
        containerList = response.data
      } else if (response.data.items && Array.isArray(response.data.items)) {
        containerList = response.data.items
      } else if (response.data.data && Array.isArray(response.data.data)) {
        containerList = response.data.data
      } else {
      }
    } else {
    }
    
    // Sort containers by sequence_number to maintain renumbered order
    containers.value = containerList.sort((a, b) => {
      // Primary sort: sequence_number (if available)
      const seqA = a.sequence_number ?? 999999
      const seqB = b.sequence_number ?? 999999
      if (seqA !== seqB) return seqA - seqB

      // Fallback sort: parse container_code for prefix and sequence
      const matchA = a.container_code?.match(/^([A-Z]+)-(\d+)\/(\d+)/)
      const matchB = b.container_code?.match(/^([A-Z]+)-(\d+)\/(\d+)/)
      if (!matchA || !matchB) return 0

      // Sort by prefix first, then sequence within prefix
      if (matchA[1] !== matchB[1]) return matchA[1].localeCompare(matchB[1])
      return parseInt(matchA[2]) - parseInt(matchB[2])
    })

    // 即使没有容器数据也要继续加载其他数据
    await loadAllMaterialAssignments(planIdParam)
    // 构建容器树形数据（包含物料）
    await buildContainerTreeData()
    
    if (containers.value.length === 0) {
      ElMessage.info('当前方案没有容器数据')
    } else {
      ElMessage.success(`成功加载 ${containers.value.length} 个容器`)
    }
  } catch (error) {
    let errorMessage = '加载容器数据失败'
    if (error.code === 'ECONNREFUSED' || error.message.includes('Network Error')) {
      errorMessage = '无法连接到后端服务，请检查后端服务是否启动 (localhost:8000)'
    } else if (error.response?.status === 401) {
      errorMessage = '用户未登录或登录已过期，请重新登录'
    } else if (error.response?.status === 403) {
      errorMessage = '没有访问权限'
    } else if (error.response?.status === 404) {
      errorMessage = '方案不存在或容器数据不存在'
    } else if (error.response?.status >= 500) {
      errorMessage = '服务器内部错误'
    } else if (error.response?.data?.detail) {
      errorMessage = error.response.data.detail
    } else if (error.response?.data?.message) {
      errorMessage = error.response.data.message
    } else if (error.message) {
      errorMessage = error.message
    }
    
    ElMessage.error(`加载容器数据失败: ${errorMessage}`)
    
    // 为了防止整个页面崩溃，设置空数组
    containers.value = []
    allMaterialAssignments.value = []
    // 不再需要构建树形数据
    // buildContainerTreeData()
  }
}

const loadAllMaterialAssignments = async (planIdParam) => {
  try {
    
    if (!planIdParam) {
      allMaterialAssignments.value = []
      return
    }
    
    const response = await materialAssignmentApi.getMaterialAssignments({ 
      plan_id: planIdParam 
    })
    
    // 检查响应数据格式
    let assignments = []
    if (response.data) {
      if (Array.isArray(response.data)) {
        assignments = response.data
      } else if (response.data.items && Array.isArray(response.data.items)) {
        assignments = response.data.items
      } else if (response.data.data && Array.isArray(response.data.data)) {
        assignments = response.data.data
      } else {
      }
    } else {
    }
    
    allMaterialAssignments.value = assignments
    
    if (assignments.length === 0) {
    }
  } catch (error) {
    let errorMessage = '加载物料分配数据失败'
    if (error.response?.status === 401) {
      errorMessage = '用户未登录或登录已过期'
    } else if (error.response?.status === 403) {
      errorMessage = '没有访问权限'
    } else if (error.response?.status === 404) {
      errorMessage = '物料分配数据不存在'
    } else if (error.response?.status >= 500) {
      errorMessage = '服务器内部错误'
    } else if (error.response?.data?.detail) {
      errorMessage = error.response.data.detail
    } else if (error.response?.data?.message) {
      errorMessage = error.response.data.message
    } else if (error.message) {
      errorMessage = error.message
    }
    
    // 不显示错误消息，只记录日志，因为物料分配可能为空
    allMaterialAssignments.value = []
  }
}


const loadPlan = async () => {
  console.log('[DEBUG] loadPlan - START, planId:', planId.value)
  try {
    // 如果是查看历史版本
    if (versionToView.value) {
      await loadVersionSnapshot()
    } else {
      // 正常加载当前版本
      const response = await packingPlanApi.getPlanDetail(planId.value)
      console.log('[DEBUG] loadPlan - response:', response)
      console.log('[DEBUG] loadPlan - response.data:', response.data)

      plan.value = response.data
      console.log('[DEBUG] loadPlan - plan.value after assignment:', plan.value)
      console.log('[DEBUG] loadPlan - plan.value.project_id:', plan.value?.project_id)
      console.log('[DEBUG] loadPlan - plan.value.plan_name:', plan.value?.plan_name)

      selectedProjectId.value = plan.value.project_id
      console.log('[DEBUG] loadPlan - selectedProjectId.value:', selectedProjectId.value)

      // 加载相关数据：装箱方案中的物料和容器
      await Promise.all([
        loadPlanMaterials(planId.value), // 修改为加载装箱方案中的物料
        loadContainers(planId.value)
      ])
    }
  } catch (error) {
    const errorMessage = error.response?.data?.detail || error.response?.data?.message || error.message || '加载装箱方案失败'
    console.error('[ERROR] loadPlan - error:', error)
    console.error('[ERROR] loadPlan - errorMessage:', errorMessage)
    ElMessage.error(`加载装箱方案失败: ${errorMessage}`)
    // Don't redirect, just throw the error to be handled by onMounted
    throw error
  }
  console.log('[DEBUG] loadPlan - END')
}

// 加载历史版本快照数据
const loadVersionSnapshot = async () => {
  try {
    
    // 获取版本快照数据
    const snapshotResponse = await packingPlanApi.getVersionSnapshot(planId.value, versionToView.value)
    
    // 同时获取基本方案信息（用于显示方案名称等）
    const planResponse = await packingPlanApi.getPlanDetail(planId.value)
    
    plan.value = planResponse.data
    selectedProjectId.value = plan.value.project_id
    
    // 更新方案标题以显示版本信息
    if (plan.value) {
      plan.value.plan_name = `${plan.value.plan_name} (v${versionToView.value})`
      plan.value.version = versionToView.value
      plan.value.status = snapshotResponse.data.status
    }
    
    // 从快照数据中恢复容器和物料数据
    const snapshotData = snapshotResponse.data.snapshot_data
    if (snapshotData) {
      // 恢复容器数据
      if (snapshotData.containers) {
        containers.value = snapshotData.containers.map(container => ({
          ...container,
          isContainer: true,
          materials: []
        }))
      }
      
      // 恢复物料分配数据
      if (snapshotData.materials) {
        allMaterialAssignments.value = snapshotData.materials
      }
      
      // 重建容器树数据
      buildContainerTreeData()
      
    }
    
    // 加载项目物料列表（用于显示物料信息）
    await loadPlanMaterials(planId.value)
    
    ElMessage.success(`已加载历史版本 v${versionToView.value}（只读模式）`)
    
  } catch (error) {
    console.error('加载历史版本失败:', error)
    ElMessage.error('加载历史版本失败: ' + (error.response?.data?.detail || error.message))
    throw error
  }
}

// 移除项目变更方法，因为不再需要工号选择

// 物料行点击事件已在后面定义


const onContainerRowClick = (row) => {
  // 只有当点击的是容器行时才选择容器
  if (row.isContainer) {
    selectContainer(row)
  } else {
  }
}

// 移除refreshProjects方法，因为不再需要项目选择

const filterMaterialNode = (value, data) => {
  if (!value) return true
  return data.material_code.includes(value) || data.description.includes(value)
}

const onMaterialDragStart = (node, ev) => {
  ev.dataTransfer.setData('material', JSON.stringify(node.data))
}

const onMaterialCheckChange = (data, checked) => {
  // 处理物料选择变化
}

const selectContainer = (container) => {
  if (!container || !container.id) {
    return
  }
  selectedContainerId.value = container.id
  selectedContainer.value = container
  loadContainerMaterials(container.id)
}

const onContainerNodeClick = (data, node) => {
  if (data.type === 'container') {
    selectContainer(data.container)
    // 同时打开容器详情对话框
    openContainerDetailDialog(data.container)
  }
}

const openContainerDetailDialog = async (container) => {
  selectedContainerForDetail.value = container
  containerDetailDialogVisible.value = true
  
  // 加载容器的物料详情
  await loadContainerDetailMaterials(container.id)
}

const loadContainerDetailMaterials = async (containerId) => {
  try {
    const response = await materialAssignmentApi.getMaterialAssignments({ 
      container_id: containerId 
    })
    containerDetailMaterials.value = response.data || []
  } catch (error) {
    ElMessage.error('加载容器物料详情失败')
  }
}

const handleContainerDetailClose = () => {
  containerDetailDialogVisible.value = false
  selectedContainerForDetail.value = null
  containerDetailMaterials.value = []
}

const saveContainerDetail = async () => {
  // 检查是否为已发布方案并提示升版
  const canSave = await checkAndPromptUpgrade('保存容器详情')
  if (!canSave) return
  
  try {
    // 这里可以添加保存容器详情的逻辑
    ElMessage.success('保存成功')
    handleContainerDetailClose()
  } catch (error) {
    ElMessage.error('保存失败')
  }
}

// 检查物料是否已分配
const isMaterialAssigned = (materialId) => {
  return allMaterialAssignments.value.some(assignment => assignment.material_id === materialId)
}

// 获取已分配的数量
const getAssignedQuantity = (materialId) => {
  return allMaterialAssignments.value
    .filter(assignment => assignment.material_id === materialId)
    .reduce((total, assignment) => total + (assignment.packed_quantity || 0), 0)
}

// 获取容器的物料数量
const getContainerMaterialCount = (containerId) => {
  return allMaterialAssignments.value.filter(
    assignment => assignment.container_id === containerId
  ).length
}

// 获取物料分配状态
const getMaterialAssignmentStatus = (material) => {
  if (!material) return { type: 'info', text: '-' }

  const assigned = material.assigned_quantity || 0
  const total = material.quantity || 0

  if (assigned === 0) {
    return { type: 'danger', text: `0/${total} 未分配` }
  } else if (assigned < total) {
    return { type: 'warning', text: `${assigned}/${total} 部分` }
  } else {
    return { type: 'success', text: `${assigned}/${total} 完成` }
  }
}

const onContainerNodeDrop = (draggingNode, dropNode, dropType) => {
  // 处理节点拖拽放置
}

const onNodeExpand = (data, node) => {
  // 节点展开时的处理
}

const onNodeCollapse = (data, node) => {
  // 节点收缩时的处理
}

const toggleNodeExpand = (node) => {
  if (node.expanded) {
    containerTreeRef.value.setNodeExpanded(node, false)
  } else {
    containerTreeRef.value.setNodeExpanded(node, true)
  }
}

const loadContainerMaterials = async (containerId) => {
  try {
    // 检查是否为临时容器ID（尚未保存到数据库的容器）
    if (containerId && containerId.toString().startsWith('temp_')) {
      containerMaterials.value = []
      return
    }
    
    const response = await materialAssignmentApi.getMaterialAssignments({ 
      container_id: containerId 
    })
    
    let assignments = response.data || []
    
    // 过滤掉无效的分配记录
    assignments = assignments.filter(assignment => {
      if (!assignment) {
        return false
      }
      if (!assignment.id) {
        return false
      }
      return true
    })
    
    // 现在后端已经包含了完整的material关系数据，不需要额外的API调用
    // 只需要处理少数情况下material数据可能缺失的情况
    for (let assignment of assignments) {
      if (!assignment.material) {
        // 如果material数据仍然缺失，从本地materialTreeData查找
        const material = materialTreeData.value.find(m => m.id === assignment.material_id)
        if (material) {
          assignment.material = {
            material_code: material.material_code,
            description: material.description,
            category: material.category,
            specification: material.specification,
            unit: material.unit
          }
        } else {
          // 设置默认值避免显示undefined
          assignment.material = {
            material_code: `MAT-${assignment.material_id}`,
            description: '物料信息缺失',
            category: '未知',
            specification: '-',
            unit: '-'
          }
        }
      }
    }
    
    containerMaterials.value = assignments
  } catch (error) {
    ElMessage.error('加载容器物料失败')
    containerMaterials.value = []
  }
}

const onMaterialDrop = (ev, container) => {
  ev.preventDefault()
  const materialData = JSON.parse(ev.dataTransfer.getData('material'))
  addMaterialToContainer(materialData, container)
}

const addMaterialToContainer = async (material, container) => {
  // 检查是否为已发布方案并提示升版
  const canAdd = await checkAndPromptUpgrade('拖拽分配物料')
  if (!canAdd) return
  
  try {
    const assignment = {
      plan_id: planId.value,
      container_id: container.id,
      material_id: material.id,
      packed_quantity: 1,
      // 临时ID，用于前端识别
      id: 'temp_assign_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9)
    }
    
    
    // 添加到暂存的创建列表
    pendingChanges.value.materialAssignments.created.push(assignment)
    
    // 添加到本地物料分配列表（用于显示）
    allMaterialAssignments.value.push({
      ...assignment,
      material_code: material.material_code,
      description: material.description,
      unit: material.unit,
      isNew: true  // 标记为新建分配
    })
    
    // 重建树结构以显示新的分配
    await buildContainerTreeData()
    
    // 更新左侧物料分配状态
    await loadPlanMaterials(planId.value)
    
    // 重新加载容器物料
    if (selectedContainerId.value === container.id) {
      loadContainerMaterialsFromLocal(container.id)
    }
    
    // 标记刚保存状态为false
    justSaved.value = false
    
    ElMessage.success('物料分配已暂存')
  } catch (error) {
    ElMessage.error('暂存物料分配失败')
  }
}

const showCreateContainerDialog = async () => {
  // 检查是否为已发布方案并提示升版
  const canCreate = await checkAndPromptUpgrade('新建箱件')
  if (!canCreate) return

  containerDialogMode.value = 'create'

  // 确保包装选项已加载
  await loadPackagingOptions()

  containerForm.value = {
    container_code: '',
    container_name: '',
    packaging_method: '',
    packaging_supplier: '',
    length: null,
    width: null,
    height: null,
    net_weight: null,
    gross_weight: null,
    notes: ''
  }
  containerDialogVisible.value = true
}

const editContainer = async (container) => {
  console.log('[DEBUG] editContainer START - container:', container.id, container.container_code)

  // 检查是否为已发布方案并提示升版
  const canEdit = await checkAndPromptUpgrade('编辑箱件')
  if (!canEdit) {
    console.log('[DEBUG] editContainer - upgrade required, operation cancelled')
    return
  }

  containerDialogMode.value = 'edit'
  console.log('[DEBUG] editContainer - mode set to:', containerDialogMode.value)

  // 确保包装选项已加载完成后再打开对话框
  try {
    console.log('[DEBUG] editContainer - loading packaging options...')
    console.log('[DEBUG] editContainer - packagingOptionsLoaded before load:', packagingOptionsLoaded.value)
    console.log('[DEBUG] editContainer - packagingMethods.length before load:', packagingMethods.value.length)
    console.log('[DEBUG] editContainer - packagingSuppliers.length before load:', packagingSuppliers.value.length)

    await loadPackagingOptions()

    console.log('[DEBUG] editContainer - packaging options loaded')
    console.log('[DEBUG] editContainer - packagingOptionsLoaded after load:', packagingOptionsLoaded.value)
    console.log('[DEBUG] editContainer - packagingMethods after load:', {
      count: packagingMethods.value.length,
      data: packagingMethods.value
    })
    console.log('[DEBUG] editContainer - packagingSuppliers after load:', {
      count: packagingSuppliers.value.length,
      data: packagingSuppliers.value
    })
  } catch (error) {
    console.error('[DEBUG] editContainer - load packaging options FAILED:', error)
    ElMessage.warning('加载包装选项失败，下拉框可能为空')
  }

  // 复制容器数据到表单
  console.log('[DEBUG] editContainer - copying container data to form...')
  containerForm.value = {
    id: container.id,
    container_code: container.container_code || '',
    container_name: container.container_name || '',
    packaging_method: container.packaging_method || '',
    packaging_supplier: container.packaging_supplier || '',
    length: container.length || null,
    width: container.width || null,
    height: container.height || null,
    net_weight: container.net_weight || null,
    gross_weight: container.gross_weight || null,
    notes: container.notes || '',
    plan_id: container.plan_id
  }
  console.log('[DEBUG] editContainer - containerForm after copy:', containerForm.value)

  // 等待Vue的下一个tick确保数据已经绑定到组件
  console.log('[DEBUG] editContainer - waiting for nextTick...')
  await nextTick()
  console.log('[DEBUG] editContainer - after first nextTick')

  // 打开对话框
  console.log('[DEBUG] editContainer - opening dialog...')
  containerDialogVisible.value = true
  console.log('[DEBUG] editContainer - containerDialogVisible set to true')

  // 等待DOM更新后验证
  await nextTick()
  console.log('[DEBUG] editContainer - after dialog opened nextTick')
  console.log('[DEBUG] editContainer - packagingMethods at dialog open:', packagingMethods.value)
  console.log('[DEBUG] editContainer - packagingSuppliers at dialog open:', packagingSuppliers.value)
  console.log('[DEBUG] editContainer END')
}


const saveContainer = async () => {
  const valid = await containerFormRef.value?.validate()
  if (!valid) return

  // 检查是否为已发布方案并提示升版
  const canSave = await checkAndPromptUpgrade('保存箱件')
  if (!canSave) return

  saving.value = true
  try {
    if (containerDialogMode.value === 'create') {
      const containerData = {
        ...containerForm.value,
        plan_id: planId.value,
        // 如果用户没有设置名称，则自动生成
        container_name: containerForm.value.container_name || getContainerNameByCode(containerForm.value.container_code),
        // 临时ID，用于前端识别
        id: 'temp_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9)
      }
      
      // 添加到暂存的创建列表
      pendingChanges.value.containers.created.push(containerData)
      
      // 添加到本地容器列表（用于显示）
      containers.value.push({
        ...containerData,
        isNew: true  // 标记为新建容器
      })
      
      ElMessage.success('容器已暂存')
    } else {
      // 更新现有容器
      const updatedData = { ...containerForm.value }
      
      // 添加到暂存的更新列表
      const existingUpdateIndex = pendingChanges.value.containers.updated.findIndex(c => c.id === updatedData.id)
      if (existingUpdateIndex >= 0) {
        pendingChanges.value.containers.updated[existingUpdateIndex] = updatedData
      } else {
        pendingChanges.value.containers.updated.push(updatedData)
      }
      
      // 更新本地容器数据
      const localContainerIndex = containers.value.findIndex(c => c.id === updatedData.id)
      if (localContainerIndex >= 0) {
        // 使用 Object.assign 确保 Vue 的响应式系统能够检测到变化
        Object.assign(containers.value[localContainerIndex], updatedData, {
          isUpdated: true  // 标记为已修改容器
        })
      }
      
      ElMessage.success('容器修改已暂存')
    }
    
    // 标记刚保存状态为false
    justSaved.value = false
    
    containerDialogVisible.value = false
    
    // 等待下一个 tick 确保DOM更新，然后重新构建容器树
    await nextTick()
    await buildContainerTreeData()
    
  } catch (error) {
    ElMessage.error('暂存容器失败')
  } finally {
    saving.value = false
  }
}

const onBoxCodePrefixChanged = (prefix) => {
  // 根据前缀自动设置箱名称模板（仅编辑模式需要）
  if (prefix && containerDialogMode.value === 'create') {
    const prefixNames = {
      'YMJ': '预埋件',
      'ZJ': '主机',
      'PTJ': '配套件',
      'BS': '备件',
      'FS': '工具',
      'WJ': '文件',
      'GH': '消耗材料',
      'ZCX': '主出线',
      'RE': '补发',
      'LCJ': '励磁机',
      'JDH': '集电环',
      'YXT': '油系统',
      'SXT': '水系统',
      'QXT': '氢系统',
      'QGD': '氢油水管道',
      'QYM': '氢油水预埋件',
      'LC': '励磁系统'
    }
    
    // 新建时不设置container_name，因为会自动生成
    // 这里可以设置其他默认值
  }
}

// 处理批量生成箱号
const onBatchGenerated = async (boxCodes, packagingInfo = {}) => {

  if (!boxCodes || boxCodes.length === 0) {
    ElMessage.warning('没有生成任何箱号')
    return
  }

  // 检查是否为已发布方案并提示升版
  const canGenerate = await checkAndPromptUpgrade('批量创建箱件')
  if (!canGenerate) {
    return
  }

  // 确认是否要批量创建容器
  try {

    // 使用native confirm避免ElMessageBox的问题
    const confirmed = confirm(`将暂存创建 ${boxCodes.length} 个容器，是否确认？`)

    if (!confirmed) {
        return
    }

  } catch (error) {
    return
  }

  saving.value = true
  let successCount = 0

  try {

    // 批量暂存容器
    for (let i = 0; i < boxCodes.length; i++) {
      const boxCode = boxCodes[i]

      try {
        const containerData = {
          container_code: boxCode,
          container_name: getContainerNameByCode(boxCode), // 自动生成名称
          plan_id: planId.value,
          packaging_method: packagingInfo.packaging_method || containerForm.value?.packaging_method || '',
          packaging_supplier: packagingInfo.packaging_supplier || containerForm.value?.packaging_supplier || '',
          length: packagingInfo.length || containerForm.value?.length || null,
          width: packagingInfo.width || containerForm.value?.width || null,
          height: packagingInfo.height || containerForm.value?.height || null,
          net_weight: packagingInfo.net_weight || containerForm.value?.net_weight || null,
          gross_weight: packagingInfo.gross_weight || containerForm.value?.gross_weight || null,
          notes: packagingInfo.notes || containerForm.value?.notes || '',
          // 临时ID，用于前端识别
          id: 'temp_' + Date.now() + '_' + i + '_' + Math.random().toString(36).substr(2, 9),
          // 设置sequence_number以维持正确顺序
          sequence_number: containers.value.length + i + 1
        }
        
        
        // 添加到暂存的创建列表
        pendingChanges.value.containers.created.push(containerData)
        
        // 添加到本地容器列表（用于显示）
        containers.value.push({
          ...containerData,
          isNew: true  // 标记为新建容器
        })
        
        successCount++
      } catch (error) {
        console.error(`❌ 创建容器失败 (${boxCode}):`, error)
        ElMessage.error(`创建容器 ${boxCode} 失败: ${error.message}`)
      }
    }
    
    
    // 标记刚保存状态为false
    justSaved.value = false
    
    // 重新构建容器树
    await buildContainerTreeData()
    
    // 自动更新已有箱件的编号总数
    await updateExistingContainerCodes(boxCodes)
    
    // 关闭对话框
    containerDialogVisible.value = false
    
    // 显示结果
    
    ElMessage.success(`成功暂存 ${successCount} 个容器，已自动更新同前缀箱件的总数`)
    
  } catch (error) {
    ElMessage.error('批量创建容器失败')
  } finally {
    saving.value = false
  }
}

// 统计并更新同前缀容器的编号
const updateExistingContainerCodes = async (newContainerCodes) => {
  
  if (!newContainerCodes || newContainerCodes.length === 0) {
    return
  }
  
  try {
    // 支持单个编号或编号数组
    const codes = Array.isArray(newContainerCodes) ? newContainerCodes : [newContainerCodes]
    
    // 按前缀分组处理
    const prefixGroups = {}
    
    codes.forEach(code => {
      const match = code.match(/^([A-Z]+)-(\d+)\/(\d+)/)
      if (match) {
        const prefix = match[1]
        if (!prefixGroups[prefix]) {
          prefixGroups[prefix] = []
        }
        prefixGroups[prefix].push({
          code,
          sequence: parseInt(match[2]),
          total: parseInt(match[3])
        })
      }
    })
    
    
    // 对每个前缀的容器进行处理
    for (const prefix in prefixGroups) {
      const newContainersOfPrefix = prefixGroups[prefix]
      const maxNewTotal = Math.max(...newContainersOfPrefix.map(c => c.total))
      
      
      // 找出该前缀的所有现有容器（除了刚创建的）
      const existingContainers = containers.value.filter(container => {
        if (!container.container_code) return false
        const match = container.container_code.match(/^([A-Z]+)-(\d+)\/(\d+)/)
        if (!match) return false
        
        const containerPrefix = match[1]
        // 排除刚创建的容器
        const isNewContainer = codes.includes(container.container_code)
        
        return containerPrefix === prefix && !isNewContainer
      })
      
      
      // 统计该前缀的总容器数（包括新增的）
      const totalContainersForPrefix = existingContainers.length + newContainersOfPrefix.length
      
      
      // 更新现有容器的总数
      for (const container of existingContainers) {
        const match = container.container_code.match(/^([A-Z]+)-(\d+)\/(\d+)(.*)$/)
        if (!match) continue
        
        const sequence = match[2]
        const suffix = match[4] || ''
        const currentTotal = parseInt(match[3])
        
        // 如果当前总数小于实际总数，需要更新
        if (currentTotal < totalContainersForPrefix) {
          const newCode = `${prefix}-${sequence}/${totalContainersForPrefix.toString().padStart(2, '0')}${suffix}`
          
          // 检查容器是否是暂存状态（有临时ID）
          const isTemporary = container.id && container.id.toString().startsWith('temp_')
          
          if (isTemporary) {
            // 暂存容器，只更新本地数据
            container.container_code = newCode
            
            // 更新暂存的创建列表中的对应项
            const pendingContainer = pendingChanges.value.containers.created.find(
              p => p.id === container.id
            )
            if (pendingContainer) {
              pendingContainer.container_code = newCode
            }
            
          } else {
            // 已保存的容器，调用API更新
            try {
              await containerApi.updateContainer(container.id, {
                ...container,
                container_code: newCode
              })
              
              // 更新本地数据
              container.container_code = newCode
            } catch (error) {
              console.error(`更新容器编号失败: ${container.id}`, error)
            }
          }
        }
      }
      
      // 更新新创建的容器的总数（如果需要）
      for (const newContainer of newContainersOfPrefix) {
        if (newContainer.total < totalContainersForPrefix) {
          const match = newContainer.code.match(/^([A-Z]+)-(\d+)\/(\d+)(.*)$/)
          if (!match) continue
          
          const sequence = match[2]
          const suffix = match[4] || ''
          const updatedCode = `${prefix}-${sequence}/${totalContainersForPrefix.toString().padStart(2, '0')}${suffix}`
          
          // 找到对应的容器并更新
          const containerToUpdate = containers.value.find(c => c.container_code === newContainer.code)
          if (containerToUpdate) {
            // 检查容器是否是暂存状态（有临时ID）
            const isTemporary = containerToUpdate.id && containerToUpdate.id.toString().startsWith('temp_')
            
            if (isTemporary) {
              // 暂存容器，只更新本地数据
              containerToUpdate.container_code = updatedCode
              
              // 更新暂存的创建列表中的对应项
              const pendingContainer = pendingChanges.value.containers.created.find(
                p => p.id === containerToUpdate.id
              )
              if (pendingContainer) {
                pendingContainer.container_code = updatedCode
              }
              
            } else {
              // 已保存的容器，调用API更新
              try {
                await containerApi.updateContainer(containerToUpdate.id, {
                  ...containerToUpdate,
                  container_code: updatedCode
                })
                
                // 更新本地数据
                containerToUpdate.container_code = updatedCode
              } catch (error) {
                console.error(`更新新容器编号失败: ${containerToUpdate.id}`, error)
              }
            }
          }
        }
      }
    }
    
    // 重新构建容器树以反映更新
    await buildContainerTreeData()
    
    
  } catch (error) {
    ElMessage.warning('更新已有箱件编号时出现问题，请手动检查')
  }
}

const deleteContainer = async (container) => {
  if (!container || !container.id) {
    ElMessage.error('容器数据无效，无法删除')
    return
  }
  
  // 检查是否为已发布方案并提示升版
  const canDelete = await checkAndPromptUpgrade('删除箱件')
  if (!canDelete) return
  
  try {
    
    // 暂时简化处理，直接使用原生confirm确保功能可用
    const confirmed = confirm(`确定要删除容器"${container.container_code}"吗？\n\n注意：这将删除容器及其所有物料分配关系，但不会删除物料本身。`)
    if (!confirmed) {
      return
    }
    
    // 标记容器和相关物料分配为待删除状态（不立即删除）
    
    // 先加载容器的物料分配关系
    await loadContainerMaterials(container.id)
    
    // 将容器的所有物料分配添加到待删除列表
    if (containerMaterials.value.length > 0) {
      
      containerMaterials.value.forEach(assignment => {
        if (assignment && assignment.id) {
          // 检查是否已在待删除列表中
          const existingIndex = pendingChanges.value.materialAssignments.deleted.findIndex(
            a => a.assignment_id === assignment.id
          )
          
          if (existingIndex === -1) {
            pendingChanges.value.materialAssignments.deleted.push({
              assignment_id: assignment.id,
              material_id: assignment.material_id,
              container_id: assignment.container_id,
              packed_quantity: assignment.packed_quantity
            })
          }
        }
      })
    }
    
    // 将容器添加到待删除列表
    const existingContainerIndex = pendingChanges.value.containers.deleted.findIndex(c => c.id === container.id)
    if (existingContainerIndex === -1) {
      pendingChanges.value.containers.deleted.push({
        id: container.id,
        container_code: container.container_code,
        plan_id: container.plan_id
      })
    }
    
    // 从本地数据中移除容器（UI更新）
    const containerIndex = containers.value.findIndex(c => c.id === container.id)
    if (containerIndex >= 0) {
      containers.value.splice(containerIndex, 1)
    }
    
    // 从物料分配中移除相关记录（UI更新）
    allMaterialAssignments.value = allMaterialAssignments.value.filter(
      a => a.container_id !== container.id
    )
    
    // 更新UI状态
    if (selectedContainerId.value === container.id) {
      selectedContainerId.value = ''
      selectedContainer.value = null
      containerMaterials.value = []
    }
    
    // 重新构建树结构
    await buildContainerTreeData()
    
    ElMessage.success(`容器"${container.container_code}"已标记为删除（需要保存生效）`)
  } catch (error) {
    if (error.response) {
      ElMessage.error('删除容器失败')
    }
    // 用户取消删除时不显示错误
  }
}

// 冻结设置相关函数
const getFreezeTooltip = () => {
  const hasPublished = !!plan.value?.published_at
  if (plan.value?.freeze_container_codes === null) {
    return '当前继承全局设置。' + (hasPublished ? '启用后，来自已发布版本的箱号在重新编号时不会被更新。' : '方案尚未发布，冻结设置暂不生效。')
  } else if (plan.value?.freeze_container_codes === true) {
    return hasPublished ? '已启用冻结：来自已发布版本的箱号不会被更新，只有新增的箱件会获得新编号。' : '已启用冻结，但方案尚未发布，冻结设置暂不生效。'
  } else {
    return '未启用冻结：重新编号时所有箱件都会被重新编号。'
  }
}

// 判断容器是否被冻结（用于显示锁图标）
// 冻结条件：方案曾经发布过 && 容器在发布前就存在 && 冻结设置启用
const isContainerFrozen = (container) => {
  if (!container || !container.id) return false

  // 新建的容器（临时ID）不算冻结
  const isNewContainer = container.id?.toString().startsWith('temp_') ||
                         pendingChanges.value.containers.created.some(c => c.id === container.id)
  if (isNewContainer) return false

  // 如果冻结设置未启用，不冻结
  if (effectiveFreezeValue.value !== true) return false

  // 如果方案从未发布过，不冻结
  if (!plan.value?.published_at) return false

  // 如果容器没有created_at，不冻结（安全处理）
  if (!container.created_at) return false

  // 容器在方案发布前就存在，则冻结
  const containerCreatedAt = new Date(container.created_at)
  const planPublishedAt = new Date(plan.value.published_at)
  return containerCreatedAt <= planPublishedAt
}

const handleFreezeSettingChange = async (value) => {
  console.log('[Freeze] handleFreezeSettingChange called with value:', value)

  if (!plan.value) {
    console.warn('[Freeze] plan.value is null, returning')
    return
  }

  try {
    // Save to server (local value already updated by v-model)
    await packingPlanApi.updatePackingPlan(planId.value, {
      freeze_container_codes: value
    })
    console.log('[Freeze] API update successful')

    ElMessage.success(value ? '已启用箱号冻结' : '已禁用箱号冻结')
    markAsModified()
  } catch (error) {
    console.error('[Freeze] Failed to update freeze setting:', error)
    ElMessage.error('更新冻结设置失败')
    // Revert on error
    plan.value.freeze_container_codes = !value
  }
}

// 处理容器操作下拉菜单命令
const handleContainerOperation = async (command) => {
  switch (command) {
    case 'renumber':
      await renumberAllContainers()
      break
    case 'batchDelete':
      await deleteAllContainers()
      break
    case 'clearAll':
      // 清空所有数据需要额外确认
      try {
        await ElMessageBox.confirm(
          '此操作将清空所有箱件及物料分配数据！\n\n这是一个危险操作，确定要继续吗？',
          '危险操作警告',
          {
            confirmButtonText: '确定清空',
            cancelButtonText: '取消',
            type: 'error',
            distinguishCancelAndClose: true
          }
        )
        await deleteAllContainers()
      } catch (error) {
        if (error === 'cancel' || error === 'close') {
          ElMessage.info('已取消清空操作')
        }
      }
      break
    default:
      console.warn('未知的操作命令:', command)
  }
}

// 一键删除所有箱件
const deleteAllContainers = async () => {
  if (!containers.value || containers.value.length === 0) {
    ElMessage.warning('当前没有箱件可删除')
    return
  }
  
  // 检查是否为已发布方案并提示升版
  const canDelete = await checkAndPromptUpgrade('删除所有箱件')
  if (!canDelete) return
  
  // 确认删除 - 使用原生confirm确保功能可用
  const confirmed = confirm(`确定要删除所有 ${containers.value.length} 个箱件吗？\n\n注意：这将删除所有箱件及其物料分配关系，但不会删除物料本身。\n此操作不可恢复！`)
  if (!confirmed) {
    ElMessage.info('已取消删除操作')
    return
  }
  
  deletingAllContainers.value = true
  
  try {
    // 逐个删除所有箱件
    const containerList = [...containers.value] // 创建副本避免修改原数组时出错
    
    for (const container of containerList) {
      // 先加载容器的物料分配关系
      await loadContainerMaterials(container.id)
      
      // 将容器的所有物料分配添加到待删除列表
      if (containerMaterials.value.length > 0) {
        containerMaterials.value.forEach(assignment => {
          if (assignment && assignment.id) {
            // 检查是否已在待删除列表中
            const existingIndex = pendingChanges.value.materialAssignments.deleted.findIndex(
              a => a.assignment_id === assignment.id
            )
            if (existingIndex === -1) {
              pendingChanges.value.materialAssignments.deleted.push({
                assignment_id: assignment.id,
                material_id: assignment.material_id,
                container_id: assignment.container_id,
                packed_quantity: assignment.packed_quantity,
                plan_id: assignment.plan_id
              })
            }
          }
        })
      }
      
      // 将容器添加到待删除列表
      const existingContainerIndex = pendingChanges.value.containers.deleted.findIndex(
        c => c.container_id === container.id
      )
      if (existingContainerIndex === -1) {
        pendingChanges.value.containers.deleted.push({
          container_id: container.id,
          container_code: container.container_code,
          container_name: container.container_name,
          plan_id: container.plan_id
        })
      }
    }
    
    // 清空本地容器数据（UI更新）
    containers.value = []
    allMaterialAssignments.value = []
    selectedContainerId.value = ''
    selectedContainer.value = null
    containerMaterials.value = []
    
    // 重新构建树结构
    await buildContainerTreeData()
    
    ElMessage.success(`已标记删除所有 ${containerList.length} 个箱件（需要保存生效）`)
    
  } catch (error) {
    console.error('删除所有箱件失败:', error)
    ElMessage.error('删除所有箱件失败: ' + (error.message || '未知错误'))
  } finally {
    deletingAllContainers.value = false
  }
}

// 一键重新排列箱子序号
const renumberAllContainers = async () => {
  if (!containers.value || containers.value.length === 0) {
    ElMessage.warning('当前没有箱件可重新排号')
    return
  }

  // 检查是否为已发布方案并提示升版
  const canRenumber = await checkAndPromptUpgrade('重新排列箱子序号')
  if (!canRenumber) return

  // 确定有效的冻结设置
  let freezeEnabled = plan.value?.freeze_container_codes
  if (freezeEnabled === null || freezeEnabled === undefined) {
    // 继承全局设置 - 默认为true（冻结）
    try {
      const response = await settingsApi.getSettings('PACKING_PLAN_CONFIG')
      const freezeSetting = (response.data || []).find(s => s.key === 'freeze_published_container_codes')
      freezeEnabled = freezeSetting ? freezeSetting.value === 'true' : true
    } catch (error) {
      console.warn('获取全局冻结设置失败，使用默认值(冻结):', error)
      freezeEnabled = true
    }
  }

  // 确认重新排号
  let confirmMessage = `确定要重新排列所有箱件的序号吗？\n\n此操作将按照箱件前缀规则排序，并重新分配连续的序号。\n只会修改箱号，不会改变其他箱件信息。`
  if (freezeEnabled && plan.value?.published_at) {
    confirmMessage += `\n\n注意：当前已启用箱号冻结，来自已发布版本的箱件编号将保持不变，只有新增的箱件会重新编号。`
  }

  const confirmed = confirm(confirmMessage)
  if (!confirmed) {
    ElMessage.info('已取消重新排号操作')
    return
  }

  renumbering.value = true

  try {
    // 获取箱件前缀排序规则
    let prefixOrder = []
    try {
      const response = await containerPrefixApi.getContainerPrefixes()
      prefixOrder = (response.data || []).map(p => p.prefix)
    } catch (error) {
      console.warn('获取前缀排序规则失败，使用默认顺序:', error)
      // 使用默认前缀顺序
      prefixOrder = ['YMJ', 'ZJ', 'PTJ', 'BS', 'FS', 'WJ', 'GH', 'ZCX', 'RE', 'LCJ', 'JDH', 'YXT', 'SXT', 'QXT', 'QGD', 'QYM', 'LC']
    }

    // 区分冻结和非冻结的容器
    const frozenContainers = []  // 来自已发布版本的容器
    const unfrozenContainers = [] // 新建的容器（发布后新增的）

    // 方案的发布时间
    const planPublishedAt = plan.value?.published_at ? new Date(plan.value.published_at) : null

    containers.value.forEach(container => {
      // 判断是否为新建的容器（临时ID或在创建列表中）
      const isNewContainer = container.id?.toString().startsWith('temp_container_') ||
                             pendingChanges.value.containers.created.some(c => c.id === container.id)

      // 冻结条件：冻结设置启用 && 方案曾经发布过 && 容器在发布前就存在
      let shouldFreeze = false
      if (freezeEnabled && !isNewContainer && planPublishedAt && container.created_at) {
        const containerCreatedAt = new Date(container.created_at)
        shouldFreeze = containerCreatedAt <= planPublishedAt
      }

      if (shouldFreeze) {
        // 来自已发布版本的容器不变
        frozenContainers.push(container)
      } else {
        // 新增的容器可以重新编号
        unfrozenContainers.push(container)
      }
    })

    // 按箱号前缀分组（只处理非冻结的容器）
    const containersByPrefix = {}
    const frozenContainersByPrefix = {}

    // 先统计冻结容器的数量（用于计算总数）
    frozenContainers.forEach(container => {
      const match = container.container_code.match(/^([A-Z]+)-/)
      if (match) {
        const prefix = match[1]
        if (!frozenContainersByPrefix[prefix]) {
          frozenContainersByPrefix[prefix] = []
        }
        frozenContainersByPrefix[prefix].push(container)
      }
    })

    // 再处理非冻结容器
    unfrozenContainers.forEach(container => {
      const match = container.container_code.match(/^([A-Z]+)-/)
      if (match) {
        const prefix = match[1]
        if (!containersByPrefix[prefix]) {
          containersByPrefix[prefix] = []
        }
        containersByPrefix[prefix].push(container)
      }
    })

    let updatedCount = 0
    let allSortedContainers = []

    // 按前缀规则排序处理每个分组
    // 合并所有前缀（包括冻结和非冻结的）
    const allPrefixes = new Set([
      ...Object.keys(containersByPrefix),
      ...Object.keys(frozenContainersByPrefix)
    ])

    // 先按规则顺序处理，再处理不在规则中的
    const orderedPrefixes = [...prefixOrder.filter(p => allPrefixes.has(p))]
    const unusedPrefixes = [...allPrefixes].filter(p => !prefixOrder.includes(p)).sort()
    const finalPrefixOrder = [...orderedPrefixes, ...unusedPrefixes]

    finalPrefixOrder.forEach(prefix => {
      const frozenInPrefix = frozenContainersByPrefix[prefix] || []
      const unfrozenInPrefix = containersByPrefix[prefix] || []

      // 计算该前缀的总数（冻结 + 非冻结）
      const totalCountForPrefix = frozenInPrefix.length + unfrozenInPrefix.length

      // 先按原序号排序冻结的容器（它们保持原有编号）
      frozenInPrefix.sort((a, b) => {
        const aMatch = a.container_code.match(/-(\d+)\//)
        const bMatch = b.container_code.match(/-(\d+)\//)
        const aSeq = aMatch ? parseInt(aMatch[1]) : 0
        const bSeq = bMatch ? parseInt(bMatch[1]) : 0
        return aSeq - bSeq
      })

      // 获取冻结容器占用的序号
      const usedSequences = new Set()
      frozenInPrefix.forEach(container => {
        const match = container.container_code.match(/-(\d+)\//)
        if (match) {
          usedSequences.add(parseInt(match[1]))
        }
      })

      // 为非冻结容器分配未被占用的序号
      let nextAvailableSeq = 1
      unfrozenInPrefix.forEach(container => {
        // 找到下一个可用的序号
        while (usedSequences.has(nextAvailableSeq)) {
          nextAvailableSeq++
        }

        const newSequence = nextAvailableSeq.toString().padStart(2, '0')
        const totalPadded = totalCountForPrefix.toString().padStart(2, '0')

        // 解析原箱号格式，保持分箱信息不变
        const oldCode = container.container_code
        let newCode

        // 匹配各种格式：YMJ-01/10-1/2 或 YMJ-01/10
        const fullMatch = oldCode.match(/^([A-Z]+)-\d+\/\d+(-\d+\/\d+)?$/)
        if (fullMatch) {
          const subBoxPart = fullMatch[2] || '' // 分箱部分（可能为空）
          newCode = `${prefix}-${newSequence}/${totalPadded}${subBoxPart}`
        } else {
          // 如果格式不匹配，使用基本格式
          newCode = `${prefix}-${newSequence}/${totalPadded}`
        }

        // 如果箱号发生变化，添加到更新列表
        if (container.container_code !== newCode) {
          // 更新本地数据
          container.container_code = newCode

          // 检查是否是新建的容器
          const createIndex = pendingChanges.value.containers.created.findIndex(c => c.id === container.id)
          if (createIndex >= 0) {
            // 更新创建列表中的箱号
            pendingChanges.value.containers.created[createIndex].container_code = newCode
          } else {
            // 添加到更新列表
            const existingUpdateIndex = pendingChanges.value.containers.updated.findIndex(c => c.id === container.id)
            if (existingUpdateIndex >= 0) {
              pendingChanges.value.containers.updated[existingUpdateIndex] = {
                ...pendingChanges.value.containers.updated[existingUpdateIndex],
                container_code: newCode
              }
            } else {
              pendingChanges.value.containers.updated.push({
                id: container.id,
                container_code: newCode
              })
            }
          }

          updatedCount++
        }

        usedSequences.add(nextAvailableSeq)
        nextAvailableSeq++
      })

      // 更新冻结容器的总数部分（如果总数变化）
      frozenInPrefix.forEach(container => {
        const match = container.container_code.match(/^([A-Z]+)-(\d+)\/(\d+)(-\d+\/\d+)?$/)
        if (match) {
          const currentTotal = parseInt(match[3])
          if (currentTotal !== totalCountForPrefix) {
            const seq = match[2]
            const subBoxPart = match[4] || ''
            const totalPadded = totalCountForPrefix.toString().padStart(2, '0')
            const newCode = `${prefix}-${seq}/${totalPadded}${subBoxPart}`

            if (container.container_code !== newCode) {
              container.container_code = newCode

              const existingUpdateIndex = pendingChanges.value.containers.updated.findIndex(c => c.id === container.id)
              if (existingUpdateIndex >= 0) {
                pendingChanges.value.containers.updated[existingUpdateIndex] = {
                  ...pendingChanges.value.containers.updated[existingUpdateIndex],
                  container_code: newCode
                }
              } else {
                pendingChanges.value.containers.updated.push({
                  id: container.id,
                  container_code: newCode
                })
              }

              updatedCount++
            }
          }
        }
      })

      // 合并排序后的容器（冻结的在前，非冻结的在后）
      allSortedContainers.push(...frozenInPrefix, ...unfrozenInPrefix)
    })

    // 更新序号（所有容器都需要更新序号以保持顺序）
    let globalSequence = 1
    allSortedContainers.forEach(container => {
      container.sequence_number = globalSequence

      const existingUpdateIndex = pendingChanges.value.containers.updated.findIndex(c => c.id === container.id)
      const createIndex = pendingChanges.value.containers.created.findIndex(c => c.id === container.id)

      if (createIndex >= 0) {
        pendingChanges.value.containers.created[createIndex].sequence_number = globalSequence
      } else if (existingUpdateIndex >= 0) {
        pendingChanges.value.containers.updated[existingUpdateIndex].sequence_number = globalSequence
      } else {
        pendingChanges.value.containers.updated.push({
          id: container.id,
          sequence_number: globalSequence
        })
      }

      globalSequence++
    })

    // 更新本地容器数组顺序
    containers.value = allSortedContainers

    // 重新构建树结构以反映更改
    await nextTick()
    await buildContainerTreeData()

    if (updatedCount > 0) {
      const frozenMsg = freezeEnabled && frozenContainers.length > 0
        ? `（${frozenContainers.length} 个已冻结箱件编号保持不变）`
        : ''
      ElMessage.success(`成功重新排列 ${updatedCount} 个箱件${frozenMsg}（需要保存生效）`)
    } else {
      ElMessage.info('所有箱件序号已经符合规则，无需更改')
    }

  } catch (error) {
    console.error('重新排号失败:', error)
    ElMessage.error('重新排号失败: ' + (error.message || '未知错误'))
  } finally {
    renumbering.value = false
  }
}

const updateMaterialQuantity = async (assignment) => {
  // 检查是否为已发布方案并提示升版
  const canUpdate = await checkAndPromptUpgrade('修改物料数量')
  if (!canUpdate) return
  
  try {
    const assignmentId = assignment.assignment_id || assignment.id
    
    // 检查是否是新建的分配（临时ID）
    if (assignmentId.toString().startsWith('temp_assign_')) {
      
      // 更新暂存的创建列表中的数量
      const createIndex = pendingChanges.value.materialAssignments.created.findIndex(a => a.id === assignmentId)
      if (createIndex >= 0) {
        pendingChanges.value.materialAssignments.created[createIndex].packed_quantity = assignment.packed_quantity
      }
    } else {
      
      // 添加到暂存的更新列表
      const existingUpdateIndex = pendingChanges.value.materialAssignments.updated.findIndex(a => (a.assignment_id || a.id) === assignmentId)
      if (existingUpdateIndex >= 0) {
        pendingChanges.value.materialAssignments.updated[existingUpdateIndex].packed_quantity = assignment.packed_quantity
      } else {
        pendingChanges.value.materialAssignments.updated.push({
          assignment_id: assignmentId,
          id: assignmentId,
          packed_quantity: assignment.packed_quantity,
          ...assignment
        })
      }
    }
    
    // 标记刚保存状态为false
    justSaved.value = false
    
    // 实时更新树结构中的数量显示（仅本地更新）
    await buildContainerTreeData()
    
    // 更新左侧物料分配状态
    await loadPlanMaterials(planId.value)
    
  } catch (error) {
    ElMessage.error('暂存物料数量修改失败')
  }
}


const clearContainerMaterials = async () => {
  // 检查是否为已发布方案并提示升版
  const canClear = await checkAndPromptUpgrade('清空容器物料')
  if (!canClear) return
  
  if (!selectedContainer.value) {
    ElMessage.warning('请先选择要清空的容器')
    return
  }
  
  if (!selectedContainer.value.id) {
    ElMessage.error('容器ID无效，无法执行清空操作')
    return
  }
  
  try {
    
    // 暂时简化处理，直接使用原生confirm确保功能可用
    const confirmed = confirm(`确定要清空容器"${selectedContainer.value.container_code}"中的所有物料吗？`)
    if (!confirmed) {
      return
    }
    
    // 先加载当前容器的物料分配
    await loadContainerMaterials(selectedContainer.value.id)
    
    if (containerMaterials.value.length === 0) {
      ElMessage.info('容器中没有物料，无需清空')
      return
    }
    
    // 标记所有物料分配为待删除状态（不立即删除）
    
    const validAssignments = containerMaterials.value.filter(assignment => {
      if (!assignment) {
        return false
      }
      if (!assignment.id) {
        return false
      }
      return true
    })
    
    
    // 将所有物料分配添加到待删除列表
    validAssignments.forEach(assignment => {
      // 检查是否已在待删除列表中
      const existingIndex = pendingChanges.value.materialAssignments.deleted.findIndex(
        a => a.assignment_id === assignment.id
      )
      
      if (existingIndex === -1) {
        pendingChanges.value.materialAssignments.deleted.push({
          assignment_id: assignment.id,
          material_id: assignment.material_id,
          container_id: assignment.container_id,
          packed_quantity: assignment.packed_quantity
        })
      }
    })
    
    // 从本地数据中移除这些物料分配（UI更新）
    const containerIdToClean = selectedContainer.value.id
    allMaterialAssignments.value = allMaterialAssignments.value.filter(
      a => a.container_id !== containerIdToClean
    )
    
    // 重新构建树结构
    await buildContainerTreeData()
    
    // 清空当前容器的物料显示
    containerMaterials.value = []
    
    ElMessage.success(`容器"${selectedContainer.value.container_code}"已标记清空（需要保存生效）`)
  } catch (error) {
    if (error.response) {
      ElMessage.error('清空容器失败')
    }
    // 用户取消时不显示错误
  }
}

const showImportDialog = async () => {
  // 检查是否为已发布方案并提示升版
  const canImport = await checkAndPromptUpgrade('导入Excel')
  if (!canImport) return
  
  importDialogVisible.value = true
}

const handleFileChange = (file) => {
  // 处理文件选择
}

const beforeUpload = (file) => {
  const isExcel = file.type === 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' ||
                  file.type === 'application/vnd.ms-excel'
  if (!isExcel) {
    ElMessage.error('只能上传Excel文件!')
    return false
  }
  return true
}

const uploadFile = async () => {
  // 执行文件上传和导入
  uploading.value = true
  try {
    // 调用导入API
    importDialogVisible.value = false
    ElMessage.success('导入成功')
  } catch (error) {
    ElMessage.error('导入失败')
  } finally {
    uploading.value = false
  }
}



const getContainerNameByCode = (code) => {
  // 解析箱号格式: YMJ-01/10-1/2
  if (!code) return '箱件'
  
  // 前缀对应的中文名称
  const prefixNames = {
    'YMJ': '预埋件',
    'ZJ': '主机',
    'PTJ': '配套件',
    'BS': '备件',
    'FS': '工具',
    'WJ': '文件',
    'GH': '消耗材料',
    'ZCX': '主出线',
    'RE': '补发',
    'LCJ': '励磁机',
    'JDH': '集电环',
    'YXT': '油系统',
    'SXT': '水系统',
    'QXT': '氢系统',
    'QGD': '氢油水管道',
    'QYM': '氢油水预埋件',
    'LC': '励磁系统'
  }
  
  // 匹配新格式: YMJ-01/10-1/2
  const match = code.match(/^([A-Z]+)-(\d+)\/(\d+)(-(\d+)\/(\d+))?$/)
  if (match) {
    const [, prefix, bigBoxSeq] = match
    const prefixName = prefixNames[prefix] || prefix
    return `${prefixName}-${bigBoxSeq.padStart(2, '0')}`
  }
  
  // 如果不匹配新格式，尝试提取前缀
  const prefixMatch = code.match(/^([A-Z]+)-/)
  if (prefixMatch) {
    const prefix = prefixMatch[1]
    return prefixNames[prefix] || `${prefix}箱件`
  }
  
  return '箱件'
}

// 构建容器树形数据（包含物料）
const buildContainerTreeData = async () => {
  const treeData = []
  
  for (const container of containers.value) {
    // 获取容器的物料分配
    const assignments = allMaterialAssignments.value.filter(
      assignment => assignment.container_id === container.id
    )
    
    const materials = assignments.map(assignment => ({
      id: `material_${assignment.id}`,
      isContainer: false,
      material_code: assignment.material?.material_code || assignment.material_code,
      description: assignment.material?.description || assignment.description,
      packed_quantity: assignment.packed_quantity,
      weight: assignment.weight,
      assignment_id: assignment.id,
      container_id: container.id
    }))
    
    treeData.push({
      ...container,
      id: container.id,
      isContainer: true,
      materials: materials,
      hasMaterials: materials.length > 0
    })
  }
  
  containerTreeData.value = treeData
}

// 物料分配相关方法

// 物料行选中事件
const currentSelectedMaterial = ref(null)

// 物料多选功能
const onMaterialSelectionChange = (selection) => {
  multiSelectedMaterials.value = selection
  
  // 为每个选中的物料设置默认分配数量
  selectedMaterials.value = selection.map(material => ({
    ...material,
    assignQuantity: material.remaining_quantity || material.total_quantity || 1
  }))
}

// 物料行点击事件（空函数，保持兼容性）
const onMaterialRowClick = (row) => {
  // 不再需要处理点击事件
}

// 显示物料分配对话框
const showMaterialAssignmentDialog = async () => {
  if (selectedMaterials.value.length === 0) {
    ElMessage.warning('请先选择要分配的物料')
    return
  }
  
  // 检查是否为已发布方案并提示升版
  const canAssign = await checkAndPromptUpgrade('分配物料')
  if (!canAssign) return
  
  // 确保每个选中的物料都有分配数量
  selectedMaterials.value = selectedMaterials.value.map(material => ({
    ...material,
    assignQuantity: material.assignQuantity || material.remaining_quantity || material.total_quantity || 1
  }))
  
  showAssignmentDialog.value = true
}

// 过滤物料数据
const filteredMaterialData = computed(() => {
  let filtered = materialTreeData.value
  
  // 综合搜索
  if (materialFilters.search) {
    const searchTerm = materialFilters.search.toLowerCase()
    filtered = filtered.filter(item => {
      return (
        (item.component_drawing && item.component_drawing.toLowerCase().includes(searchTerm)) ||
        (item.part_drawing && item.part_drawing.toLowerCase().includes(searchTerm)) ||
        (item.description && item.description.toLowerCase().includes(searchTerm)) ||
        (item.material_code && item.material_code.toLowerCase().includes(searchTerm))
      )
    })
  }
  
  // 组件图号筛选
  if (materialFilters.componentDrawing) {
    const term = materialFilters.componentDrawing.toLowerCase()
    filtered = filtered.filter(item => 
      item.component_drawing && item.component_drawing.toLowerCase().includes(term)
    )
  }
  
  // 零件图号筛选
  if (materialFilters.partDrawing) {
    const term = materialFilters.partDrawing.toLowerCase()
    filtered = filtered.filter(item => 
      item.part_drawing && item.part_drawing.toLowerCase().includes(term)
    )
  }
  
  // 分配状态筛选
  if (materialFilters.allocationStatus) {
    filtered = filtered.filter(item => {
      const totalQuantity = item.total_quantity || 0
      const allocatedQuantity = item.allocated_quantity || 0
      
      switch (materialFilters.allocationStatus) {
        case 'unallocated':
          return allocatedQuantity === 0
        case 'partial':
          return allocatedQuantity > 0 && allocatedQuantity < totalQuantity
        case 'allocated':
          return allocatedQuantity >= totalQuantity && totalQuantity > 0
        default:
          return true
      }
    })
  }
  
  return filtered
})

// 根据分配状态设置行样式
const getMaterialRowClassName = ({ row }) => {
  const classes = []
  
  // 检查是否被选中（只使用唯一ID匹配）
  const isSelected = selectedMaterials.value.some(material => 
    material.id === row.id
  )
  
  if (isSelected) {
    classes.push('material-row-selected')
  }
  
  // 根据分配状态添加样式类
  if (row.total_quantity) {
    const totalQuantity = row.total_quantity || 0
    const allocatedQuantity = row.allocated_quantity || 0
    
    
    if (allocatedQuantity === 0) {
      classes.push('material-row-unallocated') // 未分配 - 鲜红色
    } else if (allocatedQuantity >= totalQuantity) {
      classes.push('material-row-allocated') // 已全部分配 - 鲜绿色
    } else {
      classes.push('material-row-partial') // 部分分配 - 鲜橙色
    }
  }
  
  return classes.join(' ')
}

// 根据项目物料导入状态设置行样式
const getProjectMaterialRowClassName = ({ row }) => {
  if (row.existsInPlan) {
    return 'project-material-exists'
  }
  return 'project-material-can-add'
}

// 根据容器选择状态设置行样式
const getContainerRowClassName = ({ row }) => {
  let classNames = []
  
  if (selectedContainer.value && selectedContainer.value.id === row.id) {
    classNames.push('container-selected')
  }
  
  // 添加新建和修改的视觉指示
  const containerId = row.id
  
  // 检查是否在暂存的创建列表中
  const isNewContainer = pendingChanges.value.containers.created.some(c => c.id === containerId || c.container_code === row.container_code)
  
  // 检查是否在暂存的更新列表中
  const isUpdatedContainer = pendingChanges.value.containers.updated.some(c => c.id === containerId)
  
  if (isNewContainer) {
    classNames.push('container-new')  // 新建容器
  } else if (isUpdatedContainer) {
    classNames.push('container-updated')  // 修改容器
  }
  
  return classNames.join(' ')
}

// 获取分配状态标签
const getAllocationStatusTag = (row) => {
  //   material_code: row.material_code,
  //   total_quantity: row.total_quantity,
  //   allocated_quantity: row.allocated_quantity,
  //   remaining_quantity: row.remaining_quantity
  // })
  
  // 只有当 total_quantity 为 undefined 或 null 时才返回无数据
  if (row.total_quantity === undefined || row.total_quantity === null) {
    return { type: 'info', color: '#909399', text: '无数据' }
  }
  
  const totalQuantity = Number(row.total_quantity) || 0
  const remainingQuantity = Number(row.remaining_quantity) || 0
  
  
  // 根据剩余数量判断分配状态
  if (remainingQuantity === 0 && totalQuantity > 0) {
    return { type: 'success', color: '#67c23a', text: '全部分配' }
  } else if (remainingQuantity === totalQuantity) {
    return { type: 'danger', color: '#f56c6c', text: '未分配' }
  } else if (remainingQuantity < totalQuantity && remainingQuantity > 0) {
    return { type: 'warning', color: '#e6a23c', text: '部分分配' }
  } else {
    return { type: 'info', color: '#909399', text: '无数据' }
  }
}

const assignMaterialsToContainer = async (materials, containerId, quantities) => {
  // 检查是否为已发布方案并提示升版
  const canAssign = await checkAndPromptUpgrade('分配物料到箱件')
  if (!canAssign) return
  
  try {
    const assignments = materials.map((material, index) => ({
      plan_id: parseInt(planId.value),
      material_id: parseInt(material.id),
      container_id: parseInt(containerId),
      packed_quantity: parseInt(quantities[index] || 1),
      planned_quantity: 0,
      actually_packed: 0,
      small_box_quantity: 0,
      material: material  // 保存完整的物料信息
    }))
    
    
    let successCount = 0
    let failureCount = 0
    
    for (const assignment of assignments) {
      try {
        // 生成临时ID
        const tempId = `temp_assign_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
        const assignmentWithId = { ...assignment, id: tempId }
        
        // 添加到暂存的创建列表（而不是直接调用API）
        pendingChanges.value.materialAssignments.created.push(assignmentWithId)
        
        // 添加到本地物料分配列表（用于显示）
        allMaterialAssignments.value.push({
          assignment_id: tempId,
          id: tempId,
          plan_id: assignment.plan_id,
          material_id: assignment.material_id,
          container_id: assignment.container_id,
          packed_quantity: assignment.packed_quantity,
          planned_quantity: assignment.planned_quantity,
          actually_packed: assignment.actually_packed,
          small_box_quantity: assignment.small_box_quantity,
          material: assignment.material,  // 包含完整物料信息
          material_code: assignment.material.material_code,
          description: assignment.material.description,
          isNew: true  // 标记为新建分配
        })
        
        successCount++
      } catch (error) {
        failureCount++
      }
    }
    
    
    if (successCount > 0) {
      
      // 标记有未保存更改
      hasUnsavedChanges.value = true
      justSaved.value = false
      
      
      // 重建树结构以显示新的分配
      await buildContainerTreeData()
      
      // 更新左侧物料分配状态
      await loadPlanMaterials(planId.value)
      
      if (failureCount > 0) {
        ElMessage.warning(`部分分配已暂存: ${successCount}个成功, ${failureCount}个失败`)
      } else {
        ElMessage.success(`${successCount}个物料分配已暂存`)
      }
    } else {
      ElMessage.error('所有物料分配都失败了')
    }
  } catch (error) {
    ElMessage.error('分配过程发生意外错误')
  } finally {
    // 确保分配完成后关闭加载状态
    loading.value = false
  }
}

// 显示部分删除对话框
const showPartialRemoveDialog = async (materialRow) => {
  // 检查是否为已发布方案并提示升版
  const canRemove = await checkAndPromptUpgrade('部分移除物料')
  if (!canRemove) return
  
  currentRemoveMaterial.value = materialRow
  removeQuantity.value = 1
  partialRemoveDialogVisible.value = true
}

// 确认部分删除
const confirmPartialRemove = async () => {
  if (!currentRemoveMaterial.value || !removeQuantity.value) {
    return
  }
  
  // 检查是否为已发布方案并提示升版
  const canRemove = await checkAndPromptUpgrade('确认部分移除物料')
  if (!canRemove) return
  
  try {
    const material = currentRemoveMaterial.value
    const deleteQuantity = removeQuantity.value
    const remainingQuantity = material.packed_quantity - deleteQuantity
    
    if (remainingQuantity <= 0) {
      // 如果删除后数量为0，直接删除整个分配记录
      await materialAssignmentApi.deleteMaterialAssignment(material.assignment_id)
      ElMessage.success('物料已完全移除')
    } else {
      // 如果还有剩余，更新分配数量
      await materialAssignmentApi.updateMaterialAssignment(material.assignment_id, {
        packed_quantity: remainingQuantity
      })
      ElMessage.success(`已删除 ${deleteQuantity} 个物料，剩余 ${remainingQuantity} 个`)
    }
    
    // 关闭对话框
    partialRemoveDialogVisible.value = false
    currentRemoveMaterial.value = null
    
    // 静默刷新数据
    await loadAllMaterialAssignments(planId.value)
    await loadPlanMaterials(planId.value)
    await buildContainerTreeData()
    
  } catch (error) {
    ElMessage.error('部分删除失败：' + (error.response?.data?.detail || error.message))
  }
}

const removeMaterialFromContainer = async (materialRow) => {
  // 检查是否为已发布方案并提示升版
  const canRemove = await checkAndPromptUpgrade('移除物料')
  if (!canRemove) return

  const assignmentId = materialRow.assignment_id || materialRow.id
  if (!assignmentId) {
    ElMessage.error('无法移除物料：缺少分配ID')
    return
  }

  try {
    // 使用 Element Plus 确认对话框
    await ElMessageBox.confirm(
      `确定要从容器中移除物料 "${materialRow.material_code || materialRow.description}" 吗？`,
      '移除物料确认',
      {
        confirmButtonText: '确定移除',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    // 检查是否是新建的分配（临时ID）
    if (assignmentId.toString().startsWith('temp_assign_')) {
      
      // 从暂存的创建列表中移除
      const createIndex = pendingChanges.value.materialAssignments.created.findIndex(a => a.id === assignmentId)
      if (createIndex >= 0) {
        pendingChanges.value.materialAssignments.created.splice(createIndex, 1)
      }
      
      // 从本地分配列表中移除
      const localIndex = allMaterialAssignments.value.findIndex(a => (a.assignment_id || a.id) === assignmentId)
      if (localIndex >= 0) {
        allMaterialAssignments.value.splice(localIndex, 1)
      }
      
      ElMessage.success('物料分配已移除（暂存状态）')
    } else {
      
      // 添加到暂存的删除列表
      const assignmentToDelete = allMaterialAssignments.value.find(a => (a.assignment_id || a.id) === assignmentId)
      if (assignmentToDelete) {
        pendingChanges.value.materialAssignments.deleted.push({
          id: assignmentId,
          assignment_id: assignmentId,
          ...assignmentToDelete
        })
        
        // 从本地分配列表中移除（用于显示）
        const localIndex = allMaterialAssignments.value.findIndex(a => (a.assignment_id || a.id) === assignmentId)
        if (localIndex >= 0) {
          allMaterialAssignments.value.splice(localIndex, 1)
        }
      }
      
      ElMessage.success('物料分配移除已暂存')
    }
    
    // 标记刚保存状态为false
    justSaved.value = false
    
    await buildContainerTreeData()
    
    // 更新左侧物料分配状态
    await loadPlanMaterials(planId.value)
    
    // 重新加载容器物料
    if (selectedContainerId.value) {
      loadContainerMaterialsFromLocal(selectedContainerId.value)
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('移除物料失败：' + (error.response?.data?.detail || error.message))
    }
  }
}

const clearContainerAssignments = async () => {
  // 检查是否为已发布方案并提示升版
  const canClear = await checkAndPromptUpgrade('清空箱件分配')
  if (!canClear) return

  if (!selectedContainer.value) {
    ElMessage.warning('请先选择要清空的箱件')
    return
  }

  try {
    // 使用 Element Plus 确认对话框
    await ElMessageBox.confirm(
      '确定要清空此箱件的所有物料吗？此操作将移除该箱件中的所有物料分配。',
      '清空箱件确认',
      {
        confirmButtonText: '确定清空',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    const assignments = allMaterialAssignments.value.filter(
      assignment => assignment.container_id === selectedContainer.value.id
    )
    
    
    for (const assignment of assignments) {
      await materialAssignmentApi.deleteMaterialAssignment(assignment.id)
    }
    
    await loadAllMaterialAssignments(planId.value)
    await loadPlanMaterials(planId.value)
    await buildContainerTreeData()
    ElMessage.success('箱件清空成功')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('清空箱件失败：' + (error.response?.data?.detail || error.message))
    }
  }
}

const confirmAssignment = async () => {
  if (selectedMaterials.value.length === 0 || !selectedContainer.value) {
    ElMessage.warning('请选择物料和目标箱件')
    return
  }
  
  // 检查是否为已发布方案并提示升版
  const canConfirm = await checkAndPromptUpgrade('确认物料分配')
  if (!canConfirm) return
  
  // 添加加载状态防止重复提交
  if (loading.value) return
  
  try {
    const quantities = selectedMaterials.value.map(m => m.assignQuantity || m.remaining_quantity || m.total_quantity || 1)
    
    await assignMaterialsToContainer(selectedMaterials.value, selectedContainer.value.id, quantities)
    
    // 清空选择
    selectedMaterials.value = []
    showAssignmentDialog.value = false
  } catch (error) {
    ElMessage.error(`分配失败: ${error.response?.data?.detail || error.message}`)
  }
}


// 保存装箱方案 - 提交所有暂存的修改
const savePlan = async () => {
  if (!plan.value) {
    ElMessage.error('没有找到装箱方案')
    return false
  }
  
  saving.value = true
  try {
    
    let successCount = 0
    let totalOperations = 0
    
    // 统计总操作数
    totalOperations += pendingChanges.value.containers.created.length
    totalOperations += pendingChanges.value.containers.updated.length
    totalOperations += pendingChanges.value.containers.deleted.length
    totalOperations += pendingChanges.value.materialAssignments.created.length
    totalOperations += pendingChanges.value.materialAssignments.updated.length
    totalOperations += pendingChanges.value.materialAssignments.deleted.length
    
    if (totalOperations === 0) {
      ElMessage.info('没有需要保存的修改')
      return true
    }
    
    // 1. 处理容器删除
    for (const container of pendingChanges.value.containers.deleted) {
      try {
        await containerApi.deleteContainer(container.id)
        successCount++
      } catch (error) {
      }
    }
    
    // 2. 处理容器创建
    for (const containerData of pendingChanges.value.containers.created) {
      try {
        const response = await containerApi.createContainer(containerData)
        successCount++
        
        // 更新本地数据中的ID
        const localContainer = containers.value.find(c => c.container_code === containerData.container_code)
        if (localContainer && response.data) {
          localContainer.id = response.data.id
        }
      } catch (error) {
      }
    }
    
    // 3. 处理容器更新 - 使用批量API
    if (pendingChanges.value.containers.updated.length > 0) {
      try {
        await containerApi.batchUpdateContainers(pendingChanges.value.containers.updated)
        successCount += pendingChanges.value.containers.updated.length
      } catch (error) {
        console.error('批量更新容器失败:', error)
      }
    }
    
    // 4. 处理物料分配删除
    for (const assignment of pendingChanges.value.materialAssignments.deleted) {
      try {
        await materialAssignmentApi.deleteMaterialAssignment(assignment.assignment_id)
        successCount++
      } catch (error) {
      }
    }
    
    // 5. 处理物料分配创建
    for (const assignmentData of pendingChanges.value.materialAssignments.created) {
      try {
        // 创建时需要移除临时ID，使用真实的容器ID
        const realContainerId = containers.value.find(c => 
          c.container_code === assignmentData.container_code || 
          c.id === assignmentData.container_id
        )?.id
        
        if (!realContainerId) {
          continue
        }
        
        const createData = {
          plan_id: assignmentData.plan_id,
          container_id: realContainerId,
          material_id: assignmentData.material_id,
          packed_quantity: assignmentData.packed_quantity
        }
        
        const response = await materialAssignmentApi.createMaterialAssignment(createData)
        successCount++
        
        // 更新本地数据中的ID
        const localAssignment = allMaterialAssignments.value.find(a => a.id === assignmentData.id)
        if (localAssignment && response.data) {
          localAssignment.assignment_id = response.data.id
          localAssignment.id = response.data.id
        }
      } catch (error) {
      }
    }
    
    // 6. 处理物料分配更新
    for (const assignmentData of pendingChanges.value.materialAssignments.updated) {
      try {
        await materialAssignmentApi.updateMaterialAssignment(assignmentData.assignment_id, assignmentData)
        successCount++
      } catch (error) {
      }
    }
    
    // 清空暂存的修改
    pendingChanges.value = {
      containers: { created: [], updated: [], deleted: [] },
      materialAssignments: { created: [], updated: [], deleted: [] }
    }
    
    // 更新原始数据备份
    originalData.value.containers = JSON.parse(JSON.stringify(containers.value))
    originalData.value.materialAssignments = JSON.parse(JSON.stringify(allMaterialAssignments.value))
    
    // 清除未保存更改标记
    // hasUnsavedChanges 现在是计算属性，不需要手动设置
    justSaved.value = true
    hasEverSaved.value = true
    
    // 3秒后清除"已保存"状态
    setTimeout(() => {
      justSaved.value = false
    }, 3000)
    
    if (successCount === totalOperations) {
      ElMessage.success(`装箱方案已保存，成功处理 ${successCount} 项修改`)
    } else {
      ElMessage.warning(`部分保存成功：${successCount}/${totalOperations} 项修改已保存`)
    }
    
    // Issue #1 Fix: 移除重新加载逻辑,避免覆盖刚保存的容器序号
    // 前端已经维护了正确的状态(包括sequence_number),不需要重新从后端加载
    // 重新加载会导致容器按数据库默认顺序排列,丢失刚保存的sequence_number顺序
    // if (successCount > 0) {
    //   await loadContainers(planId.value)
    //   await loadPlanMaterials(planId.value)
    // }

    // 通知父窗口刷新装箱方案列表（如果有容器或物料分配的修改）
    if (successCount > 0 && window.parent && window.parent !== window) {
      try {
        window.parent.postMessage({
          type: 'PLAN_EDITOR_DATA_UPDATED',
          planId: plan.value.id,
          updatedCount: successCount,
          totalChanges: totalOperations
        }, '*')
      } catch (error) {
        console.warn('无法通知父窗口:', error)
      }
    }

    return successCount > 0
  } catch (error) {
    ElMessage.error('保存装箱方案失败')
    return false
  } finally {
    saving.value = false
  }
}

// 计算待保存修改的总数
const getTotalPendingChanges = () => {
  let total = 0
  total += pendingChanges.value.containers.created.length
  total += pendingChanges.value.containers.updated.length
  total += pendingChanges.value.containers.deleted.length
  total += pendingChanges.value.materialAssignments.created.length
  total += pendingChanges.value.materialAssignments.updated.length
  total += pendingChanges.value.materialAssignments.deleted.length
  return total
}

// 获取容器物料分配行的CSS类名
const getContainerMaterialRowClassName = ({ row }) => {
  let classNames = []
  
  const assignmentId = row.assignment_id || row.id
  
  if (assignmentId && assignmentId.toString().startsWith('temp_assign_')) {
    classNames.push('material-assignment-new')  // 新建分配
  } else {
    // 检查是否在更新列表中
    const isUpdated = pendingChanges.value.materialAssignments.updated.some(a => 
      (a.assignment_id || a.id) === assignmentId
    )
    if (isUpdated) {
      classNames.push('material-assignment-updated')  // 修改分配
    }
  }
  
  return classNames.join(' ')
}

// 从本地数据加载容器物料（不从后端加载）
const loadContainerMaterialsFromLocal = (containerId) => {
  
  // 过滤出该容器的物料分配
  const containerAssignments = allMaterialAssignments.value.filter(assignment => {
    return assignment.container_id === containerId
  })
  
  containerMaterials.value = containerAssignments
}

// 废弃所有修改，恢复原始数据
const discardChanges = async () => {
  
  // 恢复容器数据
  containers.value = JSON.parse(JSON.stringify(originalData.value.containers))
  
  // 恢复物料分配数据
  allMaterialAssignments.value = JSON.parse(JSON.stringify(originalData.value.materialAssignments))
  
  // 清空暂存的修改
  pendingChanges.value = {
    containers: { created: [], updated: [], deleted: [] },
    materialAssignments: { created: [], updated: [], deleted: [] }
  }
  
  // 重置状态
  justSaved.value = false
  
  // 重新构建容器树和物料数据
  await buildContainerTreeData()
  
  // 清空当前选中的容器物料
  containerMaterials.value = []
  selectedContainerId.value = ''
  selectedContainer.value = null
  
  ElMessage.warning('所有修改已废弃，数据已恢复到上次保存的状态')
}

// 导出装箱方案
const exportPlan = async () => {
  if (!plan.value) {
    ElMessage.error('没有找到装箱方案')
    return
  }
  
  // 检查方案是否已发布
  if (plan.value.status !== 'published') {
    const confirmed = await ElMessageBox.confirm(
      '只能导出已发布的装箱方案。当前方案尚未发布，是否先发布方案？',
      '确认发布',
      {
        confirmButtonText: '发布并导出',
        cancelButtonText: '取消',
        type: 'warning',
      }
    ).catch(() => false)

    if (confirmed) {
      // 显示 Changelog 预览对话框，让用户查看变更后再确认发布
      // 设置回调，发布成功后继续导出流程
      pendingPublishCallback.value = async () => {
        // 发布成功后继续执行导出流程的剩余部分
        await continueExport()
      }
      changelogPreviewDialogVisible.value = true
      return // 等待用户在预览对话框中确认
    } else {
      ElMessage.info('已取消导出')
      return
    }
  }

  // 继续执行导出流程
  await continueExport()
}

// 继续执行导出流程（发布检查后）
const continueExport = async () => {
  // 导出前先提示用户保存
  if (hasUnsavedChanges.value || !hasEverSaved.value) {
    const confirmed = await ElMessageBox.confirm(
      '导出前需要先保存装箱方案，是否继续？',
      '确认保存',
      {
        confirmButtonText: '保存并导出',
        cancelButtonText: '取消',
        type: 'warning',
      }
    ).catch(() => false)
    
    if (confirmed) {
      // 先保存方案
      const saveSuccess = await savePlan()
      if (!saveSuccess) {
        ElMessage.error('保存失败，无法导出')
        return
      }
    } else {
      ElMessage.info('已取消导出')
      return
    }
  }
  
  // 打开导出对话框
  exportDialogVisible.value = true
}

// 处理导出成功
const handleExportSuccess = () => {
  // 导出对话框会自动关闭，这里不需要额外处理
  // 可以在这里添加其他成功后的处理逻辑，如统计等
}

const closePlanEditor = async () => {
  
  // 检查是否有未保存的更改或从未保存过
  const pendingCount = getTotalPendingChanges()
  
  if (pendingCount > 0 || !hasEverSaved.value) {
    
    let message = ''
    if (!hasEverSaved.value) {
      message = `您还未手动保存过装箱方案，当前有 ${pendingCount} 项修改，关闭后所有更改将丢失！是否要先保存？`
    } else if (pendingCount > 0) {
      message = `当前有 ${pendingCount} 项未保存的更改，关闭后这些更改将丢失！是否要先保存？`
    }
    
    
    // 使用原生confirm确保对话框能够显示（临时解决方案）
    const userChoice = confirm(`${message}\n\n点击"确定"=先保存再关闭\n点击"取消"=不保存直接关闭`)
    
    if (userChoice) {
      // 用户选择保存
      const saveSuccess = await savePlan()
      if (!saveSuccess) {
        ElMessage.error('保存失败，无法关闭')
        return
      }
      ElMessage.success('保存成功，正在关闭...')
    } else {
      // 用户选择不保存直接关闭，再次确认
      const finalConfirm = confirm('确定要废弃所有修改吗？此操作无法撤销！\n\n点击"确定"=废弃修改并关闭\n点击"取消"=取消关闭操作')
      
      if (!finalConfirm) {
        ElMessage.info('已取消关闭')
        return
      }
      // 废弃所有修改
      discardChanges()
    }
  }
  
  
  // 关闭装箱方案编辑器
  if (isPopupMode.value) {
    // 如果是弹窗模式，通知父窗口关闭
    window.parent.postMessage({ type: 'closePlanEditor' }, '*')
    // 也可以直接关闭当前窗口
    if (window.opener) {
      window.close()
    }
  } else {
    // 如果不是弹窗模式，返回列表页
    ElMessage.success('正在关闭编辑器...')
    await router.push('/packing-plans')
  }
}

// 升版相关方法
const showUpgradeDialog = () => {
  upgradeForm.upgradeRemark = ''
  upgradeDialogVisible.value = true
}

const getNextVersion = (currentVersion) => {
  
  if (!currentVersion) {
    return '01'
  }
  
  // 移除可能的 'v' 前缀
  const cleanVersion = currentVersion.toString().replace(/^v/, '')
  
  // 尝试解析为数字
  const versionNum = parseInt(cleanVersion) || 0
  const nextVersion = (versionNum + 1).toString().padStart(2, '0')
  
  return nextVersion
}

const confirmUpgrade = async () => {
  try {
    // 验证表单
    const valid = await upgradeFormRef.value.validate()
    if (!valid) return
    
    upgrading.value = true
    
    // 调用升版API
    const upgradeData = {
      planId: planId.value,
      upgradeRemark: upgradeForm.upgradeRemark,
      newVersion: getNextVersion(plan.value.version)
    }
    
    
    // 调用实际的升版API
    let response
    try {
      response = await packingPlanApi.upgradePlan(planId.value, {
        remark: upgradeForm.upgradeRemark
      })
      
      console.log('Upgrade API Response:', response)
      
      // 更新本地数据
      if (response.data) {
        plan.value = { ...plan.value, ...response.data }
      } else {
        // 如果API没有返回新数据，手动更新
        plan.value.version = getNextVersion(plan.value.version)
        plan.value.upgrade_remark = upgradeForm.upgradeRemark
      }
    } catch (apiError) {
      throw apiError // 重新抛出错误以触发catch块
    }
    
    ElMessage.success('装箱方案升版成功')
    upgradeDialogVisible.value = false
    
    // 升版成功后跳转到新版本的编辑页面
    if (response.data && response.data.plan_id) {
      // 使用返回的新方案ID
      const newPlanId = response.data.plan_id
      const editUrl = `/popup/packing-plans/${newPlanId}/edit`
      console.log('Opening new plan in edit mode:', editUrl)
      
      // 关闭当前窗口（如果是弹出窗口）
      if (window.opener) {
        window.close()
      }
      
      // 打开新的编辑窗口
      window.open(editUrl, '_blank')
    } else if (response.data && response.data.id) {
      // 使用返回的方案ID（可能是同一个ID但新版本）
      const newPlanId = response.data.id
      const editUrl = `/popup/packing-plans/${newPlanId}/edit`
      console.log('Opening updated plan in edit mode:', editUrl)
      
      // 关闭当前窗口（如果是弹出窗口）
      if (window.opener) {
        window.close()
      }
      
      // 打开新的编辑窗口
      window.open(editUrl, '_blank')
    } else {
      // 如果没有返回新方案ID，尝试重新加载为编辑模式
      console.log('No plan ID returned, redirecting to edit mode')
      const editUrl = `/popup/packing-plans/${planId.value}/edit`
      
      // 关闭当前窗口（如果是弹出窗口）
      if (window.opener) {
        window.close()
      }
      
      // 打开编辑窗口
      window.open(editUrl, '_blank')
    }
    
  } catch (error) {
    
    let errorMessage = '升版失败'
    if (error.response?.status === 400) {
      // 400错误通常是状态不符合要求，显示详细信息
      const detail = error.response.data?.detail || '升版请求无效'
      errorMessage = `${detail}
      
当前方案状态: ${plan.value?.status || '未知'}
期望状态: published

如果方案未发布，请先发布方案后再升版。`
      
      console.error('Upgrade 400 Error Details:', {
        planId: planId.value,
        currentStatus: plan.value?.status,
        expectedStatus: 'published',
        errorDetail: detail,
        planData: plan.value
      })
    } else if (error.response?.status === 403) {
      errorMessage = '没有权限升级此装箱方案'
    } else if (error.response?.status === 500) {
      errorMessage = '服务器内部错误，请联系管理员'
    } else {
      errorMessage = error.response?.data?.detail || error.message || '升版失败'
    }
    
    ElMessage.error(errorMessage)
  } finally {
    upgrading.value = false
  }
}

// 变更历史相关方法
const showChangeHistory = () => {
  changeHistoryDialogVisible.value = true
  // 可选：刷新数据
  setTimeout(() => {
    changeHistoryRef.value?.loadChanges()
  }, 100)
}

// Changelog预览确认发布
const handlePublishConfirm = async (changelog) => {
  // 用户确认发布
  try {
    await packingPlanApi.publishPackingPlan(plan.value.id)
    ElMessage.success('方案发布成功')
    changelogPreviewDialogVisible.value = false

    // 重新加载方案信息
    await loadPlan(planId.value)

    // 如果有待执行的回调（如继续导出），执行它
    if (pendingPublishCallback.value) {
      await pendingPublishCallback.value()
      pendingPublishCallback.value = null
    }
  } catch (error) {
    console.error('发布方案失败:', error)
    ElMessage.error('发布方案失败: ' + (error.response?.data?.detail || error.message))
  }
}

// 检查是否为已发布方案并提示升版
const checkAndPromptUpgrade = async (actionName = '编辑') => {
  if (!plan.value) return false
  
  // 如果方案已发布，提示用户升版
  if (plan.value.status === 'published') {
    try {
      await ElMessageBox.confirm(
        `当前装箱方案已发布，无法直接${actionName}。是否升级到新版本进行编辑？`,
        '方案已发布',
        {
          confirmButtonText: '升级编辑',
          cancelButtonText: '取消',
          type: 'warning',
          customClass: 'upgrade-prompt-msgbox'
        }
      )
      
      // 用户确认升版，显示升版对话框
      showUpgradeDialog()
      return false // 阻止当前操作
    } catch (error) {
      // 用户取消升版
      return false
    }
  }
  
  // 方案未发布，允许编辑
  return true
}

// 新增重新加载容器和物料数据的方法
const refreshContainers = async () => {
  try {
    loading.value = true
    // 同时刷新装箱方案的物料和容器数据
    await Promise.all([
      loadPlanMaterials(planId.value),
      loadContainers(planId.value)
    ])
    ElMessage.success('数据刷新成功')
  } catch (error) {
    ElMessage.error('刷新数据失败')
  } finally {
    loading.value = false
  }
}

// 全部展开容器
const expandAllContainers = () => {
  if (containerTableRef.value) {
    containerTreeData.value.forEach(container => {
      if (container.isContainer && container.materials && container.materials.length > 0) {
        containerTableRef.value.toggleRowExpansion(container, true)
      }
    })
    ElMessage.success('已展开所有容器')
  }
}

// 全部折叠容器
const collapseAllContainers = () => {
  if (containerTableRef.value) {
    containerTreeData.value.forEach(container => {
      if (container.isContainer) {
        containerTableRef.value.toggleRowExpansion(container, false)
      }
    })
    ElMessage.success('已折叠所有容器')
  }
}

const handleRetry = async () => {
  error.value = ''
  loading.value = true
  try {
    await loadProjects()
    if (planId.value) {
      await loadPlan()
    }
  } catch (err) {
    error.value = err.message || '页面初始化失败'
    ElMessage.error('页面初始化失败: ' + (err.message || '未知错误'))
  } finally {
    loading.value = false
  }
}

// 右键菜单相关函数
const handleRowContextMenu = (row, column, event) => {
  if (!row || !row.isContainer) {
    return // 只对箱件行显示右键菜单
  }
  
  event.preventDefault()
  event.stopPropagation()
  
  // 先隐藏已存在的菜单
  if (showContextMenu.value) {
    hideContextMenu()
  }
  
  // 检查并隐藏可能干扰的overlay元素
  const overlays = document.querySelectorAll('.el-overlay')
  if (overlays.length > 0) {
  }
  
  // 右键点击时自动选中当前箱件
  selectedContainer.value = row
  selectedContainerId.value = row.id
  loadContainerMaterials(row.id)
  
  currentContextRow.value = row
  
  // 获取视口大小
  const viewportWidth = window.innerWidth
  const viewportHeight = window.innerHeight
  const menuWidth = 200
  const menuHeight = 120
  
  // 计算菜单位置，确保不超出视口
  let x = event.clientX
  let y = event.clientY
  
  if (x + menuWidth > viewportWidth) {
    x = viewportWidth - menuWidth - 10
  }
  
  if (y + menuHeight > viewportHeight) {
    y = viewportHeight - menuHeight - 10
  }
  
  contextMenuPosition.value = { x, y }
  
  // 使用 nextTick 确保 DOM 更新后再显示菜单
  nextTick(() => {
    showContextMenu.value = true
    
    // 验证菜单DOM元素是否创建
    setTimeout(() => {
      const menuEl = document.querySelector('.context-menu')
      if (menuEl) {
        // Context menu is visible
      } else {
        // Context menu is not found
      }
    }, 10)
    
    // 添加点击事件监听器来隐藏菜单
    document.addEventListener('click', hideContextMenu)
    document.addEventListener('contextmenu', hideContextMenu)
  })
}

const hideContextMenu = () => {
  showContextMenu.value = false
  currentContextRow.value = null
  
  // 移除事件监听器
  document.removeEventListener('click', hideContextMenu)
  document.removeEventListener('contextmenu', hideContextMenu)
}

const handleContextMenuCommand = (command) => {
  
  if (!currentContextRow.value) {
    hideContextMenu()
    return
  }
  
  // 保存当前行的引用，避免在隐藏菜单时丢失
  const targetRow = currentContextRow.value
  
  hideContextMenu() // 先隐藏菜单
  
  // 再次检查目标行是否有效
  if (!targetRow || !targetRow.id) {
    ElMessage.error('操作目标无效，请重新选择')
    return
  }
  
  
  switch (command) {
    case 'edit':
      editContainer(targetRow)
      break
    case 'clearMaterials':
      // 设置当前容器为选中状态，然后调用清空功能
      selectedContainer.value = targetRow
      selectedContainerId.value = targetRow.id
      clearContainerMaterials()
      break
    case 'delete':
      deleteContainer(targetRow)
      break
    default:
  }
}

// 获取物料编号的函数
const getMaterialCode = (row) => {
  if (row.material_code) return row.material_code
  if (row.material?.material_code) return row.material.material_code
  if (row.material_id) {
    // 从materialTreeData中查找
    const material = materialTreeData.value.find(m => m.id === row.material_id)
    if (material) return material.material_code
  }
  return '-'
}

// 获取物料描述的函数
const getMaterialDescription = (row) => {
  if (row.description) return row.description
  if (row.material?.description) return row.material.description
  if (row.material_id) {
    // 从materialTreeData中查找
    const material = materialTreeData.value.find(m => m.id === row.material_id)
    if (material) return material.description
  }
  return '-'
}

// 添加物料相关函数
const showAddMaterialDialog = async () => {
  // 检查是否为已发布方案并提示升版
  const canAdd = await checkAndPromptUpgrade('添加物料')
  if (!canAdd) return
  
  try {
    // 加载项目的所有物料
    if (plan.value?.project_id) {
      const projectMaterialsData = await loadMaterials(plan.value.project_id)
      projectMaterials.value = projectMaterialsData
      // 重置筛选器为默认值
      projectMaterialFilter.value = 'all'
      showAddMaterialDialogRef.value = true
    } else {
      ElMessage.error('无法获取项目信息')
    }
  } catch (error) {
    ElMessage.error('加载项目物料失败')
  }
}

const onProjectMaterialSelectionChange = (selection) => {
  selectedProjectMaterials.value = selection
}

const confirmAddMaterials = async () => {
  if (selectedProjectMaterials.value.length === 0) return

  // 检查是否为已发布方案并提示升版
  const canAdd = await checkAndPromptUpgrade('确认添加物料')
  if (!canAdd) return

  try {
    // 为每个选中的物料创建物料分配记录（分配数量为0，等待用户分配到具体容器）
    const assignmentPromises = selectedProjectMaterials.value.map(material => {
      return materialAssignmentApi.createMaterialAssignment({
        plan_id: planId.value,
        material_id: material.id,
        packed_quantity: 0, // 初始分配数量为0
        container_id: null // 暂未分配到具体容器
      })
    })

    await Promise.all(assignmentPromises)

    // 重新加载装箱方案的物料数据
    await loadPlanMaterials(planId.value)

    ElMessage.success(`成功添加 ${selectedProjectMaterials.value.length} 项物料到装箱方案`)
    showAddMaterialDialogRef.value = false
    selectedProjectMaterials.value = []
  } catch (error) {
    ElMessage.error('添加物料失败')
  }
}

// 处理物料导入命令
const handleMaterialImportCommand = (command) => {
  if (command === 'fromProject') {
    // 方法1：从项目物料选择
    showAddMaterialDialog()
  } else if (command === 'fromExcel') {
    // 方法2：从Excel导入
    showExcelImportMaterialDialog()
  }
}

// 显示Excel导入物料对话框
const showExcelImportMaterialDialog = async () => {
  // 检查是否为已发布方案并提示升版
  const canImport = await checkAndPromptUpgrade('从Excel导入物料')
  if (!canImport) return

  excelImportFile.value = null
  excelImportDialogVisible.value = true
}

// 处理Excel文件选择
const handleExcelFileChange = (file) => {
  excelImportFile.value = file
  return false // 阻止自动上传
}

// 确认导入Excel物料
const confirmExcelImportMaterials = async () => {
  if (!excelImportFile.value) {
    ElMessage.warning('请选择要导入的Excel文件')
    return
  }

  if (!plan.value?.project_id) {
    ElMessage.error('无法获取项目信息')
    return
  }

  excelImporting.value = true

  try {
    const formData = new FormData()
    formData.append('file', excelImportFile.value.raw)
    formData.append('project_id', plan.value.project_id) // 强制使用当前方案的项目ID

    const response = await fetch('/api/upload/materials/import', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('access_token')}`
      },
      body: formData
    })

    if (!response.ok) {
      const error = await response.json()
      throw new Error(error.detail || '导入失败')
    }

    const result = await response.json()

    // 显示导入结果
    if (result.failed > 0) {
      ElMessage.warning(`导入完成：成功 ${result.success} 条，失败 ${result.failed} 条`)
      if (result.errors && result.errors.length > 0) {
        console.error('导入错误:', result.errors)
      }
    } else {
      ElMessage.success(`成功导入 ${result.success} 条物料`)
    }

    // 为导入的物料创建未分配的分配记录
    // 重新加载装箱方案的物料数据
    await loadPlanMaterials(planId.value)

    excelImportDialogVisible.value = false
    excelImportFile.value = null
  } catch (error) {
    console.error('Excel导入失败:', error)
    ElMessage.error(`导入失败: ${error.message}`)
  } finally {
    excelImporting.value = false
  }
}

// 关闭窗口
const closeWindow = () => {
  // 检查是否在新窗口中打开
  if (window.opener) {
    window.close()
  } else {
    // 如果不是在新窗口中，则返回装箱方案列表
    router.push('/packing-plans')
  }
}








// 生命周期
// 添加浏览器级别的关闭提示
const handleBeforeUnload = (event) => {
  const pendingCount = getTotalPendingChanges()
  if (pendingCount > 0 || (!hasEverSaved.value && hasUnsavedChanges.value)) {
    const message = '您有未保存的更改，确定要离开此页面吗？'
    event.preventDefault()
    event.returnValue = message
    return message
  }
}

// 处理来自Detail页面的容器数据更新消息
const handleContainerUpdate = (event) => {
  if (event.data.type === 'CONTAINER_DATA_UPDATED' && event.data.planId === planId.value) {
    // 刷新容器数据
    refreshContainers()
  }
}

onMounted(async () => {
  console.log('[PlanEditor] Component mounted - freeze feature v2')
  loading.value = true
  error.value = ''
  try {

    // 添加浏览器级别的关闭提示
    window.addEventListener('beforeunload', handleBeforeUnload)

    // 监听来自Detail页面的容器数据更新消息
    window.addEventListener('message', handleContainerUpdate)

    // 加载当前用户信息
    await loadCurrentUser()
    await loadProjects()
    await loadPackagingOptions()
    await loadGlobalFreezeSettings()  // 加载全局冻结设置
    console.log('[PlanEditor] Global freeze default loaded:', globalFreezeDefault.value)
    if (planId.value) {
      await loadPlan()
      console.log('[PlanEditor] Plan loaded, freeze_container_codes:', plan.value?.freeze_container_codes)
      console.log('[PlanEditor] effectiveFreezeValue:', effectiveFreezeValue.value)
    }

    // 初始化保存状态 - 对于已存在的方案，假设之前已经保存过
    // 对于新方案，hasEverSaved保持为false
    if (plan.value && plan.value.id) {
      hasEverSaved.value = true  // 已存在的方案认为已保存过
    }

    // 备份原始数据
    originalData.value.containers = JSON.parse(JSON.stringify(containers.value))
    originalData.value.materialAssignments = JSON.parse(JSON.stringify(allMaterialAssignments.value))

    // 设置只读模式提示框自动关闭（10秒后）
    if (isReadonlyMode.value) {
      setTimeout(() => {
        showPublishedAlert.value = false
        showReadonlyAlert.value = false
      }, 10000) // 10秒后自动关闭
    }

    // 加载自动保存设置并启动定时器（仅非只读模式）
    if (!isReadonlyMode.value) {
      await loadAutoSaveSettings()
      startAutoSaveTimer()
      console.log('[AutoSave] Initialized with interval:', autoSaveInterval.value, 'minutes')
    }

  } catch (err) {
    error.value = err.message || '页面初始化失败'
    ElMessage.error('页面初始化失败: ' + (err.message || '未知错误'))
  } finally {
    loading.value = false
  }
})

// 组件销毁时清理事件监听器
onUnmounted(() => {
  hideContextMenu()
  // 清理浏览器级别的关闭提示
  window.removeEventListener('beforeunload', handleBeforeUnload)
  // 清理容器更新消息监听器
  window.removeEventListener('message', handleContainerUpdate)
  // 停止自动保存定时器
  stopAutoSaveTimer()
})

// 暴露给模板的变量和方法
defineExpose({
  plan,
  projects,
  selectedProjectId,
  materialSearchText,
  materialTreeData,
  containers,
  containerTreeData,
  allMaterialAssignments,
  selectedContainerId,
  selectedContainer,
  containerMaterials,
  leftPanelCollapsed,
  saving,
  uploading,
  loading,
  error,
  hasUnsavedChanges,
  exporting,
  justSaved,
  hasEverSaved,
  pendingChanges,
  originalData,
  discardChanges,
  getTotalPendingChanges,
  loadContainerMaterialsFromLocal,
  containerDialogVisible,
  containerDialogMode,
  importDialogVisible,
  containerForm,
  containerFormRules,
  treeProps,
  containerTreeProps,
  materialTreeRef,
  containerTreeRef,
  containerTableRef,
  containerFormRef,
  uploadRef,
  getContainerMaterialCount,
  loadProjects,
  loadMaterials,
  loadPlanMaterials,
  loadContainers,
  loadAllMaterialAssignments,
  buildContainerTreeData,
  loadPlan,
  refreshContainers,
  onMaterialRowClick,
  onMaterialSelectionChange,
  selectedMaterials,
  showAssignmentDialog,
  // 右键菜单相关
  showContextMenu,
  contextMenuPosition,
  currentContextRow,
  handleRowContextMenu,
  hideContextMenu,
  handleContextMenuCommand,
  getMaterialCode,
  getMaterialDescription,
  // 添加物料相关
  showAddMaterialDialogRef,
  projectMaterials,
  selectedProjectMaterials,
  projectMaterialFilter,
  existingMaterialIds,
  filteredProjectMaterials,
  getProjectMaterialRowClassName,
  showAddMaterialDialog,
  onProjectMaterialSelectionChange,
  confirmAddMaterials,
  assignMaterialsToContainer,
  removeMaterialFromContainer,
  showPartialRemoveDialog,
  confirmPartialRemove,
  partialRemoveDialogVisible,
  currentRemoveMaterial,
  removeQuantity,
  clearContainerAssignments,
  confirmAssignment,
  onContainerRowClick,
  filterMaterialNode,
  selectContainer,
  onContainerNodeClick,
  onContainerNodeDrop,
  onNodeExpand,
  onNodeCollapse,
  toggleNodeExpand,
  loadContainerMaterials,
  openContainerDetailDialog,
  loadContainerDetailMaterials,
  handleContainerDetailClose,
  saveContainerDetail,
  containerDetailDialogVisible,
  selectedContainerForDetail,
  containerDetailMaterials,
  isMaterialAssigned,
  getAssignedQuantity,
  onMaterialDrop,
  addMaterialToContainer,
  showCreateContainerDialog,
  editContainer,
  saveContainer,
  onBoxCodePrefixChanged,
  onBatchGenerated,
  updateExistingContainerCodes,
  deleteContainer,
  deleteAllContainers,
  renumberAllContainers,
  renumbering,
  deletingAllContainers,
  updateMaterialQuantity,
  clearContainerMaterials,
  showImportDialog,
  handleFileChange,
  beforeUpload,
  uploadFile,
  getContainerNameByCode,
  getMaterialRowClassName,
  getContainerMaterialRowClassName,
  // 权限相关
  currentUser,
  canEditPlan,
  canDeletePlan,
  canUpgradePlan,
  canPublishPlan,
  // 状态标签相关
  getStatusTagType,
  getStatusTagText,
  // 升版相关
  showUpgradeDialog,
  getNextVersion,
  confirmUpgrade,
  upgradeDialogVisible,
  upgradeForm,
  upgradeFormRef,
  checkAndPromptUpgrade,
  savePlan,
  exportPlan,
  exportDialogVisible,
  projectName,
  handleExportSuccess,
  closePlanEditor,
  handleRetry,
  // 提示框控制
  showPublishedAlert,
  showReadonlyAlert,
  // 自动保存相关
  autoSaveInterval,
  autoSaveEnabled,
  isAutoSaving,
  lastAutoSaveTime,
  formatLastAutoSaveTime,
  loadAutoSaveSettings,
  performAutoSave,
  startAutoSaveTimer,
  stopAutoSaveTimer,
  // 调试相关
  isDevelopment: process.env.NODE_ENV === 'development'
})
</script>

<style scoped>
.plan-editor {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
}

.form-help-text {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  line-height: 1.4;
}

/* 弹出窗口模式样式 */
.plan-editor.popup-mode {
  position: fixed !important;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  z-index: 9999;
  margin: 0;
  padding: 0;
}

/* 弹出模式下的内容区域高度调整 */
.plan-editor.popup-mode .editor-content {
  height: calc(100vh - 100px); /* 弹出模式下减少更少的高度 */
}

/* 弹出模式下物料表格不需要特殊高度设置，使用flex自动计算 */

/* 弹出模式下容器树也使用flex自动计算 */

.editor-header {
  padding: 5px 10px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

/* 优化物料搜索区域布局 */
.material-filters {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}

.header-controls {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0; /* 减少垂直padding */
  margin-bottom: 8px; /* 减少底部边距 */
}

.header-top-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.plan-title {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  color: #303133;
}

.header-warnings {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.save-warning {
  margin: 0;
}

.save-warning .el-alert {
  margin-bottom: 0;
}

.pending-changes-warning {
  margin-top: 8px;
}

.pending-changes-warning .el-alert {
  margin-bottom: 0;
}

.save-badge {
  margin-left: 8px;
  background: white;
  border-bottom: 1px solid #e4e7ed;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

/* Auto-save status indicator */
.auto-save-status {
  display: flex;
  align-items: center;
  margin-left: 8px;
}

.auto-save-indicator {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #67c23a;
  padding: 4px 8px;
  background: #f0f9eb;
  border-radius: 4px;
  cursor: default;
  transition: all 0.3s ease;
}

.auto-save-indicator.saving {
  color: #409eff;
  background: #ecf5ff;
}

/* Freeze setting styles */
.freeze-setting {
  display: flex;
  align-items: center;
  margin-right: 12px;
}

.freeze-control {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  background: #f5f7fa;
  border-radius: 4px;
  font-size: 12px;
}

.freeze-label {
  color: #606266;
  white-space: nowrap;
}

.inherit-indicator {
  font-size: 11px;
  color: #909399;
}

.freeze-status {
  display: flex;
  align-items: center;
  margin-right: 12px;
}

.auto-save-indicator .el-icon {
  font-size: 14px;
}

.auto-save-text {
  white-space: nowrap;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.page-title {
  margin: 0;
  font-size: 24px;
  font-weight: 600;
  color: #303133;
}

.plan-info {
  font-size: 14px;
  color: #606266;
  background: #f5f7fa;
  padding: 4px 12px;
  border-radius: 4px;
}

.editor-content {
  flex: 1;
  display: flex;
  gap: 16px;
  padding: 16px;
  overflow: hidden;
  min-height: 0;
  height: calc(100vh - 120px); /* 减去头部高度，确保有足够空间 */
}

.left-panel {
  width: 55%;
  display: flex;
  flex-direction: column;
  gap: 16px;
  height: 100%;
  min-height: 0;
}

.assignment-actions {
  height: fit-content;
}

.assignment-controls {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.selected-info {
  padding: 12px;
  background-color: #f8f9fa;
  border-radius: 6px;
  font-size: 14px;
}

.selected-info p {
  margin: 4px 0;
  color: #606266;
}

.assignment-buttons {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.material-code {
  color: #909399;
  font-size: 12px;
}

.frozen-lock-icon {
  margin-left: 4px;
  color: #e6a23c;
  font-size: 14px;
  vertical-align: middle;
}

.material-description {
  color: #606266;
}

.right-panel {
  width: 45%;
  display: flex;
  flex-direction: column;
  gap: 16px;
  overflow: hidden;
  min-width: 400px;
  height: 100%;
  min-height: 0;
}

.project-selector .card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.material-bom {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-height: 0;
}

.material-table {
  flex: 1;
  overflow: hidden;
  min-height: 0;
}

.material-table .el-table {
  height: 100%;
}

/* 移除Element Plus表格高度限制，只使用单一滚动条 */
.material-table .el-table__body-wrapper {
  max-height: none !important;
  overflow-y: auto !important;
}

.material-table .el-table__header-wrapper {
  overflow: hidden;
}

.container-table {
  height: 100%;
  overflow-y: auto;
}

.container-table .el-table {
  height: 100%;
}

/* 确保容器表格体有足够高度 */
.container-table .el-table__body-wrapper {
  max-height: none !important;
}

.container-table .danger {
  color: #f56c6c;
}

.material-node {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 8px;
  border-radius: 4px;
  border: 1px solid transparent;
  transition: all 0.2s;
}

.material-node.assigned {
  background-color: #f0f9ff;
  border-color: #b3e5fc;
}

.material-node.unassigned {
  background-color: #fff3f3;
  border-color: #ffcdd2;
}

.material-info {
  display: flex;
  gap: 12px;
  align-items: center;
  flex-wrap: nowrap;
  min-width: 0;
}

.material-info > span {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.assignment-status {
  margin-left: auto;
}

.material-code {
  font-weight: bold;
  color: #409eff;
}

.material-name {
  color: #606266;
}

.material-meta {
  display: flex;
  gap: 8px;
  align-items: center;
  font-size: 12px;
}

.quantity {
  color: #909399;
  font-size: 12px;
}

.assigned-quantity {
  color: #67c23a;
  font-size: 12px;
  font-weight: bold;
}

.container-management .card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.container-list {
  height: 300px;
  overflow-y: auto;
}

.container-item {
  margin-bottom: 16px;
}

.container-card {
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  padding: 16px;
  cursor: pointer;
  transition: all 0.3s;
}

.container-card:hover {
  border-color: #409eff;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}

.container-card.active {
  border-color: #409eff;
  background-color: #f0f9ff;
}

.container-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.container-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: bold;
}

.container-actions {
  display: flex;
  gap: 4px;
}

.container-info p {
  margin: 4px 0;
  font-size: 14px;
  color: #606266;
}

.container-stats {
  font-size: 12px !important;
  color: #909399 !important;
}

.material-details {
  flex: 1;
  overflow: hidden;
}

.material-details .card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

/* 容器树结构样式 */
.container-tree-management {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-height: 0;
}

.container-tree {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
  min-height: 0;
}

.tree-node {
  width: 100% !important;
  padding: 12px !important;
  border-radius: 6px;
  margin-bottom: 12px !important;
  transition: all 0.2s;
  position: relative !important;
  display: block !important;
  clear: both !important;
  box-sizing: border-box !important;
  min-height: 48px !important;
  overflow: visible !important;
}

.tree-node:hover {
  background-color: #f5f7fa;
  transform: translateY(-1px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.tree-node.container {
  background-color: #f8f9fa !important;
  border: 2px solid #e9ecef !important;
  margin-bottom: 20px !important;
  padding: 16px !important;
  display: block !important;
  clear: both !important;
  width: 100% !important;
  min-height: 60px !important;
  box-sizing: border-box !important;
  position: relative !important;
}

.tree-node.material {
  background-color: #ffffff !important;
  border: 1px solid #dee2e6 !important;
  margin-left: 0 !important;
  margin-top: 8px !important;
  margin-bottom: 8px !important;
  padding: 12px !important;
  display: block !important;
  clear: both !important;
  width: 100% !important;
  min-height: 48px !important;
  box-sizing: border-box !important;
  position: relative !important;
  overflow: visible !important;
}

.node-content {
  display: flex !important;
  justify-content: space-between !important;
  align-items: center !important;
  width: 100% !important;
  min-height: 40px !important;
  box-sizing: border-box !important;
  position: relative !important;
  clear: both !important;
}

.node-info {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
}

.expand-button {
  width: 20px;
  height: 20px;
  padding: 0;
  min-width: 20px;
}

.node-label {
  font-weight: 500;
  color: #303133;
}

.node-meta {
  font-size: 12px;
  color: #909399;
  margin-left: 8px;
}

.node-actions {
  display: flex;
  gap: 4px;
  align-items: center;
  opacity: 0.7;
}

.node-actions:hover {
  opacity: 1;
}

.drop-zone {
  margin-top: 8px;
  padding: 8px;
  border: 2px dashed #c0c4cc;
  border-radius: 4px;
  text-align: center;
  color: #909399;
  font-size: 12px;
  background-color: #fafafa;
  transition: all 0.2s;
}

.drop-zone:hover {
  border-color: #409eff;
  background-color: #f0f9ff;
  color: #409eff;
}

.container-tree .el-tree-node__content {
  padding: 0 !important;
  margin-bottom: 0 !important;
  height: auto !important;
}

.container-tree .el-tree-node__expand-icon {
  display: none;
}

.container-tree .el-tree-node__children {
  margin-left: 0;
  padding-left: 0;
}

/* 彻底修复树形结构堆叠问题 */
.container-tree .el-tree-node {
  position: relative;
  margin-bottom: 20px !important;
  clear: both !important;
  display: block !important;
  width: 100% !important;
  min-height: 60px !important;
  box-sizing: border-box !important;
}

.container-tree .el-tree-node:last-child {
  margin-bottom: 0 !important;
}

/* 子节点（物料节点）样式 */
.container-tree .el-tree-node > .el-tree-node__children {
  margin-left: 0 !important;
  padding-left: 0 !important;
  margin-top: 16px !important;
  width: 100% !important;
  display: block !important;
  clear: both !important;
}

.container-tree .el-tree-node > .el-tree-node__children > .el-tree-node {
  margin-left: 24px !important;
  margin-top: 12px !important;
  margin-bottom: 12px !important;
  margin-right: 0 !important;
  padding: 8px !important;
  display: block !important;
  clear: both !important;
  width: calc(100% - 24px) !important;
  box-sizing: border-box !important;
  min-height: 48px !important;
}

.container-tree .el-tree-node > .el-tree-node__children > .el-tree-node:first-child {
  margin-top: 16px !important;
}

.container-tree .el-tree-node > .el-tree-node__children > .el-tree-node:last-child {
  margin-bottom: 16px !important;
}

/* 确保节点内容不重叠 */
.container-tree .el-tree-node__content {
  margin-bottom: 0 !important;
  padding: 0 !important;
  height: auto !important;
  line-height: normal !important;
  display: block !important;
  overflow: visible !important;
  position: relative !important;
  clear: both !important;
}

/* 防止浮动元素引起的重叠 */
.container-tree .el-tree-node__content::after {
  content: "";
  display: block;
  clear: both;
}

/* 修复树形结构的基本布局 */
.container-tree .el-tree {
  background: transparent;
  overflow: visible;
}

/* 空状态和加载状态样式 */
.empty-state {
  padding: 40px 20px;
  text-align: center;
  color: #909399;
}

.loading-container {
  padding: 60px 20px;
  text-align: center;
}

/* 加载和错误状态样式 */
.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 400px;
  color: #666;
}

.error-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 400px;
  padding: 20px;
}

.normal-content {
  width: 100%;
  height: 100%;
}

/* 容器详情对话框样式 */
.container-detail-dialog {
  .container-detail-content {
    padding: 20px;
  }
  
  .container-info-section {
    margin-bottom: 30px;
    
    h3 {
      margin-bottom: 15px;
      color: #333;
      font-size: 16px;
    }
    
    .info-item {
      margin-bottom: 10px;
      
      label {
        display: inline-block;
        width: 80px;
        font-weight: bold;
        color: #666;
      }
      
      span {
        color: #333;
      }
    }
  }
  
  .container-materials-section {
    h3 {
      margin-bottom: 15px;
      color: #333;
      font-size: 16px;
    }
  }
  
  .dialog-footer {
    display: flex;
    justify-content: flex-end;
    gap: 10px;
  }
}

.box-code-generator {
  padding: 16px;
}

.batch-results {
  margin-top: 24px;
  padding: 16px;
  background-color: #f8f9fa;
  border-radius: 8px;
  border: 1px solid #e9ecef;
}

.batch-results h3 {
  margin: 0 0 16px 0;
  color: #303133;
  font-size: 16px;
}

/* 物料行颜色样式 - 非常醒目的颜色 */
:deep(.el-table .material-row-unallocated) {
  background: linear-gradient(90deg, #ffebee 0%, #fce4ec 100%) !important;
  border-left: 6px solid #e91e63 !important;
  box-shadow: inset 0 0 0 1px rgba(233, 30, 99, 0.1) !important;
}

:deep(.el-table .material-row-allocated) {
  background: linear-gradient(90deg, #e8f5e8 0%, #e1f4e1 100%) !important;
  border-left: 6px solid #2e7d32 !important;
  box-shadow: inset 0 0 0 1px rgba(46, 125, 50, 0.1) !important;
}

:deep(.el-table .material-row-partial) {
  background: linear-gradient(90deg, #fff3e0 0%, #ffecb3 100%) !important;
  border-left: 6px solid #f57c00 !important;
  box-shadow: inset 0 0 0 1px rgba(245, 124, 0, 0.1) !important;
}

:deep(.el-table .material-row-unallocated:hover) {
  background: linear-gradient(90deg, #ffcdd2 0%, #f8bbd9 100%) !important;
  box-shadow: 0 4px 16px rgba(233, 30, 99, 0.4) !important;
  transform: translateY(-1px) !important;
  transition: all 0.2s ease !important;
}

:deep(.el-table .material-row-allocated:hover) {
  background: linear-gradient(90deg, #c8e6c9 0%, #a5d6a7 100%) !important;
  box-shadow: 0 4px 16px rgba(46, 125, 50, 0.4) !important;
  transform: translateY(-1px) !important;
  transition: all 0.2s ease !important;
}

:deep(.el-table .material-row-partial:hover) {
  background: linear-gradient(90deg, #ffe0b2 0%, #ffcc80 100%) !important;
  box-shadow: 0 4px 16px rgba(245, 124, 0, 0.4) !important;
  transform: translateY(-1px) !important;
  transition: all 0.2s ease !important;
}

/* 物料选中状态样式 - 简化版 */
:deep(.el-table .material-row-selected) {
  background-color: rgba(255, 152, 0, 0.15) !important;
  border-left: 4px solid #ff9800 !important;
  font-weight: 600 !important;
}

/* 当前行样式 - 简化版，与物料选中样式一致 */
:deep(.el-table .current-row) {
  background-color: rgba(25, 118, 210, 0.15) !important;
  border-left: 4px solid #1976d2 !important;
  font-weight: 600 !important;
}

:deep(.el-table .current-row:hover) {
  background-color: rgba(25, 118, 210, 0.25) !important;
}

/* 容器选中样式 - 与物料选中样式一致 */
:deep(.container-selected) {
  background-color: rgba(156, 39, 176, 0.15) !important;
  border-left: 4px solid #9c27b0 !important;
  font-weight: 600 !important;
}

:deep(.container-selected:hover) {
  background-color: rgba(156, 39, 176, 0.25) !important;
}

/* 物料操作按钮样式 */
.material-actions {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 4px;
}

.material-actions .el-button {
  margin: 0;
}

.material-actions .el-button--danger {
  --el-color-danger: #f56565;
  --el-color-danger-light-3: #feb2b2;
}

.material-actions .el-button--danger:hover {
  transform: scale(1.1);
  transition: transform 0.2s ease;
}

/* 筛选器样式 */
.material-filters {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
}

/* 分配操作按钮样式 */
.assignment-actions {
  margin-left: auto;
}

/* 保存按钮的数字标识样式 */
.save-badge :deep(.el-badge__content) {
  background-color: inherit !important;
  color: inherit !important;
  border-color: inherit !important;
}

/* 根据按钮类型调整badge颜色 */
.el-button--primary .save-badge :deep(.el-badge__content) {
  background-color: #409eff !important;
  color: white !important;
}

.el-button--success .save-badge :deep(.el-badge__content) {
  background-color: #67c23a !important;
  color: white !important;
}

.el-button--warning .save-badge :deep(.el-badge__content) {
  background-color: #e6a23c !important;
  color: white !important;
}

.el-button--danger .save-badge :deep(.el-badge__content) {
  background-color: #f56c6c !important;
  color: white !important;
}

.batch-actions {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.codes-display {
  max-height: 200px;
  overflow-y: auto;
  padding: 8px;
  background-color: white;
  border-radius: 4px;
  border: 1px solid #dcdfe6;
}
/* 底部操作栏样式 */
.bottom-action-bar {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  background: #fff;
  border-top: 1px solid #dcdfe6;
  padding: 12px 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  z-index: 1000;
  box-shadow: 0 -2px 8px rgba(0, 0, 0, 0.1);
}

.action-info {
  display: flex;
  gap: 12px;
  align-items: center;
}

.action-buttons {
  display: flex;
  gap: 12px;
}

/* 物料分配浮动面板样式 */
.assignment-floating-panel {
  position: fixed;
  bottom: 80px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 1500;
  width: 80%;
  max-width: 800px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
}

.assignment-card {
  border-radius: 8px;
  overflow: hidden;
}

.assignment-panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

.assignment-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.assignment-summary {
  padding: 16px;
  background-color: #f8f9fa;
  border-radius: 6px;
}

.target-container {
  display: flex;
  align-items: center;
  gap: 8px;
}

.target-container label {
  font-weight: 500;
  color: #606266;
}

.material-assignment-list {
  max-height: 250px;
  overflow-y: auto;
}

.assignment-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
}

/* 对话框头部样式 */
.dialog-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.dialog-header h4 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

/* 容器详情对话框样式 */
.container-detail-dialog {
  --el-dialog-border-radius: 8px;
}

.container-detail-dialog .el-dialog__header {
  padding: 16px 24px;
  border-bottom: 1px solid #ebeef5;
}

.container-detail-dialog .el-dialog__body {
  padding: 24px;
}

/* 自定义右键菜单样式 */
.context-menu {
  position: fixed;
  background: #fff;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
  z-index: 99990;
  min-width: 160px;
  padding: 4px 0;
}

/* 修复ElMessageBox显示问题的样式 */
.delete-container-confirm-box,
.clear-container-confirm-box {
  z-index: 99999 !important;
  position: fixed !important;
}

.delete-container-confirm-box .el-overlay,
.clear-container-confirm-box .el-overlay {
  z-index: 99998 !important;
}

/* 确保确认对话框在最顶层 */
.el-message-box {
  z-index: 99999 !important;
}

.el-message-box.delete-container-confirm-box,
.el-message-box.clear-container-confirm-box {
  z-index: 99999 !important;
  position: fixed !important;
  top: 50% !important;
  left: 50% !important;
  transform: translate(-50%, -50%) !important;
  background-color: white !important;
  border: 2px solid #f56c6c !important;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3) !important;
}

.context-menu-item {
  display: flex;
  align-items: center;
  padding: 8px 16px;
  cursor: pointer;
  transition: background-color 0.3s;
  font-size: 14px;
  color: #606266;
}

.context-menu-item:hover {
  background-color: #f5f7fa;
  color: #409eff;
}

.context-menu-item.danger {
  color: #f56c6c;
}

.context-menu-item.danger:hover {
  background-color: #fef0f0;
  color: #f56c6c;
}

.context-menu-item .el-icon {
  margin-right: 8px;
  font-size: 16px;
}

.context-menu-divider {
  height: 1px;
  background-color: #e4e7ed;
  margin: 4px 0;
}

.context-menu-mask {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 1999;
  background: transparent;
}

/* 物料头部控制样式 */
.header-controls {
  display: flex;
  align-items: center;
  gap: 12px;
}

.empty-materials {
  height: 400px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.add-material-content {
  padding: 16px 0;
}

/* 物料筛选栏样式 */
.material-filter-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding: 12px 16px;
  background-color: #f5f7fa;
  border-radius: 6px;
}

.material-filter-bar .el-radio-group {
  display: flex;
  gap: 0;
}

.material-filter-bar .el-radio-button {
  display: flex;
  align-items: center;
}

.filter-hint {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: #909399;
}

.filter-hint .el-icon {
  font-size: 14px;
}

/* 项目物料导入行样式 */
:deep(.project-material-exists) {
  background-color: #fafafa !important;
  color: #909399;
}

:deep(.project-material-exists:hover) {
  background-color: #f5f5f5 !important;
}

:deep(.project-material-exists .el-checkbox__input.is-disabled + .el-checkbox__label) {
  color: #c0c4cc;
}

:deep(.project-material-can-add) {
  background-color: #f0f9eb !important;
}

:deep(.project-material-can-add:hover) {
  background-color: #e1f3d8 !important;
}

/* 表格行右键样式 */
.el-table .el-table__row {
  cursor: pointer;
}

.el-table .el-table__row:hover {
  background-color: #f5f7fa;
}

/* 自定义滚动条样式 - 加高且常驻显示 */
.material-table,
.container-table,
.left-panel,
.right-panel {
  /* 针对Firefox */
  scrollbar-width: thin;
  scrollbar-color: #c1c1c1 #f1f1f1;
}

.material-table::-webkit-scrollbar,
.container-table::-webkit-scrollbar,
.left-panel::-webkit-scrollbar,
.right-panel::-webkit-scrollbar {
  width: 12px;
  height: 12px;
}

.material-table::-webkit-scrollbar-track,
.container-table::-webkit-scrollbar-track,
.left-panel::-webkit-scrollbar-track,
.right-panel::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 6px;
}

.material-table::-webkit-scrollbar-thumb,
.container-table::-webkit-scrollbar-thumb,
.left-panel::-webkit-scrollbar-thumb,
.right-panel::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 6px;
  border: 2px solid #f1f1f1;
  min-height: 40px; /* 滚动条拖拽区域最小高度 */
}

.material-table::-webkit-scrollbar-thumb:hover,
.container-table::-webkit-scrollbar-thumb:hover,
.left-panel::-webkit-scrollbar-thumb:hover,
.right-panel::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}

/* 只读模式样式 */
.plan-editor.readonly-mode {
  /* position removed to avoid conflict with popup-mode */
}

.plan-editor.readonly-mode::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.02);
  pointer-events: none;
  z-index: 1;
}

/* 当同时是popup模式和只读模式时，使用fixed定位 */
.plan-editor.popup-mode.readonly-mode::before {
  position: fixed;
}

.plan-editor.readonly-mode .material-table,
.plan-editor.readonly-mode .container-table {
  background-color: #fafbfc;
  opacity: 0.95;
}

.plan-editor.readonly-mode .el-table__row {
  background-color: #f8f9fa !important;
}

.plan-editor.readonly-mode .el-card {
  border-color: #e4e7ed;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.06);
}

.readonly-placeholder {
  text-align: center;
  color: #909399;
  padding: 40px 20px;
  font-style: italic;
}

.published-plan-warning {
  margin-bottom: 16px;
}

.readonly-mode-warning {
  margin-bottom: 16px;
}

.material-table::-webkit-scrollbar-thumb:active,
.container-table::-webkit-scrollbar-thumb:active,
.left-panel::-webkit-scrollbar-thumb:active,
.right-panel::-webkit-scrollbar-thumb:active {
  background: #787878;
}

.material-table::-webkit-scrollbar-corner,
.container-table::-webkit-scrollbar-corner,
.left-panel::-webkit-scrollbar-corner,
.right-panel::-webkit-scrollbar-corner {
  background: #f1f1f1;
}

/* Element Plus 表格内的滚动条 */
:deep(.el-table .el-table__body-wrapper) {
  scrollbar-width: thin;
  scrollbar-color: #c1c1c1 #f1f1f1;
}

:deep(.el-table .el-table__body-wrapper::-webkit-scrollbar) {
  width: 12px;
  height: 12px;
}

:deep(.el-table .el-table__body-wrapper::-webkit-scrollbar-track) {
  background: #f1f1f1;
  border-radius: 6px;
}

:deep(.el-table .el-table__body-wrapper::-webkit-scrollbar-thumb) {
  background: #c1c1c1;
  border-radius: 6px;
  border: 2px solid #f1f1f1;
  min-height: 40px;
}

:deep(.el-table .el-table__body-wrapper::-webkit-scrollbar-thumb:hover) {
  background: #a8a8a8;
}

:deep(.el-table .el-table__body-wrapper::-webkit-scrollbar-thumb:active) {
  background: #787878;
}

/* 树形组件滚动条 */
:deep(.el-tree) {
  scrollbar-width: thin;
  scrollbar-color: #c1c1c1 #f1f1f1;
}

:deep(.el-tree::-webkit-scrollbar) {
  width: 12px;
}

:deep(.el-tree::-webkit-scrollbar-track) {
  background: #f1f1f1;
  border-radius: 6px;
}

:deep(.el-tree::-webkit-scrollbar-thumb) {
  background: #c1c1c1;
  border-radius: 6px;
  border: 2px solid #f1f1f1;
  min-height: 40px;
}

:deep(.el-tree::-webkit-scrollbar-thumb:hover) {
  background: #a8a8a8;
}

/* 响应式设计 */
@media (max-width: 1200px) {
  .left-panel {
    width: 55%;
  }
  
  .right-panel {
    width: 45%;
  }
}

@media (max-width: 768px) {
  .editor-content {
    flex-direction: column;
  }
  
  .left-panel,
  .right-panel {
    width: 100%;
  }
  
  .assignment-floating-panel {
    width: 95%;
  }
}

/* 强制显示下拉选项 */
.allocation-status-dropdown {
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

/* 部分删除对话框样式 */
.partial-remove-info {
  margin-bottom: 20px;
  padding: 15px;
  background-color: #f8f9fa;
  border-radius: 6px;
  border-left: 4px solid #409eff;
}

.partial-remove-info p {
  margin: 8px 0;
  color: #606266;
}

.partial-remove-info strong {
  color: #303133;
}

.partial-remove-input {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 20px;
}

.partial-remove-input label {
  font-weight: 500;
  color: #606266;
  min-width: 80px;
}

/* 箱件管理头部样式 */
.header-title {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.title-row {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.title-text {
  font-size: 16px;
  font-weight: 500;
  color: #303133;
}

.target-info {
  display: flex;
  gap: 6px;
  align-items: center;
}

.target-info {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

/* 右键菜单warning样式 */
.context-menu-item.warning {
  color: #e6a23c;
}

.context-menu-item.warning:hover {
  background-color: #fdf6ec;
  color: #cf9236;
}

/* 容器状态指示样式 */
.container-new {
  background-color: #f0f9ff !important;
  border-left: 4px solid #67c23a !important;
}

.container-new:hover {
  background-color: #e6f7ff !important;
}

.container-updated {
  background-color: #fff7e6 !important;
  border-left: 4px solid #e6a23c !important;
}

.container-updated:hover {
  background-color: #fef2e6 !important;
}

.container-selected {
  background-color: #e6f7ff !important;
  border-left: 4px solid #409eff !important;
}

/* 物料分配状态指示样式 */
.material-assignment-new {
  background-color: #f0f9ff !important;
  border-left: 4px solid #67c23a !important;
}

.material-assignment-new:hover {
  background-color: #e6f7ff !important;
}

.material-assignment-updated {
  background-color: #fff7e6 !important;
  border-left: 4px solid #e6a23c !important;
}

.material-assignment-updated:hover {
  background-color: #fef2e6 !important;
}

/* 确保包装选项下拉框能正确显示 */
.packaging-select-dropdown {
  z-index: 99999 !important;
}

.packaging-select-dropdown .el-select-dropdown__item {
  padding: 0 20px;
  height: 34px;
  line-height: 34px;
  font-size: 14px;
  color: #606266;
}

.packaging-select-dropdown .el-select-dropdown__item.hover,
.packaging-select-dropdown .el-select-dropdown__item:hover {
  background-color: #f5f7fa;
}

.packaging-select-dropdown .el-select-dropdown__item.selected {  
  background-color: #409eff;
  color: #fff;
}
</style>
