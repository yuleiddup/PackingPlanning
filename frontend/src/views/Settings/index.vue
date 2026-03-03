<template>
  <div class="settings-page">
    <div class="page-header">
      <h1>规则设置</h1>
      <p class="page-description">配置系统的各种业务规则和参数</p>
    </div>
    
    <div class="settings-content">
      <el-tabs v-model="activeTab" type="border-card" @tab-change="handleTabChange">
        <!-- 箱件模块代码管理 -->
        <el-tab-pane label="箱件模块代码" name="container-prefixes">
          <ContainerPrefixes ref="containerPrefixesRef" @rules-updated="handleRulesUpdated" />
        </el-tab-pane>
        
        <!-- 箱件排序规则 -->
        <el-tab-pane label="箱件排序规则" name="sort-rules">
          <ContainerSortRules ref="containerSortRulesRef" @rules-updated="handleRulesUpdated" />
        </el-tab-pane>
        
        <!-- 箱件编码规则 -->
        <el-tab-pane label="箱件编码规则" name="code-rules">
          <ContainerCodeRules />
        </el-tab-pane>
        
        <!-- 包装设置 -->
        <el-tab-pane label="包装设置" name="packaging-settings">
          <PackagingSettings ref="packagingSettingsRef" />
        </el-tab-pane>

        <!-- 装箱方案设置 -->
        <el-tab-pane label="装箱方案设置" name="packing-plan-settings">
          <PackingPlanSettings ref="packingPlanSettingsRef" />
        </el-tab-pane>

        <!-- 工厂设置 -->
        <el-tab-pane label="工厂设置" name="factory-settings">
          <FactorySettings ref="factorySettingsRef" />
        </el-tab-pane>

        <!-- 单位设置 -->
        <el-tab-pane label="单位设置" name="unit-settings">
          <UnitSettings ref="unitSettingsRef" />
        </el-tab-pane>

        <!-- 系统配置 -->
        <el-tab-pane label="系统配置" name="system-config">
          <SystemConfig />
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import ContainerPrefixes from './components/ContainerPrefixes.vue'
import ContainerSortRules from './components/ContainerSortRules.vue'
import ContainerCodeRules from './components/ContainerCodeRules.vue'
import PackagingSettings from './components/PackagingSettings.vue'
import PackingPlanSettings from './components/PackingPlanSettings.vue'
import FactorySettings from './components/FactorySettings.vue'
import UnitSettings from './components/UnitSettings.vue'
import SystemConfig from './components/SystemConfig.vue'

const activeTab = ref('container-prefixes')
const containerPrefixesRef = ref()
const containerSortRulesRef = ref()
const packagingSettingsRef = ref()
const packingPlanSettingsRef = ref()
const factorySettingsRef = ref()
const unitSettingsRef = ref()

// 处理标签页切换
const handleTabChange = async (tabName) => {
  console.log('Settings: 切换到标签页', tabName)

  // 切换到任一相关标签页时，刷新最新数据
  await nextTick()

  if (tabName === 'container-prefixes' && containerPrefixesRef.value) {
    console.log('Settings: 刷新箱件模块代码数据')
    containerPrefixesRef.value.refreshData?.()
  } else if (tabName === 'sort-rules' && containerSortRulesRef.value) {
    console.log('Settings: 刷新排序规则数据')
    containerSortRulesRef.value.refreshData?.()
  } else if (tabName === 'packaging-settings' && packagingSettingsRef.value) {
    console.log('Settings: 刷新包装设置数据')
    packagingSettingsRef.value.refreshData?.()
  } else if (tabName === 'packing-plan-settings' && packingPlanSettingsRef.value) {
    console.log('Settings: 刷新装箱方案设置数据')
    packingPlanSettingsRef.value.refreshData?.()
  } else if (tabName === 'factory-settings' && factorySettingsRef.value) {
    console.log('Settings: 刷新工厂设置数据')
    factorySettingsRef.value.refreshData?.()
  } else if (tabName === 'unit-settings' && unitSettingsRef.value) {
    console.log('Settings: 刷新单位设置数据')
    unitSettingsRef.value.refreshData?.()
  }
}

// 处理规则更新事件
const handleRulesUpdated = async (source) => {
  console.log('Settings: 规则已更新，来源:', source)
  
  // 等待下一个tick确保DOM更新完成
  await nextTick()
  
  // 刷新所有相关组件（除了触发更新的组件本身）
  if (source !== 'container-prefixes' && containerPrefixesRef.value) {
    console.log('Settings: 通知箱件模块代码组件刷新')
    containerPrefixesRef.value.refreshData?.()
  }
  
  if (source !== 'sort-rules' && containerSortRulesRef.value) {
    console.log('Settings: 通知排序规则组件刷新')
    containerSortRulesRef.value.refreshData?.()
  }
}
</script>

<style scoped>
.settings-page {
  padding: 24px;
  background: #f5f7fa;
  min-height: 100vh;
}

.page-header {
  margin-bottom: 24px;
}

.page-header h1 {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 8px 0;
}

.page-description {
  color: #606266;
  font-size: 14px;
  margin: 0;
}

.settings-content {
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.settings-content :deep(.el-tabs__content) {
  padding: 24px;
}
</style>