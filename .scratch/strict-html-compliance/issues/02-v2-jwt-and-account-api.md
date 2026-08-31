# 02 V2 JWT 与账号公开闭环

Status: ready-for-agent
Progress: resolved
Blocked by: 01

## Goal

完成 Step 2.2、2.3、2.5 的后端公开行为：JWT token/refresh、登录/资料/改密、超管初始化和五角色账号管理 API，同时保持 V1 Session 回归通过。

## Test Seams

- `/api/token/`、`/api/auth/login/`、V2 profile/password/accounts HTTP 接缝。
- 停用账号、角色/租户作用域和 token 刷新/失效行为。
- V1 Session 既有回归。

## Work

- [x] 先写真实 HTTP 失败测试，再逐接缝实现。
- [x] 发布 V2 OpenAPI 契约与错误语义。
- [x] 验证 SQLite、PostgreSQL 和 V1 回归。
- [x] 回写矩阵证据。

## Result

- 新增 `/api/token/`、`/api/token/refresh/`、`/api/auth/login/`、`/api/auth/profile/`、`/api/auth/password/` 与 `/api/users/`。
- JWT access 为 30 分钟、refresh 为 7 天；refresh 旋转且旧 refresh 加入黑名单，停用账号与改密后旧 access 失效。
- `/api/users/` 实现超级管理员、公司管理员、门店管理员的数据范围和创建约束；学员创建仍保持账号、档案、权益原子一致。
- 新增交互式 `seed_superadmin` 命令，默认手机号 `13900000000`，密码隐藏输入并二次确认。
- V1 Session 与 V2 JWT 分开生成契约：`openapi/backend-v1.json` 保持 V1，`openapi/backend-v2.json` 发布 V2。
- 修复 Stage 7 验证器在未进入媒体阶段时仍启动 MinIO 清理容器的问题；清理现按已登记资源执行。

## Verification

- V2 JWT/账号公开接缝：12 passed。
- JWT/账号与 V1 兼容组合：57 passed。
- PostgreSQL 16：15 passed。
- V1/V2 OpenAPI 契约：5 passed；V2 `spectacular --fail-on-warn --validate` 无警告。
- Stage 7 截止与清理回归：4 passed，其中截止路径连续 3 次通过。
- 完整后端 SQLite 套件：854 passed, 79 skipped。
- `manage.py check`：0 issues；`makemigrations --check --dry-run`：No changes detected；`pip check`：无损坏依赖；`git diff --check`：通过。

## Remaining Issues

- 训练师代学员创建账号/档案属于任务 04 的学员 API 闭环，不在本任务的管理端 `/api/users/` 权限内。
- 前端 token 存储、路由守卫与账号管理页面属于任务 03；因此相关 UI Step 仍不得标记完成。

## Comments

- 2026-08-25：严格完成 Step 2.2、2.3、2.5；未把仅有后端支撑的 UI 条目标记为通过。
- 2026-08-26：补强 Step 2.3 登录失败合同。`POST /api/auth/login/` 保持 401 并使用统一错误信封；正确密码的停用账号才返回 `account_disabled`，未知手机号、正常账号错误密码、停用账号错误密码均返回 `invalid_credentials`。OpenAPI 401 专用 schema 与 enum 已落盘；JWT/OpenAPI 18 passed，相关认证/注册/seed 回归另有 24 passed，预览服务真实 HTTP 返回新信封。
