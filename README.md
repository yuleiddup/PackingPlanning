# 发电机装箱清单管理系统

基于 Python FastAPI + Vue.js 3 开发的现代化装箱清单管理平台，支持智能化装箱方案设计与版本管理。

## ✨ 功能特性

### 🎯 核心功能
- 🔐 **用户认证** - JWT身份认证，角色权限管理
- 📦 **物料管理** - 物料信息维护、分类管理、Excel导入导出
- 📋 **装箱方案** - 方案创建、版本管理、审批流程
- 🎨 **可视化编辑器** - 左侧BOM树 + 右侧容器管理，拖拽式操作
- 📊 **数据分析** - 装箱率统计、成本分析
- 🔄 **Excel集成** - 支持Excel导入导出，自动生成装箱方案
- 📱 **响应式设计** - 支持桌面和移动设备

### 🚀 新增特性 (v1.1.0)
- ⭐ **版本控制系统** - 装箱方案支持版本管理 (v00→v01→v02...)
- ⭐ **Excel智能导入** - 一键导入装箱清单，自动生成完整方案
- ⭐ **可视化编辑器** - 直观的拖拽式物料分配界面
- ⭐ **状态管理** - 草稿→已发布→已归档完整流程
- ⭐ **实时同步** - 编辑操作实时保存，多用户协作支持

## 🛠️ 技术栈

### 后端
- **FastAPI** - 高性能异步Web框架
- **SQLAlchemy** - ORM数据库操作，支持异步操作
- **MySQL** - 关系型数据库
- **Redis** - 缓存数据库
- **Alembic** - 数据库迁移工具
- **Pandas** - 数据处理和Excel操作
- **PyMySQL** - 同步数据库驱动
- **aiomysql** - 异步数据库驱动

### 前端
- **Vue.js 3** - 现代响应式前端框架，Composition API
- **Element Plus** - Vue 3 UI组件库
- **Pinia** - 状态管理
- **Vue Router** - 路由管理
- **Vite** - 构建工具
- **Axios** - HTTP客户端

## 🚀 快速开始

### 环境要求

- Python 3.11+
- Node.js 18+
- MySQL 8.0+
- Redis 6.0+

### 后端部署

1. **安装依赖**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\\Scripts\\activate
pip install -r requirements.txt
```

2. **配置环境变量**
```bash
cp .env.example .env
# 编辑 .env 文件，配置数据库连接等信息
```

3. **数据库初始化**
```bash
# 创建数据库
mysql -u root -p -e "CREATE DATABASE packing_planning DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 执行数据库迁移
alembic upgrade head

# 创建测试用户
python create_test_user.py
```

4. **启动后端服务**
```bash
python run.py
```

### 前端部署

1. **安装依赖**
```bash
cd frontend
npm install
```

2. **启动开发服务器**
```bash
npm run dev
```

3. **构建生产版本**
```bash
npm run build
```

### 访问系统

- 前端地址: http://localhost:3000
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs

### 默认账号

- 用户名: `admin`
- 密码: `admin123`

## 📁 项目结构

```
packing-planning/
├── backend/                 # 后端代码
│   ├── app/
│   │   ├── api/            # API路由
│   │   │   ├── auth.py
│   │   │   ├── materials.py
│   │   │   ├── packing_plans.py
│   │   │   ├── projects.py
│   │   │   ├── containers.py          # 🆕 容器管理API
│   │   │   ├── material_assignments.py # 🆕 物料分配API
│   │   │   └── upload.py
│   │   ├── core/           # 核心配置
│   │   ├── models/         # 数据模型
│   │   │   ├── user.py
│   │   │   ├── project.py
│   │   │   ├── material.py
│   │   │   ├── packing_plan.py
│   │   │   ├── container.py           # 🆕 容器模型
│   │   │   └── material_assignment.py # 🆕 物料分配模型
│   │   ├── schemas/        # Pydantic模型
│   │   │   ├── container.py           # 🆕 容器Schema
│   │   │   └── material_assignment.py # 🆕 分配Schema
│   │   ├── services/       # 业务逻辑
│   │   │   ├── packing_plan_service.py # ✅ 增强版本控制
│   │   │   ├── excel_import_service.py # ✅ 智能导入
│   │   │   ├── container_service.py    # 🆕 容器服务
│   │   │   └── material_assignment_service.py # 🆕 分配服务
│   │   └── utils/          # 工具函数
│   ├── alembic/            # 数据库迁移
│   ├── logs/               # 日志文件
│   ├── uploads/            # 文件上传
│   ├── test_packing_list.xlsx # 🆕 测试数据文件
│   ├── test_import.py      # 🆕 导入测试脚本
│   └── requirements.txt    # Python依赖
├── frontend/               # 前端代码
│   ├── src/
│   │   ├── components/     # 组件
│   │   ├── views/          # 页面
│   │   │   └── PackingPlans/
│   │   │       ├── index.vue    # ✅ 增强版本控制+导入
│   │   │       ├── Detail.vue
│   │   │       └── PlanEditor.vue # 🆕 可视化编辑器
│   │   ├── router/         # 路由
│   │   ├── store/          # 状态管理
│   │   ├── services/       # API服务
│   │   │   ├── containers.js          # 🆕 容器API服务
│   │   │   ├── material-assignments.js # 🆕 分配API服务
│   │   │   └── packing-plans.js       # ✅ 增强版本控制
│   │   └── styles/         # 样式文件
│   └── package.json        # Node.js依赖
├── docs/                   # 文档
├── FEATURE_GUIDE.md        # 🆕 功能使用指南
└── README.md               # ✅ 更新的需求文档
```

## 🔧 开发指南

### API接口

主要接口分组：
- `/api/auth/*` - 用户认证相关
- `/api/projects/*` - 项目管理
- `/api/materials/*` - 物料管理  
- `/api/packing-plans/*` - 装箱方案
  - `POST /{plan_id}/publish` - 🆕 发布方案（版本控制）
- `/api/containers/*` - 🆕 容器管理
- `/api/material-assignments/*` - 🆕 物料分配管理
- `/api/upload/*` - 文件上传下载
  - `POST /packing-plans/import` - 🆕 Excel导入装箱方案

### 数据库设计

核心数据表：
- `users` - 用户表
- `projects` - 项目表
- `materials` - 物料表
- `packing_plans` - 装箱方案表 (✅ 新增版本控制字段)
- `containers` - 箱件表 (🆕 详细容器信息)
- `material_assignments` - 物料分配表 (🆕 完整分配关系)

### 前端组件

主要组件：
- `Layout` - 页面布局
- `MaterialForm` - 物料表单
- `ImportDialog` - 导入对话框
- `PlanEditor` - 🆕 可视化装箱编辑器
- `DataTable` - 数据表格

## 📊 功能模块

### 物料管理
- ✅ 物料信息维护（编号、描述、规格等）
- ✅ 物料分类管理
- ✅ Excel批量导入
- ✅ 数据验证和去重
- ✅ 搜索和筛选
- ✅ BOM树状展示

### 装箱方案 (🆕 重大升级)
- ✅ 方案创建和编辑
- ✅ **版本管理** - 自动版本递增 (v00→v01→v02...)
- ✅ **状态管理** - 草稿→已发布→已归档
- ✅ **智能导入** - Excel一键生成完整方案
- ✅ **可视化编辑器** - 拖拽式物料分配
- ✅ 物料分配到箱件
- ✅ 装箱清单导出
- ✅ 实时数据同步

### 可视化编辑器 (🆕 核心功能)
- ✅ **左侧BOM面板**
  - 项目选择器
  - 物料树状展示
  - 智能搜索功能
  - 拖拽操作支持
- ✅ **右侧容器面板**
  - 容器卡片管理
  - 拖拽区域接收
  - 新建/编辑/删除容器
  - 物料分配表格
  - 实时数量编辑

### Excel集成 (🆕 智能化升级)
- ✅ 物料导入模板
- ✅ **装箱清单智能导入** - 自动生成完整方案
- ✅ 装箱清单导出
- ✅ 箱件清单导出
- ✅ 数据验证和错误提示
- ✅ 导入结果统计

## 🎯 使用指南

### 快速上手流程

1. **Excel导入** - 导入装箱清单，自动生成基础方案
2. **可视化编辑** - 使用拖拽编辑器优化物料分配
3. **版本发布** - 发布方案，自动更新版本号
4. **数据导出** - 导出最终装箱清单和箱件清单

### Excel文件格式要求

**必填列：**
- `工厂` - 工厂代码
- `制造令` - 制造订单号
- `箱号` - 容器编号
- `组件图号` - 组件图纸号
- `零件图号` - 零件图纸号
- `品名规格` - 物料描述

**可选列：**
- `数量`、`单重`、`单位`、`备注` 等

### 示例数据
```
工厂    | 制造令  | 箱号    | 组件图号   | 零件图号   | 品名规格 | 数量
1307   | MO001  | BOX001 | COMP001   | PART001   | 电机定子  | 2
1307   | MO001  | BOX001 | COMP002   | PART002   | 电机转子  | 1
```

## 🐛 问题排查

### 常见问题

1. **数据库连接失败**
   - 检查MySQL服务是否启动
   - 确认数据库连接配置正确
   - 检查数据库是否已创建

2. **前端请求失败**
   - 确认后端服务已启动
   - 检查代理配置
   - 查看浏览器控制台错误

3. **文件上传失败**
   - 检查文件格式是否支持(.xlsx, .xls)
   - 确认文件大小不超过限制(10MB)
   - 检查uploads目录权限

4. **版本控制问题**
   - 确认方案处于草稿状态
   - 检查用户权限
   - 查看后端日志

5. **Excel导入失败**
   - 检查Excel文件格式和必填列
   - 确认数据完整性
   - 查看导入错误提示

### 测试功能

1. **测试Excel导入**
```bash
cd backend
source venv/bin/activate
python test_import.py
```

2. **生成测试数据**
```bash
python create_test_excel.py
```

## 📈 性能优化

- ✅ 异步数据库操作
- ✅ 前端组件懒加载
- ✅ API请求批量处理
- ✅ 实时数据缓存
- ✅ 文件上传优化

## 🔒 安全特性

- ✅ JWT token认证
- ✅ 角色权限控制
- ✅ 文件类型验证
- ✅ SQL注入防护
- ✅ CORS配置

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🔄 更新日志

### v1.1.0 (2024-01-08) - 重大功能升级
- 🆕 **版本控制系统** - 装箱方案支持版本管理
- 🆕 **Excel智能导入** - 一键生成完整装箱方案
- 🆕 **可视化编辑器** - 拖拽式物料分配界面
- 🆕 **容器管理API** - 完整的容器CRUD操作
- 🆕 **物料分配API** - 灵活的分配关系管理
- ✅ **性能优化** - 异步操作和缓存机制
- ✅ **用户体验** - 实时反馈和错误处理
- ✅ **文档完善** - 详细的使用指南和API文档

### v1.0.0 (2023-12-15) - 初始版本
- ✅ 基础用户认证系统
- ✅ 物料管理功能
- ✅ 装箱方案基础功能
- ✅ Excel导入导出
- ✅ 响应式前端界面

## 🙏 致谢

感谢所有贡献者和开源项目的支持！

特别感谢：
- FastAPI 团队 - 优秀的异步Web框架
- Vue.js 团队 - 现代化前端框架
- Element Plus 团队 - 精美的UI组件库

---

📖 **详细使用说明请参考 [FEATURE_GUIDE.md](FEATURE_GUIDE.md)**

如有问题，请提交 Issue 或联系项目维护者。