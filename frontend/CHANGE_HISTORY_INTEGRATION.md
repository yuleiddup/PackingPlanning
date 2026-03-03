# 草稿变更历史前端组件集成指南

## 📦 已创建的组件

### 1. API 服务 (draft-changes.js)
**位置**: `src/services/draft-changes.js`

提供以下API方法：
- `getChanges(planId, params)` - 获取变更历史列表
- `getChangeDetail(changeId)` - 获取单个变更详情
- `getChangelogPreview(planId)` - 获取Changelog预览
- `archiveChanges(planId)` - 归档变更记录

### 2. 变更历史列表组件 (ChangeHistory.vue)
**位置**: `src/views/PackingPlans/components/ChangeHistory.vue`

**功能**:
- 展示变更历史列表（表格形式）
- 支持筛选：变更类型、实体类型、时间范围、归档状态
- 分页支持
- 点击行查看详情

**Props**:
- `planId` (Number, required) - 装箱方案ID

**Methods**:
- `loadChanges()` - 刷新变更列表

### 3. 变更详情对话框 (ChangeDetailDialog.vue)
**位置**: `src/views/PackingPlans/components/ChangeDetailDialog.vue`

**功能**:
- 展示单个变更的完整信息
- 前后数据对比（JSON格式）
- 字段差异高亮显示

**Props**:
- `modelValue` (Boolean) - 对话框显示状态
- `changeId` (Number) - 变更记录ID

### 4. Changelog 预览组件 (ChangelogPreview.vue)
**位置**: `src/views/PackingPlans/components/ChangelogPreview.vue`

**功能**:
- 展示变更汇总统计（物料、箱件、分配）
- 显示变更亮点
- 支持确认发布回调

**Props**:
- `modelValue` (Boolean) - 对话框显示状态
- `planId` (Number) - 装箱方案ID
- `showConfirm` (Boolean, default: false) - 是否显示确认发布按钮

**Events**:
- `confirm` - 确认发布时触发，参数为 changelog 数据

**Methods**:
- `loadChangelog()` - 刷新changelog

---

## 🔧 集成方式

### 方式一：在方案编辑器中添加变更历史按钮

在 `PlanEditor.vue` 的头部操作栏添加变更历史按钮：

```vue
<template>
  <div class="plan-editor">
    <div class="editor-header">
      <div class="header-actions">
        <!-- 现有按钮... -->

        <!-- 新增：变更历史按钮 -->
        <el-button
          type="info"
          size="small"
          @click="showChangeHistory"
          :disabled="saving"
        >
          <el-icon><Clock /></el-icon>
          变更历史
        </el-button>
      </div>
    </div>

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
  </div>
</template>

<script setup>
import { ref } from 'vue'
import ChangeHistory from './components/ChangeHistory.vue'

const changeHistoryDialogVisible = ref(false)
const changeHistoryRef = ref(null)
const planId = ref(null) // 从路由或props获取

const showChangeHistory = () => {
  changeHistoryDialogVisible.value = true
  // 可选：刷新数据
  setTimeout(() => {
    changeHistoryRef.value?.loadChanges()
  }, 100)
}
</script>
```

### 方式二：在发布前预览 Changelog

修改发布按钮的处理逻辑，发布前显示变更汇总：

```vue
<template>
  <div class="plan-editor">
    <!-- 发布按钮 -->
    <el-button
      type="success"
      @click="showPublishConfirm"
    >
      发布方案
    </el-button>

    <!-- Changelog 预览对话框 -->
    <changelog-preview
      v-model="changelogDialogVisible"
      :plan-id="planId"
      :show-confirm="true"
      @confirm="handlePublishConfirm"
    />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import ChangelogPreview from './components/ChangelogPreview.vue'

const changelogDialogVisible = ref(false)
const planId = ref(null)

const showPublishConfirm = () => {
  // 显示 changelog 预览
  changelogDialogVisible.value = true
}

const handlePublishConfirm = async (changelog) => {
  // 用户确认发布
  try {
    // 调用发布 API
    await publishPlan(planId.value)
    ElMessage.success('方案发布成功')
    changelogDialogVisible.value = false
  } catch (error) {
    ElMessage.error('发布失败: ' + error.message)
  }
}
</script>
```

### 方式三：独立的变更历史页面

创建一个独立路由页面用于查看变更历史：

```vue
<!-- src/views/PackingPlans/ChangeHistory.vue -->
<template>
  <div class="change-history-page">
    <div class="page-header">
      <el-button @click="$router.back()">
        <el-icon><Back /></el-icon>
        返回
      </el-button>
      <h2>{{ planName }} - 变更历史</h2>
    </div>

    <change-history :plan-id="planId" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import ChangeHistory from './components/ChangeHistory.vue'

const route = useRoute()
const planId = ref(Number(route.params.id))
const planName = ref('')

onMounted(async () => {
  // 加载方案名称
  const plan = await loadPlanDetails(planId.value)
  planName.value = plan.plan_name
})
</script>
```

路由配置：
```javascript
{
  path: '/packing-plans/:id/changes',
  name: 'PackingPlanChanges',
  component: () => import('@/views/PackingPlans/ChangeHistory.vue'),
  meta: { title: '变更历史' }
}
```

---

## 📋 完整使用示例

### 示例：带变更历史的方案编辑器

```vue
<template>
  <div class="enhanced-plan-editor">
    <!-- 标签页 -->
    <el-tabs v-model="activeTab" type="border-card">
      <!-- 编辑器标签页 -->
      <el-tab-pane label="方案编辑" name="editor">
        <!-- 原有的编辑器内容 -->
        <div class="editor-content">
          <!-- ... -->
        </div>
      </el-tab-pane>

      <!-- 变更历史标签页 -->
      <el-tab-pane label="变更历史" name="history">
        <change-history :plan-id="planId" ref="historyRef" />
      </el-tab-pane>

      <!-- 版本记录标签页 -->
      <el-tab-pane label="版本记录" name="versions">
        <!-- 版本历史组件 -->
      </el-tab-pane>
    </el-tabs>

    <!-- 发布确认对话框with Changelog -->
    <changelog-preview
      v-model="publishDialogVisible"
      :plan-id="planId"
      :show-confirm="true"
      @confirm="handlePublish"
    />
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import ChangeHistory from './components/ChangeHistory.vue'
import ChangelogPreview from './components/ChangelogPreview.vue'

const route = useRoute()
const activeTab = ref('editor')
const planId = ref(Number(route.params.id))
const historyRef = ref(null)
const publishDialogVisible = ref(false)

// 切换到变更历史标签时刷新数据
watch(activeTab, (newTab) => {
  if (newTab === 'history') {
    historyRef.value?.loadChanges()
  }
})

const handlePublish = async (changelog) => {
  // 发布逻辑
  console.log('Publishing with changelog:', changelog)
}
</script>
```

---

## 🎨 样式定制

所有组件都使用 Element Plus 的 CSS 变量，可以通过修改主题色来定制：

```scss
// 在 styles/variables.scss 中
:root {
  --el-color-primary: #409eff;
  --el-color-success: #67c23a;
  --el-color-warning: #e6a23c;
  --el-color-danger: #f56c6c;
  --el-color-info: #909399;
}
```

---

## 🔔 注意事项

1. **权限控制**: 所有用户都可以查看变更历史（基于后端设计）
2. **性能**: 变更历史支持分页，建议每页50-100条
3. **刷新**: 执行增删改操作后，可调用 `loadChanges()` 刷新列表
4. **归档**: 方案发布后变更自动归档，可通过筛选查看

---

## 📝 更新现有文件

如需在现有页面添加变更历史，只需：

1. 导入组件
2. 添加对话框/标签页
3. 绑定 planId
4. 添加触发按钮

**最小化修改示例**:
```vue
<!-- 只需添加3行代码 -->
<script setup>
import ChangeHistory from './components/ChangeHistory.vue'  // 1. 导入
const showHistory = ref(false)  // 2. 状态
</script>

<template>
  <el-button @click="showHistory = true">变更历史</el-button>  <!-- 3. 按钮 -->
  <el-dialog v-model="showHistory" title="变更历史" width="90%">
    <change-history :plan-id="planId" />  <!-- 4. 组件 -->
  </el-dialog>
</template>
```
