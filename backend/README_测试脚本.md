# 测试脚本使用说明

本目录包含Excel导出增强功能的测试脚本。

## 📁 文件说明

| 文件名 | 类型 | 用途 |
|--------|------|------|
| `test_excel_export.py` | Python脚本 | 自动化创建测试数据并导出Excel |
| `test_queries.sql` | SQL脚本 | 验证数据库层面的实现 |
| `cleanup_test_data.sql` | SQL脚本 | 清理所有测试数据 |

## 🚀 快速使用

### 1. 自动化测试（推荐）

```bash
# 确保后端服务正在运行
python run.py

# 新开终端，运行测试脚本
python test_excel_export.py
```

**脚本会自动**:
- 登录系统（admin/admin123）
- 创建5个测试场景的数据
- 发布方案并导出Excel
- 生成10个Excel文件

**生成的文件**:
```
TEST-001_首次发布.xlsx
TEST-002_NULL测试.xlsx
TEST-003_v00_修改前.xlsx
TEST-003_v01_修改后.xlsx
TEST-004_v00_删除前.xlsx
TEST-004_v01_删除后.xlsx
TEST-006_v00_装箱清单.xlsx
TEST-006_v00_箱件清单.xlsx
TEST-006_v01_装箱清单.xlsx
TEST-006_v01_箱件清单.xlsx
```

### 2. SQL验证

```bash
# 方法1: 直接执行
mysql -u root -p packing_planning < test_queries.sql

# 方法2: 在MySQL客户端中
mysql -u root -p packing_planning
source test_queries.sql;
```

**验证内容**:
- published_at字段和索引
- 时间差是否正常
- 变更记录完整性
- NULL值处理
- 数据统计

### 3. 清理测试数据

```bash
# 在MySQL客户端中执行
mysql -u root -p packing_planning

# 执行清理脚本
source cleanup_test_data.sql;

# 确认删除（默认会ROLLBACK）
COMMIT;  # 确认删除

# 或取消删除
ROLLBACK;  # 取消删除
```

## 📋 验证清单

打开生成的Excel文件，检查以下内容：

### TEST-001_首次发布.xlsx
- [ ] "清单版本备注"显示: `首次发布，2025-11-14`
- [ ] 日期为发布时间（不是创建时间）

### TEST-002_NULL测试.xlsx
- [ ] 搜索"nan" → 0个结果
- [ ] 空白单元格完全为空

### TEST-003_v01_修改后.xlsx
- [ ] M-QTY-001的"分箱数量"有**橙色背景**
- [ ] 颜色: #FFC864

### TEST-004_v01_删除后.xlsx
- [ ] M-DEL-002整行有**删除线**

### TEST-006_v01_装箱清单.xlsx
- [ ] M-ALL-002: 橙色背景
- [ ] M-ALL-003: 删除线
- [ ] M-ALL-004: 橙色背景
- [ ] M-ALL-006: 版本备注

## 🐛 问题排查

### 脚本运行失败

**错误**: `Connection refused`
- **原因**: 后端服务未启动
- **解决**: 运行 `python run.py`

**错误**: `Invalid credentials`
- **原因**: 用户名或密码错误
- **解决**: 检查 admin/admin123 是否正确

### Excel格式不正确

**问题**: 仍显示"nan"
- 检查 `excel_service.py` 第337行: `df.fillna('')`
- 重启后端服务

**问题**: 无橙色背景
- 检查是否真的修改了数量
- 查询: `SELECT * FROM draft_changes WHERE change_type='ASSIGNMENT_UPDATED'`

## 📚 更多信息

详细测试文档请查看:
- `../测试文档_Excel导出增强功能.md` - 完整测试文档
- `../快速测试指南.md` - 5分钟快速指南
- `../实现总结.md` - 实现工作总结

## 📞 技术支持

遇到问题？
1. 查看后端日志: `logs/app.log`
2. 运行SQL验证: `test_queries.sql`
3. 查看完整文档: `../测试文档_Excel导出增强功能.md`
