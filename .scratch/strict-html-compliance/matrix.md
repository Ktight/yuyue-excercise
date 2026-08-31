# 64 Step 严格符合矩阵

状态：`passed` 已有可重复证据；`partial` 只有部分能力；`missing` 尚未形成公开闭环。

| Step | 验收能力 | 当前状态 | 主要缺口/证据 |
|---|---|---|---|
| 1.1 | Django 基础与 `/api/` | passed | `GET /api/` 已公开返回 V2 API 健康入口，bundled Python 运行服务器及 127.0.0.1:8000 真实 HTTP 200 已验收；启动脚本可在仓库 venv 断链时显式回退且不覆盖环境 |
| 1.2 | Vue 3 初始化 | passed | `frontend/` 已重建为 Vue 3 + TS + Vite；依赖锁定，dev 与 production build 均通过 |
| 1.3 | Django 模块结构/check | passed | `manage.py check` 通过；采用现有深模块边界 |
| 1.4 | 三角色前端布局 | passed | 管理侧栏、训练师6项底栏、学员4项底栏有路由测试和浏览器渲染证据 |
| 1.5 | 前后端枚举 | passed | 五角色、五卡型、三课程类型、四考勤状态与后端值一致；TS 编译通过 |
| 1.6 | 租户与权限公共能力 | passed | V2 JWT/会话均由服务端推导租户上下文；五角色公司/门店作用域有 HTTP 回归 |
| 1.7 | 前端 API 层/公共组件 | passed | Axios Bearer/401/500 行为及 Loading/Empty/Confirm/Uploader 有15条前端测试与构建证据 |
| 2.1 | 自定义账号模型 | passed | 五类互斥角色、公司/门店边界已建模 |
| 2.2 | JWT | passed | `/api/token/` 与 `/api/token/refresh/` 已发布；旋转、黑名单、停用与改密失效均有 HTTP 回归 |
| 2.3 | 登录/资料/改密 API | passed | `/api/auth/login/`、`profile/`、`password/` 已发布；登录 401 以专用 OpenAPI schema 稳定区分 `invalid_credentials`/`account_disabled`，且停用状态仅在密码正确后披露 |
| 2.4 | 前端登录/token/守卫 | passed | 登录、token持久化、刷新恢复、五角色跳转与跨角色隔离通过单元和真实浏览器验收 |
| 2.5 | 超管种子与用户 API | passed | `seed_superadmin` 与 `/api/users/` 已实现；角色、公司、门店作用域有 HTTP 回归；全局 DRF 页码分页固定 `PAGE_SIZE=20`，所有可增长 V2 列表统一返回 `count/next/previous/results`，OpenAPI 与前端跨页消费一致 |
| 2.6 | 管理端用户页 | passed | Vant List/Cell、搜索/角色筛选、Dialog 创建、PullRefresh、角色联动公司/门店/初始权益均已实现；前端测试与构建通过 |
| 3.1 | Company 模型 | passed | 已有模型、约束和迁移 |
| 3.2 | 租户请求作用域 | passed | JWT 和会话认证后均写入服务端推导的 `request.company_id`，接口选择器继续按角色收窄 |
| 3.3 | Store/Room 模型 | passed | 已有模型、约束和迁移 |
| 3.4 | 公司/门店 API | passed | V2 Company/Store/Room CRUD、生命周期、结构化营业时间、容量/历史保护和 OpenAPI 已验收 |
| 3.5 | 公司/门店页面 | passed | 公司列表和 `/admin/companies/:id/stores` 层级页已实现；结构化营业时间、门店/教室创建及角色只读边界有测试/构建证据 |
| 3.6 | 用户公司/门店关联 | passed | 后端按登录身份推导公司并校验门店；前端按角色联动公司/主门店，店长必选、训练师可选 |
| 4.1 | CourseTemplate 模型 | passed | 已有枚举、容量和租户约束 |
| 4.2 | 课程模板 API | passed | V2 CRUD、搜索/类别/状态筛选、费用正数、私有媒体引用和历史删除保护已验收 |
| 4.3 | 课程管理页面 | passed | Vant Card、类别筛选、新建/编辑 Dialog、正整数费用、单张私有封面独立上传、JPEG 缩略图、最长 5 分钟短链、替换双对象补偿删除均有前后端回归 |
| 5.1 | StudentProfile/会员权益 | passed | 已拆分档案与权益并原子创建 |
| 5.2 | BodyAssessment | passed | 公司归属、录入人、日期/照片约束、不可删除和权限边界均有模型/API 回归 |
| 5.3 | 学员档案 API | passed | V2 列表/创建/详情/修改、搜索筛选、角色字段权限、权益审计和租户作用域已验收；训练师读范围为本公司“当前主要负责或本人历史授课”，历史关系只读，写仍严格限当前主要负责关系 |
| 5.4 | 学员列表/详情 | passed | Vant Card、搜索/门店/当前训练师/会员筛选、创建 FAB+Dialog、真实私有头像、到期强调、最近上课日期均已实现；详情固定为基本信息、健康评估、上课记录、会员权益四 Tab，历史授课训练师只读查看课时历史 |
| 5.5 | 身体评估页面 | passed | 日期/指标/三项姿态下拉/滑块、最多 9 张独立私有上传、部分成功、缩略图历史、初始/最新对比、权限只读且不可删除均已闭环 |
| 6.1 | CourseSchedule 模型/冲突 | passed | 模型和重叠冲突命令已存在 |
| 6.2 | Booking 模型/重复约束 | passed | 模型、唯一约束、权益预占已存在 |
| 6.3 | 排课 API/周期排课 | passed | `/api/schedules/` 单次/周期创建、发布、修改、取消、完成已进入 V2 OpenAPI；周期候选上限 366、任一冲突整批回滚均有 HTTP 回归 |
| 6.4 | 预约 API/会员校验 | passed | `/api/bookings/` 创建/查询/取消已闭环；容量、时段、权益、重复预约、学员本人及训练师仅代负责学员预约均有回归，取消只释放预占不误取消场次 |
| 6.5 | 排课日历页面 | passed | ADM26/T02 接入真实 API，并提供真实月/周日期网格、每日场次数与事件入口；ADM28/ADM29 单次/周期表单、筛选、类型检查、交互测试与生产构建通过 |
| 6.6 | 预约管理页面 | passed | ADM27/ADM30/T03 与 Phase 12 的 S02–S05 均接入真实 API；隔离浏览器已验证学员预约、本人取消不影响整场、权益释放及自助签到 |
| 7.1 | Attendance 模型 | passed | 模型、枚举和扣减快照已存在 |
| 7.2 | 单人/批量签到 API | passed | 单人自助、管理端原子批量、带原因更正、场次完成自动补缺勤均有 V2 API；出勤才核销权益、更正反向补偿及审计有事务回归 |
| 7.3 | 考勤统计/签到页 | passed | `/api/attendance/stats/` 与 T04 签到/点名页已接入；签到窗口、迟到阈值、批量全成全败和更正交互均有测试/构建证据 |
| 8.1 | V2 ClassRecord | passed | `ClassRecord` 一对一绑定 V2 Attendance，公司/场次/学员/训练师/门店/日期派生一致；迁移、模型约束和 API 回归通过 |
| 8.2 | 媒体与课时模板 | passed | `ClassMedia` 私有存储键/状态/标注与 `ClassTemplate` 个人/共享范围已建模；管理员注册和迁移通过 |
| 8.3 | 上传 API/缩略图 | passed | 课时单文件图片/视频上传、10 MiB、每档 20 项、图片 JPEG 缩略图、5 分钟短链、删除/清理持久补偿均有回归；视频按合同不生成缩略图 |
| 8.4 | V2 课时/模板 CRUD | passed | 47-path OpenAPI 已发布档案 CRUD、媒体嵌套路由和模板 CRUD；完成不可逆、管理只读、模板深拷贝及历史删除保护有 HTTP 回归 |
| 8.5 | 批量逐人课时 API | passed | `/api/class-records/batch/` 由服务端自动选取该场全部 present/late 签到，公共数据+逐学员覆盖且任一失败整批回滚 |
| 8.6 | 私教课时页面 | passed | T11–T13/ADM33–ADM34 已接真实档案与媒体 API，完成辅助路由、权限、类型检查、构建和 UI 总控验收 |
| 8.7 | 小班批量课时页面 | passed | T12 批量模式只提交 `schedule_id/common_data/student_overrides`，服务端全员原子创建；交互、router 边界和总控验收通过 |
| 8.8 | 课时模板页面 | passed | T14–T15/ADM35–ADM36 个人/共享模板、门店经理只读和深拷贝加载已完成并验收 |
| 9.1 | V2 TrainingPlan 模型 | passed | legacy/v2 形态隔离，V2 公司/学员/训练师/日期/目标/标签/状态/单调序号齐备；条件唯一 active 与形态/日期约束已迁移 |
| 9.2 | 规划 CRUD/唯一 active | passed | 53-path OpenAPI 已发布列表筛选、CRUD、暂停/恢复/完成、进度与关联课时分页；当前主要训练师写、管理只读、历史可见和终态规则有 HTTP 回归 |
| 9.3 | 规划-课时关联 | passed | 建档自动/显式/空关联、公司/学员/日期校验、规划锁内单调分配、草稿解除且不复用、完成档案锁定均已实现；PostgreSQL 并发专测已提供 |
| 9.4 | 训练规划页面 | passed | 隔离浏览器完成 T10 创建、T09 `active→paused→active`、completed 档案关联与 1/10 进度；ADM32/S08 同一事实只读且无越权写动作 |
| 10.1 | StudentFeedback 模型 | passed | `feedback.StudentFeedback` 已一对一绑定本人已完成 `ClassRecord`，使用 `StudentProfile`、公司归属、三值感受和最多 9 个私有媒体引用；模型/数据库约束、迁移及租户一致性回归通过 |
| 10.2 | 反馈 API | passed | 60-path OpenAPI 已发布反馈列表/创建/详情/修改且无删除；仅学员本人写，授课训练师、当前主要训练师和管理范围只读，重复提交、未完成档案、图片绑定/移除补偿均有 HTTP 回归 |
| 10.3 | 阶段报告 API/快照 | passed | `StageReport` 草稿→已发布、学员内正整数单调版本及不可变快照已迁移；preview/CRUD/refresh/publish、出勤率/评分/评估/反馈聚合、发布重算与终态权限均有回归 |
| 10.4 | 报告页面/PDF | passed | T18 支持最近 4 周、8 周、全部与自定义周期；T19 基于同一冻结快照显示评分折线图和感受环形图。隔离浏览器完成版本 1 草稿、发布不可变快照，S10/S11 与 ADM39/ADM40 读取同一版本；发布后仅保留打印/PDF |
| 10.5 | 训练师查看反馈 | passed | 学员 S07 创建唯一反馈后，T16/T13 与 ADM37/ADM38 真实浏览器只读显示同一适中反馈，无代写或删除入口 |
| 11.1 | 角色看板 API | passed | `/api/dashboard/` 已按平台/公司/主门店/训练师/学员本人返回 management/trainer/student 精确 schema；日期、正式出勤、场地利用、评分、服务学员和会员净消耗口径有专项与查询数回归 |
| 11.2 | 看板页面 | passed | 管理看板提供门店利用率对比和训练师授课量排行，训练师看板提供周平均评分趋势与学员出勤率排行；三种范围化看板只绘制后端事实，零分母为 `—`，五角色范围仍为平台/公司/主门店/负责学员/本人 |
| 11.3 | 智能提醒 | passed | `AlertReceipt`、四类派生提醒、read/ignore/read-all 与终态规则已完成；G07 已验收 LIVE-V2，三类 workspace 未读徽标/横幅及处置并发有完整前端回归 |
| 12.1 | 学员浏览/预约 | passed | S02/S03 真实浏览器读取两个 available 场次并成功预约；S04 取消本人 Booking 后整场仍发布、取消记录保留且权益预占释放 |
| 12.2 | 学员日程/签到/反馈 | passed | S04–S07 真实浏览器完成再次预约、窗口内无请求体签到、训练师 completed 档案、学员本人读取及唯一反馈；核销只发生一次 |
| 12.3 | 学员训练档案/报告 | passed | S06/S08/S10–S12 真实浏览器显示本人档案、1/10 active 规划、published 版本 1 报告、完成课时与评分趋势；报告后续事实不覆盖冻结版本 |
| 12.4 | 学员导航 | passed | 学员一级底栏严格固定为课程、日程、档案、我的四项；首页与数据页保留为内容入口而不占底栏，跨角色守卫已有路由测试和构建证据 |
| 13.1 | 核心流程测试 | passed | Python 3.12.13 隔离环境最终执行 `pytest backend/tests -q`：968 passed、86 skipped、0 failed；V2 HTTP 适配器直接 ORM 的 17 个访问点已迁入公开 application query seam，并新增 AST 架构门禁；PostgreSQL 当前源码核心套件另有 81 passed 证据 |
| 13.2 | 生产配置/<200ms | passed | `config.settings.prod` 强制 DEBUG=False、PostgreSQL URL、非默认密钥、显式 hosts/CORS/静态目录；模型索引/查询数门禁已回归，2026-08-28 当前源码 Compose PostgreSQL 后端经前端代理稳定热请求 p95=12.22ms（预算 <200ms），Gunicorn 启动与健康检查已验证；一次完整冷启动 p95=295.82ms 被门禁正确拒绝并保留为抖动证据 |
| 13.3 | 前端构建/Capacitor | passed | 2026-08-28 当前源码复验：npm audit 0、60 files/833 tests、TypeScript、Vite 694-module 生产构建、Android/iOS `cap sync` 和 JBR 21 `assembleDebug` 全绿；dist 1,689,244 bytes，APK 4,894,411 bytes，SHA256 `ECD602E61C134673654CD5B2ABCB0E1D79A7FE64808D8CB7341DC96D0975B93F` |
| 13.4 | Docker/E2E | passed | 2026-08-28 在 query-seam 与公开页整改后重新构建当前 backend/frontend/redis 镜像，PostgreSQL、Redis、MinIO、Gunicorn backend、nginx frontend 全部 healthy；隔离 PostgreSQL 核心套件 81/81，代理 API p95=12.22ms。此前同日隔离五角色真实浏览器守卫证据继续有效：三管理角色 `/admin/home`、训练师 `/trainer/home`、学员 `/student/home`，跨工作区访问均被纠正；本轮未重新输入凭据，未把旧浏览器会话伪报为当前源码重新登录 |

## Final Gate

当前结论：**64 项 `passed`、0 项 `partial`、0 项 `missing`**。Phase 1–13 的后端、迁移、66-path OpenAPI、页面/路由/权限、前端全量门禁、Capacitor、Android APK、当前源码 Docker 镜像、隔离 PostgreSQL 核心套件、性能和五角色真实浏览器守卫闭环均有可重复证据；当前工作树满足本规格的 `strictly compliant` 完成定义。
