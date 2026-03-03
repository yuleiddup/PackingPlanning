## 1. 数据库设计与迁移

- [x] 1.1 创建 `DraftChange` 数据模型
  - 定义 `DraftChangeType` 枚举（包含所有物料、分配、箱件操作类型）
  - 创建 `DraftChange` SQLAlchemy 模型类
  - 添加必要的关联关系（packing_plan, creator）
  - 验证 JSON 字段支持（MySQL 8.0+）

- [x] 1.2 生成并执行数据库迁移脚本
  - 使用 Alembic 创建迁移脚本：`alembic revision -m "add_draft_changes_table"`
  - 在迁移脚本中创建 `draft_changes` 表
  - 添加索引：`(plan_id, created_at DESC)` 复合索引
  - 添加外键约束
  - 执行迁移：`alembic upgrade head`

- [x] 1.3 更新 `__init__.py` 导入新模型
  - 在 `app/models/__init__.py` 中导入 `DraftChange` 和 `DraftChangeType`
  - 确保模型在应用启动时被正确加载

## 2. 后端服务实现

- [x] 2.1 实现 `DraftChangeService`
  - 创建 `app/services/draft_change_service.py`
  - 实现 `record_change()` 方法：记录单个变更
  - 实现 `record_batch_changes()` 方法：批量记录变更
  - 实现变更描述自动生成逻辑（基于变更类型和数据）
  - 实现异步写入机制（可选，第一版可同步）

- [x] 2.2 在 `MaterialService` 中集成变更追踪
  - 在 `create_material()` 后调用 `draft_change_service.record_change()`，类型为 `MATERIAL_CREATED`
  - 在 `update_material()` 前获取旧数据，更新后记录 `MATERIAL_UPDATED`
  - 在 `delete_material()` 前获取数据，删除后记录 `MATERIAL_DELETED`
  - 在批量导入方法中调用 `record_batch_changes()`

- [x] 2.3 在 `ContainerService` 中集成变更追踪
  - 在 `create_container()` 后记录 `CONTAINER_CREATED`
  - 在 `update_container()` 前后记录 `CONTAINER_UPDATED`
  - 在 `delete_container()` 时记录 `CONTAINER_DELETED`

- [x] 2.4 在 `MaterialAssignmentService` 中集成变更追踪
  - 在 `create_assignment()` 后记录 `ASSIGNMENT_CREATED`
  - 在 `update_assignment()` 前后记录 `ASSIGNMENT_UPDATED`
  - 在 `move_assignment()` 时记录 `ASSIGNMENT_MOVED`（包含原箱和新箱信息）
  - 在 `delete_assignment()` 时记录 `ASSIGNMENT_DELETED`

- [x] 2.5 实现变更历史查询服务
  - 在 `DraftChangeService` 中实现 `get_changes()` 方法
  - 支持参数：plan_id（必需）, change_type（可选）, start_date（可选）, end_date（可选）
  - 实现分页支持：page, page_size（默认50）
  - 返回格式化的变更记录列表

- [x] 2.6 实现 Changelog 生成逻辑
  - 在 `DraftChangeService` 中实现 `generate_changelog()` 方法
  - 统计各类型变更的数量（added, updated, deleted）
  - 生成变更亮点列表（highlights）
  - 返回结构化的 JSON 摘要

- [x] 2.7 集成 Changelog 到方案发布流程
  - 在 `PackingPlanService.publish_plan()` 方法中
  - 发布前调用 `generate_changelog()` 生成摘要
  - 将摘要存储到 `PackingPlanVersion.changelog_summary`
  - 将变更记录标记为"已归档"（is_archived=1）

## 3. API 接口开发

- [x] 3.1 创建变更历史查询接口
  - 创建 `app/api/draft_changes.py` 路由文件
  - 实现 `GET /api/draft-changes/{plan_id}` 接口
  - 支持查询参数：`change_type`, `start_date`, `end_date`, `page`, `page_size`
  - 返回分页的变更记录列表
  - 添加权限验证：只有方案创建者或管理员可查看

- [x] 3.2 创建变更详情接口
  - 实现 `GET /api/draft-changes/detail/{change_id}` 接口
  - 返回完整的 `old_data` 和 `new_data` 对比
  - 格式化显示变更差异

- [x] 3.3 创建 Changelog 预览接口
  - 实现 `GET /api/draft-changes/{plan_id}/changelog` 接口
  - 调用 `generate_changelog()` 生成当前草稿的摘要
  - 用于在发布前预览变更汇总

- [x] 3.4 更新方案发布接口
  - 修改 `POST /api/packing-plans/{plan_id}/publish` 接口
  - 在发布成功响应中包含生成的 changelog
  - 创建 `PackingPlanPublishResponse` 响应模型
  - 更新 API 文档说明新增的 changelog 字段

- [x] 3.5 注册新路由到主应用
  - 在 `app/main.py` 中引入并注册 `draft_changes` 路由
  - 更新 Swagger 文档标签

## 4. 前端界面开发

- [ ] 4.1 创建变更历史组件
  - 创建 `frontend/src/components/ChangeHistory.vue`
  - 实现变更记录列表展示（表格形式）
  - 支持按类型、时间筛选
  - 实现分页加载

- [ ] 4.2 实现变更详情弹窗
  - 创建 `ChangeDetailDialog.vue` 组件
  - 展示变更前后数据的对比视图
  - 对数值型字段显示变化量
  - 对文本字段高亮差异

- [ ] 4.3 集成变更历史到方案编辑页面
  - 在方案详情页添加"变更历史"标签页或按钮
  - 点击后打开变更历史组件
  - 实时更新（用户操作后刷新变更列表）

- [ ] 4.4 实现发布前的 Changelog 预览
  - 修改方案发布确认对话框
  - 调用 `changelog-preview` API 获取摘要
  - 展示变更统计和亮点
  - 用户确认后执行发布

- [ ] 4.5 展示已发布方案的 Changelog
  - 在版本历史页面显示每个版本的 changelog
  - 支持展开查看详细变更记录
  - 格式化显示变更摘要

## 5. 测试

- [ ] 5.1 单元测试
  - 为 `DraftChangeService` 编写单元测试
  - 测试各种变更类型的记录功能
  - 测试 changelog 生成逻辑
  - 测试查询和分页功能

- [ ] 5.2 集成测试
  - 测试完整的变更记录流程（创建物料 → 记录 → 查询）
  - 测试批量操作的变更记录
  - 测试方案发布时的 changelog 生成

- [ ] 5.3 API 测试
  - 使用 Postman 或类似工具测试所有新增接口
  - 验证权限控制
  - 验证数据格式和错误处理

- [ ] 5.4 前端测试
  - 手动测试变更历史界面的各项功能
  - 测试筛选、分页、详情查看
  - 测试发布流程中的 changelog 预览

- [ ] 5.5 性能测试
  - 测试高频操作（如拖拽分配）时的性能影响
  - 测试大量变更记录的查询性能
  - 验证数据库索引效果

## 6. 文档与部署

- [ ] 6.1 更新 API 文档
  - 在 Swagger/ReDoc 中补充新接口的详细说明
  - 添加请求/响应示例

- [ ] 6.2 编写用户文档
  - 说明如何查看变更历史
  - 说明发布时的 changelog 功能

- [ ] 6.3 数据库备份
  - 在生产环境执行迁移前进行数据库备份

- [ ] 6.4 执行生产部署
  - 停止服务
  - 执行数据库迁移
  - 部署新版本代码
  - 重启服务
  - 验证功能正常

## 7. 后续优化（可选）

- [ ] 7.1 实现异步变更记录（使用 Celery 或 Redis 队列）
- [ ] 7.2 实现变更记录的数据归档策略
- [ ] 7.3 实现 Excel 导出功能
- [ ] 7.4 添加变更统计仪表板
- [ ] 7.5 实现变更记录的搜索功能（全文搜索）
