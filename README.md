# NewYoga 私教训练管理系统

NewYoga 是一个面向老板、教练和会员的私教训练管理系统。当前版本以“后端最小完备”为业务基线，包含人员与账号、场馆、排课、训练规划、训练记录以及图片/视频媒体管理。

当前版本：`1.0.0`

## 项目结构

```text
backend/                         Django 后端、数据库模型、业务命令和测试
frontend/
  apps/mobile/                   会员与教练移动端
  apps/admin/                    管理后台
  packages/api-client/           前后端共用 API 客户端
  packages/ui/                   共用 UI 包
docs/                            领域文档、架构决策和运行手册
openapi/                         后端 OpenAPI 契约
requirements/                    Python 依赖及锁定结果
scripts/                         验证和运行脚本
compose.yaml                     PostgreSQL 与 MinIO 本地服务
```

## 本地环境

- Python 3.12.10
- Node.js 与 npm
- 可选：Docker Desktop（PostgreSQL、MinIO）

复制 `.env.example` 为 `.env`，并按本地环境调整配置。真实 `.env`、SQLite 数据库、依赖目录和构建产物均不会提交到仓库。

## 启动后端

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements\dev.txt
.\.venv\Scripts\python.exe backend\manage.py migrate
.\.venv\Scripts\python.exe backend\manage.py runserver
```

默认地址：`http://127.0.0.1:8000/`

## 启动前端

```powershell
cd frontend
npm install
npm run dev:mobile
```

移动端默认使用 `4173` 端口。管理后台可在另一个终端运行：

```powershell
cd frontend
npm run dev:admin
```

## 验证

```powershell
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe -m pytest backend\tests -q
cd frontend
npm run build
```

更完整的 SQLite、PostgreSQL 与媒体存储验证流程见 [本地开发运行手册](docs/runbook/local-development.md)。业务范围和核心规则见 [领域文档](docs/domain/)。
