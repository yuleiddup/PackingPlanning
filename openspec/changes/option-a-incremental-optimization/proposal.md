# Proposal: 选项A - 原编辑器局部性能优化

## Why

用户反馈装箱方案编辑器在保存时存在性能问题："保存方案时还是逐个储层数据的"，导致保存操作耗时过长。同时，当物料和箱件数量达到 500+ 时，页面响应变慢。

**核心问题**：
1. **保存性能问题**：保存时发送 100+ 个独立的 PUT 请求，导致保存耗时 10-30 秒
2. **DOM 渲染性能**：大量数据时渲染 500+ DOM 元素导致页面卡顿
3. **搜索响应延迟**：实时搜索未防抖，每次输入都触发 API 请求
4. **N+1 查询问题**：后端未使用关联加载，产生大量数据库查询

**优点**：
- ✅ 保留现有 PlanEditor.vue 的所有功能（6000+ 行业务逻辑）
- ✅ 风险最小，不影响现有业务流程
- ✅ 用户无需学习新界面
- ✅ 可以逐步推进，每个优化独立实施

## What Changes

### 核心优化点

1. **批量保存 API（最高优先级）**
   - 新增 `PUT /api/containers/batch` 批量更新接口
   - 前端合并所有待保存修改为单个批量请求
   - **预期效果**：保存时间从 10-30s 降至 1-3s（90-95% 性能提升）

2. **虚拟滚动（高优先级）**
   - 在物料表格和箱件树上集成现有 `useVirtualScroll` composable
   - 仅渲染可见区域的 DOM 元素（约 20-30 项）
   - **预期效果**：大数据集渲染时间从 2-3s 降至 <500ms

3. **UX 增强：物料数量可视化（高优先级）** ⭐ 新增亮点
   - 物料表格新增"分配状态"列，显示 `已分配/总数量` (如: 5/10)
   - 通过颜色标识分配状态：
     - 🔴 未分配（0/总数）- 红色徽章
     - 🟡 部分分配（<总数）- 橙色徽章
     - 🟢 完全分配（=总数）- 绿色徽章
   - **预期效果**：用户一眼识别物料分配进度

4. **UX 增强：箱件操作按钮优化（中优先级）** ⭐ 新增亮点
   - 箱件面板顶部操作按钮合并为下拉菜单
   - 主要操作：新增箱件（保留为主按钮）
   - 次要操作合并到"更多操作 ▾"下拉菜单：
     - 批量重编号
     - 批量删除
     - 导出箱件清单
     - 清空所有箱件
   - **预期效果**：减少UI拥挤，提升界面简洁度

5. **搜索防抖（中优先级）**
   - 物料/箱件搜索框添加 300ms 防抖
   - 避免每次输入都触发 API 请求
   - **预期效果**：减少 70-80% 的搜索 API 请求

6. **后端关联加载（中优先级）**
   - 使用 SQLAlchemy `selectinload()` 预加载关联数据
   - 添加数据库索引：materials.project_id, containers.plan_id
   - **预期效果**：API 响应时间从 500-800ms 降至 100-200ms

7. **前端缓存（低优先级）**
   - 实施 LRU 缓存策略缓存常用数据
   - 智能失效策略（5-10 分钟 TTL）
   - **预期效果**：减少 50-60% 重复 API 请求

### 不改变的内容

- ✅ 保留所有现有功能：物料信息完整展示、箱件编辑/新增、物料分配、拖拽操作
- ✅ 保留现有 UI 布局和交互逻辑
- ✅ 保留权限管理和只读模式
- ✅ 保留导出/导入功能
- ✅ 保留升版和状态管理

## Impact

### Affected Specs
- `backend-api`: 新增批量更新接口
- `database-schema`: 添加性能索引
- `frontend-editor`: 集成虚拟滚动、防抖、批量保存

### Affected Code

**Frontend**：
- `frontend/src/views/PackingPlans/PlanEditor.vue` - 主编辑器文件（约 200 行改动）
  - 集成虚拟滚动到物料表格（第 2000-2500 行区域）
  - 集成虚拟滚动到箱件树（第 3000-3500 行区域）
  - 添加搜索防抖（第 1500-1600 行区域）
  - 修改保存逻辑使用批量 API（第 4500-4800 行区域）

**Backend**：
- `backend/app/api/containers.py` - 新增批量更新端点（+40 行）
- `backend/app/services/container_service.py` - 批量更新服务方法（+60 行）
- `backend/app/services/material_service.py` - 关联加载优化（~20 行改动）
- `backend/app/schemas/container.py` - 批量更新 Schema（+15 行）
- `backend/alembic/versions/xxx_performance_indexes.py` - 新增数据库索引迁移

**Database**：
- 新增索引：`idx_materials_project_id`, `idx_containers_plan_id`, `idx_assignments_material_id`

### 代码改动量估算
- Frontend: ~300 行改动 / 6043 行总代码 = 5.0% 改动率
  - 批量保存逻辑: ~50 行
  - 虚拟滚动集成: ~60 行
  - 物料分配状态可视化: ~40 行 ⭐
  - 箱件操作按钮优化: ~50 行 ⭐
  - 搜索防抖: ~30 行
  - 样式调整: ~70 行
- Backend: ~135 行新增代码
- Database: 1 个迁移文件

## Root Cause Analysis

### 1. 批量保存性能问题

**现状**：
```javascript
// 当前保存逻辑（PlanEditor.vue 约 4600 行）
for (const change of pendingChanges) {
  await api.put(`/api/containers/${change.id}`, change.data)  // 逐个请求
}
```

**问题**：
- 100 个修改 = 100 个 HTTP 请求
- 每个请求开销：DNS 查询、TCP 连接、TLS 握手、HTTP 往返
- 串行执行，总耗时 = 单个请求时间 × 请求数量

**根本原因**：
- 后端未提供批量更新接口
- 前端按单条记录保存

### 2. DOM 渲染性能问题

**现状**：
```vue
<!-- 物料表格（PlanEditor.vue 约 2100 行） -->
<el-table :data="filteredMaterials">
  <el-table-column v-for="col in columns" />  <!-- 渲染所有 500+ 行 -->
</el-table>
```

**问题**：
- 500 物料 × 10 列 = 5000 个 DOM 节点
- 每次滚动都重绘所有节点
- 浏览器渲染引擎负载过高

**根本原因**：
- 未使用虚拟滚动技术
- 渲染所有数据而非可见数据

### 3. 搜索响应延迟

**现状**：
```javascript
// 搜索输入监听（PlanEditor.vue 约 1550 行）
watch(searchQuery, (newVal) => {
  fetchMaterials(newVal)  // 每次输入立即触发
})
```

**问题**：
- 用户输入"发电机"（3 个字）→ 触发 3 次 API 请求
- 网络请求阻塞后续输入响应
- 服务器压力增大

**根本原因**：
- 未实施防抖策略
- 实时响应设计不合理

### 4. N+1 查询问题

**现状**：
```python
# material_service.py 当前代码
materials = await db.execute(select(Material).where(...))
for material in materials:
    assignments = await db.execute(  # N+1 查询
        select(MaterialAssignment).where(material_id=material.id)
    )
```

**问题**：
- 获取 500 个物料 = 1 个查询 + 500 个关联查询 = 501 个数据库查询
- 数据库连接池耗尽
- 响应时间随数据量线性增长

**根本原因**：
- 未使用 ORM 关联加载（selectinload）
- 缺少数据库索引

## Proposed Solution

### 1. 批量保存 API（Phase 1 - Week 1）

**Backend Implementation**：

```python
# backend/app/schemas/container.py
class ContainerBatchUpdate(BaseModel):
    """批量更新容器 Schema"""
    id: int
    container_code: Optional[str] = None
    container_name: Optional[str] = None
    weight: Optional[float] = None
    # ... 其他可选字段

# backend/app/services/container_service.py
async def batch_update_containers(
    db: AsyncSession,
    updates: List[ContainerBatchUpdate]
) -> Dict:
    """批量更新容器"""
    container_ids = [u.id for u in updates]

    # 单次查询获取所有容器
    query = select(Container).where(Container.id.in_(container_ids))
    result = await db.execute(query)
    containers = {c.id: c for c in result.scalars().all()}

    # 应用所有更新
    for update in updates:
        container = containers.get(update.id)
        if container:
            for field, value in update.dict(exclude_unset=True).items():
                if field != 'id':
                    setattr(container, field, value)

    # 单次提交
    await db.commit()
    return {"updated": len(updates)}

# backend/app/api/containers.py
@router.put("/batch", response_model=dict)
async def batch_update_containers(
    updates: List[ContainerBatchUpdate],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量更新容器接口"""
    result = await ContainerService.batch_update_containers(db, updates)
    return result
```

**Frontend Implementation**：

```javascript
// PlanEditor.vue 保存逻辑改造（约 4650 行位置）
const savePlan = async () => {
  saving.value = true
  try {
    // 收集所有待保存修改
    const containerUpdates = Object.values(pendingChanges.value)
      .filter(change => change.type === 'container')
      .map(change => ({
        id: change.id,
        ...change.data
      }))

    // 单次批量请求
    if (containerUpdates.length > 0) {
      await api.put('/api/containers/batch', containerUpdates)
    }

    // 清空待保存队列
    pendingChanges.value = {}
    hasUnsavedChanges.value = false
    ElMessage.success(`成功保存 ${containerUpdates.length} 条修改`)
  } catch (error) {
    ElMessage.error('保存失败: ' + error.message)
  } finally {
    saving.value = false
  }
}
```

### 2. 虚拟滚动集成（Phase 1 - Week 1-2）

**物料表格虚拟滚动**：

```vue
<!-- PlanEditor.vue 物料表格改造（约 2100 行位置） -->
<template>
  <div class="virtual-materials-container" ref="materialsContainer">
    <div :style="{ height: containerHeight + 'px', overflow: 'auto' }" @scroll="handleScroll">
      <div :style="{ height: totalHeight + 'px', position: 'relative' }">
        <div :style="{ transform: `translateY(${offsetY}px)` }">
          <el-table :data="visibleMaterials" height="auto">
            <el-table-column prop="material_code" label="物料编码" width="120" />
            <el-table-column prop="material_name" label="物料名称" width="200" />
            <el-table-column prop="component_drawing" label="组件图号" width="150" />
            <el-table-column prop="part_drawing" label="零件图号" width="150" />

            <!-- ⭐ 新增：分配状态列 -->
            <el-table-column label="分配状态" width="140" align="center">
              <template #default="{ row }">
                <el-tag
                  :type="getAssignmentStatusType(row)"
                  effect="dark"
                  size="small"
                >
                  {{ row.assigned_quantity || 0 }}/{{ row.quantity }}
                  <span style="margin-left: 4px">{{ getAssignmentStatusText(row) }}</span>
                </el-tag>
              </template>
            </el-table-column>

            <el-table-column prop="specification" label="规格" width="150" />
            <el-table-column prop="category" label="类别" width="100" />
            <!-- ... 其他列 -->
          </el-table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useVirtualScroll } from '@/composables/useVirtualScroll'

const materialsContainer = ref(null)
const {
  visibleItems: visibleMaterials,
  containerStyle,
  contentStyle,
  offsetStyle,
  handleScroll
} = useVirtualScroll(filteredMaterials, {
  itemHeight: 48,  // 表格行高
  containerHeight: 600,
  bufferSize: 10
})

// ⭐ 新增：分配状态判断
const getAssignmentStatusType = (material) => {
  const assigned = material.assigned_quantity || 0
  const total = material.quantity || 0

  if (assigned === 0) return 'danger'    // 红色 - 未分配
  if (assigned < total) return 'warning' // 橙色 - 部分分配
  return 'success'                        // 绿色 - 完全分配
}

const getAssignmentStatusText = (material) => {
  const assigned = material.assigned_quantity || 0
  const total = material.quantity || 0

  if (assigned === 0) return '未分配'
  if (assigned < total) return '部分'
  return '完成'
}

// 其余逻辑保持不变...
</script>

<style scoped>
/* ⭐ 新增：分配状态徽章样式优化 */
.el-tag {
  font-weight: 500;
  font-family: 'Consolas', 'Monaco', monospace;
}
</style>
```

**箱件树虚拟滚动 + 操作按钮优化**：

```vue
<!-- PlanEditor.vue 箱件树改造（约 3100 行位置） -->
<template>
  <div class="containers-panel">
    <!-- ⭐ 新增：优化后的操作按钮区 -->
    <div class="panel-header">
      <el-input
        v-model="containerSearchQuery"
        placeholder="搜索箱件..."
        clearable
        style="width: 200px"
      />

      <!-- 主要操作：新增箱件 -->
      <el-button type="primary" @click="showCreateContainerDialog">
        <el-icon><Plus /></el-icon>
        新增箱件
      </el-button>

      <!-- ⭐ 次要操作：下拉菜单 -->
      <el-dropdown trigger="click" @command="handleContainerOperation">
        <el-button>
          更多操作
          <el-icon class="el-icon--right"><ArrowDown /></el-icon>
        </el-button>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item command="renumber">
              <el-icon><Sort /></el-icon>
              批量重编号
            </el-dropdown-item>
            <el-dropdown-item command="batchDelete" divided>
              <el-icon><Delete /></el-icon>
              批量删除
            </el-dropdown-item>
            <el-dropdown-item command="export">
              <el-icon><Download /></el-icon>
              导出箱件清单
            </el-dropdown-item>
            <el-dropdown-item command="clearAll" divided>
              <el-icon style="color: var(--el-color-danger)"><DeleteFilled /></el-icon>
              <span style="color: var(--el-color-danger)">清空所有箱件</span>
            </el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>

    <!-- 虚拟滚动箱件树 -->
    <div class="virtual-containers-tree" ref="containersTreeRef">
      <div :style="containerStyle" @scroll="handleContainerScroll">
        <div :style="contentStyle">
          <div :style="offsetStyle">
            <el-tree
              :data="visibleContainers"
              node-key="id"
              :props="{ label: 'container_name', children: 'material_assignments' }"
              @node-click="handleNodeClick"
              draggable
              @node-drop="handleDrop"
            >
              <!-- 树节点内容保持不变 -->
            </el-tree>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { Plus, ArrowDown, Sort, Delete, Download, DeleteFilled } from '@element-plus/icons-vue'

const {
  visibleItems: visibleContainers,
  containerStyle,
  contentStyle,
  offsetStyle,
  handleScroll: handleContainerScroll
} = useVirtualScroll(containers, {
  itemHeight: 56,  // 树节点高度
  containerHeight: 700,
  bufferSize: 5
})

// ⭐ 新增：统一的箱件操作处理
const handleContainerOperation = async (command) => {
  switch (command) {
    case 'renumber':
      await batchRenumberContainers()
      break
    case 'batchDelete':
      const selectedContainers = treeRef.value.getCheckedNodes()
      if (selectedContainers.length === 0) {
        ElMessage.warning('请先选择要删除的箱件')
        return
      }
      await ElMessageBox.confirm(
        `确定要删除 ${selectedContainers.length} 个箱件吗？`,
        '批量删除确认',
        { type: 'warning' }
      )
      await batchDeleteContainers(selectedContainers.map(c => c.id))
      break
    case 'export':
      await exportContainersList()
      break
    case 'clearAll':
      await ElMessageBox.confirm(
        '确定要清空所有箱件吗？此操作不可恢复！',
        '危险操作确认',
        { type: 'error', confirmButtonText: '确定清空' }
      )
      await clearAllContainers()
      break
  }
}
</script>

<style scoped>
.panel-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  border-bottom: 1px solid var(--el-border-color-light);
}
</style>
```

### 3. 搜索防抖（Phase 2 - Week 2）

```javascript
// PlanEditor.vue 搜索逻辑改造（约 1550 行位置）
import { useDebouncedRef } from '@vueuse/core'

// 物料搜索
const materialSearchQuery = ref('')
const debouncedMaterialSearch = useDebouncedRef(materialSearchQuery, 300)

watch(debouncedMaterialSearch, async (newVal) => {
  if (newVal.length >= 2 || newVal.length === 0) {
    await fetchMaterials(newVal)
  }
})

// 箱件搜索
const containerSearchQuery = ref('')
const debouncedContainerSearch = useDebouncedRef(containerSearchQuery, 300)

watch(debouncedContainerSearch, async (newVal) => {
  if (newVal.length >= 2 || newVal.length === 0) {
    await fetchContainers(newVal)
  }
})
```

### 4. 后端关联加载优化（Phase 2 - Week 2）

```python
# backend/app/services/material_service.py
from sqlalchemy.orm import selectinload, joinedload

async def get_materials_by_plan(db: AsyncSession, plan_id: int):
    """获取方案的所有物料（带关联加载）"""
    query = (
        select(Material)
        .options(
            selectinload(Material.material_assignments)
                .selectinload(MaterialAssignment.container),
            joinedload(Material.project)
        )
        .where(Material.project_id == plan_id)
        .order_by(Material.material_code)
    )
    result = await db.execute(query)
    return result.scalars().all()

# backend/app/services/container_service.py
async def get_containers_by_plan(db: AsyncSession, plan_id: int):
    """获取方案的所有箱件（带关联加载）"""
    query = (
        select(Container)
        .options(
            selectinload(Container.material_assignments)
                .selectinload(MaterialAssignment.material)
        )
        .where(Container.plan_id == plan_id)
        .order_by(Container.sequence_number)
    )
    result = await db.execute(query)
    return result.scalars().all()
```

**数据库索引迁移**：

```python
# backend/alembic/versions/xxx_performance_indexes.py
"""添加性能优化索引

Revision ID: perf_opt_001
"""
from alembic import op

def upgrade():
    # 物料表索引
    op.create_index('idx_materials_project_id', 'materials', ['project_id'])
    op.create_index('idx_materials_category', 'materials', ['category'])

    # 箱件表索引
    op.create_index('idx_containers_plan_id', 'containers', ['plan_id'])
    op.create_index('idx_containers_code', 'containers', ['container_code'])

    # 分配表复合索引
    op.create_index('idx_assignments_material', 'material_assignments', ['material_id'])
    op.create_index('idx_assignments_container', 'material_assignments', ['container_id'])

def downgrade():
    op.drop_index('idx_materials_project_id')
    op.drop_index('idx_materials_category')
    op.drop_index('idx_containers_plan_id')
    op.drop_index('idx_containers_code')
    op.drop_index('idx_assignments_material')
    op.drop_index('idx_assignments_container')
```

### 5. 前端缓存（Phase 3 - Week 3，可选）

```javascript
// PlanEditor.vue 添加缓存层（约 1200 行位置）
import { useCachedData } from '@/composables/useCachedData'

const { getCachedData, invalidateCache } = useCachedData()

// 带缓存的物料加载
const loadMaterialsWithCache = async (planId) => {
  return await getCachedData(
    `materials:${planId}`,
    () => api.get(`/api/materials?plan_id=${planId}`),
    { ttl: 5 * 60 * 1000 }  // 5分钟缓存
  )
}

// 带缓存的箱件加载
const loadContainersWithCache = async (planId) => {
  return await getCachedData(
    `containers:${planId}`,
    () => api.get(`/api/containers?plan_id=${planId}`),
    { ttl: 5 * 60 * 1000 }
  )
}

// 保存后失效缓存
const savePlan = async () => {
  await batchUpdateContainers(...)
  invalidateCache(/^(materials|containers):/)  // 正则失效相关缓存
}
```

## Success Metrics

### 性能指标

| 指标 | 当前 | 目标 | 测量方法 |
|------|------|------|----------|
| 保存时间（100条修改） | 10-30s | 1-3s | Chrome DevTools Network |
| 初始渲染时间（500+物料） | 2-3s | <500ms | Performance.mark() |
| 搜索响应时间 | 500ms+ | <100ms | Network latency |
| API 响应时间 | 500-800ms | 100-200ms | Backend logging |
| 内存占用（500+数据） | 300-500MB | <200MB | Chrome Task Manager |

### 用户体验指标

- ✅ 保存操作等待时间降低 80-90%
- ✅ 页面滚动流畅度提升（60 FPS）
- ✅ 搜索输入延迟降低 70-80%
- ✅ 零功能缺失，用户无需培训
- ⭐ **物料分配进度一目了然**（颜色徽章可视化）
- ⭐ **箱件操作更简洁**（按钮合并到下拉菜单）
- ⭐ **界面更清爽**（减少视觉噪音，提升专注度）

## Implementation Plan

### Phase 1: 核心性能优化（Week 1-2）

**Week 1**：
- [ ] Day 1-2: 实现批量保存 API（Backend）
  - ContainerBatchUpdate Schema
  - batch_update_containers 服务方法
  - PUT /api/containers/batch 端点
  - 单元测试和集成测试

- [ ] Day 3-4: 前端批量保存集成
  - 修改 PlanEditor.vue 保存逻辑
  - 合并 pendingChanges 为批量请求
  - 错误处理和重试机制
  - 用户反馈优化

- [ ] Day 5: 测试和验证
  - 保存性能测试（100+ 修改）
  - 错误场景测试
  - 回归测试

**Week 2**：
- [ ] Day 1-2: 虚拟滚动集成
  - 物料表格虚拟滚动
  - 箱件树虚拟滚动
  - 拖拽功能兼容性测试
  - 滚动性能优化

- [ ] Day 3: UX 增强实施 ⭐
  - 物料分配状态可视化（已分配/总数 + 颜色徽章）
  - 箱件操作按钮优化（下拉菜单合并）
  - UI 样式调整和优化

- [ ] Day 4: 搜索防抖实现
  - 物料搜索防抖
  - 箱件搜索防抖
  - 最小搜索长度限制

- [ ] Day 5: Phase 1 集成测试
  - 端到端测试
  - 性能基准测试
  - 用户验收测试
  - UX 改进效果验证 ⭐

### Phase 2: 后端优化（Week 3）

- [ ] Day 1-2: 关联加载优化
  - Material Service eager loading
  - Container Service eager loading
  - API 响应时间测试

- [ ] Day 3: 数据库索引
  - 创建迁移文件
  - 执行索引创建
  - 查询性能验证

- [ ] Day 4-5: 性能测试和调优
  - 负载测试
  - 数据库查询分析
  - 性能瓶颈排查

### Phase 3: 可选优化（Week 4，根据需要）

- [ ] Day 1-2: 前端缓存实现
  - useCachedData composable 集成
  - 缓存策略配置
  - 缓存失效机制

- [ ] Day 3-5: 全面测试和上线
  - 完整回归测试
  - 性能基准对比
  - 生产环境部署
  - 监控和告警配置

## Risks and Mitigation

| 风险 | 影响 | 概率 | 缓解措施 |
|------|------|------|----------|
| 批量 API 引入新 Bug | 高 | 低 | 全面单元测试、集成测试、金丝雀发布 |
| 虚拟滚动破坏拖拽功能 | 高 | 中 | 自定义拖拽处理器、充分测试 |
| 数据库索引影响写入性能 | 中 | 低 | 性能测试验证、必要时调整索引策略 |
| 防抖导致搜索体验下降 | 低 | 低 | 用户测试验证、调整防抖时间 |
| 缓存导致数据不一致 | 中 | 中 | 智能失效策略、强制刷新选项 |

## Dependencies

**现有依赖**：
- Vue 3 + Composition API
- Element Plus UI 组件库
- SQLAlchemy + aiomysql
- MySQL 8.0+

**新增依赖**：
- `@vueuse/core` - 用于防抖工具（前端已有）
- 现有 `useVirtualScroll` composable（前端已有）

**无需新增外部库**

## Rollback Plan

如果出现严重问题，可以快速回滚：

1. **前端回滚**：
   - Git revert 相关提交
   - 重新部署旧版本前端
   - 回滚时间：< 5 分钟

2. **后端回滚**：
   - 禁用批量 API 端点（feature flag）
   - 回滚数据库迁移（如果索引有问题）
   - 回滚时间：< 10 分钟

3. **数据库回滚**：
   ```bash
   alembic downgrade -1  # 回滚索引
   ```

## Testing Strategy

### 单元测试
- [ ] 批量更新 API 单元测试（Backend）
- [ ] 批量请求组装逻辑测试（Frontend）
- [ ] 虚拟滚动可见项计算测试
- [ ] 防抖函数测试

### 集成测试
- [ ] 批量保存端到端流程
- [ ] 虚拟滚动 + 拖拽功能
- [ ] 搜索防抖 + API 调用
- [ ] 关联加载数据完整性

### 性能测试
- [ ] 100 条修改批量保存性能
- [ ] 500+ 物料渲染性能
- [ ] 搜索响应时间测试
- [ ] 数据库查询性能测试

### 用户验收测试
- [ ] 保存功能正常
- [ ] 所有现有功能可用
- [ ] 性能提升可感知
- [ ] 无新增 Bug

## Monitoring and Observability

### 前端监控
```javascript
// 性能监控
performance.mark('save-start')
await savePlan()
performance.mark('save-end')
performance.measure('save-duration', 'save-start', 'save-end')

// 错误监控
window.addEventListener('error', (event) => {
  if (event.filename.includes('PlanEditor')) {
    logError('PlanEditor Error', event.error)
  }
})
```

### 后端监控
```python
# API 性能日志
@router.put("/batch")
async def batch_update_containers(...):
    start_time = time.time()
    result = await ContainerService.batch_update_containers(db, updates)
    duration = time.time() - start_time
    logger.info(f"Batch update completed: {len(updates)} items in {duration:.2f}s")
    return result
```

### 关键指标
- 批量保存平均耗时
- 批量保存失败率
- 虚拟滚动渲染帧率
- API 响应时间 P50/P95/P99
- 数据库查询耗时

## Open Questions

1. ✅ **已确认**：是否需要支持物料批量更新？
   - **答**: Phase 1 先实现容器批量更新，物料批量更新在 Phase 2 根据需要添加

2. ✅ **已确认**：虚拟滚动是否影响现有拖拽逻辑？
   - **答**: 需要适配，在 Phase 1 测试中验证

3. ❓ **待确认**：防抖时间是否需要用户可配置？
   - **建议**: 默认 300ms，后续根据用户反馈调整

4. ❓ **待确认**：数据库索引是否需要在生产环境低峰期创建？
   - **建议**: 索引创建使用 ONLINE 算法，不锁表

## Approval Requirements

- [ ] 产品负责人确认优化方案不影响现有功能
- [ ] 技术负责人审核批量 API 设计
- [ ] QA 团队确认测试计划覆盖充分
- [ ] DBA 审核数据库索引方案
- [ ] 运维团队确认监控和回滚预案

## Success Criteria

优化成功的标准：

✅ **性能提升**：
- 保存时间降低 ≥80%（从 10-30s 到 1-3s）
- 渲染时间降低 ≥70%（从 2-3s 到 <500ms）
- API 响应时间降低 ≥60%（从 500-800ms 到 100-200ms）

✅ **功能完整性**：
- 所有现有功能正常工作
- 零新增 Bug（P0/P1 级别）
- 回归测试通过率 100%

✅ **用户满意度**：
- 用户验收通过
- 无性能相关投诉
- 操作流畅度明显提升

## Related Changes

- 与 `optimize-editor-performance-ux` 方案互斥
- 可与 `optimize-data-performance` 方案协同
- 独立于其他功能开发

## Alternative Approaches Considered

1. **完全重写编辑器** → 拒绝（风险太高，参见选项 C）
2. **使用第三方虚拟表格库** → 拒绝（与 Element Plus 集成复杂）
3. **服务端分页** → 拒绝（不适合拖拽编辑场景）
4. **WebSocket 实时同步** → 推迟（当前非核心需求）

## Conclusion

选项 A 是最稳妥的优化方案，通过**最小改动**实现**最大性能提升**，同时**零功能缺失**。适合快速见效、风险可控的场景。

**核心优势**：
- ✅ 保留 100% 现有功能
- ✅ 4 周内完成实施
- ✅ 可逐步推进，每个 Phase 独立上线
- ✅ 回滚成本低

**适用场景**：
- 需要快速解决性能问题
- 用户已熟悉现有界面
- 开发资源有限
- 风险容忍度低
