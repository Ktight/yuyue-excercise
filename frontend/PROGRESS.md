# 瑜悦练前端主动维护交接文档

## 2026-07-24 下班交接：商业化审查加固

- 当前工作树：`C:\Users\82759\Desktop\reporteveryday\projects\yoga\yuyue-commercial-fixes`
- 当前分支：`fix/commercial-readiness-audit`
- 基线：`2a1b881`
- 当前改动全部仍在本地，未提交、未推送、未创建 PR。
- 前端 `check:all` 已通过：461 个源文件、60 个测试文件、176 项测试、897 个构建模块。
- 后端 65 项 pytest、迁移漂移检查和 production deploy check 已通过。
- contracts 1.9.1 候选的 OpenAPI、枚举、示例及确定性生成已通过。
- Playwright 18 项 E2E 尚未完成；Chromium 下载中断且目标可执行文件不存在，禁止记为通过。
- 下次必须先完成 Chromium 安装和 E2E，再做最终差异审查、提交拆分与 PR 决策。
- 完整事实记录：[`COMMERCIAL_READINESS_PROGRESS_2026-07-24.md`](../COMMERCIAL_READINESS_PROGRESS_2026-07-24.md)。

更新时间：2026-07-24
事实基线：`origin/main` 提交 `a7fba3a`，contracts `1.9.0`

## 1. 当前结论

- 当前分支：`frontend/unsaved-form-protection`（基于 Phase 11 独立交付分支）
- 前端功能基线：`49cdab0 feat(frontend): complete frontend-only delivery`
- 当前准确状态：`FRONTEND_DEMO_COMPLETE / MOCK_READY / AUTOMATED_CHECKS_PASSED / REAL_API_NOT_FULLY_VERIFIED`
- Phase 1～11 及功能 00～20 的纯前端范围已经收口，可在 Mock 模式下完整演示。
- Phase 9、10 已按正式 contracts 1.7.0/1.8.0 对齐；Phase 11 管理看板和提醒中心已按
  contracts 1.9.0 对齐，学员自助仍依赖草案契约。
- PR [#5](https://github.com/Ktight/yuyue-excercise/pull/5) 已于 2026-07-24 合并到 `main`，合并提交为 `2afbb75`。
- 当前 Phase 11 分支直接建立在最新 `origin/main@a7fba3a` 上，未夹带仍在审查的 PR #8。
- GitHub 没有为 PR #5 报告自动化检查；合并后已在本地重新执行完整质量门禁和 E2E。
- Phase 11 后端实现与官方 contracts 1.9.0 已进入主线，前端正式适配已经完成。
- 13 个关键业务表单已接入统一未保存离开保护；路由离开、浏览器关闭、保存成功和保存失败边界均已覆盖。
- 仓库根目录仍有两个来源不明的未跟踪文件，不属于前端交付，禁止使用 `git add .` 将其带入提交。

## 2. 已完成事项

### Phase 1～7

- 完成认证、用户、公司、门店、场地、课程模板、学员、会员、身体评估、排课、预约和考勤前端。
- 页面只读取稳定的前端领域模型，后端路径、方法、分页包裹和 `snake_case` 字段集中在 `src/backend-adapters/`。
- 已完成主要列表、详情、创建、编辑、启停、取消、状态切换、角色导航、错误状态和 Mock 演示闭环。

### Phase 8

- 完成课堂模板、体式序列、课时档案、单条/批量建档和课堂媒体前端。
- 完成从课堂记录加载模板、将课堂记录保存为模板、媒体说明和排序等交互。

### Phase 9～10

- 完成训练计划 CRUD、状态动作、进度显示、课堂记录关联与解除关联。
- 完成学员反馈提交/查询、重复提交处理和不可修改规则。
- 完成阶段报告查询、日期范围、统计、体态对比、反馈汇总和浏览器打印。
- 已按 contracts 1.8.0 修正反馈路径、正式字段、User ID 语义和出勤率映射。

### Phase 11 和学员自助

- 管理看板和提醒中心已从暂定实现升级为 contracts 1.9.0 正式适配。
- 看板展示生成时间与上海时区；提醒使用服务端分页、仅未读、完整动作响应和路径白名单。
- 建立独立 `student-self-service` 模块，完成学员聚合首页、训练历史/详情、训练计划/详情和完整档案。
- 暂定 wire 字段只存在适配器，演示数据只存在 Mock，页面只使用稳定 ViewModel。

### 商业演示与工程能力

- 补齐超级管理员、公司管理员、店长、训练师和学员五角色 Mock 登录。
- 补齐排课周视图、预约详情、身体评估对比、角色感知 404 和学员导航。
- 补齐 13 个高价值表单的未保存离开保护，并复用应用级确认服务。
- 完成 PWA、Docker/Nginx、包体预算和 Capacitor Android/iOS 工程。

## 3. 关键决策

1. 本人只负责 `frontend/**`；不修改 `backend/**` 和 `contracts/**`。
2. OpenAPI 和 enums 是正式生成源，禁止在前端复制维护后端枚举和 DTO。
3. 页面、组件和 Store 不直接解析后端原始响应。
4. 后端差异优先只修改 `src/backend-adapters/`、对应 Mock 和适配器测试。
5. 后端未交付时允许契约一致的 MSW 演示，但 Mock 通过不等于真实 API 联调完成。
6. DRAFT 接口的假设必须集中记录，禁止分散写入多个页面。
7. 真实接口、角色权限、双租户和异常矩阵完成前，不把项目标记为 `VERIFIED`。
8. 当前用户生命周期没有正式硬删除契约，前端不猜测 `DELETE`，使用契约已有的停用能力。

## 4. 当前验证证据

基于官方 `origin/main@a7fba3a` 的独立分支，于 2026-07-24 重新验证：

- `check:all`：通过
- 模块边界：452 个源文件通过
- Vitest：57 个测试文件、165 项测试通过
- 生产构建：890 个模块转换成功
- 包体：最大 JS 分块 320.7 KiB，总 JS 778.5 KiB
- Playwright：17 项 E2E 通过
- `npm audit`：0 个漏洞
- Android/iOS `cap sync`：通过
- 学员首页和训练历史人工浏览器检查：无横向溢出、页面警告或控制台错误

这些证据证明前端工程和 Mock 演示可用，不代表完整真实 API 或生产环境验收通过。

## 5. 尚未完成和后端依赖

当前统一以 [FRONTEND_BACKEND_REPLACEMENT_MATRIX.md](./FRONTEND_BACKEND_REPLACEMENT_MATRIX.md) 为准：

- `BE-FE-16`：管理看板契约和前端适配已完成；等待真实角色和租户范围联调
- `BE-FE-17`：提醒分页、筛选、枚举、动作和白名单已完成；等待真实 API 联调
- `BE-FE-18～21`：学员首页、训练历史、训练计划和完整档案正式契约
- `BE-FE-22`：批量课堂记录部分失败结果
- `BE-FE-23`：媒体和图片上传服务
- `BE-FE-24`：报告保存、发布、后端导出和分享
- `BE-FE-25`：HttpOnly Cookie、CSRF、CSP 和刷新撤销联合方案

此外尚未完成：

- 五个真实角色、双租户和空数据的完整真实 API 联调
- 400、401、403、404、409、500 错误矩阵
- Android APK 构建（本机缺 Android SDK）
- iOS Archive（需要 macOS/Xcode）
- Docker image 最终验证（需要 Docker Engine）

## 6. 下一步执行顺序

### A. 合并后安全收口

- [x] PR #5 已由仓库维护者合并到 `main`。
- [x] 确认原前端分支完整包含在 `origin/main`，合并前后文件树无差异。
- [x] 从 `origin/main@a7fba3a` 新建 `frontend/phase-11-contract-1.9-clean`，未直接修改本地 `main`。
- [x] 合并后重新执行 `check:all` 和 17 项 Playwright E2E，全部通过。
- [x] 两个异常根目录文件继续保持未跟踪，未进入任何前端提交。
- [x] 审查 Phase 11 后端交接，确认提醒分页与旧 adapter 不兼容。
- [x] 生成 `PHASE_11_CONTRACT_DECISION_RESPONSE.md`，给出一次性冻结建议。
- [x] 生成 contracts 1.9.0 类型与枚举，完成看板和提醒中心集中适配。
- [x] 完整 `check:all` 和 17 项 Playwright E2E 通过。
- [ ] 使用真实管理角色、双租户和错误矩阵完成 Phase 11 API 联调。

### B. 后端契约交付后

在 `frontend/` 中依次执行：

```powershell
npm run generate
npm run check:all
npm run test:e2e
```

然后按以下顺序处理：

1. 更新生成类型和枚举。
2. 只修改对应 `backend-adapters` 映射。
3. 更新同模块 Mock 和适配器测试。
4. 使用真实账号执行角色、租户和错误矩阵。
5. 保存前端提交号、后端提交号、契约版本和验证证据。
6. 只有完成真实联调的模块才能从 `MOCK_READY` 提升为 `INTEGRATED`。

## 7. 新对话继续前的读取顺序

1. 本文件 `frontend/PROGRESS.md`
2. [FRONTEND_STATUS.md](./FRONTEND_STATUS.md)
3. [FRONTEND_BACKEND_REPLACEMENT_MATRIX.md](./FRONTEND_BACKEND_REPLACEMENT_MATRIX.md)
4. `contracts/status.json`
5. 当前任务对应的 Phase 或功能文档

开始修改前必须再次检查：

```powershell
git branch --show-current
git status --short
git log -5 --oneline
git log --oneline HEAD..origin/main
```

## 8. 禁止事项

- 禁止执行 `git add .`。
- 禁止把来源不明的根目录文件带入前端提交。
- 禁止修改 `backend/**`、`contracts/openapi.yaml` 或 `contracts/enums.json`。
- 禁止在 Vue 页面中猜测接口字段或写入 Mock 数据。
- 禁止为了通过演示绕过真实角色权限。
- 禁止把草案接口、Mock 演示或自动化测试记录成真实 API 验收完成。
## 2026-07-27 继续开发记录

### 已完成并验证

- 完成五角色第一轮界面分化，重点解决超级管理员、公司管理员、店长和教练页面观感过于一致的问题。
- 管理端按平台、公司、门店三个经营层级显示不同角色壳、颜色、首页定位和快捷任务；教练端调整为移动优先的今日授课工作台。
- 分化改动通过 61 个测试文件/182 项测试、生产构建和 18 项 Playwright E2E。
- 完成日期与时区、分页完整性、角色能力边界、确认弹窗、未保存表单、Mock 严格失败策略及管理页动作稳定性修复。
- 修复教练周视图演示数据随日期过期的问题。
- 前端门禁通过：461 个源文件、60 个测试文件、177 项测试、897 个构建模块。
- Playwright 18 项全部通过，五角色入口和主要业务路径可用于 Mock 演示。
- 当前独立工作树中的后端配套改动通过 67 项 pytest；contracts 通过 67 路径、105 操作、12 枚举和 268 示例校验。

### 当前边界与下一步

- 当前改动没有提交、推送或合入 `main`。
- 未完成真实生产环境、五个真实账号、双租户及完整错误码矩阵联调，不虚报为完整真实 API 验收。
- 下一步先审阅关键差异，再按“后端安全与业务规则 / contracts 1.9.1 / 前端正确性与 CI”拆分提交并创建 PR。

### 管理范围修正（2026-07-27）

- 纠正公司管理员和店长仍可进入宽泛列表页的产品与权限问题。
- 公司管理员现在固定在本公司上下文：公司入口直达本公司资料，门店列表仅包含本公司门店。
- 店长现在固定在本门店上下文：门店入口直达本门店详情，不能进入门店总列表。
- 会话桥接新增 `companyId / storeId`，路由、导航和 MSW 使用同一范围来源，避免页面显示与 Mock 权限各自判断。
- 新增公司路由、Mock 会话解析和管理范围 E2E 测试；已有组织删除测试改为显式使用超级管理员会话。
- 验证结果：`check:all` 通过（465 个源文件、63 个测试文件、187 项测试、898 个构建模块），Playwright 20/20 通过。
- 当前仍为 `MOCK_E2E_VERIFIED`；真实后端是否严格执行相同租户过滤，需后续用两个公司、两个门店的真实账号矩阵验证。

### 课堂媒体上传组件（2026-07-27）

- 将课堂记录中的图片/视频上传拆分为 `MediaFilePicker`、`MediaUploadQueue`、`ClassMediaCard`、`ClassMediaGallery` 和页面级 `ClassMediaPanel`。
- 新增集中上传规则、队列模型及单元测试，避免文件限制散落在页面中。
- 教练可在草稿课堂记录中选择或拖放多个图片/视频，查看本地预览、上传状态、失败原因并重试。
- 上传完成后支持图片预览、视频内嵌播放、说明和展示顺序编辑、确认移除；只读角色只展示媒体。
- 正式 API 调用继续集中在 `class-media.adapter.ts`；未修改 `backend/**` 和 `contracts/**`。
- `check:all` 通过：474 个源文件、66 个测试文件、195 项测试、911 个构建模块；课堂媒体上传专项 E2E 通过。

### 后续 Phase 组件先行（2026-07-27）

- 将文件拖放、媒体预览和上传队列从课堂媒体模块下沉至 `app/components`，避免课程封面、体测照片等后续能力复制实现。
- 新增 `BatchOperationResult`，组件只接收领域化失败项并发出重试 key；BE-FE-22 正式 Schema 未交付前不接入当前原子批量流程。
- 新增 `ReportDeliveryPanel` 并接入阶段报告页面：打印/保存 PDF 可用，后台导出和分享以禁用状态如实展示。
- 后续服务端能力通过 props、事件和 adapter 注入，组件不导入生成类型、不调用 `httpClient`。
- 验证结果：`check:all` 通过（480 个源文件、68 个测试文件、197 项测试、920 个构建模块），Playwright 21/21 通过。

### 可预览桌面端与移动端（2026-07-27）

- Mock 登录页新增五角色一键演示面板，演示者无需手动输入账号即可进入对应角色。
- 角色演示定位固定为：超级管理员/公司管理员/门店管理员以桌面后台为主，教练/学员以移动端为主。
- 演示入口受 `VITE_ENABLE_MOCK=true` 控制，不进入正常生产登录流程。
- 新增手机端教练课堂媒体与五角色入口回归；现有学员导航、报告和平板管理端回归继续保留。
- 验证结果：`check:all` 通过（482 个源文件、69 个测试文件、198 项测试、923 个构建模块），Playwright 23/23 通过。
