# Tasks: 选项A - 原编辑器局部性能优化

## Phase 1: 核心性能优化 (Week 1-2)

### Week 1: 批量保存 API

#### Task 1.1: Backend - 批量更新 Schema 设计
- [ ] 创建 `ContainerBatchUpdate` Schema
  - 位置: `backend/app/schemas/container.py`
  - 字段: id (必填), 其他字段可选
  - 验证规则: id > 0, weight >= 0 等
  ```python
  class ContainerBatchUpdate(BaseModel):
      id: int = Field(..., gt=0, description="容器ID")
      container_code: Optional[str] = Field(None, max_length=50)
      container_name: Optional[str] = Field(None, max_length=200)
      weight: Optional[float] = Field(None, ge=0)
      # ... 其他可选字段
  ```
- **预计时间**: 2 hours
- **验收标准**: Schema 定义完整,通过 Pydantic 验证测试

#### Task 1.2: Backend - 批量更新服务方法
- [ ] 实现 `batch_update_containers` 方法
  - 位置: `backend/app/services/container_service.py`
  - 功能: 单次查询 + 批量更新 + 事务
  - 错误处理: 部分失败返回详细错误信息
  ```python
  @staticmethod
  async def batch_update_containers(
      db: AsyncSession,
      updates: List[ContainerBatchUpdate]
  ) -> Dict[str, Any]:
      # 1. 验证更新列表非空
      # 2. 单次查询获取所有容器
      # 3. 应用所有更新
      # 4. 统计成功/失败
      # 5. 提交事务
      pass
  ```
- **预计时间**: 4 hours
- **验收标准**: 通过单元测试,支持部分失败场景

#### Task 1.3: Backend - 批量更新 API 端点
- [ ] 创建 `PUT /api/containers/batch` 端点
  - 位置: `backend/app/api/containers.py`
  - 权限: 需要 current_user 认证
  - 响应: `{"updated": int, "failed": int, "errors": []}`
  ```python
  @router.put("/batch", response_model=dict)
  async def batch_update_containers(
      updates: List[ContainerBatchUpdate],
      db: AsyncSession = Depends(get_db),
      current_user: User = Depends(get_current_user)
  ):
      result = await ContainerService.batch_update_containers(db, updates)
      return result
  ```
- **预计时间**: 2 hours
- **验收标准**: Swagger 文档正确,手动测试通过

#### Task 1.4: Backend - 单元测试
- [ ] 编写批量更新测试用例
  - 位置: `backend/tests/services/test_container_service.py`
  - 场景:
    - 全部成功更新
    - 部分失败更新 (ID 不存在)
    - 空列表处理
    - 事务回滚测试
  ```python
  async def test_batch_update_success():
      pass
  async def test_batch_update_partial_failure():
      pass
  async def test_batch_update_empty_list():
      pass
  async def test_batch_update_rollback():
      pass
  ```
- **预计时间**: 4 hours
- **验收标准**: 覆盖率 ≥90%,所有测试通过

#### Task 1.5: Frontend - 批量保存逻辑改造
- [ ] 修改 PlanEditor.vue 保存函数
  - 位置: `frontend/src/views/PackingPlans/PlanEditor.vue` 约第 4650 行
  - 改动:
    1. 收集所有 pendingChanges 中的容器修改
    2. 组装批量请求数组
    3. 调用 `PUT /api/containers/batch`
    4. 处理响应和错误
    5. 清空 pendingChanges
  ```javascript
  const savePlan = async () => {
    saving.value = true
    try {
      // 收集容器修改
      const containerUpdates = Object.values(pendingChanges.value)
        .filter(change => change.type === 'container')
        .map(change => ({ id: change.id, ...change.data }))

      // 批量更新
      if (containerUpdates.length > 0) {
        const response = await api.put('/api/containers/batch', containerUpdates)
        console.log(`批量更新成功: ${response.data.updated} 条`)
      }

      // 清空队列
      pendingChanges.value = {}
      hasUnsavedChanges.value = false
      ElMessage.success('保存成功')
    } catch (error) {
      ElMessage.error('保存失败: ' + error.message)
    } finally {
      saving.value = false
    }
  }
  ```
- **预计时间**: 3 hours
- **验收标准**: 保存 100 条修改 <3 秒,网络面板只显示 1 个请求

#### Task 1.6: Integration - 端到端测试
- [ ] 测试批量保存完整流程
  - 准备: 创建测试方案,添加 100 个箱件
  - 执行: 修改所有箱件重量
  - 验证: 保存时间 <5 秒,数据库数据正确
  - 回归: 验证其他功能未受影响
- **预计时间**: 4 hours
- **验收标准**: 所有测试通过,性能达标

### Week 2: 虚拟滚动集成

#### Task 2.1: Frontend - 物料表格虚拟滚动
- [ ] 集成 useVirtualScroll 到物料表格
  - 位置: `frontend/src/views/PackingPlans/PlanEditor.vue` 约第 2100 行
  - 步骤:
    1. 引入 `useVirtualScroll` composable
    2. 包装表格容器添加滚动监听
    3. 使用 `visibleMaterials` 代替 `filteredMaterials`
    4. 应用 container/content/offset 样式
  ```vue
  <div ref="materialsContainer" class="virtual-scroll-wrapper">
    <div :style="materialContainerStyle" @scroll="handleMaterialScroll">
      <div :style="materialContentStyle">
        <div :style="materialOffsetStyle">
          <el-table :data="visibleMaterials">
            <!-- 表格列保持不变 -->
          </el-table>
        </div>
      </div>
    </div>
  </div>
  ```
  ```javascript
  const {
    visibleItems: visibleMaterials,
    containerStyle: materialContainerStyle,
    contentStyle: materialContentStyle,
    offsetStyle: materialOffsetStyle,
    handleScroll: handleMaterialScroll
  } = useVirtualScroll(computed(() => filteredMaterials.value), {
    itemHeight: 48,
    containerHeight: 600,
    bufferSize: 10,
    overscan: 3
  })
  ```
- **预计时间**: 6 hours
- **验收标准**: 500 物料渲染 <500ms, DOM 节点 <50 个

#### Task 2.2: Frontend - 箱件树虚拟滚动
- [ ] 集成 useVirtualScroll 到箱件树
  - 位置: `frontend/src/views/PackingPlans/PlanEditor.vue` 约第 3100 行
  - 步骤:
    1. 包装树容器添加滚动监听
    2. 使用 `visibleContainers` 代替 `containers`
    3. 应用样式
  ```vue
  <div ref="containersTreeRef" class="virtual-scroll-wrapper">
    <div :style="containerStyle" @scroll="handleContainerScroll">
      <div :style="contentStyle">
        <div :style="offsetStyle">
          <el-tree :data="visibleContainers" />
        </div>
      </div>
    </div>
  </div>
  ```
- **预计时间**: 6 hours
- **验收标准**: 500 箱件渲染 <500ms,树操作正常

#### Task 2.3: UX 增强 - 物料分配状态可视化 ⭐
- [ ] 在物料表格添加"分配状态"列
  - 位置: `frontend/src/views/PackingPlans/PlanEditor.vue` 约第 2100 行
  - 实现:
    ```vue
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
    ```
  - 添加状态判断函数:
    ```javascript
    const getAssignmentStatusType = (material) => {
      const assigned = material.assigned_quantity || 0
      const total = material.quantity || 0
      if (assigned === 0) return 'danger'    // 红色
      if (assigned < total) return 'warning' // 橙色
      return 'success'                        // 绿色
    }
    ```
- **预计时间**: 3 hours
- **验收标准**: 分配状态颜色正确显示，用户能一眼识别进度

#### Task 2.4: UX 增强 - 箱件操作按钮优化 ⭐
- [ ] 将箱件面板操作按钮合并为下拉菜单
  - 位置: `frontend/src/views/PackingPlans/PlanEditor.vue` 约第 3050 行
  - 实现:
    ```vue
    <div class="panel-header">
      <!-- 主要操作 -->
      <el-button type="primary" @click="showCreateContainerDialog">
        <el-icon><Plus /></el-icon>
        新增箱件
      </el-button>

      <!-- 次要操作下拉菜单 -->
      <el-dropdown @command="handleContainerOperation">
        <el-button>
          更多操作<el-icon class="el-icon--right"><ArrowDown /></el-icon>
        </el-button>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item command="renumber">批量重编号</el-dropdown-item>
            <el-dropdown-item command="batchDelete">批量删除</el-dropdown-item>
            <el-dropdown-item command="export">导出箱件清单</el-dropdown-item>
            <el-dropdown-item command="clearAll">清空所有箱件</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>
    ```
  - 统一操作处理函数:
    ```javascript
    const handleContainerOperation = async (command) => {
      switch (command) {
        case 'renumber': await batchRenumberContainers(); break
        case 'batchDelete': await confirmAndBatchDelete(); break
        case 'export': await exportContainersList(); break
        case 'clearAll': await confirmAndClearAll(); break
      }
    }
    ```
- **预计时间**: 3 hours
- **验收标准**: 操作按钮合并为下拉菜单，界面更简洁

#### Task 2.5: Frontend - 拖拽功能适配
- [ ] 验证和修复虚拟滚动环境下的拖拽
  - 测试场景:
    - 拖拽物料到箱件
    - 拖拽箱件重新排序
    - 虚拟滚动后拖拽仍正常
  - 修复策略:
    - 使用全局坐标而非局部坐标
    - 处理滚动偏移量
    - 动态更新拖拽目标
- **预计时间**: 4 hours
- **验收标准**: 所有拖拽场景正常工作

#### Task 2.6: Frontend - 搜索防抖实现
- [ ] 物料搜索防抖
  - 位置: `frontend/src/views/PackingPlans/PlanEditor.vue` 约第 1550 行
  - 实现:
    ```javascript
    import { useDebouncedRef } from '@vueuse/core'

    const materialSearchQuery = ref('')
    const debouncedMaterialSearch = useDebouncedRef(materialSearchQuery, 300)

    watch(debouncedMaterialSearch, async (newVal) => {
      if (newVal.length >= 2 || newVal.length === 0) {
        await fetchMaterials(newVal)
      }
    })
    ```
- **预计时间**: 2 hours
- **验收标准**: 输入"发电机"只触发 1 次请求

- [ ] 箱件搜索防抖
  - 位置: 约第 3000 行
  - 同物料搜索逻辑
- **预计时间**: 2 hours
- **验收标准**: 搜索请求减少 70%+

#### Task 2.7: Testing - 虚拟滚动和UX性能测试
- [ ] 性能基准测试
  - 测试用例:
    - 500 物料初始渲染时间
    - 滚动 FPS 测量
    - 内存占用对比
    - ⭐ 物料分配状态显示性能
  - 工具: Chrome DevTools Performance
- [ ] UX 验收测试 ⭐
  - 分配状态颜色正确
  - 一眼识别未分配/部分/完成
  - 下拉菜单操作流畅
  - 界面简洁度提升
- **预计时间**: 4 hours
- **验收标准**: 渲染 <500ms, FPS >55, 内存 <200MB, UX 改进明显

## Phase 2: 后端优化 (Week 3)

### Task 3.1: Backend - Material Service 关联加载
- [ ] 实现物料关联加载
  - 位置: `backend/app/services/material_service.py`
  - 修改 `get_materials_by_plan` 方法:
  ```python
  async def get_materials_by_plan(db: AsyncSession, plan_id: int):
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
  ```
- **预计时间**: 3 hours
- **验收标准**: N+1 查询消除,API 响应 <200ms

### Task 3.2: Backend - Container Service 关联加载
- [ ] 实现箱件关联加载
  - 位置: `backend/app/services/container_service.py`
  - 修改 `get_containers_by_plan` 方法:
  ```python
  async def get_containers_by_plan(db: AsyncSession, plan_id: int):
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
- **预计时间**: 3 hours
- **验收标准**: 查询数减少到 2-3 个

### Task 3.3: Database - 性能索引迁移
- [ ] 创建数据库索引迁移
  - 创建迁移文件:
  ```bash
  alembic revision -m "add_performance_indexes"
  ```
  - 编辑迁移文件:
  ```python
  def upgrade():
      # 物料表索引
      op.create_index('idx_materials_project_id', 'materials', ['project_id'])
      op.create_index('idx_materials_category', 'materials', ['category'])

      # 箱件表索引
      op.create_index('idx_containers_plan_id', 'containers', ['plan_id'])
      op.create_index('idx_containers_code', 'containers', ['container_code'])

      # 分配表索引
      op.create_index('idx_assignments_material', 'material_assignments', ['material_id'])
      op.create_index('idx_assignments_container', 'material_assignments', ['container_id'])

  def downgrade():
      op.drop_index('idx_materials_project_id')
      # ... 其他索引
  ```
- **预计时间**: 2 hours
- **验收标准**: 迁移成功,索引生效

### Task 3.4: Database - 执行迁移和验证
- [ ] 执行索引迁移
  ```bash
  # 开发环境测试
  alembic upgrade head

  # 验证索引
  mysql> SHOW INDEX FROM materials;
  mysql> SHOW INDEX FROM containers;
  mysql> SHOW INDEX FROM material_assignments;
  ```
- [ ] 查询性能验证
  ```sql
  -- 验证索引使用
  EXPLAIN SELECT * FROM materials WHERE project_id = 1;
  -- 应显示 "Using index"
  ```
- **预计时间**: 2 hours
- **验收标准**: 所有索引正确创建,查询使用索引

### Task 3.5: Backend - 性能测试
- [ ] API 响应时间测试
  - 测试场景:
    - GET /api/materials?plan_id=1 (500 物料)
    - GET /api/containers?plan_id=1 (500 箱件)
  - 测量指标:
    - 响应时间 P50/P95/P99
    - 数据库查询数量
    - 查询总耗时
  - 对比 Before/After
- **预计时间**: 4 hours
- **验收标准**: 响应时间降低 ≥60%

### Task 3.6: Backend - 负载测试
- [ ] 使用 locust 或 ab 进行负载测试
  ```python
  # locustfile.py
  from locust import HttpUser, task

  class PlanEditorUser(HttpUser):
      @task
      def load_materials(self):
          self.client.get("/api/materials?plan_id=1")

      @task
      def load_containers(self):
          self.client.get("/api/containers?plan_id=1")
  ```
  - 测试: 10 并发用户,持续 5 分钟
  - 指标: RPS, 平均响应时间, 错误率
- **预计时间**: 4 hours
- **验收标准**: RPS ≥100, 错误率 <1%

## Phase 3: 可选优化 (Week 4)

### Task 4.1: Frontend - 前端缓存实现 (可选)
- [ ] 集成 useCachedData composable
  - 位置: `frontend/src/views/PackingPlans/PlanEditor.vue`
  - 改造数据加载函数:
  ```javascript
  import { useCachedData } from '@/composables/useCachedData'

  const { getCachedData, invalidateCache } = useCachedData()

  const loadMaterials = async (planId) => {
    return await getCachedData(
      `materials:${planId}`,
      () => api.get(`/api/materials?plan_id=${planId}`),
      { ttl: 5 * 60 * 1000 }  // 5分钟
    )
  }

  const loadContainers = async (planId) => {
    return await getCachedData(
      `containers:${planId}`,
      () => api.get(`/api/containers?plan_id=${planId}`),
      { ttl: 5 * 60 * 1000 }
    )
  }
  ```
- **预计时间**: 4 hours
- **验收标准**: 重复加载命中缓存,API 请求减少 50%+

### Task 4.2: Frontend - 缓存失效策略
- [ ] 保存后失效缓存
  ```javascript
  const savePlan = async () => {
    await batchUpdateContainers(...)

    // 失效相关缓存
    invalidateCache(/^(materials|containers):/)

    // 重新加载
    await loadMaterials(plan.value.id)
    await loadContainers(plan.value.id)
  }
  ```
- **预计时间**: 2 hours
- **验收标准**: 保存后立即刷新数据

### Task 4.3: Testing - 完整回归测试
- [ ] 功能回归测试清单
  - [ ] 物料列表显示完整 (所有列)
  - [ ] 箱件编辑正常
  - [ ] 物料分配拖拽正常
  - [ ] 搜索过滤正常
  - [ ] 保存功能正常
  - [ ] 导入导出正常
  - [ ] 权限控制正常
  - [ ] 升版功能正常
- **预计时间**: 8 hours
- **验收标准**: 所有功能测试通过

### Task 4.4: Testing - 性能基准对比
- [ ] 性能对比报告
  - Before vs After 数据:
    - 保存时间
    - 渲染时间
    - API 响应时间
    - 内存占用
    - 搜索请求数
  - 生成对比表格和图表
- **预计时间**: 4 hours
- **验收标准**: 所有指标达到目标

### Task 4.5: Deployment - 生产环境部署
- [ ] 准备部署清单
  - [ ] 前端构建和部署
  - [ ] 后端代码部署
  - [ ] 数据库迁移执行
  - [ ] 监控配置
  - [ ] 告警配置
- [ ] 金丝雀发布 (10% 流量)
  - 监控 1 小时,无异常则全量发布
- [ ] 回滚预案准备
- **预计时间**: 4 hours
- **验收标准**: 部署成功,无生产事故

### Task 4.6: Documentation - 优化文档
- [ ] 编写优化说明文档
  - 优化内容总结
  - 性能提升数据
  - 使用注意事项
  - 回滚方案
- [ ] 更新 API 文档
  - 新增批量更新接口文档
  - Swagger 注释完善
- **预计时间**: 4 hours
- **验收标准**: 文档完整清晰

## 任务时间估算

### Week 1: 批量保存 API
- Task 1.1: 2h
- Task 1.2: 4h
- Task 1.3: 2h
- Task 1.4: 4h
- Task 1.5: 3h
- Task 1.6: 4h
**小计: 19 hours**

### Week 2: 虚拟滚动 + UX 增强
- Task 2.1: 6h
- Task 2.2: 6h
- Task 2.3: 3h ⭐ (物料状态可视化)
- Task 2.4: 3h ⭐ (箱件按钮优化)
- Task 2.5: 4h
- Task 2.6: 4h
- Task 2.7: 4h
**小计: 30 hours**

### Week 3: 后端优化
- Task 3.1: 3h
- Task 3.2: 3h
- Task 3.3: 2h
- Task 3.4: 2h
- Task 3.5: 4h
- Task 3.6: 4h
**小计: 18 hours**

### Week 4: 可选优化
- Task 4.1: 4h
- Task 4.2: 2h
- Task 4.3: 8h
- Task 4.4: 4h
- Task 4.5: 4h
- Task 4.6: 4h
**小计: 26 hours**

**总计: 93 hours ≈ 12 工作日 (按每天 8 小时)**

## 里程碑

- **M1 (Week 1 结束)**: 批量保存 API 完成并测试通过
- **M2 (Week 2 结束)**: 虚拟滚动集成完成 + UX 增强上线，前端性能和用户体验显著提升 ⭐
- **M3 (Week 3 结束)**: 后端优化完成,API 响应时间达标
- **M4 (Week 4 结束)**: 全部优化完成,生产环境上线

## 风险跟踪

| 任务 | 风险 | 影响 | 缓解措施 |
|------|------|------|----------|
| Task 2.3 | 虚拟滚动破坏拖拽 | 高 | 充分测试,准备回退方案 |
| Task 3.6 | 负载测试发现性能问题 | 中 | 预留调优时间 |
| Task 4.5 | 生产部署失败 | 高 | 金丝雀发布,快速回滚 |

## 验收标准总览

### 性能指标
- ✅ 保存时间降低 ≥80%
- ✅ 渲染时间降低 ≥70%
- ✅ API 响应降低 ≥60%
- ✅ 搜索请求减少 ≥70%

### 功能完整性
- ✅ 所有现有功能正常
- ✅ 零 P0/P1 新增 Bug
- ✅ 回归测试通过率 100%

### 代码质量
- ✅ 单元测试覆盖率 ≥90%
- ✅ 代码审查通过
- ✅ 文档完整

### 用户体验
- ✅ 用户验收通过
- ✅ 性能提升可感知
- ✅ 无负面用户反馈
