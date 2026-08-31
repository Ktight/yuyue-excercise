# 前端 UI 实施窗口 1：全局基础、公共页面与集成入口

Status: complete
Progress: completed-and-verified

## 负责范围

- `frontend/src/App.vue`、`main.ts`、`router/**`、`styles.css`
- `frontend/src/layouts/**`、`components/common/**`
- `frontend/src/views/auth/**`、`views/common/**`
- 共享 API/client、认证 store 及相应共享测试
- G01–G07 公共页面、80 页面路由登记、五角色守卫与最终集成入口

## 禁止范围

- 不修改后端。
- 不修改 `views/admin/**`、`views/trainer/**`、`views/student/**`。
- 不发明 OpenAPI 未发布端点，不给 TARGET/LEGACY 页面制造假数据或假成功。
- 视觉参考不得覆盖领域、权限、状态机或 API 契约。

## 必读上下文

- `AGENTS.md`
- `CONTEXT.md`
- `docs/domain/` 五份业务基线
- `docs/frontend/README.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `docs/frontend/page-component-map.md`
- `openapi/backend-v2.json`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/components.md`
- `.scratch/mobile-ui-definition/interaction-flows.md`
- `.scratch/mobile-ui-definition/interaction-map.md`
- 视觉参考：`C:\Users\82759\Desktop\reporteveryday\projects\yoga\yoga-app-ui-guide (1).html`

## 执行记录

- 2026-08-26：窗口 1 已认领。开始读取权威上下文和盘点现有前端。
- 2026-08-26：已落盘 `router/pageRegistry.ts`，以 `id/path/title/maturity/roles/depth/alias` 登记 G01–G07、ADM01–ADM40、T01–T20、S01–S13，共 80 个页面模板；未落盘角色页面统一懒加载无假数据的“暂未开放”页面。
- 2026-08-26：已落盘 `router/motion.ts` 和全局 route transition CSS 合约：`route-forward`、`route-back`、`route-fade`，210ms；移动端方向位移、桌面轻位移、reduced-motion 1ms 且关闭位移。共享接口已通知总控、窗口 2、窗口 3。
- 2026-08-26：共享路由/动效首次 `npm run typecheck` 通过。
- 2026-08-26：曾按当时冻结契约接入窗口 3 TARGET T/S 映射；其后 Phase 6–7 OpenAPI 发布 schedules/bookings/attendance，后发总控指令将 T02–T04、ADM26–ADM30 升级为 LIVE。已向总控报告同段 router 冲突并暂停该段，等待后端总控最小合并完成后复核，不以旧 TARGET 结论冒充最终状态。
- 2026-08-26：按当前 OpenAPI 收紧共享排课契约：Schedule list 仅接受已发布 filters/ordering，区分 single/recurring create，update 排除 create-only 字段，补 `POST schedules/{id}/complete/`；booking/attendance query ID 使用 integer。共享契约聚焦测试通过。
- 2026-08-26：显式定义 `CompanyCreate`、`StoreWrite`、`StoreUpdate`：公司创建不允许 `status/registration_slug`，门店写入不允许响应兼容字段 `business_hours`，更新不允许 `company_id`；已补编译期负例和请求体测试，并通知窗口 2 重新 typecheck。
- 2026-08-26：G05/G06/G07 顶层模板不再为工作区路径声明 alias；三类工作区各自以 Layout children 复用资料、安全、通知组件。assessment create/detail 使用独立 route record，避免 alias 参数集合不一致。
- 2026-08-26：窗口 2 最终 ADM 独立入口经总控确认后完成装配：ADM01–25/31–40 逐 ID 懒加载 `views/admin/pages/ADMxx.vue`；冻结的 ADM26–30 保持 Schedule/Booking/ScheduleForm；admin assessment detail 复用 ADM21。测试实际解析 35 个 lazy loader，并断言 40 个 ADM route 均不落通用 Placeholder。
- 2026-08-26：用户验收退回公共认证层。重新开启窗口 1：登录错误按 401/403/network/5xx 分类，登录请求禁止误触 token refresh；G03/G04 生产级表单与状态待注册 OpenAPI 冻结后完成真实接入。
- 2026-08-26：当前 40-path OpenAPI 落盘后完成公开注册真实接入，包含公开健康根入口与六条注册路径。G03 正式路径 `/register/:registrationSlug`，读取入口与正常门店并提交申请；G04 正式路径 `/register/result/:applicationId`，仅以 sessionStorage 中一次性 tracking token 请求结果，token 不进入 URL/日志。G03/G04 与 ADM14/15 registry 均更新为 LIVE；窗口 2 已完成 ADM14/15 审核端点接入。
- 2026-08-26：五角色经 Vite `/api/auth/login/` 真实 HTTP 登录均返回 access，角色与落点分别为 super_admin→`/admin/organizations`、company_admin/store_manager→`/admin/users`、trainer→`/trainer/students`、student→`/student/profile`；验证输出未包含 token 或密码。
- 2026-08-26：修复 Trainer/Student 底部导航 maturity badge：强制横向 writing mode、nowrap/keep-all、28–36px 微型 chip 和 icon wrapper 右上角定位；共享样式回归已加入。
- 2026-08-26：公共页生产视觉审计收口：G05/G06/G07 的内部页面 ID 仅保留为 `data-page-id`，可见 eyebrow 改为“个人中心 / 账号与安全 / 消息中心”。管理端侧栏新增三管理角色均可见的“注册审核”入口并覆盖 detail active；三类账号区均提供明确标注“开发中”的 G07 预览入口。
- 2026-08-26：视觉参考令牌审计收口：`styles.css` 的表单边框、辅助文字、toolbar 阴影统一改用 `--color-border`、`--color-text-secondary`、`--shadow-xs`；静态回归阻断 `#d9dfdb/#728078/#66736c/#22382e0d` 回流，未修改任何状态语义色。
- 2026-08-26：管理端窄屏导航收口：`AdminLayout` 以同一主导航/账号导航数据提供 720px 以下顶部栏与抽屉，包含注册审核、资料、安全及明确标注开发中的提醒入口；支持选择后关闭、Esc、遮罩关闭及 `aria-expanded/aria-controls/aria-label/aria-modal`。聚焦回归确认点击注册审核会等待 lazy route 完成并落到 `/admin/registration-applications`，未新增 route transition。
- 2026-08-26：生产文案审计收口：FeaturePendingNotice、PlaceholderView、AlertsView、RegistrationView 的用户可见文案已移除 V1/V2、REST、OpenAPI、接口/合同、假数据/假成功等技术验收措辞，改为自然的“功能开发中/暂不可操作/机构审核后确定”说明；禁用、不发请求及 maturity 语义保持不变。新增四文件静态回归阻断技术措辞进入公共 DOM。
- 2026-08-26：Phase 8 的 47-path OpenAPI 已只读确认。共享 `api/modules/training.ts` 接缝按事实合同收紧：档案列表仅允许已声明 filters/ordering；create/update 分离并禁止 update 修改 attendance/source binding；batch 只允许 `schedule_id/common_data/student_overrides`，不允许客户端发送 `attendance_ids`；模板 create/update/list 与媒体 update 使用精确请求类型。API 聚焦测试 4/4 通过。
- 2026-08-26：Phase 8 最终装配尚未验收。只读发现并发线程已在窗口 2/3 最终确认前提前把 T11–T15、ADM33–36 registry 改为 live，并将 ADM33–36 临时映射至 trainer views；窗口 1 未继续修改 registry/router。共享类型收紧后 typecheck 正确阻断 `views/trainer/BatchRecord.vue` 仍发送未声明 `attendance_ids`，已通知窗口 3 修正并向总控报告并发冲突；等待窗口 2/3 最终组件确认后再做 80 模板/角色守卫/全量装配验收。
- 2026-08-26：Phase 8 最终装配已在窗口 2/3 明确确认后完成。ADM33–36 分别装配 admin-owned `pages/ADM33.vue`–`ADM36.vue`；T11–T15 分别装配 trainer-owned RecordList/RecordForm/RecordDetail/ClassTemplateList/ClassTemplateForm。辅助入口已包含 T12 create/batch、T15 new、ADM36 new/edit，仍复用原页面 ID，不增加模板数。
- 2026-08-26：Phase 8 权限最终复验：ADM33/34/35 对三类管理员可达；ADM36 与 `/admin/class-templates/new`、`/:id/edit` 仅 super_admin/company_admin，store_manager 只能进入 ADM35 列表及展开只读详情；T11–T15 与三个 trainer 辅助入口仅 trainer。S06–S07 继续 target。全局仍只有 App.vue 一个 route transition 边界。
- 2026-08-26：总控已使用本地 preview 公司管理员完成真实 in-app 浏览器登录，并验收 `/admin/users`、`/admin/registration-applications`；数据重试后 HTTP 200，截图未见生产元数据泄漏。当前浏览器不具备调整视口能力，375px 管理端抽屉以基础自动化回归验收。

## 结果

- G01–G07 公共页面、全局视觉基础、三类响应式工作区 Layout、统一 route transition 与 reduced-motion 已完成。
- G/ADM/T/S 共 80 个页面模板以页面 ID 为唯一模板 route name 注册，五角色守卫与当前登录落点已完成。
- Phase 6–7 LIVE 排课/预约/点名仅装配 ADM26–30、T02–T04；S02–S05 继续 TARGET，不调用这些 API、不伪装完成。
- Phase 8 LIVE 课时档案/模板已装配 ADM33–36、T11–T15；S06–S07 继续 TARGET。批量建档由服务端覆盖全部合格签到，前端请求不含 `attendance_ids`。
- Shared API、auth refresh、媒体上传/私有图片及六个生产级共享状态组件已完成。

## 验证

- 最终 47-path OpenAPI 与 Phase 8 路由落盘后：`npm.cmd run typecheck` 通过。
- `npm.cmd test`：25/25 files、176/176 tests 通过；覆盖 G03/G04 真实公开注册 API、登录错误语义、80 页面模板、40 ADM 非 Placeholder、五角色落点与守卫、兼容 redirect/alias、assessment 独立路由、唯一 route transition、reduced-motion、管理端窄屏导航、公共生产文案/视觉 token 回流阻断，以及 Phase 8 ADM33–36/T11–T15 组件、辅助路由、批量合同、媒体/模板和 store_manager 权限边界。S06–S07 maturity 断言保持 target。
- `npm.cmd run build`：通过，Vite 7.3.6，648 modules transformed。
- 管理端真实登录桌面浏览器已验收；375px 窄屏布局以自动化回归验收，覆盖菜单 ARIA、打开、Esc/遮罩关闭、选择后关闭、真实路由落点及无横向溢出的 CSS 约束。
- 五角色经 Vite 代理真实登录均为 HTTP 200 且返回 access；验证输出未打印 token。公开 G03 页面已在 1280px 桌面与 375px 手机视口只读检查，无横向滚动，真实入口返回公司及正常门店。
- 只读确认冻结 LIVE 映射：T02 Schedule、T03 Booking、T04 CheckIn；ADM26 Schedule、ADM27/30 Booking、ADM28/29 ScheduleForm。S02–S05 registry 保持 target。

## 遗留问题

- Phase 8 T11–T15、ADM33–36 已完成组件确认、LIVE 装配与全量验收；S06–S07 继续 TARGET。门店经理仅可只读查看公司共享模板，不可进入新建/编辑路由。
- G03/G04 已为 LIVE：使用公开注册入口、申请提交和 tracking-token 结果查询真实端点；不是占位或“暂未开放”。
- G07 仍为 TARGET，提醒与回执接口未发布，继续明确“暂未开放”且不提供假数据、假提交或假成功。
- S02–S05 虽然后端对应通用 API 已发布，但学生端页面本轮仍为 TARGET；API 可用不等同学生端交互已开放。
