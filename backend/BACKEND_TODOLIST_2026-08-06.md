# 瑜悦练后端 TODO 清单（2026-08-06）

> **角色视角**：后端开发  
> **契约基线**：contracts `2.0.0`（69 paths / 106 operations / 12 enums / 265 examples）  
> **联合状态**：`BACKEND_API_READY / FRONTEND_INTEGRATION_PENDING / PRODUCTION_NOT_YET_VERIFIED`  
> **工作区**：`D:\yuyue`（所有依赖、临时文件、备份、日志产物禁止写入 C 盘）  
> **依据**：《瑜悦练_全项目完成情况与后续计划汇报_2026-08-05.html》、`瑜悦练_前后端统一交接文档_2026-08-05.md`、`后端生产级交付TODO与验收路线图.md`

---

## 0. 管理结论（后端口径）

| 维度 | 状态 | 说明 |
| --- | --- | --- |
| 核心业务 API | ✅ 可联调 | 注册 2.0.0、考勤状态机、课堂记录、反馈、预约筛选、学员课程发现已实现 |
| 本地强化批次 | ✅ 已远程 | PR #15/#16 已合入 main；PR #17 继续加固（CI 绿，待合并） |
| 生产门禁 | 🔴 未关闭 | PostgreSQL 实库迁移/并发、真实备份恢复、短信/S3 生产凭据、正式告警目的地、UAT 签字 |
| 前端联调 | ⏳ 待前端 | 后端不阻塞；可按 main（及 #17 合并后）拉取 BE-QUERY-02、会话撤销、探针等 |

**禁止表述**：`PRODUCTION_READY`、生产级已交付、13/13 验证完成。

---

## 1. D 盘环境与命令约定

所有后端操作统一使用以下环境变量，避免占用 C 盘：

```powershell
cd D:\yuyue\backend
$env:TEMP = 'D:\yuyue\.tmp'
$env:TMP = 'D:\yuyue\.tmp'
$env:PYTHONDONTWRITEBYTECODE = '1'
# 使用 D 盘 venv（Python 3.12.13），勿设置 PYTHONPATH 指向 .deps
$python = 'D:\yuyue\backend\venv\Scripts\python.exe'
# 首次初始化：D:\DeveloperData\20130\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m venv D:\yuyue\backend\venv
# 然后：& $python -m pip install --require-hashes -r requirements.lock
```

| 路径 | 用途 |
| --- | --- |
| `D:\yuyue\backend` | 源码与迁移 |
| `D:\yuyue\.tmp` | 临时文件 |
| `D:\yuyue\.deps` | 隔离 Python 依赖 |
| `D:\yuyue\contracts` | OpenAPI 源与校验 |
| `D:\yuyue\backend\scripts\` | 备份/恢复/基础设施脚本 |

PostgreSQL/Redis/MinIO 联调优先使用 Compose（`D:\yuyue\docker-compose.yml`）或本机 `127.0.0.1:5432` 服务，数据目录配置在 D 盘。

---

## 2. 已完成（后端无需重复开发）

以下项已有代码 + 测试证据，后续只做**维护、提交、环境验收**，不重新设计。

| ID | 能力 | 契约/证据 |
| --- | --- | --- |
| BE-G0-01 | 考勤状态机 `pending→checked_in→present/late/absent/leave` | `attendance` 模块 + 专项测试 |
| BE-G0-02 | 最小学员注册（手机/验证码/密码/姓名/同意版本） | `auth` + 稳定错误码 |
| BE-AUTH-01 | 注册 2.0.0 已冻结，禁止回退旧 Schema | 交接文档 §3 |
| BE-BIZ-01 | 学员签到 + 教练确认 | 已合并 main@f81e48a |
| BE-BIZ-04/05 | 课堂记录 draft→completed；反馈一次不可变 | `training` + `feedback` |
| BE-QUERY-01 | 预约列表 `schedule_id/status/date_from/date_to/排序` | `bookings.yaml` |
| BE-QUERY-03 | 学员课程发现（排课搜索/难度/排序） | `student-self-service` |
| BE-QUERY-02 | 课堂记录 `schedule_id/status` 筛选 | 本地已实现，契约已同步 |
| BE-BIZ-03 | 会话立即撤销（`session_version`） | 本地迁移 0006 |
| BE-BIZ-06 | 会员权益不可变流水 `MembershipTransaction` | 本地迁移 0006 |
| BE-SEC-01 | 16 项 CheckConstraint + 迁移前脏数据扫描 | 本地 SQLite 已通过 |
| BE-INF-03 | `/api/readiness/`、`/api/startup/` | `core/probes.py` + 测试 |
| BE-INF-04 | 独立 `backend-release` 迁移任务 | `docker-compose.yml` 本地批次 |
| BE-OBS | JSON 请求日志、Request ID、安全审计 | `core/logging.py` |
| BE-DR | PostgreSQL 备份/隔离恢复脚本 | `scripts/*.ps1` + Runbook |
| UAT-DATA | 五角色、两公司、双门店种子与验证 | `seed_demo_data` + `verify_demo_handoff` |

**本地测试基线**：`125 passed, 3 skipped, 1 warning`（3 项需 `CI_INFRA_INTEGRATION=1`）。

---

## 3. P0 后端待办（阻断正式交付）

### 批次 A｜本地成果 → 可拉取远程交付

> **前置决策**：需项目负责人授权提交/推送及目标分支。未经授权仅保持本地。

| # | 任务 | 动作 | 完成条件 | 阻塞方 |
| --- | --- | --- | --- | --- |
| A-1 | 整理工作树 | 排除 `buildx/`、`errorr.md`；确认变更范围 | `git status` 仅含预期后端/契约/Compose 文件 | 开发 |
| A-2 | 提交前门禁 | 在 D 盘环境跑全量测试 + 契约校验 + `makemigrations --check` | 125 passed；契约 69/106/265 通过；无迁移漂移 | 开发 |
| A-3 | 创建 PR | 推送到指定分支，触发 GitHub Actions | 远程 CI 全绿（含 PG18/Redis8/MinIO/E2E） | 开发 + 负责人 |
| A-4 | 契约 tag | 发布 `2.0.0` git tag / 镜像 tag（如授权） | tag 与 OpenAPI、`status.json` 一致 | 负责人 |
| A-5 | 更新交接状态 | ✅ 交接文档已去除 NOT_PUSHED；注明 #15/#16 已合、#17 进行中 | 前端可基于 main / #17 联调 BE-QUERY-02、探针等 | 开发 |

### 批次 B｜关闭后端环境 P0 门禁

| # | ID | 任务 | 动作 | 完成条件 |
| --- | --- | --- | --- | --- |
| B-1 | BE-INF-01 | PostgreSQL 18 实库迁移 | 空库 + 含历史数据副本各跑一遍 migrate | 无错误；约束生效 |
| B-2 | BE-INF-01 | 迁移回滚演练 | 在隔离库验证 expand/contract 策略 | 有书面记录与耗时 |
| B-3 | BE-INF-01 | 3 项条件集成测试 | `CI_INFRA_INTEGRATION=1` 跑 `test_infrastructure.py` 全套 | 3 skipped → 3 passed |
| B-4 | BE-BIZ-06 | PostgreSQL 并发扣次 | `test_concurrent_count_card_booking_never_goes_negative` 实跑 | 余额不为负；幂等 |
| B-5 | BE-INF-03 | 探针容器验收 | DB/Redis 中断时 readiness=503，liveness=200 | Compose/K8s 证据 |
| B-6 | BE-INF-04 | release job 实测 | `backend-release` 成功后再启 Gunicorn；失败时应用不启动 | 日志 + 截图 |
| B-7 | BE-INF-06 | 真实备份恢复 | 执行 `backup_postgresql.ps1` + `verify_postgresql_restore.ps1` | 恢复库数据抽查通过；RPO/RTO 记录 |
| B-8 | BE-INF-04 | 应用回滚演练 | 按 `RELEASE_AND_ROLLBACK_RUNBOOK.md` 执行 | 回滚步骤可复现 |

**外部依赖（后端无法自造）**：生产/类生产 PostgreSQL、Redis、私有 S3、短信沙箱凭据 → 部署负责人。

### 批次 C｜支撑前后端联合 UAT（后端职责）

| # | 任务 | 动作 | 完成条件 |
| --- | --- | --- | --- |
| C-1 | 提供稳定联调地址 | DEBUG 环境 `http://127.0.0.1:8000/api/` 或部署 HTTPS | 前端可五角色登录 |
| C-2 | 种子数据可重复 | `seed_demo_data` + `verify_demo_handoff` 文档化 | 每次 UAT 前一键初始化 |
| C-3 | 错误矩阵留证 | 配合前端收集 400/401/403/404/409/429/503 样例 | 含 Request ID + 稳定 error_code |
| C-4 | 全链路 API 冒烟 | 注册→预约→签到→确认→课堂记录→反馈 | curl/脚本 + 日志归档至 D 盘 |
| C-5 | 跨租户负向 | 第二公司账号访问第一公司资源 | 404/403，无数据泄漏 |

---

## 4. P1 后端待办（首次正式发布前应关闭）

| # | ID | 任务 | 当前缺口 | 完成条件 |
| --- | --- | --- | --- | --- |
| P1-1 | BE-G0-04 | 版本治理收尾 | 🟡 `validate_contracts` 已校验 openapi/root/status/README/CHANGELOG 版本一致；`contracts-2.0.0` git tag / 镜像 tag 仍待合入 main 后发布 | 单一权威版本；CI 无漂移；tag 与 OpenAPI 一致 |
| P1-2 | BE-BIZ-02 | 真实短信沙箱 | ✅ `SandboxSMSBackend` + allowlist/固定码 + 非名单 503；生产禁止沙箱 | 沙箱号码 E2E；503 映射验证 |
| P1-3 | BE-BIZ-07 | 排课时间重叠 | ✅ 应用层 + PG ExclusionConstraint；CI 已验证 | PG 下并发创建重叠排课被拒绝 |
| P1-4 | BE-SEC-01 | PG 跨表一致性 | ✅ `(id,company)` UniqueConstraint + PG composite FK（booking/attendance/class_record/feedback/membership）；SQLite 跳过 FK | 故意跨租户写入被 DB/服务拒绝 |
| P1-5 | BE-SEC-04 | 私有媒体签名访问 | ✅ 生产 `querystring_auth` + `get_media_access_url` | 越权不可长期访问；413/415 边界 |
| P1-5b | BE-SEC-06 | 写操作 Idempotency-Key | ✅ 预约创建/取消、签到/确认、反馈创建、课时创建/完成、会员 PATCH 已接入 | 重试返回相同成功响应；键复用冲突拒绝 |
| P1-6 | BE-SEC-03 | 高敏数据保留/删除 | 🟡 `export_user_privacy_pack` / `anonymize_user_account` + 测试已落地；保留流水/审计；正式期限仍待法务/产品签字 | 产品/法务签字 + 删除/导出演练证据 |
| P1-7 | BE-INF-05 | 指标/追踪/告警 | 🟡 `/api/metrics/` + SLO + `evaluate_metric_alerts` + `drill_metric_alerts`（含 webhook mock 演练）；分布式追踪仍缺 | RED 指标 + SLO + 故障演练告警 |
| P1-7b | BE-INF-02 | 后台任务队列 | ✅ Postgres `BackgroundJob` + stale lock reclaim + 日维保入队；worker `--enqueue-maintenance` | 可靠重试；缩略图/清理入队 |
| P1-8 | BE-INF-07 | 容量实跑 | 🟡 `run_capacity_smoke` + CI 步骤已落地；正式规模输入与签字仍待 | P95/P99 在预算内；见 `CAPACITY_MODEL_BASELINE.md` |
| P1-9 | AUTHZ-MATRIX | 106 操作权限矩阵 | ✅ 50 critical tenant writes 全部 covered（0 deferred）；CI `--fail-on-gaps` | 每操作至少 1 个跨租户负向测试 |
| P1-10 | BE-QA-03 | 运行时契约一致性 | ✅ `verify_contract_runtime` + CI 步骤 | 真实响应 vs Schema 抽检通过 |

---

## 5. P2 / 产品决策门禁（非当前原方案阻断）

以下**不计入**当前未完成，除非产品新发正式需求：

| ID | 说明 | 后端动作 |
| --- | --- | --- |
| BE-MEDIA-01～03 | 课程封面、评估照片、反馈媒体 | 冻结契约前不实现；前端保留空态 |
| BE-DASH-01 | 服务端教练聚合看板 | 候选；前端可组合现有接口 |
| BE-STORE-COACH-01 | 店长管理教练账号 | 非正式能力 |
| BE-BIZ-03 扩展 | 忘记密码、MFA、设备会话列表 | 独立契约 |
| BE-BIZ-04 扩展 | 课堂记录 amendment/version | 独立契约 |
| BE-DATA-01～04 | 完整成长数据域、PDF 快照 | 后续版本 |

---

## 6. 契约与实现对照（后端维护清单）

| 契约模块 | x-status | 后端责任 |
| --- | --- | --- |
| `auth.yaml` / 注册 2.0.0 | API_READY | 维持；不回退 |
| `attendance.yaml` | API_READY | 维持状态机；禁止恢复 auto-create |
| `class-records.yaml` | API_READY | 维持筛选参数；completed 不可 patch |
| `bookings.yaml` | API_READY | 维持筛选/排序/分页 |
| `system.yaml` health/readiness/startup | API_READY | 环境验收 |
| `system.yaml` /version | DRAFT | **不实现**，除非产品冻结 |
| `dashboards.yaml` / `reminders.yaml` | 部分 DRAFT | 响应形状与前端 adapter 不一致处需产品决策 |

---

## 7. 建议执行顺序（后端单人/小团队）

```text
Week 1  批次 A（提交/PR/远程 CI）→ 批次 B-1～B-4（PG 迁移 + 3 集成测试）
Week 2  批次 B-5～B-8（探针/release/备份/回滚）→ 批次 C（UAT 支撑）
Week 3  P1 项按部署资源到位情况并行：短信沙箱、媒体签名、权限矩阵补测
持续    与前端同步：可拉取 commit、错误码样例、Request ID 日志路径（D 盘）
```

---

## 8. 每日自检命令（D 盘）

```powershell
cd D:\yuyue\backend
$env:TEMP='D:\yuyue\.tmp'; $env:TMP='D:\yuyue\.tmp'; $env:PYTHONPATH='D:\yuyue\.deps'

# 1. 全量测试
python -m pytest -q

# 2. 迁移漂移
python manage.py makemigrations --check --dry-run

# 3. 生产静态检查
python manage.py check --deploy

# 4. 契约（在 contracts 目录）
cd D:\yuyue\contracts
npm run validate   # 或项目既定校验命令

# 5. UAT 数据（DEBUG 环境）
cd D:\yuyue\backend
python manage.py seed_demo_data
python manage.py verify_demo_handoff

# 6. 基础设施集成（需 PG/Redis/S3 就绪）
$env:CI_INFRA_INTEGRATION='1'
python -m pytest core/tests/test_infrastructure.py -q
```

---

## 9. 需外部输入（阻塞项）

| 事项 | 提供方 | 阻塞的后端任务 |
| --- | --- | --- |
| 是否提交/推送及目标分支 | 项目负责人 | A-1～A-5 |
| 类生产 PG/Redis/S3 凭据 | 部署负责人 | B-1～B-8 |
| 短信供应商沙箱 | 业务/部署 | P1-2 |
| RPO/RTO、容量、告警阈值 | 运维/业务 | P1-7、P1-8、B-7 |
| 媒体/教练看板/店长权限是否首发 | 产品 | P2 项 |
| 退款/爽约/保留规则 | 产品/财务/法务 | 会员流水展示规则 |

---

## 10. 关联文档（均位于 D:\yuyue）

| 文档 | 用途 |
| --- | --- |
| `后端生产级交付TODO与验收路线图.md` | 完整 Gate 0～5 定义 |
| `瑜悦练_前后端统一交接文档_2026-08-05.md` | 前后端能力状态表 |
| `backend/PHASE3_BACKEND_UAT_PACKAGE_2026-08-05.md` | UAT 账号与拓扑 |
| `backend/BACKUP_RESTORE_RUNBOOK.md` | 备份恢复步骤 |
| `backend/RELEASE_AND_ROLLBACK_RUNBOOK.md` | 发布回滚 |
| `backend/PRIVACY_AND_RETENTION_BASELINE.md` | 隐私与保留 |
| `backend/CAPACITY_MODEL_BASELINE.md` | 容量模型 |

---

**文档版本**：2026-08-06  
**执行更新**：2026-08-06 批次 C 后端 UAT 冒烟已通过（`verify_uat_smoke` → `BACKEND_UAT_SMOKE_PASSED`）；证据目录 `D:\yuyue\backups\uat-evidence\`。批次 B 本地 PG/Redis/备份已关；PR [#15](https://github.com/Ktight/yuyue-excercise/pull/15) 可合并。  
**下次更新触发条件**：远程 CI 全绿 / 批次 B 环境验收完成 / 联合 UAT 签字
