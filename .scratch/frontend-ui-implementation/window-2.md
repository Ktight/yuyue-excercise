# 窗口 2：40 个管理工作区页面

Status: complete/resolved
Progress: completed-40-of-40

## Scope / Constraints

- 实现 ADM01–ADM40；所有权限于 `views/admin/**`、`components/admin/**` 和管理端测试。
- LIVE 页面连接当前 `openapi/backend-v2.json` 真实接口；TARGET/LEGACY 仅展示专属信息结构、冻结规则、禁用动作和“暂未开放”。
- 未修改 App、router、layout、styles、common、trainer、student、后端或权威文档；未发明 API、查询参数、假数据或假成功。

## Required Context

- [x] `AGENTS.md`、`CONTEXT.md`
- [x] `docs/domain/` 五份基线
- [x] `docs/frontend/README.md`、`phase-2-5-backend-contract.md`、`page-component-map.md`
- [x] `openapi/backend-v2.json`（2026-08-26 Phase 8 冻结版本，47 paths）
- [x] `.scratch/mobile-ui-definition/pages.md`、`components.md`、`interaction-flows.md`、`interaction-map.md`
- [x] `C:\Users\82759\Desktop\reporteveryday\projects\yoga\yoga-app-ui-guide (1).html`（仅视觉参考）

## Progress Log

- 2026-08-26：建立 ADM01–ADM40 独立稳定导出、唯一 catalog、TARGET/LEGACY 壳和真实资源工作区。
- 2026-08-26：ADM02–10、ADM11/13、ADM18–25 分别装配组织、账号、学员、课程模板专属模块，清除错误业务对象复用。
- 2026-08-26：按 Phase 6–7 冻结映射装配 ADM26 Schedule、ADM27/30 Booking、ADM28/29 ScheduleForm；未修改共享 trainer/router。
- 2026-08-26：门店请求只发 `weekly_business_hours`；公司创建不发 `status/active/registration_slug`；补齐组件合同与测试。
- 2026-08-26：完成无局部整页入场动画、无第二层路由 Transition 自查。
- 2026-08-26：重新验收后撤回“路由存在即页面完成”的判断；当时未开放的 16 页全部改为职责匹配的专属 dashboard/detail/list/review/attendance/plan/record/template/feedback/report 结构，不再以通用 sections 作为页面主体。
- 2026-08-26：OpenAPI 升至 39 paths 后，ADM14/15 从上述 16 页中升级为真实注册申请列表/审核 LIVE 页面；余下 14 个 TARGET/LEGACY 页继续使用逐页专属 DOM。
- 2026-08-26：DOM 测试逐页断言 14 个未开放页面的独立 `data-target-layout`、结构选择器和职责文案；ADM14/15 另以真实 API、权限、状态和错误测试覆盖。
- 2026-08-26：OpenAPI 后续增加公开 `/api/` 健康根入口至 40 paths，注册六条 schema 不变；ADM15 卡类型、权益起止日、初始余额、主要训练师和拒绝原因均补充显式 `label[for]`/唯一 `id` 可访问关联。
- 2026-08-26：清除管理页面常驻的状态合同、后端冻结规则、页面动作等验收元数据；成熟度改为“已开放/部分开放/开发中”，可见 eyebrow 仅保留业务分类，内部 ADM 编号只保留在 `data-page-id`。
- 2026-08-26：ADM03 合同与标识区新增同源相对正式注册链接 `/register/{registration_slug}` 的可点击预览与复制按钮；复制时仅在浏览器内用当前 origin 组装完整 URL，失败提供可操作提示，不新增或持久化 host/后端字段。
- 2026-08-26：完成管理端生产文案清理：40 页 summary/unavailable/eyebrow 与管理端静态页面不再向用户显示字段名、HTTP 状态码、API/端点、V2、后端/服务端实现措辞；业务能力与成熟度未改变。静态回归覆盖 40 个页头/未开放说明和 14 个 TARGET/LEGACY 专属工作区。
- 2026-08-26：Phase 8 的 47-path OpenAPI 与前端事实契约正式冻结后，ADM33/34 接入管理角色按服务端范围只读的课时档案与私有媒体监督工作区；不提供建档、修改、删除、上传或移除媒体动作。
- 2026-08-26：ADM35/36 接入固定公司共享范围的模板列表、详情展开、新建、编辑、启停与受限删除；超级/公司管理员可维护，门店经理仅列表和详情只读，且编辑组件另有拒绝维护的纵深保护。

## ADM01–ADM40 ID → 路由 → 入口/实现（40/40）

每个 ID 均有独立兼容入口；ADM01–25、ADM31–40 由 router 直接装配该入口。ADM26–30 按总控冻结映射由 router 直连共享 trainer 组件，独立 ADM 包装入口保留稳定导出但不形成第二层页面壳。路径只读唯一 `router/pageRegistry.ts`；页面专属 title、roles、maturity、sections、actions、rules 来自同 ID catalog 配置。

| ID | 权威路径 | 独立入口 | 内容模块 |
|---|---|---|---|
| ADM01 | `/admin/home` | `views/admin/pages/ADM01.vue` | Workspace + ADM01 |
| ADM02 | `/admin/organizations` | `views/admin/pages/ADM02.vue` | Organization/company-list |
| ADM03 | `/admin/organizations/:companyId` | `views/admin/pages/ADM03.vue` | Organization/company-detail |
| ADM04 | `/admin/organizations/:companyId?/edit` | `views/admin/pages/ADM04.vue` | Organization/company-editor |
| ADM05 | `/admin/stores` | `views/admin/pages/ADM05.vue` | Organization/store-list |
| ADM06 | `/admin/stores/:id` | `views/admin/pages/ADM06.vue` | Organization/store-detail |
| ADM07 | `/admin/stores/:id?/edit` | `views/admin/pages/ADM07.vue` | Organization/store-editor |
| ADM08 | `/admin/rooms` | `views/admin/pages/ADM08.vue` | Organization/room-list |
| ADM09 | `/admin/rooms/:id` | `views/admin/pages/ADM09.vue` | Organization/room-detail |
| ADM10 | `/admin/rooms/:id?/edit` | `views/admin/pages/ADM10.vue` | Organization/room-editor |
| ADM11 | `/admin/users` | `views/admin/pages/ADM11.vue` | Accounts/list |
| ADM12 | `/admin/users/:id` | `views/admin/pages/ADM12.vue` | Workspace + ADM12 TARGET |
| ADM13 | `/admin/users/:id?/edit` | `views/admin/pages/ADM13.vue` | Accounts/editor partial |
| ADM14 | `/admin/registration-applications` | `views/admin/pages/ADM14.vue` | AdminRegistrationWorkspace/list LIVE |
| ADM15 | `/admin/registration-applications/:id` | `views/admin/pages/ADM15.vue` | AdminRegistrationWorkspace/review LIVE |
| ADM16 | `/admin/trainers` | `views/admin/pages/ADM16.vue` | Workspace + ADM16 TARGET |
| ADM17 | `/admin/trainers/:id` | `views/admin/pages/ADM17.vue` | Workspace + ADM17 TARGET |
| ADM18 | `/admin/students` | `views/admin/pages/ADM18.vue` | Students/list |
| ADM19 | `/admin/students/:id` | `views/admin/pages/ADM19.vue` | Students/detail |
| ADM20 | `/admin/students/:id/assessments` | `views/admin/pages/ADM20.vue` | Students/assessments |
| ADM21 | `/admin/students/:id/assessments/new` | `views/admin/pages/ADM21.vue` | Students/assessment-editor |
| ADM22 | `/admin/students/:id/membership` | `views/admin/pages/ADM22.vue` | Students/membership |
| ADM23 | `/admin/course-templates` | `views/admin/pages/ADM23.vue` | Courses/list |
| ADM24 | `/admin/course-templates/:id` | `views/admin/pages/ADM24.vue` | Courses/detail |
| ADM25 | `/admin/course-templates/:id?/edit` | `views/admin/pages/ADM25.vue` | Courses/editor |
| ADM26 | `/admin/schedules` | `views/admin/pages/ADM26.vue` | trainer/Schedule LIVE |
| ADM27 | `/admin/schedules/:id` | `views/admin/pages/ADM27.vue` | trainer/Booking LIVE |
| ADM28 | `/admin/schedules/:id?/edit` | `views/admin/pages/ADM28.vue` | trainer/ScheduleForm PARTIAL |
| ADM29 | `/admin/schedules/recurring/new` | `views/admin/pages/ADM29.vue` | trainer/ScheduleForm LIVE |
| ADM30 | `/admin/bookings` | `views/admin/pages/ADM30.vue` | trainer/Booking LIVE |
| ADM31 | `/admin/attendance` | `views/admin/pages/ADM31.vue` | Workspace + ADM31 TARGET |
| ADM32 | `/admin/training-plans` | `views/admin/pages/ADM32.vue` | Workspace + ADM32 TARGET |
| ADM33 | `/admin/class-records` | `views/admin/pages/ADM33.vue` | `AdminClassRecordsWorkspace` / list LIVE |
| ADM34 | `/admin/class-records/:id` | `views/admin/pages/ADM34.vue` | `AdminClassRecordsWorkspace` / detail LIVE |
| ADM35 | `/admin/class-templates` | `views/admin/pages/ADM35.vue` | `AdminClassTemplatesWorkspace` / list LIVE |
| ADM36 | `/admin/class-templates/new`、`/admin/class-templates/:id/edit` | `views/admin/pages/ADM36.vue` | `AdminClassTemplatesWorkspace` / editor LIVE |
| ADM37 | `/admin/feedback` | `views/admin/pages/ADM37.vue` | Workspace + ADM37 TARGET |
| ADM38 | `/admin/feedback/:id` | `views/admin/pages/ADM38.vue` | Workspace + ADM38 TARGET |
| ADM39 | `/admin/reports` | `views/admin/pages/ADM39.vue` | Workspace + ADM39 TARGET |
| ADM40 | `/admin/reports/:id` | `views/admin/pages/ADM40.vue` | Workspace + ADM40 TARGET |

计数证据：专测断言 `adminPageIds` 40 项、`pages/index.ts` 40 个导出、权威 `adminPages` 40 个相同顺序 ID；逐项存在 title、roles、sections、actions、rules。

## 组件合同 → 页面证据

| 组件 | 页面使用 |
|---|---|
| `CompanyActivationPanel` | ADM03/04：后端状态、首次启用、创建后不假定启用 |
| `RoomCapacityField` | ADM09/10：正整数、409 原因 |
| `CourseCostFields` | ADM24/25：两项成本 `min=1` |
| `MembershipStatusBadge` | ADM18/19/22：直接显示后端 `validity_status` |
| `MembershipEditorWithReason` | ADM22：类型控制字段、非空原因 |
| `AssessmentTimeline` | ADM19/20：真实时间线、无删除 |
| `AssessmentComparisonCard` | ADM19/20：仅比较真实值 |
| 既有 `MembershipChangeTimeline` | ADM19/22：只读审计 |
| 既有 `WeeklyBusinessHoursEditor` | ADM07：完整 mon–sun |
| 既有 `PrivateImageUploader/PrivateMediaImage` | ADM21/24/25：私有引用；无永久 URL；体测最多 9 张逐文件上传 |

## 已验证契约

- CompanyCreate 不含 `status/active/registration_slug`；Store create/update 不含 `business_hours`，update 不含 `company_id`。
- 账号单角色；超级管理员显式公司；账号编辑保持 partial。
- 教室容量正整数并保留 409；课程两项成本至少 1；封面无 URL 输入。
- 学员列表只用四个 OpenAPI 筛选；会员状态不重复推算。
- 权益类型 + 去空白非空原因 + 只读审计；体测无删除、最多九张逐文件上传、只比较真实值。
- ADM26–30 已删除旧“端点未开放”文案；ADM31 保持 TARGET。
- ADM14 只使用 q、status、home_store_id；ADM15 使用 detail/approve/reject，pending 只能不可逆转为 approved/rejected；超级管理员只读，公司管理员/门店经理按服务端范围审核。
- ADM15 批准请求只含完整初始权益与可选主要训练师；拒绝只含去空白非空 reason；409 后刷新并呈现权威终态。
- ADM03 列表仍只展示 `registration_slug`；详情展示相对正式路径。DOM/行为测试覆盖链接 href、剪贴板成功提示和权限拒绝时的明确失败提示。
- ADM33 列表只发送 `student_id`、`schedule_id`、`trainer_id`、`status`、`date_from`、`date_to`、`ordering` 中实际填写的冻结筛选；ADM34 并行读取档案详情和媒体列表，所有内容只读。
- ADM35 查询固定发送 `scope=company_shared`；门店经理 DOM 不出现新建、编辑或删除动作。ADM36 创建固定公司共享范围，超级管理员显式选择目标公司，公司管理员使用自身范围；更新请求只含允许修改字段，只有停用模板显示删除动作。
- 其余 TARGET/LEGACY 页面均有职责匹配的筛选、列表、详情、表单、状态机或确认区；无 API 子组件、假数据、假提交或假成功。

## Verification

- `npm.cmd test -- --run tests/admin-phase8-workspaces.test.ts tests/admin-workspaces.test.ts tests/registration-applications-api.test.ts`：通过，3 files / 22 tests。
- `npm.cmd run typecheck`：通过。
- `npm.cmd test -- --run`：通过，25 files / 176 tests。
- `npm.cmd run build`：通过，648 modules transformed。
- 动效 rg 自查：admin 所有权文件无 `<Transition>`、`route-forward/back/fade` 或局部整页 keyframe；live 共享页不再套 AdminWorkspacePage，避免双标题/双壳。

## Shared Gaps / Handoff

2026-08-26 Phase 8 共享 trainer 文件、类型与测试夹具均由对应窗口恢复。窗口 2 最终只读复验确认共享 router 已将 ADM33–ADM36 装配到 admin pages，并新增 `/admin/class-templates/new`；门店经理可达 ADM35，但访问 ADM36 新建/编辑入口会由权限守卫回落。最终全量、typecheck 和 build 全部通过。

2026-08-26 已只读确认第一轮三项共享缺口落盘：`Schedule.vue` 已有单次/周期双入口；`ScheduleForm.vue` 已按 ADM29 路由初始化 recurring；`Booking.vue` 已有管理端 publish、complete、整场 cancel 非空原因，且与单条 Booking 取消明确区分。

此前按排课版 OpenAPI 逐字段复核发现并上报的查询参数与路由缺口均已由共享窗口落盘：ScheduleForm 对 stores/rooms 无参数、users 仅发送 role 后客户端过滤；Booking 对 students 无参数后客户端过滤；router 已装配 ADM01–25、ADM31–40，并按冻结映射直连 ADM26–30。

最终点名复验也已通过：ADM30 渲染全部预约记录，已取消记录保留取消时间、取消原因及权益 hold/released/consumed 文案，只有 booked 行显示单条取消动作；Schedule 对 draft、published、cancelled、completed 显示独立状态，且“已满/可预约”只从 published 场次派生。

## Remaining Issues

- ADM28 仍按权威 registry 标为 partial：新建单次已可用，现有场次详情回填/更新交互尚未完整开放，页面与 catalog 未伪装为完成。
- ADM31–32、ADM37–40（以及其他 catalog 标注 TARGET/LEGACY 的页面）保持暂未开放；S06–S07 未因 Phase 8 后端读取能力存在而提高成熟度。
- 共享 router/registry 装配需求：ADM33/34/35 应指向各自 admin pages；ADM36 仅授予 `super_admin/company_admin`，并提供 `/admin/class-templates/new` 与 `/admin/class-templates/:id/edit` 两个入口。`store_manager` 仅可进入 ADM35，不应匹配或显示 ADM36 路由动作。
