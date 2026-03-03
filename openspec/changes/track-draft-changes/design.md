## Context

系统目前存在 `VersionChange` 和 `OperationLog` 两个变更追踪机制：
- `VersionChange`：用于记录已发布版本之间的差异（v00 → v01）
- `OperationLog`：通用操作审计日志，记录所有用户操作

但缺少针对**草稿状态下的细粒度变更追踪**。需求场景：
1. 用户在草稿期间多次修改物料、分配关系、箱件
2. 可能对同一对象进行多次迭代修改、撤销、重做
3. 发布时需要汇总所有变更生成 changelog
4. 未来需要导出到 Excel

约束条件：
- 必须支持高频率的变更记录（用户拖拽操作）
- 需要追踪变更的前后状态对比
- 数据库性能不能受到明显影响
- 需要与现有的版本管理系统协同工作

## Goals / Non-Goals

### Goals
1. 提供细粒度的草稿变更追踪机制
2. 支持变更历史的查询和展示
3. 发布时自动生成结构化的 changelog
4. 数据结构支持未来的 Excel 导出
5. 最小化对现有代码的侵入性

### Non-Goals
1. 不实现实时协同编辑（多人同时编辑同一草稿）
2. 不实现完整的 undo/redo 功能（仅记录历史）
3. 第一阶段不实现 Excel 导出（仅预留接口）
4. 不改变现有的版本管理机制（VersionChange 仍用于版本间对比）

## Decisions

### Decision 1: 数据模型设计

**选择方案：扩展现有的 `VersionChange` 模型**

新增 `DraftChange` 表，专门用于草稿期间的变更追踪：

```python
class DraftChangeType(enum.Enum):
    # 物料操作
    MATERIAL_CREATED = "material_created"
    MATERIAL_UPDATED = "material_updated"
    MATERIAL_DELETED = "material_deleted"

    # 分配关系操作
    ASSIGNMENT_CREATED = "assignment_created"
    ASSIGNMENT_UPDATED = "assignment_updated"
    ASSIGNMENT_DELETED = "assignment_deleted"
    ASSIGNMENT_MOVED = "assignment_moved"

    # 箱件操作
    CONTAINER_CREATED = "container_created"
    CONTAINER_UPDATED = "container_updated"
    CONTAINER_DELETED = "container_deleted"

class DraftChange(Base):
    __tablename__ = "draft_changes"

    id = Column(Integer, primary_key=True)
    plan_id = Column(Integer, ForeignKey("packing_plans.id"), nullable=False, index=True)
    change_type = Column(Enum(DraftChangeType), nullable=False)

    # 变更对象
    entity_type = Column(String(50))  # 'material', 'assignment', 'container'
    entity_id = Column(Integer)  # 对象ID（可能为null，如已删除）

    # 变更数据（JSON格式存储完整的前后状态）
    old_data = Column(JSON)  # 变更前数据
    new_data = Column(JSON)  # 变更后数据

    # 变更描述
    description = Column(Text)  # 自动生成的变更描述

    # 审计信息
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, server_default=func.now(), index=True)

    # 关联关系
    packing_plan = relationship("PackingPlan")
    creator = relationship("User")
```

**Rationale（理由）**：
- JSON 字段灵活存储任意变更数据，避免为每种变更类型创建不同字段
- `entity_type` + `entity_id` 提供统一的对象引用机制
- 独立表避免污染现有的 `VersionChange`（版本间变更）和 `OperationLog`（审计日志）
- 索引优化查询性能（plan_id, created_at）

**Alternatives considered（其他方案）**：
1. ❌ **复用 OperationLog**：太通用，缺少草稿变更的专门语义
2. ❌ **扩展 VersionChange**：会混淆"版本间变更"和"草稿内变更"的概念
3. ❌ **为每种实体创建独立的变更表**：过于复杂，难以维护

### Decision 2: 变更记录触发机制

**选择方案：服务层主动记录（Service Layer Interceptor）**

在 `MaterialService`, `ContainerService`, `MaterialAssignmentService` 中：
- 每个增删改方法调用后，主动调用 `DraftChangeService.record_change()`
- 传入变更类型、对象信息、前后状态

示例：
```python
class MaterialService:
    async def update_material(self, material_id: int, update_data: dict):
        # 1. 获取旧数据
        old_material = await self.get_material(material_id)

        # 2. 执行更新
        updated_material = await self._update_in_db(material_id, update_data)

        # 3. 记录变更
        await draft_change_service.record_change(
            plan_id=updated_material.plan_id,
            change_type=DraftChangeType.MATERIAL_UPDATED,
            entity_type="material",
            entity_id=material_id,
            old_data=old_material.dict(),
            new_data=updated_material.dict(),
            user_id=current_user.id
        )

        return updated_material
```

**Rationale**：
- 明确的控制点，易于理解和维护
- 可以精确控制记录的数据内容
- 易于测试和调试
- 对现有代码的侵入性最小

**Alternatives considered**：
1. ❌ **数据库触发器（Database Triggers）**：难以获取用户上下文，维护困难
2. ❌ **ORM事件监听（SQLAlchemy Events）**：难以区分草稿和已发布状态，获取完整上下文困难
3. ❌ **装饰器模式**：增加代码复杂度，不够直观

### Decision 3: Changelog 生成策略

**选择方案：发布时聚合生成摘要**

在方案发布（DRAFT → PUBLISHED）时：
1. 查询该方案的所有 `DraftChange` 记录
2. 按类型分组统计：
   - 新增了多少物料、箱件
   - 删除了多少物料、箱件
   - 修改了多少分配关系
   - 列出关键变更（如大量物料移动）
3. 生成摘要存储到 `PlanVersionHistory.upgrade_summary`
4. 保持原始的 `DraftChange` 记录不删除（用于详细查询）

示例摘要格式：
```json
{
  "summary": {
    "materials": {"added": 10, "updated": 5, "deleted": 2},
    "containers": {"added": 3, "updated": 1, "deleted": 0},
    "assignments": {"created": 15, "moved": 8, "updated": 12, "deleted": 3}
  },
  "highlights": [
    "新增10个物料",
    "将8个物料从箱A移动到箱B",
    "删除2个已过期物料"
  ]
}
```

**Rationale**：
- 发布是低频操作，可以承受聚合计算开销
- 摘要便于快速了解版本变化
- 保留原始数据支持详细查询
- JSON 格式灵活，易于扩展

### Decision 4: 性能优化策略

**批量操作的变更记录**：
- Excel导入等批量操作，使用批量插入（`bulk_insert_mappings`）
- 单次事务内完成，减少数据库往返

**查询优化**：
- 默认查询最近的变更（如最近100条）
- 支持分页和时间范围过滤
- 添加复合索引：`(plan_id, created_at DESC)`

**数据归档**：
- 草稿发布后，可选择性地归档（软删除）旧草稿的变更记录
- 保留摘要信息在 `PlanVersionHistory`

## Risks / Trade-offs

### Risk 1: 高频操作的性能影响
- **风险**：用户拖拽频繁修改分配关系，每次都记录变更可能影响响应速度
- **缓解**：
  - 使用异步写入（后台任务队列）
  - 批量操作时使用批量插入
  - 添加数据库索引优化查询
  - 如果性能仍有问题，考虑使用 Redis 缓冲再批量写入数据库

### Risk 2: JSON 字段的查询限制
- **风险**：使用 JSON 存储变更数据，难以基于字段内容进行复杂查询
- **缓解**：
  - 对于需要频繁查询的字段（如 container_code），单独提取为独立列
  - JSON 仅用于存储完整的前后状态快照
  - MySQL 8.0+ 支持 JSON 函数，可以进行基本的 JSON 字段查询

### Risk 3: 数据量增长
- **风险**：长期运行后，`draft_changes` 表数据量可能很大
- **缓解**：
  - 草稿发布后，定期归档旧数据
  - 添加数据保留策略（如保留1年的详细记录）
  - 实现数据分区（按时间分区）

### Trade-off: 实时性 vs 性能
- **选择**：优先保证记录的完整性和准确性，可接受轻微的延迟
- **理由**：变更历史主要用于审计和回顾，不需要毫秒级的实时性

## Migration Plan

### Phase 1: 数据库迁移
1. 创建 `draft_changes` 表
2. 添加必要的索引
3. 对现有草稿方案不做追溯（视为初始状态）

### Phase 2: 后端实现
1. 实现 `DraftChangeService`
2. 在各个 Service 层方法中添加变更记录调用
3. 实现变更历史查询 API
4. 实现发布时的 changelog 生成逻辑

### Phase 3: 前端展示
1. 添加变更历史查询界面
2. 在发布确认对话框中展示 changelog 摘要
3. 优化用户体验

### Phase 4: Excel 导出（未来）
1. 设计 Excel 导出格式
2. 实现导出 API
3. 前端添加导出按钮

### Rollback Plan
- 如果需要回滚，删除 `draft_changes` 表
- 移除 Service 层的变更记录调用
- 不影响现有数据和功能

## Open Questions

1. **变更描述的自动生成规则**：
   - 需要定义清晰的描述模板（如"将物料 {code} 从箱 {old} 移动到 {new}"）
   
  开发建议：后续再细化，先按你的理解开发
   
   - 是否支持用户手动编辑描述？
   
     开发建议：不能编辑，避免误操作
   
2. **Excel 导出的具体格式**：
   - 单个 Sheet 还是多个 Sheet（按类型分）？
   - 需要包含哪些字段？

   开发建议：excel导出即装箱方案的导出，使用原有的装箱方案导出功能，changelog要按条目展示在其备注列，后续再细化（todo）
   
3. **变更记录的权限控制**：
   
   - 是否所有用户都能查看变更历史？

   - 还是仅限管理员或方案创建者？
   
     开发建议：都能查看，因为不允许用户修改，所以不存在变更权限问题
   
4. **批量操作的粒度**：
   - Excel 导入100个物料，是记录100条变更，还是1条批量操作记录？
   - 建议：记录1条批量操作 + 详细列表存在 JSON 中
   
   开发建议：导入物料可以记录批量操作，但是最终物料需要完全分配到箱子，所以记录的是新增xx物料，分配到yy箱件
