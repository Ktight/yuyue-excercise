# 03 当前源码回归修复

Status: ready-for-agent
Progress: resolved
Blocked by: none

## Scope

修复严格符合矩阵落盘后产生的前端回归，恢复当前源码的类型检查、单元测试与生产构建；按既有权威顺序重新核验矩阵，不改写冻结领域基线或 ADR。

## Context

- `.scratch/strict-html-compliance/spec.md`
- `.scratch/strict-html-compliance/matrix.md`
- `CONTEXT.md`
- `docs/domain/系统范围.md`
- `docs/domain/业务规则.md`
- `docs/adr/0001-separate-persistence-apps-from-use-case-coordination.md`
- `docs/adr/0003-python-312-django-52-pip-toolchain.md`
- `frontend/src/views/student/CheckIn.vue`
- `frontend/src/views/student/BookingList.vue`
- `frontend/src/views/trainer/TrainerInsights.vue`

## Required outcomes

- 修复 `CheckIn.vue` 的可空认证用户类型错误。
- 恢复预约已出勤/权益核销状态的界面事实。
- 修复训练师区间看板读取回归。
- 当前前端全量测试、TypeScript 检查与生产构建通过。
- 清理前端权威页面映射与移动端定义中已经被 Phase 12 验收取代的旧 `TARGET/暂未开放` 描述。
- 更新严格矩阵与本任务的最终验证证据。

## Verification

- 首次当前快照门禁复现：TypeScript 1 项错误；Vitest 52 files passed / 2 failed、682 passed / 2 failed。
- 文件稳定后专项：`student-self-check-in-flow.test.ts` + `trainer-pages.test.ts` → 43/43。
- 当前全量前端：58 files / 794 tests，全部通过。
- `npm run typecheck` 通过；Vite production build 691 modules 通过。
- npm audit 0；Android/iOS Capacitor sync 通过；Android `assembleDebug` 成功；最终 dist 1,637,618 bytes；APK SHA256 `D450AA9A4A331390B8171F1F91DB2E694FAF1B2B036232498297764329C2E365`；APK 完成后无更新的 `frontend/src` 文件。
- 后端快速门禁：Django check 0 issues；`makemigrations --check --dry-run` 无漂移。
- 文档事实复核：S04、S06–S13 的路由、成熟度、反馈图片、单笔权益预占及入口描述与 `pageRegistry.ts` 和当前页面实现一致；未把 ADM12、ADM13 编辑部分、ADM16–ADM17、ADM31 等目标页误标为 LIVE。
- Docker Desktop 异常关机遗留的损坏 `dockerInference` socket 已通过可恢复的 `run.stale-20260828-1014` 目录备份隔离；Docker Client/Server 29.6.2 恢复正常。
- 修复 `verify_phase13_docker.ps1` 未把 `FrontendPort/PostgresPort` 等参数注入 Compose 的缺陷；部署合同回归先红后绿，最终 6/6，PowerShell 语法检查通过。
- 当前源码 Docker 镜像重建成功；PostgreSQL、Redis、MinIO、backend、frontend 全部 healthy；隔离 PostgreSQL 核心套件 81/81，API p95=12.36ms。
- 前端任务在保留的 `newyoga-phase13-current-browser` 隔离栈完成五角色真实浏览器登录、角色落点、跨工作区守卫和页面标题复验；五次均无登录告警，未修改后端或 Docker。

## Remaining

无。当前隔离浏览器栈和 8091–8095 临时同源代理按用户查看需要保持运行；它们不是交付缺口，可在验收结束后安全停止并删除隔离卷。

## Comments

- 2026-08-28：已复现 TypeScript 1 项错误、Vitest 2 项失败，开始修复。
- 2026-08-28：确认首次全量运行期间 `BookingList.vue`、`CheckIn.vue` 和自助签到流程文件仍在变化；文件稳定后原有精确回归测试和全量门禁均转绿。
- 2026-08-28：依据严格规格 Authority，不降级 Django、不改写深模块 ADR，也不把权益预占改为预约时直接实扣；这些是已解决的内部实现冲突，不是公开行为缺口。
- 2026-08-28：当前 APK 已重建；Docker 当前镜像复验因本机引擎不可用保留为唯一 Remaining。
- 2026-08-28：按用户要求先关闭所有不依赖 Docker 的文档一致性缺口；未修改后端业务代码、前端页面、路由或 Docker 配置。
- 2026-08-28：Docker 根因是异常关机遗留的不可访问 ReparsePoint socket，而非项目镜像或 WSL 数据损坏；未执行恢复出厂、重装或数据盘重置。
- 2026-08-28：当前镜像、健康检查、81 项 PostgreSQL 门禁、性能和五角色真实浏览器守卫闭环全部通过，严格矩阵收口为 64/64。
