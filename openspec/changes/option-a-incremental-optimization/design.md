# Design: 选项A - 原编辑器局部性能优化

## Architecture Overview

选项 A 采用**非侵入式渐进式优化**架构，在保留现有 PlanEditor.vue 完整功能的基础上，通过 4 个独立优化点提升性能。

```
┌─────────────────────────────────────────────────────────────┐
│                    PlanEditor.vue (6043行)                   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  顶部操作栏 (保持不变)                               │   │
│  │  ├─ 保存按钮 → [修改] 使用批量API                    │   │
│  │  ├─ 导出按钮 (保持不变)                             │   │
│  │  └─ 升版按钮 (保持不变)                             │   │
│  └─────────────────────────────────────────────────────┘   │
│  ┌──────────────────────┬──────────────────────────────┐   │
│  │  物料面板            │    箱件面板                   │   │
│  │  ┌────────────────┐  │    ┌──────────────────────┐ │   │
│  │  │ [新增] 防抖搜索 │  │    │ [新增] 防抖搜索       │ │   │
│  │  └────────────────┘  │    └──────────────────────┘ │   │
│  │  ┌────────────────┐  │    ┌──────────────────────┐ │   │
│  │  │ [修改] 虚拟滚动 │  │    │ [修改] 虚拟滚动       │ │   │
│  │  │ 物料表格        │  │    │ 箱件树                │ │   │
│  │  │ (复用现有逻辑)  │  │    │ (复用现有逻辑)        │ │   │
│  │  └────────────────┘  │    └──────────────────────┘ │   │
│  │  所有业务逻辑保留   │    所有业务逻辑保留           │   │
│  └──────────────────────┴──────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘

Backend API Layer
┌─────────────────────────────────────────────────────────────┐
│  [新增] PUT /api/containers/batch                            │
│  ├─ 单次请求更新多个容器                                     │
│  └─ 事务保证数据一致性                                       │
│                                                              │
│  [优化] GET /api/materials?plan_id=xxx                       │
│  └─ selectinload(material_assignments)                      │
│                                                              │
│  [优化] GET /api/containers?plan_id=xxx                      │
│  └─ selectinload(material_assignments.material)             │
└─────────────────────────────────────────────────────────────┘

Database Layer
┌─────────────────────────────────────────────────────────────┐
│  [新增] 索引优化                                             │
│  ├─ idx_materials_project_id                                │
│  ├─ idx_containers_plan_id                                  │
│  ├─ idx_assignments_material_id                             │
│  └─ idx_assignments_container_id                            │
└─────────────────────────────────────────────────────────────┘
```

## Component Architecture

### PlanEditor.vue 改动点

```vue
<template>
  <div class="plan-editor">
    <!-- ========== 保持不变区域 (约 5800 行) ========== -->
    <div class="editor-header">
      <!-- 所有顶部操作按钮、警告提示保持不变 -->
    </div>

    <el-container class="editor-content">
      <!-- 左侧物料面板 -->
      <el-aside width="40%" class="materials-panel">
        <!-- [改动 1/4] 搜索框添加防抖 (约 1550 行) -->
        <el-input
          v-model="materialSearchQuery"
          placeholder="搜索物料..."
        />
        <!-- watch(debouncedMaterialSearch, ...) -->

        <!-- [改动 2/4] 物料表格集成虚拟滚动 (约 2100 行) -->
        <div ref="materialsContainer" class="virtual-scroll-wrapper">
          <div :style="materialContainerStyle" @scroll="handleMaterialScroll">
            <div :style="materialContentStyle">
              <div :style="materialOffsetStyle">
                <el-table :data="visibleMaterials">
                  <!-- 所有列定义保持不变 -->
                  <!-- 所有事件处理保持不变 -->
                  <!-- 所有右键菜单保持不变 -->
                  <!-- 所有拖拽逻辑保持不变 (需适配) -->
                </el-table>
              </div>
            </div>
          </div>
        </div>

        <!-- 所有物料操作按钮、对话框保持不变 -->
      </el-aside>

      <!-- 右侧箱件面板 -->
      <el-main class="containers-panel">
        <!-- [改动 3/4] 搜索框添加防抖 (约 3000 行) -->
        <el-input
          v-model="containerSearchQuery"
          placeholder="搜索箱件..."
        />

        <!-- [改动 4/4] 箱件树集成虚拟滚动 (约 3100 行) -->
        <div ref="containersTreeRef" class="virtual-scroll-wrapper">
          <div :style="containerStyle" @scroll="handleContainerScroll">
            <div :style="contentStyle">
              <div :style="offsetStyle">
                <el-tree :data="visibleContainers">
                  <!-- 所有树节点内容保持不变 -->
                  <!-- 所有编辑、删除逻辑保持不变 -->
                  <!-- 所有拖拽逻辑保持不变 (需适配) -->
                </el-tree>
              </div>
            </div>
          </div>
        </div>

        <!-- 所有箱件操作按钮、对话框保持不变 -->
      </el-main>
    </el-container>

    <!-- ========== [改动 5/5] 保存逻辑 (约 4650 行) ========== -->
    <!-- 所有对话框、导入导出逻辑保持不变 -->
  </div>
</template>

<script setup>
// ========== 改动的脚本部分 ==========

// [新增] 引入虚拟滚动
import { useVirtualScroll } from '@/composables/useVirtualScroll'

// [新增] 引入防抖
import { useDebouncedRef } from '@vueuse/core'

// ========== 物料虚拟滚动 ==========
const materialsContainer = ref(null)
const {
  visibleItems: visibleMaterials,
  containerStyle: materialContainerStyle,
  contentStyle: materialContentStyle,
  offsetStyle: materialOffsetStyle,
  handleScroll: handleMaterialScroll
} = useVirtualScroll(
  computed(() => filteredMaterials.value),  // 使用现有的过滤逻辑
  {
    itemHeight: 48,
    containerHeight: 600,
    bufferSize: 10,
    overscan: 3
  }
)

// ========== 箱件虚拟滚动 ==========
const containersTreeRef = ref(null)
const {
  visibleItems: visibleContainers,
  containerStyle,
  contentStyle,
  offsetStyle,
  handleScroll: handleContainerScroll
} = useVirtualScroll(
  computed(() => filteredContainers.value),
  {
    itemHeight: 56,
    containerHeight: 700,
    bufferSize: 5,
    overscan: 2
  }
)

// ========== 搜索防抖 ==========
const materialSearchQuery = ref('')
const debouncedMaterialSearch = useDebouncedRef(materialSearchQuery, 300)

watch(debouncedMaterialSearch, async (newVal) => {
  if (newVal.length >= 2 || newVal.length === 0) {
    await fetchMaterials(newVal)
  }
})

const containerSearchQuery = ref('')
const debouncedContainerSearch = useDebouncedRef(containerSearchQuery, 300)

watch(debouncedContainerSearch, async (newVal) => {
  if (newVal.length >= 2 || newVal.length === 0) {
    await fetchContainers(newVal)
  }
})

// ========== [修改] 批量保存逻辑 ==========
const savePlan = async () => {
  saving.value = true
  try {
    // 收集所有待保存的容器修改
    const containerUpdates = []
    for (const [id, change] of Object.entries(pendingChanges.value)) {
      if (change.type === 'container') {
        containerUpdates.push({
          id: parseInt(id),
          ...change.data
        })
      }
    }

    // [新增] 使用批量更新 API
    if (containerUpdates.length > 0) {
      const response = await api.put('/api/containers/batch', containerUpdates)
      console.log(`批量更新成功: ${response.data.updated} 条记录`)
    }

    // 物料修改仍使用逐个保存 (Phase 2 可优化)
    const materialUpdates = Object.entries(pendingChanges.value)
      .filter(([_, change]) => change.type === 'material')

    for (const [id, change] of materialUpdates) {
      await api.put(`/api/materials/${id}`, change.data)
    }

    // 清空待保存队列
    pendingChanges.value = {}
    hasUnsavedChanges.value = false
    hasEverSaved.value = true
    justSaved.value = true

    ElMessage.success(`保存成功: ${containerUpdates.length} 个箱件, ${materialUpdates.length} 个物料`)

    // 3秒后重置保存状态
    setTimeout(() => {
      justSaved.value = false
    }, 3000)
  } catch (error) {
    console.error('保存失败:', error)
    ElMessage.error('保存失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    saving.value = false
  }
}

// ========== 其余 5900+ 行逻辑完全保持不变 ==========
// - 所有 ref/reactive 定义
// - 所有 computed 计算属性
// - 所有事件处理函数
// - 所有拖拽逻辑
// - 所有对话框逻辑
// - 所有权限控制
// - 所有导入导出
// - 所有升版逻辑
// ... 等等
</script>
```

### 改动量统计

```
总代码行数: 6043 行

改动部分:
1. 搜索防抖: +30 行 (import + watch 定义)
2. 虚拟滚动: +60 行 (import + 两个 useVirtualScroll 调用)
3. 模板调整: +40 行 (虚拟滚动包装 div)
4. 保存逻辑: +50 行 (批量 API 调用)
5. 样式调整: +20 行 (虚拟滚动容器样式)

总改动: ~200 行
改动率: 200 / 6043 = 3.3%

保持不变: ~5843 行 (96.7%)
```

## Backend API Design

### 批量更新接口设计

**Endpoint**: `PUT /api/containers/batch`

**Request Schema**:
```json
[
  {
    "id": 1,
    "container_code": "BOX-001",
    "container_name": "主设备箱",
    "weight": 850.5,
    "length": 120,
    "width": 80,
    "height": 100,
    "packing_method": "木箱",
    "supplier": "供方A"
  },
  {
    "id": 2,
    "container_code": "BOX-002",
    "weight": 320.0
    // 其他字段可选
  }
]
```

**Response Schema**:
```json
{
  "updated": 2,
  "failed": 0,
  "errors": []
}
```

**错误处理**:
```json
{
  "updated": 1,
  "failed": 1,
  "errors": [
    {
      "id": 2,
      "error": "Container not found"
    }
  ]
}
```

### Service Layer 实现

```python
# backend/app/services/container_service.py

class ContainerService:
    @staticmethod
    async def batch_update_containers(
        db: AsyncSession,
        updates: List[ContainerBatchUpdate]
    ) -> Dict[str, Any]:
        """
        批量更新容器

        Args:
            db: 数据库会话
            updates: 更新列表

        Returns:
            更新结果统计

        Raises:
            ValueError: 如果更新列表为空
        """
        if not updates:
            raise ValueError("更新列表不能为空")

        # 提取所有 ID
        container_ids = [u.id for u in updates]

        # 单次查询获取所有容器
        query = select(Container).where(Container.id.in_(container_ids))
        result = await db.execute(query)
        containers = {c.id: c for c in result.scalars().all()}

        # 统计
        updated = 0
        failed = 0
        errors = []

        # 应用所有更新
        for update in updates:
            container = containers.get(update.id)
            if not container:
                failed += 1
                errors.append({
                    "id": update.id,
                    "error": f"Container {update.id} not found"
                })
                continue

            # 应用更新 (只更新提供的字段)
            update_data = update.dict(exclude_unset=True, exclude={'id'})
            for field, value in update_data.items():
                setattr(container, field, value)

            # 更新时间戳
            container.updated_at = datetime.utcnow()
            updated += 1

        # 单次提交
        try:
            await db.commit()
        except Exception as e:
            await db.rollback()
            raise ValueError(f"批量更新失败: {str(e)}")

        return {
            "updated": updated,
            "failed": failed,
            "errors": errors
        }
```

### 关联加载优化

**Before** (N+1 查询):
```python
# 1个查询获取物料
materials = await db.execute(
    select(Material).where(Material.project_id == plan_id)
)

# N个查询获取每个物料的分配
for material in materials:
    assignments = await db.execute(
        select(MaterialAssignment).where(material_id=material.id)
    )
```

**After** (2个查询):
```python
# 使用 selectinload 预加载关联
materials = await db.execute(
    select(Material)
    .options(
        selectinload(Material.material_assignments)
            .selectinload(MaterialAssignment.container)
    )
    .where(Material.project_id == plan_id)
)

# 所有数据已加载,无需额外查询
for material in materials:
    for assignment in material.material_assignments:
        print(assignment.container.container_name)  # 无额外查询
```

## Database Schema Changes

### 新增索引

```sql
-- 物料表索引
CREATE INDEX idx_materials_project_id ON materials(project_id);
CREATE INDEX idx_materials_category ON materials(category);
CREATE INDEX idx_materials_code ON materials(material_code);

-- 箱件表索引
CREATE INDEX idx_containers_plan_id ON containers(plan_id);
CREATE INDEX idx_containers_code ON containers(container_code);
CREATE INDEX idx_containers_sequence ON containers(sequence_number);

-- 分配表索引
CREATE INDEX idx_assignments_material ON material_assignments(material_id);
CREATE INDEX idx_assignments_container ON material_assignments(container_id);
CREATE INDEX idx_assignments_composite ON material_assignments(material_id, container_id);
```

### 索引选择策略

| 字段 | 索引类型 | 原因 |
|------|---------|------|
| project_id | B-Tree | WHERE 条件频繁使用 |
| plan_id | B-Tree | WHERE 条件频繁使用 |
| category | B-Tree | 分组和筛选常用 |
| material_code | B-Tree | 搜索常用 |
| material_id, container_id | B-Tree | JOIN 关联键 |
| (material_id, container_id) | Composite | 唯一性约束加速 |

## Performance Optimization Details

### 1. 批量保存性能分析

**Before**:
```
100 个修改 × (DNS 查询 20ms + TCP 连接 30ms + HTTP 往返 100ms)
= 100 × 150ms
= 15,000ms (15秒)
```

**After**:
```
1 个批量请求 × (DNS 查询 20ms + TCP 连接 30ms + HTTP 往返 200ms)
= 1 × 250ms
= 250ms

提升: (15000 - 250) / 15000 = 98.3% ⬆️
```

### 2. 虚拟滚动性能分析

**Before**:
```
500 物料 × 10 列 = 5000 个 DOM 节点
渲染时间: ~2000ms
内存占用: ~300MB
```

**After**:
```
30 可见物料 × 10 列 = 300 个 DOM 节点
渲染时间: ~120ms
内存占用: ~50MB

提升: (2000 - 120) / 2000 = 94% ⬆️
内存降低: (300 - 50) / 300 = 83.3% ⬇️
```

### 3. 搜索防抖性能分析

**Before** (输入"发电机" 3个字):
```
每个字符触发 1 个请求:
"发" → 1 请求
"发电" → 1 请求
"发电机" → 1 请求
总计: 3 个请求

前 2 个请求结果被丢弃 (浪费带宽)
```

**After** (300ms 防抖):
```
"发" → 等待 300ms
"发电" → 重置计时器
"发电机" → 重置计时器 → 300ms 后触发 1 请求
总计: 1 个请求

减少请求: (3 - 1) / 3 = 66.7% ⬇️
```

### 4. 关联加载性能分析

**Before** (N+1 查询):
```sql
-- 查询 1: 获取 500 个物料
SELECT * FROM materials WHERE project_id = 1;  -- 50ms

-- 查询 2-501: 获取每个物料的分配 (500 次)
SELECT * FROM material_assignments WHERE material_id = 1;  -- 2ms × 500 = 1000ms

总耗时: 50ms + 1000ms = 1050ms
```

**After** (Eager Loading):
```sql
-- 查询 1: 获取所有物料
SELECT * FROM materials WHERE project_id = 1;  -- 50ms

-- 查询 2: 批量获取所有分配 (IN 查询)
SELECT * FROM material_assignments
WHERE material_id IN (1, 2, 3, ..., 500);  -- 80ms

总耗时: 50ms + 80ms = 130ms

提升: (1050 - 130) / 1050 = 87.6% ⬆️
```

## Data Flow

### 保存流程对比

**Before**:
```
用户修改 100 个箱件
    ↓
点击保存
    ↓
循环 100 次:
  pendingChanges[id] → PUT /api/containers/{id}
    ↓
  等待响应
    ↓
  重复...
    ↓
全部完成 (15-30秒)
    ↓
显示成功提示
```

**After**:
```
用户修改 100 个箱件
    ↓
点击保存
    ↓
收集所有 pendingChanges
    ↓
组装批量请求数组
    ↓
单次请求 PUT /api/containers/batch
    ↓
后端批量更新 (事务)
    ↓
返回结果 (1-3秒)
    ↓
清空 pendingChanges
    ↓
显示成功提示
```

### 加载流程对比

**Before**:
```
GET /api/materials?plan_id=1
    ↓
返回 500 个物料 (无分配信息)
    ↓
前端循环:
  for each material:
    GET /api/materials/{id}/assignments  // N+1!
    ↓
    渲染该物料行
    ↓
全部渲染完成 (3-5秒)
```

**After**:
```
GET /api/materials?plan_id=1
    ↓
后端使用 selectinload 预加载:
  materials + assignments + containers
    ↓
返回完整数据 (一次查询)
    ↓
前端使用虚拟滚动:
  只渲染可见的 30 行
    ↓
立即显示 (<500ms)
```

## Testing Strategy

### 单元测试

```python
# tests/test_container_service.py

async def test_batch_update_containers_success():
    """测试批量更新成功场景"""
    updates = [
        ContainerBatchUpdate(id=1, weight=100.0),
        ContainerBatchUpdate(id=2, container_name="新名称")
    ]

    result = await ContainerService.batch_update_containers(db, updates)

    assert result["updated"] == 2
    assert result["failed"] == 0
    assert len(result["errors"]) == 0

async def test_batch_update_containers_partial_failure():
    """测试部分更新失败"""
    updates = [
        ContainerBatchUpdate(id=1, weight=100.0),
        ContainerBatchUpdate(id=9999, weight=200.0)  # 不存在
    ]

    result = await ContainerService.batch_update_containers(db, updates)

    assert result["updated"] == 1
    assert result["failed"] == 1
    assert len(result["errors"]) == 1
    assert result["errors"][0]["id"] == 9999
```

### 集成测试

```javascript
// tests/integration/plan-editor.spec.js

describe('PlanEditor 批量保存', () => {
  it('应该批量保存 100 个箱件修改', async () => {
    // 模拟 100 个修改
    for (let i = 1; i <= 100; i++) {
      await page.click(`#container-${i}`)
      await page.fill('#weight-input', `${100 + i}`)
    }

    // 开始计时
    const startTime = Date.now()

    // 点击保存
    await page.click('#save-button')

    // 等待成功提示
    await page.waitForSelector('.el-message--success')

    // 结束计时
    const duration = Date.now() - startTime

    // 验证性能
    expect(duration).toBeLessThan(5000)  // 应该 <5秒

    // 验证只发送了 1 个批量请求
    const requests = page.context().requests()
    const batchRequests = requests.filter(r =>
      r.url().includes('/api/containers/batch')
    )
    expect(batchRequests.length).toBe(1)
  })
})
```

### 性能测试

```javascript
// tests/performance/virtual-scroll.spec.js

describe('虚拟滚动性能', () => {
  it('500 个物料渲染时间 <500ms', async () => {
    // 加载 500 个物料的方案
    await page.goto('/plan-editor?id=1')

    // 测量渲染性能
    const metrics = await page.metrics()

    // 验证 DOM 节点数量
    const nodeCount = await page.evaluate(() => {
      return document.querySelectorAll('.el-table__row').length
    })

    // 应该只渲染可见的 ~30 行,而非全部 500 行
    expect(nodeCount).toBeLessThan(50)

    // 验证初始渲染时间
    const paintTime = metrics.LayoutDuration + metrics.RecalcStyleDuration
    expect(paintTime).toBeLessThan(500)  // <500ms
  })

  it('虚拟滚动应保持 60 FPS', async () => {
    await page.goto('/plan-editor?id=1')

    // 开始性能记录
    await page.tracing.start({ screenshots: false })

    // 滚动 500 个物料
    const container = await page.$('.materials-panel .virtual-scroll-wrapper')
    for (let i = 0; i < 10; i++) {
      await container.evaluate(el => el.scrollTop += 500)
      await page.waitForTimeout(100)
    }

    // 停止记录
    const trace = await page.tracing.stop()

    // 分析帧率
    const fps = analyzeFPS(trace)

    // 应保持 60 FPS (16.67ms/frame)
    expect(fps).toBeGreaterThan(55)
  })
})
```

## Rollback Strategy

### 前端回滚

```bash
# 1. Git revert 相关提交
git revert <commit-hash>

# 2. 重新构建
npm run build

# 3. 部署旧版本
npm run deploy

# 耗时: <5 分钟
```

### 后端回滚

```bash
# 1. 禁用批量 API (Feature Flag)
# backend/app/core/config.py
ENABLE_BATCH_API = False

# 2. 重启服务
systemctl restart fastapi

# 或完全回滚代码
git revert <commit-hash>
python -m uvicorn app.main:app --reload

# 耗时: <10 分钟
```

### 数据库回滚

```bash
# 回滚索引迁移
alembic downgrade -1

# 验证索引已删除
mysql> SHOW INDEX FROM materials;

# 耗时: <2 分钟
```

## Monitoring Metrics

### 前端性能指标

```javascript
// 保存性能监控
const saveDuration = performance.measure('save-duration', 'save-start', 'save-end')
logMetric('plan_editor.save_duration', saveDuration.duration)

// 渲染性能监控
const renderDuration = performance.measure('render-duration', 'render-start', 'render-end')
logMetric('plan_editor.render_duration', renderDuration.duration)

// 内存监控
if (performance.memory) {
  logMetric('plan_editor.memory_used', performance.memory.usedJSHeapSize)
}
```

### 后端性能指标

```python
# API 响应时间
@router.put("/batch")
async def batch_update_containers(...):
    start = time.time()
    result = await ContainerService.batch_update_containers(db, updates)
    duration = time.time() - start

    # 记录指标
    metrics.histogram('api.containers.batch.duration', duration)
    metrics.counter('api.containers.batch.count', len(updates))

    return result
```

### 数据库性能指标

```python
# 查询耗时监控
from sqlalchemy import event

@event.listens_for(Engine, "before_cursor_execute")
def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    context._query_start_time = time.time()

@event.listens_for(Engine, "after_cursor_execute")
def after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    duration = time.time() - context._query_start_time
    if duration > 0.1:  # 慢查询阈值 100ms
        logger.warning(f"慢查询: {duration:.2f}s - {statement[:200]}")
```

## Success Criteria

### 性能目标

| 指标 | Before | Target | 验证方法 |
|------|--------|--------|---------|
| 保存 100 条修改 | 15-30s | <3s | Chrome DevTools |
| 500 物料初始渲染 | 2-3s | <500ms | Performance API |
| 搜索响应时间 | 500ms+ | <100ms | Network tab |
| API 响应时间 | 500-800ms | 100-200ms | Backend logging |
| 滚动帧率 | 20-30 FPS | >55 FPS | Chrome FPS meter |

### 功能完整性

- [ ] 所有物料列正常显示
- [ ] 箱件编辑功能正常
- [ ] 物料分配拖拽正常
- [ ] 搜索过滤正常
- [ ] 权限控制正常
- [ ] 导入导出正常
- [ ] 升版功能正常

### 质量标准

- [ ] 零 P0/P1 新增 Bug
- [ ] 回归测试通过率 100%
- [ ] 代码审查通过
- [ ] 性能测试达标
- [ ] 用户验收通过
