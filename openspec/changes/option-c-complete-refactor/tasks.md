# Tasks: 选项C - 补全重构编辑器完整功能

## Overview

**总工期**: 14 周（约 3.5 个月）
**总工时**: ~560 小时（2-3 人全职）
**组件数量**: 22+ 个新组件
**Composables**: 8+ 个新 composables

## Phase 1: 核心查看功能 (Week 1-2, 80 hours)

### 物料信息完整展示

#### Task 1.1: 补全 MaterialCard.vue 物料信息列
- [ ] 添加缺失字段显示
  - component_drawing (组件图号)
  - part_drawing (零件图号)
  - specification (规格)
  - unit (单位)
  - notes (备注)
- [ ] 优化卡片布局
- [ ] 添加展开/折叠功能
- **预计时间**: 8 hours

#### Task 1.2: 创建 MaterialDetailDialog.vue
- [ ] 组件结构设计
- [ ] 完整信息展示
- [ ] 分配历史显示
- [ ] 关联箱件列表
- [ ] 响应式布局
- **预计时间**: 12 hours

#### Task 1.3: 创建 ContainerDetailDialog.vue
- [ ] 组件结构设计
- [ ] 完整箱件信息展示
- [ ] 内部物料列表
- [ ] 重量统计
- [ ] 尺寸可视化
- **预计时间**: 12 hours

#### Task 1.4: 创建 useMaterialManagement.js (查看部分)
- [ ] 物料加载逻辑
- [ ] 搜索过滤逻辑
- [ ] 统计计算
- [ ] 缓存集成
- [ ] 错误处理
- **预计时间**: 16 hours

#### Task 1.5: 创建 useContainerManagement.js (查看部分)
- [ ] 箱件加载逻辑
- [ ] 树结构组织
- [ ] 统计计算
- [ ] 缓存集成
- **预计时间**: 16 hours

#### Task 1.6: 集成和测试
- [ ] MaterialsPanel 集成详情对话框
- [ ] ContainersPanel 集成详情对话框
- [ ] 单元测试（覆盖率 ≥90%）
- [ ] 集成测试
- **预计时间**: 16 hours

**Phase 1 里程碑**: 用户可完整查看所有物料和箱件信息

---

## Phase 2: 编辑和新增功能 (Week 3-4, 96 hours)

### 物料和箱件编辑

#### Task 2.1: 创建 MaterialEditDialog.vue
- [ ] 表单设计（所有可编辑字段）
- [ ] 表单验证规则
- [ ] 保存逻辑集成
- [ ] 错误处理和反馈
- **预计时间**: 16 hours

#### Task 2.2: 创建 ContainerEditDialog.vue
- [ ] 表单设计（包装方式、尺寸、重量等）
- [ ] 箱号重新生成逻辑
- [ ] 箱名称自动生成
- [ ] 表单验证
- [ ] 保存逻辑
- **预计时间**: 20 hours

#### Task 2.3: 创建 ContainerCreateDialog.vue
- [ ] 集成 BoxCodeSelector 组件
- [ ] 包装方式选择器
- [ ] 供方选择器
- [ ] 批量创建支持
- [ ] 表单验证和提交
- **预计时间**: 20 hours

#### Task 2.4: 创建 MaterialContextMenu.vue
- [ ] 右键菜单结构
- [ ] 菜单项定义（查看、编辑、删除）
- [ ] 权限控制集成
- [ ] 事件处理
- **预计时间**: 12 hours

#### Task 2.5: 创建 ContainerContextMenu.vue
- [ ] 右键菜单结构
- [ ] 菜单项定义（查看、编辑、删除、清空、重排序）
- [ ] 权限控制集成
- **预计时间**: 12 hours

#### Task 2.6: 增强 useMaterialManagement.js (编辑部分)
- [ ] createMaterial 方法
- [ ] updateMaterial 方法
- [ ] deleteMaterial 方法
- [ ] 本地状态同步
- **预计时间**: 8 hours

#### Task 2.7: 增强 useContainerManagement.js (编辑部分)
- [ ] createContainer 方法
- [ ] batchCreateContainers 方法
- [ ] updateContainer 方法
- [ ] deleteContainer 方法
- [ ] batchRenumber 方法
- **预计时间**: 8 hours

**Phase 2 里程碑**: 用户可编辑、新增、删除物料和箱件

---

## Phase 3: 物料分配功能 (Week 5-6, 96 hours)

### 拖拽和分配

#### Task 3.1: 创建 useDragDrop.js
- [ ] 拖拽开始处理
- [ ] 拖拽过程处理
- [ ] 拖拽结束处理
- [ ] 虚拟滚动兼容
- [ ] 拖拽效果优化
- **预计时间**: 24 hours

#### Task 3.2: 创建 useAssignment.js
- [ ] assignMaterial 方法
- [ ] removeAssignment 方法
- [ ] adjustQuantity 方法
- [ ] clearContainer 方法
- [ ] 本地状态同步
- **预计时间**: 20 hours

#### Task 3.3: 创建 AssignmentDialog.vue
- [ ] 数量输入表单
- [ ] 可用数量显示
- [ ] 分配模式选择（全部/部分）
- [ ] 表单验证
- **预计时间**: 16 hours

#### Task 3.4: 创建 PartialRemoveDialog.vue
- [ ] 删除数量输入
- [ ] 当前分配显示
- [ ] 表单验证
- [ ] 删除逻辑
- **预计时间**: 12 hours

#### Task 3.5: 集成拖拽到 MaterialsList 和 ContainersList
- [ ] MaterialCard 拖拽源
- [ ] ContainerNode 拖拽目标
- [ ] 拖拽指示器
- [ ] Drop 事件处理
- **预计时间**: 16 hours

#### Task 3.6: 测试拖拽功能
- [ ] 拖拽性能测试
- [ ] 虚拟滚动兼容性测试
- [ ] 边界情况测试
- [ ] 单元测试和集成测试
- **预计时间**: 8 hours

**Phase 3 里程碑**: 完整的物料分配拖拽功能

---

## Phase 4: 保存和状态管理 (Week 7-8, 88 hours)

### 暂存和批量保存

#### Task 4.1: 创建 usePendingChanges.js
- [ ] pendingChanges 状态管理
- [ ] addPendingChange 方法
- [ ] removePendingChange 方法
- [ ] clearPendingChanges 方法
- [ ] saveAllChanges 方法（批量保存）
- [ ] 撤销/重做支持（可选）
- **预计时间**: 24 hours

#### Task 4.2: 创建 SaveIndicator.vue
- [ ] 实时显示待保存数量
- [ ] 保存状态指示（保存中/已保存/有未保存）
- [ ] 保存进度显示
- [ ] 动画效果
- **预计时间**: 12 hours

#### Task 4.3: 创建 UnsavedWarning.vue
- [ ] 关闭前警告对话框
- [ ] 路由离开拦截
- [ ] 选项（保存并关闭/直接关闭/取消）
- **预计时间**: 8 hours

#### Task 4.4: 集成 pendingChanges 到所有编辑操作
- [ ] 箱件编辑时记录修改
- [ ] 物料编辑时记录修改
- [ ] 分配操作时记录修改
- [ ] 删除操作时记录修改
- **预计时间**: 16 hours

#### Task 4.5: 集成批量保存 API
- [ ] 收集所有待保存修改
- [ ] 分组（容器/物料/分配）
- [ ] 调用批量 API（容器）
- [ ] 调用单个 API（物料、分配）
- [ ] 错误处理和重试
- **预计时间**: 20 hours

#### Task 4.6: 测试保存功能
- [ ] 批量保存性能测试
- [ ] 保存失败恢复测试
- [ ] 并发修改冲突测试
- [ ] 单元测试和集成测试
- **预计时间**: 8 hours

**Phase 4 里程碑**: 完整的保存和状态管理功能

---

## Phase 5: 导入导出功能 (Week 9-10, 80 hours)

### Excel 导入导出

#### Task 5.1: 创建 ImportDialog.vue
- [ ] 文件选择器
- [ ] 文件上传逻辑
- [ ] 进度显示
- [ ] 错误反馈
- [ ] 导入结果预览
- **预计时间**: 24 hours

#### Task 5.2: 创建 ExportDialog.vue
- [ ] 导出选项配置
- [ ] 导出格式选择
- [ ] 下载管理
- [ ] 进度显示
- **预计时间**: 16 hours

#### Task 5.3: 创建 VersionHistoryDialog.vue
- [ ] 版本列表展示
- [ ] 版本详情查看
- [ ] 版本对比功能
- [ ] 版本恢复（查看模式）
- **预计时间**: 24 hours

#### Task 5.4: 增强 useImportExport.js
- [ ] importExcel 方法
- [ ] exportExcel 方法
- [ ] getVersionHistory 方法
- [ ] compareVersions 方法
- [ ] 进度跟踪
- **预计时间**: 12 hours

#### Task 5.5: 测试导入导出
- [ ] 大文件导入测试
- [ ] 导出格式验证
- [ ] 版本对比准确性
- [ ] 单元测试
- **预计时间**: 4 hours

**Phase 5 里程碑**: 完整的导入导出和版本历史功能

---

## Phase 6: 权限和升版功能 (Week 11-12, 80 hours)

### 权限控制和版本升级

#### Task 6.1: 创建 usePermissions.js
- [ ] 用户角色检查
- [ ] 操作权限验证
- [ ] 只读模式控制
- [ ] 权限缓存
- **预计时间**: 16 hours

#### Task 6.2: 创建 useVersionControl.js
- [ ] 版本号生成逻辑
- [ ] 升版数据复制
- [ ] 版本状态管理
- [ ] 版本发布逻辑
- **预计时间**: 16 hours

#### Task 6.3: 创建 UpgradeDialog.vue
- [ ] 升版确认对话框
- [ ] 新版本号显示
- [ ] 升版说明输入
- [ ] 升版逻辑执行
- **预计时间**: 16 hours

#### Task 6.4: 集成权限控制到所有操作
- [ ] 编辑按钮权限控制
- [ ] 删除按钮权限控制
- [ ] 保存按钮权限控制
- [ ] 只读模式 UI 状态
- **预计时间**: 16 hours

#### Task 6.5: 实现操作审计日志
- [ ] 记录所有编辑操作
- [ ] 记录保存操作
- [ ] 记录升版操作
- [ ] 审计日志查询
- **预计时间**: 12 hours

#### Task 6.6: 测试权限和升版
- [ ] 不同角色权限测试
- [ ] 只读模式测试
- [ ] 升版流程测试
- [ ] 审计日志验证
- **预计时间**: 4 hours

**Phase 6 里程碑**: 完整的权限控制和升版功能

---

## Phase 7: 测试和优化 (Week 13-14, 120 hours)

### 全面测试和上线准备

#### Task 7.1: 单元测试补全
- [ ] 所有组件单元测试（22+ 组件）
- [ ] 所有 composables 单元测试（8+ composables）
- [ ] 覆盖率目标 ≥90%
- [ ] 边界情况测试
- **预计时间**: 40 hours

#### Task 7.2: 集成测试
- [ ] 完整功能流程测试
- [ ] 物料管理流程
- [ ] 箱件管理流程
- [ ] 物料分配流程
- [ ] 保存和导出流程
- [ ] 升版流程
- **预计时间**: 24 hours

#### Task 7.3: 性能测试
- [ ] 渲染性能测试（500+ 物料）
- [ ] 虚拟滚动性能测试
- [ ] 拖拽性能测试
- [ ] 保存性能测试（100+ 修改）
- [ ] 内存占用测试
- [ ] 性能优化
- **预计时间**: 16 hours

#### Task 7.4: 回归测试
- [ ] 功能对等验证（与原 PlanEditor.vue 对比）
- [ ] 所有功能点验证
- [ ] 边界情况测试
- [ ] 兼容性测试（浏览器、设备）
- **预计时间**: 20 hours

#### Task 7.5: 用户验收测试
- [ ] 准备测试用例
- [ ] 用户测试会话
- [ ] 收集反馈
- [ ] 修复问题
- [ ] 再次验证
- **预计时间**: 12 hours

#### Task 7.6: 上线准备
- [ ] 部署方案制定
- [ ] 回滚预案
- [ ] 监控配置
- [ ] 文档编写（用户指南、技术文档）
- [ ] 培训材料准备
- **预计时间**: 8 hours

**Phase 7 里程碑**: 生产环境上线

---

## 总工时统计

| Phase | 内容 | 工时 | 周数 |
|-------|------|------|------|
| Phase 1 | 核心查看功能 | 80h | 2 周 |
| Phase 2 | 编辑和新增功能 | 96h | 2 周 |
| Phase 3 | 物料分配功能 | 96h | 2 周 |
| Phase 4 | 保存和状态管理 | 88h | 2 周 |
| Phase 5 | 导入导出功能 | 80h | 2 周 |
| Phase 6 | 权限和升版功能 | 80h | 2 周 |
| Phase 7 | 测试和优化 | 120h | 2 周 |
| **总计** | | **640h** | **14 周** |

**人力配置建议**:
- 2-3 人全职开发
- 每周 40 小时工作量
- 预留 20% 缓冲时间（应对意外情况）

## 里程碑和交付物

### M1 (Week 2): 核心查看功能
- ✅ MaterialDetailDialog.vue
- ✅ ContainerDetailDialog.vue
- ✅ useMaterialManagement.js (查看)
- ✅ useContainerManagement.js (查看)
- **验收**: 用户可完整查看所有信息

### M2 (Week 4): 编辑和新增功能
- ✅ MaterialEditDialog.vue
- ✅ ContainerEditDialog.vue
- ✅ ContainerCreateDialog.vue
- ✅ 右键菜单组件
- **验收**: 用户可编辑、新增、删除

### M3 (Week 6): 物料分配功能
- ✅ AssignmentDialog.vue
- ✅ PartialRemoveDialog.vue
- ✅ useDragDrop.js
- ✅ useAssignment.js
- **验收**: 完整的拖拽分配功能

### M4 (Week 8): 保存和状态管理
- ✅ SaveIndicator.vue
- ✅ UnsavedWarning.vue
- ✅ usePendingChanges.js
- ✅ 批量保存集成
- **验收**: 批量保存功能正常

### M5 (Week 10): 导入导出功能
- ✅ ImportDialog.vue
- ✅ ExportDialog.vue
- ✅ VersionHistoryDialog.vue
- **验收**: Excel 导入导出正常

### M6 (Week 12): 权限和升版功能
- ✅ UpgradeDialog.vue
- ✅ usePermissions.js
- ✅ useVersionControl.js
- **验收**: 权限控制和升版正常

### M7 (Week 14): 生产环境上线
- ✅ 所有测试通过
- ✅ 性能达标
- ✅ 用户验收通过
- ✅ 成功上线
- **验收**: 生产环境稳定运行

## 风险管理

| 风险 | 应对措施 |
|------|----------|
| 工期延长 | 严格控制范围，按 Phase 交付，可裁剪非核心功能 |
| 功能遗漏 | 维护详细功能对比清单，每个 Phase 验收时核对 |
| 性能回归 | 持续性能测试，每个 Phase 都测量性能指标 |
| 测试不充分 | 预留充足测试时间（2 周），自动化测试覆盖 |
| 人力资源不足 | 多人并行开发，代码审查，知识分享 |

## 验收标准

### 功能完整性
- [ ] 100% 功能对等（与原 PlanEditor.vue）
- [ ] 所有功能点验证通过
- [ ] 用户验收测试通过

### 性能指标
- [ ] 保存时间 <3s (100 条修改)
- [ ] 渲染时间 <500ms (500+ 物料)
- [ ] 搜索响应 <100ms
- [ ] 内存占用 <200MB

### 代码质量
- [ ] 单元测试覆盖率 ≥90%
- [ ] 代码审查通过
- [ ] 文档完整
- [ ] 无 P0/P1 Bug

### 用户体验
- [ ] 用户满意度调查 ≥90%
- [ ] 操作流畅度提升可感知
- [ ] 无负面用户反馈
