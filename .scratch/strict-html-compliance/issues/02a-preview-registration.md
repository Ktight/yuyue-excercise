# 02a 本地预览账号与 V2 学员注册审核闭环

Status: ready-for-agent
Progress: resolved
Blocked by: 02

## Goal

提供安全、幂等且仅限本地开发的五角色预览账号初始化命令，并按冻结领域基线实现公开学员注册申请、凭据化结果查询、租户范围审核及原子账号/档案/权益创建合同。

## Work

- 新增 `StudentRegistrationApplication` V2 独立模型，避免把 V1 `MemberRegistrationApplication` 的旧三角色/无租户历史误当成 V2 真源；字段覆盖公司、主门店、密码哈希、查询凭据哈希、审核终态、拒绝原因和创建学员。
- 数据库条件唯一约束保证同一手机号同时最多一份 pending 申请；状态一致性检查约束保证 pending 持有哈希且无审核结果，approved/rejected 清空哈希并具备各自必需字段。
- 公开租户入口按不可变 `registration_slug` 返回正常门店；公开申请只保存 Django 密码哈希，不创建账号、档案或权益。
- 申请结果必须使用只返回一次的 `tracking_token` 对应请求头查询；错误凭据与不存在统一 404，不提供手机号枚举入口。
- 公司管理员审核本公司、门店经理审核本门店；超级管理员平台只读，训练师和学员无权访问。批准原子创建账号、学员档案、权益和权益新建审计，拒绝只保存原因；终态不可逆。
- OpenAPI 新增 API 根入口及 6 条注册相关路径，当前总计 40 paths；前端合同和移动页面/流程/导图已移除旧 `LEGACY-V1/TARGET-V2` 后端事实。
- 新增 `seed_preview_accounts`：仅允许 DEBUG + SQLite，幂等创建五个互斥 V2 角色、预览公司/门店、学员档案/权益；密码运行时随机生成，可显式轮换，代码和生产配置均无固定密码。
- 新增 `scripts/start_local_preview.ps1`：优先使用仓库 venv，解释器断链时明确回退 bundled Python 并复用 site-packages，不创建、删除或覆盖用户 venv。
- `CONTEXT.md` 增加 Registration Tracking Credential，明确其不是登录令牌、手机号查询或可复用密码。

## Verification

- `seed_preview_accounts --rotate-password` 已由总控实际执行；五个账号经 Vite `/api/auth/login/` 逐个返回各自单一角色。最终密码由总控保管，本窗口不再旋转。
- 本窗口在 127.0.0.1:8000 完成真实 HTTP：五角色登录 200、租户入口 200、公开提交 pending、凭据查询、公司管理员拒绝、结果变为 rejected 且 `can_login=false`。
- UI 总控真实浏览器闭环通过：G03 加载租户/正常门店并提交、G04 pending、公司管理员 ADM14/ADM15 填完整权益原子批准、终态无恢复动作、新手机号以原密码登录并落到 `/student/profile`；G03/G04/ADM14/ADM15 成熟度升级为完整 `LIVE-V2`。
- `powershell -ExecutionPolicy Bypass -File scripts/start_local_preview.ps1 -CheckOnly`：明确报告 venv 断链并回退 bundled Python，Django check、migrate 和预检通过，未改写 `.venv`。
- 注册、状态数据库约束、preview seed 与 V2 OpenAPI 聚焦回归：10 passed。
- `manage.py spectacular --urlconf config.v2_urls --custom-settings config.v2_schema.SPECTACULAR_SETTINGS --validate --fail-on-warn`：通过；生成物与 `openapi/backend-v2.json` 字节一致。
- `manage.py check`：0 issues；`makemigrations --check --dry-run`：No changes detected。
- `scripts/verify_domain_baseline.py`：5 files、23 objects 和冻结边界通过。
- 前端 `npm run typecheck`、21 files / 111 tests、Vite production build（628 modules）全部通过；G03/G04/ADM14/ADM15 使用真实 V2 API，无假提交或假成功。
- 最终冻结代码全量后端回归：900 passed、81 skipped、0 failed（401.94 秒）；跳过项为已有环境专用测试。

## Remaining

- 本地预览凭据只用于当前 SQLite 开发库；不得复制到服务器或生产环境。

## Comments

- 2026-08-26：源自用户真实登录失败与“注册功能必须完整”的验收反馈；不修改前端业务页面或共享路由，只提供后端事实与 OpenAPI/前端合同。
