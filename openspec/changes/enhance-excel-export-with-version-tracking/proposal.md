## Why

当前系统的Excel导出功能在处理方案版本变更时存在以下问题：

1. **发布时间记录不准确**：首次发布备注使用方案创建时间（created_at），而非实际发布时间
2. **空值显示问题**：物料备注列为空时显示"nan"，不符合Excel规范
3. **版本备注缺失**：用户在升版时输入的版本备注（upgrade_remark）未体现在Excel的备注列中
4. **变更追踪不完整**：方案升版导致的各种变化（物料新增、分配变更、数量修改、箱件增删）在Excel中没有对应的可视化处理
5. **变更历史未利用**：已有的draft_changes变更历史功能未与Excel导出集成

这导致：
- 导出的装箱清单和箱件清单缺少完整的版本演进历史
- 用户无法通过Excel文件追溯方案的修改过程
- 升版备注等重要信息丢失
- 无法满足审计和质量追踪需求

## What Changes

### 1. 数据模型增强
- **新增字段**：`packing_plans` 表增加 `published_at` 字段，记录方案首次发布的精确时间
- **空值处理**：确保所有文本字段的空值在数据库层面正确存储为NULL或空字符串

### 2. Excel导出逻辑增强

#### 装箱清单（Packing List）导出改进
- **首次发布时间**：使用 `published_at` 替代 `created_at` 作为初始发布时间
- **空值显示**：物料备注列为空时显示空单元格，而非"nan"
- **版本备注体现**：所有有变更的行在备注列显示对应版本的 `upgrade_remark` 和发布日期
- **物料新增**：新增物料分配后，装箱清单增加物料行，备注填写版本备注及发布日期
- **物料移动**（A箱→B箱）：
  - A箱内物料所在行应用删除线格式
  - B箱新增对应物料行
  - 两行的备注列都填写版本备注及发布日期
- **数量修改**（分配关系不变）：
  - 数量和分箱数量单元格填充橙色背景（RGB: 255, 200, 100）
  - 备注列填写版本备注及发布日期

#### 箱件清单（Container List）导出改进
- **首次发布时间**：使用 `published_at` 替代 `created_at`
- **空值显示**：所有文本字段为空时显示空单元格
- **版本备注体现**：变更的箱件在备注列显示 `upgrade_remark` 和发布日期
- **箱件新增**：箱件清单增加行，备注填写版本备注及发布日期
- **箱件删除**：对应行加删除线，备注填写版本备注及发布日期

### 3. 变更历史集成
- **变更类型识别**：基于 `draft_changes` 表的 `change_type` 字段识别变更类型
- **变更数据应用**：从 `old_data` 和 `new_data` 提取变更详情
- **格式化规则映射**：
  - `MATERIAL_CREATED` + `ASSIGNMENT_CREATED` → 新增物料行
  - `ASSIGNMENT_MOVED` → 删除线 + 新增行
  - `ASSIGNMENT_UPDATED` → 橙色背景标注
  - `CONTAINER_CREATED` → 新增箱件行
  - `CONTAINER_DELETED` → 删除线
  - `CONTAINER_UPDATED` → 备注说明

### 4. openpyxl格式化支持
- **删除线字体**：`Font(strike=True)`
- **单元格填充色**：`PatternFill(start_color='FFC864', end_color='FFC864', fill_type='solid')`
- **备注格式**：`[v{version}] {upgrade_remark} ({publish_date})`

## Impact

### 影响的规范（Affected Specs）
- 新增 `excel-export-version-tracking` 规范 - Excel导出的版本变更追踪规范

### 影响的代码（Affected Code）
- `backend/app/models/packing_plan.py` - 新增 `published_at` 字段
- `backend/app/services/excel_service.py` - 增强 `export_packing_list()` 和 `export_container_list()` 方法
- `backend/app/services/packing_plan_service.py` - 发布方案时设置 `published_at`
- `backend/alembic/versions/` - 新增数据库迁移脚本

### 数据库影响
- **表变更**：`packing_plans` 表新增 `published_at DATETIME` 字段
- **迁移策略**：对于已发布的历史方案，使用 `created_at` 回填 `published_at`
- **索引影响**：可能需要在 `published_at` 字段上创建索引以优化查询

### 向后兼容性
- **API兼容**：导出API接口保持不变，仅增强返回的Excel文件格式
- **数据兼容**：历史方案通过迁移脚本自动更新，不影响现有数据
- **前端兼容**：Excel导出为后端生成，前端无需修改

### 依赖关系
- **依赖变更**：`track-draft-changes` - 需要变更历史记录功能已实现
- **Python库**：openpyxl ≥3.0.0 （已安装）
- **数据库**：MySQL 8.0+（已满足）

## Success Criteria

1. ✅ 导出的Excel文件中，首次发布备注显示正确的发布日期（published_at）
2. ✅ 物料备注列为空时显示空单元格，不显示"nan"
3. ✅ 所有变更行的备注列正确显示版本备注和发布日期
4. ✅ 物料移动操作在Excel中正确显示删除线和新增行
5. ✅ 数量修改的单元格正确显示橙色背景
6. ✅ 箱件增删操作正确显示新增行和删除线
7. ✅ 导出功能性能不受明显影响（<500ms延迟）
8. ✅ 所有变更类型都有对应的格式化规则和测试用例

## Risk Assessment

### 技术风险
- **性能风险** (中等)：复杂的SQL JOIN和格式化可能影响导出速度
  - 缓解措施：优化SQL查询，使用索引，分批处理大量数据
- **数据一致性** (低)：历史数据迁移可能出现异常
  - 缓解措施：充分测试迁移脚本，提供回滚方案

### 业务风险
- **用户习惯改变** (低)：Excel格式的变化可能需要用户适应
  - 缓解措施：提供变更说明文档，保留原有导出格式作为备选

### 时间风险
- **开发时间** (中等)：涉及数据库迁移、SQL查询优化、格式化逻辑
  - 预估：3-5个工作日
  - 缓解措施：分阶段实施，优先实现核心功能

## Alternatives Considered

### 方案A：前端格式化（已否决）
- **优点**：不需要修改后端逻辑
- **缺点**：
  - 前端需要获取完整的变更历史数据，数据传输量大
  - Excel生成依赖前端库（如ExcelJS），兼容性问题
  - 无法在导出时做性能优化

### 方案B：仅新增published_at字段（部分采纳）
- **优点**：影响范围小，实施简单
- **缺点**：无法满足完整的变更追踪需求
- **决策**：作为第一阶段实施，后续再增强格式化功能

### 方案C：完全重构Excel导出服务（已否决）
- **优点**：可以彻底优化架构
- **缺点**：
  - 开发周期长（2-3周）
  - 风险高，可能引入新问题
  - 当前架构基本满足需求

## Open Questions

1. **历史数据处理**：对于没有变更历史的旧版本方案，如何在Excel中展示？
   - 建议：显示为"初始版本"，不做特殊标注

2. **删除线样式**：删除的物料行是否需要保留在导出的Excel中？
   - 建议：保留，以完整展示变更历史

3. **颜色标准**：橙色背景的RGB值是否需要与UI设计规范统一？
   - 建议：使用 `#FFC864` （255, 200, 100）作为标准色

4. **多版本变更**：如果同一物料在多个版本中都有变更，备注列如何显示？
   - 建议：显示最近一次变更的版本备注

## Notes

- 本变更基于 `track-draft-changes` 变更的成果，需要确保变更历史功能已完全实现
- Excel格式化使用openpyxl库的Font、PatternFill等样式API
- published_at字段的设置时机：方案状态从DRAFT变为PUBLISHED时
- 空值处理需要在数据提取和Excel写入两个层面都进行检查
