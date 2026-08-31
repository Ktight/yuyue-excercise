# 11 生产构建、Capacitor、Docker 与最终 E2E

Status: ready-for-agent
Progress: resolved
Blocked by: 10

## Goal

完成 Phase 13，并逐项证明 64 Step 全部通过；任何必需跳过项都会阻止最终关闭。

## Implemented

- 后端与前端 Dockerfile 已按方案字面版本固定为 `python:3.11-slim` 和 `node:18-alpine`；部署合同测试同时冻结两者。
- 生产设置强制 PostgreSQL、`DEBUG=False`、非默认密钥、显式 hosts/CORS/静态目录；Compose 使用 PostgreSQL、backend、frontend、Redis 四服务，后端由 Gunicorn 承载。
- 前端生产构建固定 ES2020、Terser、页面懒加载及 vendor/charts 分包；已接入 Capacitor Android/iOS，Android 使用 app id `com.ruijui.yoga`。
- Android 工程升级至 AGP 8.13.0/Gradle 8.14.3，compileSdk 36、targetSdk 35；提供 `scripts/verify_phase13_frontend.ps1` 作为统一可重复门禁。

## Verification (2026-08-27)

- 后端完整 SQLite 回归：`.scratch/phase13-venv/Scripts/python.exe -m pytest backend/tests -q --basetemp=.scratch/pytest-phase13-final-20260827-a` → **954 passed, 86 skipped, 0 failed**（441.08 秒）。
- 部署合同专项：`backend/tests/test_deployment_contract.py` → **5 passed**，包含两份 Dockerfile 的精确基础镜像断言。
- 此前真实 Compose PostgreSQL 核心套件：**72 passed**；通过 nginx/frontend 访问后端的热请求 **p95=12.23ms**，低于 200ms 门禁。
- `scripts/verify_phase13_frontend.ps1 -Offline` → npm audit **0 vulnerabilities**；Vitest **37 files / 430 tests passed**；TypeScript/Vite production build（672 modules）与 Android/iOS Capacitor sync 成功。
- 同一脚本验证 dist **1,198,407 bytes**（严格小于 2 MiB），Android `assembleDebug --offline` **BUILD SUCCESSFUL**；APK：`frontend/android/app/build/outputs/apk/debug/app-debug.apk`，包名 `com.ruijui.yoga`，SHA256 `F206FAB11C9E938D7A51BC22C8E38BAA491AE7EBF399158DF0A4C9F92EC370A4`。
- 使用 Android 36 Google Play x86_64 系统镜像和 WHPX 创建专用 `newyoga_preview_api36` AVD；ADB 报告 Android 16、`sys.boot_completed=1`。当前 SHA256 APK 流式安装成功，`.MainActivity` 冷启动成功并为 `topResumedActivity`，进程 `com.ruijui.yoga` 存活；最终登录页截图见 `.scratch/strict-html-compliance/newyoga-android-current-login.png`。
- Docker Desktop 29.6.2 已恢复。Docker Hub daemon 的内部 `hubproxy` 对所有新标签（包括 `hello-world:latest`）错误返回 not found；改从 AWS Public ECR 的 Docker Official Images 镜像取得 Node 18 Alpine 3.21 与 Python 3.11 slim，官方 manifest digest 分别为 `sha256:8d6421…09d9e` 与 `sha256:be1575…c0d76`，映射到 Dockerfile 字面标签后完成 backend/frontend `--no-cache` 重建。
- 为避免破坏旧 PostgreSQL 卷，使用独立项目 `newyoga-strict-e2e` 和全新隔离卷启动六服务（方案四服务 + 私有媒体 MinIO/init）；PostgreSQL、Redis、MinIO、backend、frontend 均 healthy，init 正常退出。容器内 Django check 0 issues、无待迁移；实际运行时为 Python 3.11.16、Node 18.20.8 构建、nginx 1.28.3。
- 生产 nginx `GET /` 200、代理 `GET /api/` 200、匿名阶段报告 401；60 次热请求 p95 **5.86ms**（预算 <200ms）。
- 通过 Codex 内置真实浏览器访问隔离栈 `http://127.0.0.1:8080`：根路径正确跳转登录页；有效公开注册链接 `/register/strict-e2e-public` 正确解析机构与启用门店，空表提交被客户端逐字段校验阻止且未产生写入；无效链接 `/register/strict-e2e-missing` 稳定显示“注册链接不存在或已失效”，没有进入申请流程。
- `seed_preview_accounts` 新增双重显式 `--isolated-e2e` + `NEWYOGA_STRICT_E2E_SEED=1` PostgreSQL 门禁，并在写入前拒绝任何含非 E2E 身份/机构的数据库；默认 SQLite 预览行为不变。`backend/tests/test_seed_preview_accounts.py` → **5 passed**，覆盖缺少环境开关、空隔离库成功和非 E2E 身份拒绝。首次执行前只读核验隔离库 `UserAccount` 数量为 **0**。
- 经用户明确授权，在隔离 PostgreSQL 中创建五个一次性单角色账号；真实浏览器逐一登录均成功且控制台 0 error。落地与范围分别为：super_admin `/admin/organizations`（平台全部公司）、company_admin `/admin/users`（本公司）、store_manager `/admin/users`（主门店）、trainer `/trainer/students`（负责学员）、student `/student/profile`（本人）。账号密码仅用于本轮本机验收，不写入证据文档。
- 五角色浏览器检查暴露并修复两项真实前端缺陷：已接 API 的 trainer/student 一级入口仍错误显示“开发中”；六个 `/admin/*/edit` 静态新建地址被动态详情路由当作对象 ID。新增导航和路由回归后，完整前端门禁为 npm audit **0**、Vitest **43 files / 521 tests passed**、TypeScript/Vite/Capacitor/Android assemble 全绿；dist **1,279,600 bytes**，APK SHA256 `D64D4EA1AC692E01CDE73029F6901C3B61347A7C30954922FC6DFAE49D358DD6`。

## Final strict evidence

- 用户已明确授权提交隔离测试数据。2026-08-27 在 `newyoga-strict-e2e` 完成门店营业时段、教室、课程模板、两个独立场次、预约/本人取消、权益释放、再次预约、自助签到、训练规划状态迁移、完成档案、唯一反馈、报告草稿/发布和管理/训练师/学员只读视图的真实浏览器 E2E；全程只写隔离 PostgreSQL，无删除、无生产数据接触。
- 浏览器闭环发现并修复管理/训练师看板 `course_count` 标签错配和课时详情模板插值语法错误；页面成熟度与五角色默认工作台落点随后统一收口。
- 最终前端全量门禁：Vitest **46 files / 536 tests passed**，TypeScript 检查、Vite production build（672 modules）、npm audit（0 vulnerabilities）和 Android/iOS Capacitor sync 全部通过；最终 dist **1,292,208 bytes**（<2 MiB）。
- 使用 Android Studio JBR 21 对同步后的工程重新执行 `:app:assembleDebug` 成功；最终 APK 为 `frontend/android/app/build/outputs/apk/debug/app-debug.apk`，大小 **4,601,446 bytes**，SHA256 `F5D12343645497E53AD06F8FAB31783A2450FD3EC9F9C3817F46A3C9F8ECE014`。
- 最新前端镜像已重新构建并部署到 `newyoga-strict-e2e`。PostgreSQL、Redis、MinIO、backend、frontend 全部 healthy；`manage.py check` 为 0 issues，`migrate --plan` 为 `No planned migration operations`。重建后真实浏览器复验 `/admin/home`：默认管理工作台、`已开放` 成熟度、`课程量 2` 新口径和原隔离业务数据均正确。
- 后续数据一致性审计修复学员场次预约计数重复 JOIN、门店/规划/档案 N+1 和最新评估过度读取；最终完整后端回归更新为 **962 passed、86 skipped、0 failed**。最终 `newyoga-strict-e2e` 后端镜像重建后全 healthy，PostgreSQL 回滚探针证明预约实际 2/接口 2、门店与规划查询数不随 1→6 行增长、最新评估只用 1 次业务查询且 JSON 数组类型稳定。
- Step 13.4 与 Phase 9–12 浏览器门禁均已满足；最终门禁结果和重建镜像证据写入矩阵后，本任务无剩余项。
