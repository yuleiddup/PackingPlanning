# Proposal: 选项C - 补全重构编辑器完整功能

## Why

当前的 PlanEditorRefactored.vue 仅实现了性能优化架构（虚拟滚动、防抖、响应式布局），但缺失了核心业务功能，导致无法替代原有的 PlanEditor.vue（6000+ 行）。

**核心挑战**：
1. **功能缺失严重**：物料信息列不完整、缺少箱件编辑/新增、物料分配拖拽、箱件内物料删除等核心功能
2. **业务逻辑复杂**：原编辑器包含 6000+ 行代码，涉及权限管理、状态控制、导入导出、升版等
3. **迁移风险高**：需要逐步迁移所有业务逻辑,同时保持性能优化

**优势**：
- ✅ 最终实现理想架构：现代化组件设计 + 性能优化 + 完整功能
- ✅ 代码可维护性提升：模块化组件 (6000行 → 多个 200-300行组件)
- ✅ 技术债务清零：重构消除历史包袱
- ✅ 长期收益高：后续功能开发和维护更容易

**劣势**：
- ❌ 工作量巨大：预计 8-12 周完整实施
- ❌ 风险较高：需要全面测试验证
- ❌ 短期无法上线：需要完成所有功能才能替换

## What Changes

### 核心目标

在 PlanEditorRefactored.vue 基础上，**补全所有缺失的业务功能**，实现功能对等的同时保持性能优化架构。

### 改动范围

1. **物料管理完整功能**
   - 补全物料信息列（组件图号、零件图号、规格、类别等）
   - 实现物料右键菜单（编辑、删除、查看详情）
   - 实现物料拖拽到箱件分配
   - 实现物料多选批量分配
   - 实现物料导入导出

2. **箱件管理完整功能**
   - 实现箱件新增对话框（BoxCodeSelector 集成）
   - 实现箱件编辑功能（包装方式、尺寸、重量等）
   - 实现箱件右键菜单（编辑、删除、清空、重新排序）
   - 实现箱号批量生成
   - 实现箱件拖拽排序

3. **物料分配完整功能**
   - 实现拖拽物料到箱件
   - 实现分配数量调整对话框
   - 实现部分删除功能
   - 实现箱件物料清空
   - 实现分配历史记录

4. **保存和状态管理**
   - 实现 pendingChanges 暂存机制
   - 集成批量保存 API
   - 实现保存状态指示器
   - 实现未保存提示

5. **权限和只读模式**
   - 实现已发布方案只读控制
   - 实现升版功能集成
   - 实现用户权限检查
   - 实现操作审计日志

6. **导入导出功能**
   - 实现 Excel 导入对话框
   - 实现 Excel 导出对话框
   - 实现历史版本查看
   - 实现版本对比功能

### 新增组件清单

**已完成** (来自 optimize-editor-performance-ux):
- ✅ MaterialsList.vue - 虚拟滚动物料列表
- ✅ MaterialCard.vue - 紧凑物料卡片
- ✅ MaterialsPanel.vue - 物料面板容器
- ✅ ContainersList.vue - 虚拟滚动箱件列表
- ✅ ContainerNode.vue - 箱件树节点
- ✅ ContainersPanel.vue - 箱件面板容器
- ✅ PanelSplitter.vue - 可拖拽分隔条

**需要新增**:
- [ ] MaterialDetailDialog.vue - 物料详情对话框
- [ ] MaterialEditDialog.vue - 物料编辑对话框
- [ ] MaterialContextMenu.vue - 物料右键菜单
- [ ] ContainerDetailDialog.vue - 箱件详情对话框
- [ ] ContainerEditDialog.vue - 箱件编辑对话框
- [ ] ContainerCreateDialog.vue - 箱件新增对话框 (集成 BoxCodeSelector)
- [ ] ContainerContextMenu.vue - 箱件右键菜单
- [ ] AssignmentDialog.vue - 物料分配数量对话框
- [ ] PartialRemoveDialog.vue - 部分删除对话框
- [ ] ImportDialog.vue - Excel 导入对话框
- [ ] ExportDialog.vue - Excel 导出对话框
- [ ] VersionHistoryDialog.vue - 版本历史对话框
- [ ] UpgradeDialog.vue - 升版对话框
- [ ] SaveIndicator.vue - 保存状态指示器
- [ ] UnsavedWarning.vue - 未保存警告组件

### Composables 新增

**已完成**:
- ✅ useDebouncedSearch.js - 防抖搜索
- ✅ useCachedData.js - 前端缓存

**需要新增**:
- [ ] useMaterialManagement.js - 物料管理逻辑
- [ ] useContainerManagement.js - 箱件管理逻辑
- [ ] useAssignment.js - 物料分配逻辑
- [ ] usePendingChanges.js - 暂存修改管理
- [ ] usePermissions.js - 权限控制逻辑
- [ ] useImportExport.js - 导入导出逻辑 (已有，需增强)
- [ ] useDragDrop.js - 拖拽功能封装
- [ ] useVersionControl.js - 版本控制逻辑

## Impact

### Affected Specs
- `frontend-editor` - 主要影响，完整重构
- `frontend-components` - 新增 15+ 组件
- `frontend-composables` - 新增 8 个 composables
- `backend-api` - 需要批量更新 API（参见选项 A）
- `database-schema` - 需要性能索引（参见选项 A）

### Affected Code

**Frontend 新增/修改**:
- `PlanEditorRefactored.vue` - 主编辑器（+2000 行逻辑）
- `components/PlanEditor/*` - 15+ 新组件（每个 200-300 行）
- `composables/*` - 8 个新 composables（每个 100-200 行）
- 总计新增: ~6000 行（与原 PlanEditor.vue 相当，但模块化）

**Backend**:
- 与选项 A 相同（批量 API、关联加载、索引）

### 代码组织对比

**Before** (原 PlanEditor.vue):
```
PlanEditor.vue - 6043 行
├─ <template> - 1500 行
├─ <script setup> - 4400 行
│  ├─ 74 个 ref/reactive
│  ├─ 所有业务逻辑混在一起
│  └─ 难以维护和测试
└─ <style> - 143 行
```

**After** (重构后):
```
PlanEditorRefactored.vue - 800 行
├─ <template> - 200 行 (组件组合)
├─ <script setup> - 550 行 (协调逻辑)
└─ <style> - 50 行

components/PlanEditor/ - 15 个组件
├─ MaterialsList.vue - 250 行 (虚拟滚动)
├─ MaterialCard.vue - 180 行 (紧凑卡片)
├─ MaterialsPanel.vue - 300 行 (面板容器)
├─ MaterialDetailDialog.vue - 250 行 (详情对话框)
├─ MaterialEditDialog.vue - 280 行 (编辑对话框)
├─ MaterialContextMenu.vue - 200 行 (右键菜单)
├─ ContainersList.vue - 280 行 (虚拟滚动)
├─ ContainerNode.vue - 220 行 (树节点)
├─ ContainersPanel.vue - 320 行 (面板容器)
├─ ContainerDetailDialog.vue - 280 行 (详情对话框)
├─ ContainerEditDialog.vue - 350 行 (编辑对话框，集成 BoxCodeSelector)
├─ ContainerCreateDialog.vue - 320 行 (新增对话框)
├─ ContainerContextMenu.vue - 230 行 (右键菜单)
├─ AssignmentDialog.vue - 280 行 (分配对话框)
├─ PartialRemoveDialog.vue - 200 行 (部分删除)
├─ ImportDialog.vue - 400 行 (导入)
├─ ExportDialog.vue - 350 行 (导出)
├─ VersionHistoryDialog.vue - 300 行 (历史版本)
├─ UpgradeDialog.vue - 250 行 (升版)
├─ SaveIndicator.vue - 150 行 (保存指示器)
├─ UnsavedWarning.vue - 180 行 (未保存警告)
└─ PanelSplitter.vue - 200 行 (分隔条)

composables/ - 8 个 composables
├─ useMaterialManagement.js - 350 行
├─ useContainerManagement.js - 400 行
├─ useAssignment.js - 300 行
├─ usePendingChanges.js - 250 行
├─ usePermissions.js - 200 行
├─ useDragDrop.js - 280 行
├─ useVersionControl.js - 220 行
└─ useDebouncedSearch.js - 120 行 (已有)

总代码行数: ~7500 行 (比原来多 25%)
但模块化程度高，可维护性强
```

## Root Cause Analysis

### 当前 PlanEditorRefactored.vue 的问题

1. **只有框架,没有业务逻辑**
   - 当前: 389 行,只有基础布局和虚拟滚动
   - 需要: 补全 5500+ 行业务逻辑

2. **缺少关键组件**
   - 当前: 7 个基础组件
   - 需要: 22+ 个完整功能组件

3. **缺少业务 composables**
   - 当前: 2 个工具 composables
   - 需要: 8+ 个业务 composables

### 为什么需要重构而非局部优化

**原 PlanEditor.vue 的技术债务**:
1. **单文件过大**: 6000+ 行难以维护
2. **逻辑耦合严重**: 所有功能混在一起
3. **测试困难**: 单元测试覆盖率低
4. **性能问题**: 未使用虚拟滚动、防抖等技术
5. **代码重复**: 多处类似逻辑未抽象

**重构的长期价值**:
1. **可维护性**: 模块化组件易于理解和修改
2. **可测试性**: 每个组件和 composable 独立测试
3. **可复用性**: 组件可在其他页面复用
4. **性能优化**: 天然集成虚拟滚动、防抖、缓存
5. **团队协作**: 多人可并行开发不同组件

## Proposed Solution

### 实施策略: 分阶段补全功能

### Phase 1: 核心查看功能 (Week 1-2)

**目标**: 实现物料和箱件的完整信息展示，用户可查看但不能编辑

- [ ] 补全物料信息列
  - 组件图号 (component_drawing)
  - 零件图号 (part_drawing)
  - 规格 (specification)
  - 类别 (category)
  - 单位 (unit)
  - 备注 (notes)

- [ ] 实现物料详情对话框
  - 显示完整物料信息
  - 显示分配历史
  - 显示关联箱件

- [ ] 实现箱件详情对话框
  - 显示完整箱件信息
  - 显示内部物料列表
  - 显示重量统计

**交付物**:
- MaterialDetailDialog.vue
- ContainerDetailDialog.vue
- useMaterialManagement.js (查看功能)
- useContainerManagement.js (查看功能)

### Phase 2: 编辑和新增功能 (Week 3-4)

**目标**: 实现物料和箱件的编辑、新增、删除功能

- [ ] 物料编辑对话框
  - 表单验证
  - 数据提交
  - 错误处理

- [ ] 箱件新增对话框
  - 集成 BoxCodeSelector
  - 包装方式选择
  - 尺寸重量输入
  - 批量创建支持

- [ ] 箱件编辑对话框
  - 所有字段可编辑
  - 箱号重新生成
  - 箱名称自动生成

- [ ] 右键菜单集成
  - MaterialContextMenu.vue
  - ContainerContextMenu.vue

**交付物**:
- MaterialEditDialog.vue
- MaterialContextMenu.vue
- ContainerEditDialog.vue
- ContainerCreateDialog.vue
- ContainerContextMenu.vue
- useMaterialManagement.js (完整功能)
- useContainerManagement.js (完整功能)

### Phase 3: 物料分配功能 (Week 5-6)

**目标**: 实现物料到箱件的分配、数量调整、删除功能

- [ ] 拖拽物料到箱件
  - useDragDrop composable
  - 拖拽效果优化
  - 虚拟滚动兼容

- [ ] 分配数量调整
  - AssignmentDialog.vue
  - 部分分配
  - 全部分配

- [ ] 删除分配
  - 单个删除
  - 部分数量删除 (PartialRemoveDialog.vue)
  - 清空箱件

**交付物**:
- AssignmentDialog.vue
- PartialRemoveDialog.vue
- useDragDrop.js
- useAssignment.js

### Phase 4: 保存和状态管理 (Week 7-8)

**目标**: 实现暂存修改、批量保存、状态指示功能

- [ ] pendingChanges 暂存机制
  - usePendingChanges composable
  - 修改记录跟踪
  - 撤销/重做支持

- [ ] 批量保存 API 集成
  - 收集所有修改
  - 批量请求
  - 错误处理和重试

- [ ] 保存状态指示
  - SaveIndicator.vue
  - 实时显示待保存数量
  - 保存进度显示

- [ ] 未保存警告
  - UnsavedWarning.vue
  - 关闭前提示
  - 路由离开拦截

**交付物**:
- SaveIndicator.vue
- UnsavedWarning.vue
- usePendingChanges.js
- 批量保存逻辑集成

### Phase 5: 导入导出功能 (Week 9-10)

**目标**: 实现 Excel 导入导出、历史版本查看

- [ ] Excel 导入
  - ImportDialog.vue
  - 文件选择和上传
  - 进度显示
  - 错误反馈

- [ ] Excel 导出
  - ExportDialog.vue
  - 导出选项配置
  - 下载管理

- [ ] 历史版本
  - VersionHistoryDialog.vue
  - 版本列表
  - 版本对比

**交付物**:
- ImportDialog.vue
- ExportDialog.vue
- VersionHistoryDialog.vue
- useImportExport.js (增强)

### Phase 6: 权限和升版功能 (Week 11-12)

**目标**: 实现权限控制、只读模式、升版功能

- [ ] 权限控制
  - usePermissions composable
  - 角色检查
  - 操作权限验证

- [ ] 只读模式
  - 已发布方案只读
  - UI 禁用状态
  - 提示信息

- [ ] 升版功能
  - UpgradeDialog.vue
  - 版本号生成
  - 数据复制

- [ ] 操作审计
  - 操作日志记录
  - 审计追踪

**交付物**:
- UpgradeDialog.vue
- usePermissions.js
- useVersionControl.js
- 审计日志集成

### Phase 7: 测试和优化 (Week 13-14)

**目标**: 全面测试、性能优化、上线准备

- [ ] 单元测试
  - 所有组件单元测试
  - 所有 composables 测试
  - 覆盖率 ≥90%

- [ ] 集成测试
  - 完整功能流程测试
  - 拖拽功能测试
  - 保存功能测试

- [ ] 性能测试
  - 渲染性能
  - 内存占用
  - API 响应时间

- [ ] 回归测试
  - 功能对等验证
  - 边界情况测试
  - 兼容性测试

**交付物**:
- 完整测试套件
- 性能测试报告
- 回归测试报告
- 上线部署方案

## Success Metrics

### 功能对等性

| 功能模块 | 原 PlanEditor.vue | PlanEditorRefactored.vue | 状态 |
|---------|-------------------|--------------------------|------|
| 物料列表展示 | ✅ 完整 | ❌ 部分缺失 | 待补全 |
| 物料编辑 | ✅ | ❌ | 待实现 |
| 箱件新增 | ✅ | ❌ | 待实现 |
| 箱件编辑 | ✅ | ❌ | 待实现 |
| 物料分配 | ✅ | ❌ | 待实现 |
| 拖拽功能 | ✅ | ❌ | 待实现 |
| 保存功能 | ✅ | ❌ (无暂存) | 待实现 |
| 导入导出 | ✅ | ❌ | 待实现 |
| 权限控制 | ✅ | ❌ | 待实现 |
| 升版功能 | ✅ | ❌ | 待实现 |
| **性能优化** | ❌ | ✅ | **已实现** |
| **虚拟滚动** | ❌ | ✅ | **已实现** |
| **响应式布局** | ❌ | ✅ | **已实现** |

### 性能目标

与选项 A 相同：
- 保存时间: <3s (100 条修改)
- 渲染时间: <500ms (500+ 物料)
- 搜索响应: <100ms
- API 响应: 100-200ms
- 内存占用: <200MB

### 代码质量目标

- **模块化**: 单文件不超过 400 行
- **可测试性**: 单元测试覆盖率 ≥90%
- **可维护性**: 代码复杂度 ≤10 (cyclomatic complexity)
- **可复用性**: 组件可在其他页面复用
- **文档完整**: 所有组件和 composables 有 JSDoc 注释

## Implementation Plan

**总工期**: 14 周（约 3.5 个月）

### Phase 1-2: 查看和编辑 (4 周)
- Week 1-2: 核心查看功能
- Week 3-4: 编辑和新增功能

### Phase 3-4: 分配和保存 (4 周)
- Week 5-6: 物料分配功能
- Week 7-8: 保存和状态管理

### Phase 5-6: 高级功能 (4 周)
- Week 9-10: 导入导出功能
- Week 11-12: 权限和升版功能

### Phase 7: 测试和上线 (2 周)
- Week 13-14: 全面测试和优化

## Risks and Mitigation

| 风险 | 影响 | 概率 | 缓解措施 |
|------|------|------|----------|
| 工期延长 | 高 | 中 | 严格控制范围,按 Phase 交付 |
| 功能遗漏 | 高 | 中 | 详细功能对比清单,逐项验证 |
| 性能回归 | 中 | 低 | 持续性能测试,保持优化架构 |
| 用户抵触 | 中 | 低 | A/B 测试,渐进式迁移 |
| 团队资源不足 | 高 | 中 | 多人并行开发,代码审查 |

## Dependencies

- 所有选项 A 的依赖（批量 API、后端优化）
- Vue 3 + Composition API
- Element Plus
- 现有 BoxCodeSelector 组件
- 现有 useImportExport composable

## Alternative Approaches Considered

1. **直接修改原 PlanEditor.vue** → 拒绝（技术债务无法消除）
2. **第三方编辑器组件** → 拒绝（定制需求无法满足）
3. **分步替换策略** → 考虑（Phase 完成后可部分上线）

## Open Questions

1. ❓ 是否允许 Phase 完成后部分上线（如只读查看功能）?
2. ❓ 是否需要保留原 PlanEditor.vue 作为降级方案?
3. ❓ 是否需要数据迁移（如果数据结构有变化）?
4. ❓ 用户培训是否需要（如果 UI 有较大变化）?

## Approval Requirements

- [ ] 产品负责人确认 14 周工期可接受
- [ ] 技术负责人审核重构方案和架构设计
- [ ] QA 团队确认测试计划和资源
- [ ] 项目经理确认人力资源配置
- [ ] 用户代表确认 UI/UX 变化可接受

## Success Criteria

优化成功的标准：

✅ **功能完整性**:
- 100% 功能对等（与原 PlanEditor.vue）
- 零功能缺失
- 用户验收通过

✅ **性能提升**:
- 与选项 A 相同的性能目标
- 保存时间降低 ≥80%
- 渲染时间降低 ≥70%

✅ **代码质量**:
- 模块化程度高（22+ 组件）
- 单元测试覆盖率 ≥90%
- 代码审查通过

✅ **长期价值**:
- 可维护性提升（代码复杂度降低）
- 技术债务清零
- 后续开发效率提升

## Conclusion

选项 C 是最理想的长期方案，通过**完全重构**实现**性能优化 + 功能完整 + 架构现代化**。

**核心优势**:
- ✅ 最终实现理想架构
- ✅ 技术债务清零
- ✅ 长期可维护性最高
- ✅ 性能优化天然集成

**核心劣势**:
- ❌ 工期长（14 周）
- ❌ 风险高（全面重构）
- ❌ 资源投入大（2-3 人全职）

**适用场景**:
- 长期产品规划
- 有充足开发资源
- 可接受 3.5 个月工期
- 追求最佳技术架构
