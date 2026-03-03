<template>
  <div class="packing-plan-settings">
    <div class="section-header">
      <h3>装箱方案设置</h3>
      <p class="section-description">
        配置装箱方案的全局默认设置
      </p>
    </div>

    <!-- 箱号冻结设置 -->
    <el-card class="settings-card">
      <template #header>
        <div class="card-header">
          <span>箱号冻结设置</span>
          <div class="header-actions">
            <el-button size="small" @click="refreshData" :loading="loading">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>
        </div>
      </template>

      <div v-loading="loading" class="settings-content">
        <el-form label-width="200px" label-position="left">
          <el-form-item>
            <template #label>
              <span class="label-with-tooltip">
                冻结已发布方案箱号
                <el-tooltip
                  content="启用后，已发布方案的箱号在重编号时不会被更新。新方案默认继承此设置，可在方案编辑页面单独覆盖。"
                  placement="top"
                  :show-after="100"
                >
                  <el-icon class="help-icon"><QuestionFilled /></el-icon>
                </el-tooltip>
              </span>
            </template>
            <el-switch
              v-model="settings.freezePublishedContainerCodes"
              active-text="冻结"
              inactive-text="不冻结"
            />
          </el-form-item>

          <!-- 操作按钮 -->
          <el-form-item>
            <div class="action-buttons">
              <el-button type="primary" @click="saveFreezeSettings" :loading="savingFreeze" :disabled="!hasFreezeChanges">
                确认保存
              </el-button>
              <el-button @click="resetFreezeSettings" :disabled="!hasFreezeChanges">
                重置
              </el-button>
            </div>
            <div v-if="hasFreezeChanges" class="unsaved-hint">
              有未保存的更改
            </div>
          </el-form-item>
        </el-form>
      </div>
    </el-card>

    <!-- 物料对比默认决策 -->
    <el-card class="settings-card">
      <template #header>
        <div class="card-header">
          <span>物料对比默认决策</span>
        </div>
      </template>

      <div v-loading="loading" class="settings-content">
        <el-form label-width="200px" label-position="left">
          <!-- 仅目标方案有时的默认决策 -->
          <el-form-item>
            <template #label>
              <el-tag type="success" size="small">仅目标方案</el-tag>
            </template>
            <el-select
              v-model="settings.added"
              placeholder="选择默认决策"
              style="width: 300px"
            >
              <el-option
                v-for="opt in decisionOptions.added"
                :key="opt.value"
                :label="opt.label"
                :value="opt.value"
              />
            </el-select>
            <div class="setting-description">
              当物料仅存在于目标方案时，对比界面的默认选择
            </div>
          </el-form-item>

          <!-- 仅原始方案有时的默认决策 -->
          <el-form-item>
            <template #label>
              <el-tag type="danger" size="small">仅原始方案</el-tag>
            </template>
            <el-select
              v-model="settings.removed"
              placeholder="选择默认决策"
              style="width: 300px"
            >
              <el-option
                v-for="opt in decisionOptions.removed"
                :key="opt.value"
                :label="opt.label"
                :value="opt.value"
              />
            </el-select>
            <div class="setting-description">
              当物料仅存在于原始方案时，对比界面的默认选择
            </div>
          </el-form-item>

          <!-- 数量不同时的默认决策 -->
          <el-form-item>
            <template #label>
              <el-tag type="warning" size="small">数量不同</el-tag>
            </template>
            <el-select
              v-model="settings.modified"
              placeholder="选择默认决策"
              style="width: 300px"
            >
              <el-option
                v-for="opt in decisionOptions.modified"
                :key="opt.value"
                :label="opt.label"
                :value="opt.value"
              />
            </el-select>
            <div class="setting-description">
              当两个方案中物料数量不同时，对比界面的默认选择
            </div>
          </el-form-item>

          <!-- 操作按钮 -->
          <el-form-item>
            <div class="action-buttons">
              <el-button type="primary" @click="saveSettings" :loading="saving" :disabled="!hasChanges">
                确认保存
              </el-button>
              <el-button @click="resetSettings" :disabled="!hasChanges">
                重置
              </el-button>
            </div>
            <div v-if="hasChanges" class="unsaved-hint">
              有未保存的更改
            </div>
          </el-form-item>
        </el-form>

        <!-- 颜色说明 -->
        <div class="color-legend">
          <h4>颜色说明</h4>
          <div class="legend-items">
            <div class="legend-item">
              <el-tag type="success" size="small">仅目标方案</el-tag>
              <span>物料仅存在于目标方案（新增）</span>
            </div>
            <div class="legend-item">
              <el-tag type="danger" size="small">仅原始方案</el-tag>
              <span>物料仅存在于原始方案（删除）</span>
            </div>
            <div class="legend-item">
              <el-tag type="warning" size="small">数量不同</el-tag>
              <span>两个方案中物料数量不一致</span>
            </div>
            <div class="legend-item">
              <el-tag type="info" size="small">相同</el-tag>
              <span>物料在两个方案中完全一致</span>
            </div>
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh, QuestionFilled } from '@element-plus/icons-vue'
import { settingsApi } from '@/api/settings'

const loading = ref(false)
const saving = ref(false)
const savingFreeze = ref(false)

// Settings values (current form state)
const settings = reactive({
  added: 'use_target',
  removed: 'use_target',
  modified: 'use_target_qty',
  freezePublishedContainerCodes: true
})

// Original values (from server, for reset)
const originalSettings = reactive({
  added: 'use_target',
  removed: 'use_target',
  modified: 'use_target_qty',
  freezePublishedContainerCodes: true
})

// Setting IDs for updates
const settingIds = reactive({
  added: null,
  removed: null,
  modified: null,
  freezePublishedContainerCodes: null
})

// Check if there are unsaved changes
const hasChanges = computed(() => {
  return settings.added !== originalSettings.added ||
         settings.removed !== originalSettings.removed ||
         settings.modified !== originalSettings.modified
})

// Check if freeze setting has unsaved changes
const hasFreezeChanges = computed(() => {
  return settings.freezePublishedContainerCodes !== originalSettings.freezePublishedContainerCodes
})

// Decision options for each type
const decisionOptions = {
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
    { value: 'use_source_qty', label: '以原始数量为准' }
  ]
}

// Key mapping
const keyMapping = {
  added: 'compare_default_decision_added',
  removed: 'compare_default_decision_removed',
  modified: 'compare_default_decision_modified'
}

// Load settings from API
const loadSettings = async () => {
  loading.value = true
  try {
    const response = await settingsApi.getSettings('PACKING_PLAN_CONFIG')
    const data = response.data || []

    // Map settings by key
    for (const item of data) {
      if (item.key === 'compare_default_decision_added') {
        settings.added = item.value
        originalSettings.added = item.value
        settingIds.added = item.id
      } else if (item.key === 'compare_default_decision_removed') {
        settings.removed = item.value
        originalSettings.removed = item.value
        settingIds.removed = item.id
      } else if (item.key === 'compare_default_decision_modified') {
        settings.modified = item.value
        originalSettings.modified = item.value
        settingIds.modified = item.id
      } else if (item.key === 'freeze_published_container_codes') {
        // Convert string 'true'/'false' to boolean
        const freezeValue = item.value === 'true' || item.value === true
        settings.freezePublishedContainerCodes = freezeValue
        originalSettings.freezePublishedContainerCodes = freezeValue
        settingIds.freezePublishedContainerCodes = item.id
      }
    }

    console.log('Loaded packing plan settings:', settings)
  } catch (error) {
    console.error('Failed to load packing plan settings:', error)
    ElMessage.error('加载装箱方案设置失败')
  } finally {
    loading.value = false
  }
}

// Save all settings
const saveSettings = async () => {
  saving.value = true
  let successCount = 0
  let errorCount = 0

  const types = ['added', 'removed', 'modified']

  for (const type of types) {
    // Only save if changed
    if (settings[type] === originalSettings[type]) continue

    const settingId = settingIds[type]
    const key = keyMapping[type]

    try {
      if (!settingId) {
        // Create new setting
        const response = await settingsApi.createSetting({
          key: key,
          value: settings[type],
          description: getDescription(type),
          setting_type: 'PACKING_PLAN_CONFIG'
        })
        settingIds[type] = response.data.id
        originalSettings[type] = settings[type]
        successCount++
      } else {
        // Update existing setting
        await settingsApi.updateSetting(settingId, {
          value: settings[type]
        })
        originalSettings[type] = settings[type]
        successCount++
      }
    } catch (error) {
      console.error(`Failed to save setting ${type}:`, error)
      errorCount++
    }
  }

  saving.value = false

  if (errorCount > 0) {
    ElMessage.error(`保存失败: ${errorCount} 项设置保存出错`)
  } else if (successCount > 0) {
    ElMessage.success('设置已保存')
  }
}

// Reset settings to original values
const resetSettings = () => {
  settings.added = originalSettings.added
  settings.removed = originalSettings.removed
  settings.modified = originalSettings.modified
}

// Save freeze setting
const saveFreezeSettings = async () => {
  console.log('[Settings] saveFreezeSettings called')
  console.log('[Settings] Current value:', settings.freezePublishedContainerCodes)
  console.log('[Settings] Setting ID:', settingIds.freezePublishedContainerCodes)

  savingFreeze.value = true

  try {
    const settingId = settingIds.freezePublishedContainerCodes
    const value = settings.freezePublishedContainerCodes ? 'true' : 'false'
    console.log('[Settings] Saving value:', value)

    if (!settingId) {
      // Create new setting
      console.log('[Settings] Creating new setting...')
      const response = await settingsApi.createSetting({
        key: 'freeze_published_container_codes',
        value: value,
        description: '是否冻结已发布方案的箱号（重编号时不更新已发布方案的箱号）',
        setting_type: 'PACKING_PLAN_CONFIG'
      })
      settingIds.freezePublishedContainerCodes = response.data.id
      originalSettings.freezePublishedContainerCodes = settings.freezePublishedContainerCodes
      console.log('[Settings] Created with ID:', response.data.id)
      ElMessage.success('冻结设置已保存')
    } else {
      // Update existing setting
      console.log('[Settings] Updating setting ID:', settingId)
      await settingsApi.updateSetting(settingId, {
        value: value
      })
      originalSettings.freezePublishedContainerCodes = settings.freezePublishedContainerCodes
      console.log('[Settings] Update successful')
      ElMessage.success('冻结设置已保存')
    }
  } catch (error) {
    console.error('[Settings] Failed to save freeze setting:', error)
    ElMessage.error('保存冻结设置失败')
  } finally {
    savingFreeze.value = false
  }
}

// Reset freeze setting to original value
const resetFreezeSettings = () => {
  settings.freezePublishedContainerCodes = originalSettings.freezePublishedContainerCodes
}

// Get description for setting type
const getDescription = (type) => {
  const descriptions = {
    added: '物料对比-仅目标方案有时的默认决策',
    removed: '物料对比-仅原始方案有时的默认决策',
    modified: '物料对比-数量不同时的默认决策'
  }
  return descriptions[type] || ''
}

// Refresh data
const refreshData = () => {
  loadSettings()
}

// Expose to parent
defineExpose({
  refreshData
})

onMounted(() => {
  loadSettings()
})
</script>

<style scoped>
.packing-plan-settings {
  padding: 20px;
}

.section-header {
  margin-bottom: 24px;
}

.section-header h3 {
  font-size: 18px;
  font-weight: 600;
  margin: 0 0 8px 0;
  color: #303133;
}

.section-description {
  margin: 0;
  color: #606266;
  font-size: 14px;
  line-height: 1.5;
}

.settings-card {
  margin-bottom: 24px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.settings-content {
  min-height: auto;
}

.settings-content.large {
  min-height: 200px;
}

.setting-description {
  font-size: 12px;
  color: #909399;
  margin-top: 12px;
  line-height: 1.4;
}

.action-buttons {
  display: flex;
  gap: 12px;
}

.unsaved-hint {
  margin-top: 8px;
  font-size: 12px;
  color: #e6a23c;
}

:deep(.el-form-item) {
  margin-bottom: 24px;
}

:deep(.el-form-item__label) {
  font-weight: 500;
  color: #303133;
}

.label-with-tooltip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.help-icon {
  font-size: 14px;
  color: #909399;
  cursor: help;
  transition: color 0.2s;
}

.help-icon:hover {
  color: #409eff;
}

.color-legend {
  margin-top: 32px;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
}

.color-legend h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.legend-items {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #606266;
}
</style>
