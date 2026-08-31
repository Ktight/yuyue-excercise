# 08 学员、主要训练师、体测与权益

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-ADMIN-04`
- 页面：ADM18–ADM22，以及复用的 T05–T08、G05/S09/S13 权限边界
- 能力：学员列表/创建/详情/状态、主要训练师、体测与私有照片、权益调整与审计
- 当前基线：`LIVE-V2`

## 权威输入

- `CONTEXT.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-ADMIN-04`
- `openapi/backend-v2.json`
- 已封存 F-GLOBAL-03、F-ADMIN-02 的账号/本人资料边界
- `docs/domain/**` 只读；附加 HTML 不覆盖当前合同

## 必须成立的流程

1. ADM18 只用 `q/home_store_id/primary_trainer_id/membership_status`，无分页/排序/scope 参数；JWT 范围、名称下拉、清筛选、后台刷新、latest-wins、初始/筛选 empty 成立，并进入 ADM19。
2. 直接创建学员按创建者范围：super_admin 显式公司和同公司正常门店；company_admin 本公司；store_manager 主门店；trainer 有主门店固定、无主门店显式选择本公司正常门店且本人自动成为主要训练师。精确请求和原子失败不得制造局部成功。
3. ADM19 显示服务端账号、档案、权益/审计、体测事实；普通学员本人只可写 gender/birth_date/emergency_contact/training_goal/preferred_style，专业健康字段无保存入口；birth_date 不晚于上海当前日期。
4. 管理/训练师写字段严格按角色、负责关系和对象范围；前端不以隐藏按钮代替后端授权，但也不显示越权动作。所有写请求白名单字段、函数防重、dirty、字段错误和安全失败成立。
5. 更换/解除主要训练师前显示进行中规划阻断；只选择当前范围 active trainer。409 后重读真实负责关系；门店经理不能迁入/迁出主门店，训练师/学员无分配入口。
6. 学员档案 active/disabled 状态动作不可乐观；停用的预约、规划、未完成课时档案约束完全以后端 409 为准并安全显示。恢复不暗示恢复已取消业务；状态动作互斥、竞态重读和终态收敛完整。
7. ADM22 仅允许 renew/replace/balance_correction，trim 后 reason 必填；renew 只发日期，replace 只发合同允许的权益字段，balance_correction 只发余额。角色切换类型时清除隐藏值，精确 body 无 UI 临时字段。
8. 权益保存成功后使用响应并刷新 `MembershipChangeTimeline`；create/renew/replace/balance_correction/attendance_deduction/attendance_correction 均用自然中文展示，审计不可编辑/删除，前后快照不泄漏技术字段。
9. 体测列表/详情显示 recorder 和服务端事实；company_admin 可创建/修正本公司记录，当前主要训练师仅可创建负责学员并修正本人录入且仍负责的记录；super_admin/store_manager/student 只读。所有角色无体测删除入口/调用。
10. 体测函数硬校验 assessment_date 不晚于上海今日、同日冲突交后端 409、height/weight>0、flexibility/core 为 1–10 整数；更新不可迁移 student/company/recorder。
11. 体测图片最多 9 张，只收大于0且≤10MiB JPEG/PNG/WebP，purpose 固定 body_assessment；逐项上传/失败/重试/部分成功明确，仅成功稳定引用进表单，不持久化短期 URL。
12. 体测绑定失败保留未绑定引用供重试/放弃；放弃只删除当前上传人未绑定引用。已绑定照片通过体测 PATCH 移除；页面卸载不删除已绑定媒体；访问 URL 到期重新签发。
13. 所有页面覆盖 loading/background/empty/401/403/404/409/network/5xx、函数防重、失败保留、请求竞态、dirty；动态技术 message/code、API/V2、内部页面 ID/英文枚举不进 DOM。
14. 自动化覆盖精确 API/参数、三管理+trainer+student权限、创建范围、本人/专业字段、主教练/状态冲突、三权益变更体与审计刷新、体测权限/校验/无删除、9图上传和绑定生命周期、并发/竞态/dirty/安全错误。

## 待前端只读交接

- 已于 2026-08-26 完成，只读证据见下方“前端只读交接”。

## 审查结论

现状只读交接完成。当前真实接口与基础页面均已接入，但按本任务 14 条严格流程应判定为 **PARTIAL / changes required**，不能仅以 registry 的 LIVE 标记视为闭环。未经总控确认不得整改或进入 F-ADMIN-05。

总控第一次审查：**不通过，授权只整改 F-ADMIN-04**。暂不改变既有 maturity，不进入 F-ADMIN-05，不改 `docs/domain/**`；整改边界：

1. 收紧 students 列表参数类型为四字段白名单；ADM18 实现 JWT 范围门店/active trainer 名称选择、清筛选、后台刷新、latest-wins、初始/筛选 empty。参考数据失败与学生列表隔离，不要求用户手填公司/门店/训练师编号。
2. 管理端与 T05 直接创建统一实现函数硬校验和精确 body：super_admin 选择可见公司并只见该公司正常门店/active trainer；company_admin 本公司；store_manager 主门店；trainer 主门店固定或从本公司正常门店选择且不发送可覆盖 primary trainer。手机号/密码、日期/余额/卡种、范围均校验；student 账号/档案/权益/审计失败只表达整体未创建，密码成功清内存，表单 dirty。
3. ADM19 将账号/档案、体测、权益审计加载状态解耦，已成功区块不因某个子资源失败消失。管理 PATCH 按角色白名单：不得无条件回传 status/home_store/primary trainer；store_manager 无迁店，trainer/student 无管理归属入口。本人 G05 已封存逻辑不重复改。
4. 实现 ADM19 受控主要训练师更换/解除：只列 JWT 范围 active trainer；确认文案明确进行中规划阻断，训练师/学员无入口，store_manager 不能迁店。动作函数级互斥、不乐观；409 映射 `student_has_active_training_plan` 并重读，只有真实关系响应/重读成功才同步。
5. 实现学员档案 active/disabled 动作：明确停用三类后端约束和“恢复不恢复已取消业务”；函数/按钮互斥，不乐观。已知 409 安全映射，404/409 后重读真实状态，重读失败不声称同步。
6. ADM22 类型切换清除隐藏值并硬校验；renew/replace/balance_correction 分别构造精确 body。PATCH 成功先以响应校准并明确“权益已保存”，timeline GET 单独刷新；审计失败只提示“权益已保存但记录刷新失败”并可独立重试，绝不把已成功 PATCH 说成整体失败。写入与刷新各自 latest-wins/防重/dirty。
7. `MembershipChangeTimeline` 将 kind、前后快照卡种全部白名单翻译为自然中文；未知枚举显示安全“未知类型”而非直显技术值。六类审计只读，无编辑/删除/原始 JSON。
8. 修复体测只读路由：super_admin/store_manager 可从 ADM20 进入同一 admin assessment 详情但始终只读；company_admin 按范围写，trainer 走 T08 且仅当前负责、本人 recorder 可改，student S09 只读。T06 历史只读训练师不显示必然无权的新建入口；所有页面无 delete。
9. admin/trainer 体测函数硬校验上海今日、真实日期、height/weight>0、两评分 1–10 整数；update body 不迁移 student/company/recorder。400 白名单、同日/权限/状态 409 安全映射，失败保留与 dirty/竞态完整。
10. assessment 页面持有 `PrivateImageUploader` ref；POST/PATCH 成功后立即 `markBound()` 再导航。绑定失败保留 session 引用和输入；显式放弃才 DELETE 未绑定引用。已绑定照片移除只通过 assessment PATCH，卸载不 DELETE；9张/格式/大小/purpose/短期 URL 规则继续复用共享组件。
11. admin/trainer 学员流程统一隔离动态后端 code/message/detail，已知业务冲突用稳定中文；unknown/API/HTTP/V2/英文枚举不进 DOM。写动作均有函数防重、请求代次、失败保留、真实 RouterView dirty/beforeunload。
12. 新增专项回归覆盖 14 条任务矩阵，特别是五角色创建范围、主要训练师/状态两个状态机、权益成功+审计失败、super/store 体测只读路由、trainer recorder 权限、体测校验、assessment 实际 markBound/绑定失败/已绑定移除/卸载、竞态/dirty/安全错误。完成后跑定向、全量、typecheck、build；逻辑验收前不得调整 S13/其他 maturity，最终再统一文档一致性。

## 前端只读交接（2026-08-26）

本轮只读取源码、OpenAPI、领域基线和测试，并运行现有定向测试；除本任务记录外未修改任何代码、文档成熟度或测试。

### 一、ADM18 列表、创建与创建者范围

**路由与组件链**

- `frontend/src/router/pageRegistry.ts:15,46-50`：ADM18–ADM20、ADM22 对 `super_admin/company_admin/store_manager` 开放；ADM21 仅 `company_admin`。`frontend/src/router/index.ts:72-76` 懒加载五个 admin page；`frontend/src/views/admin/pages/ADM18.vue:1-2` 等薄包装进入 `AdminPageRenderer`，后者在 `frontend/src/views/admin/AdminPageRenderer.vue:21,25,51` 将 ADM18–22 映射到同一个 `AdminStudentsWorkspace` 的五种 mode。
- ADM18 行点击进入 `/admin/students/{id}`（`AdminStudentsWorkspace.vue:97`）。训练师使用独立 T05 `/trainer/students`（`pageRegistry.ts:76`、`router/index.ts:84`）；student 没有创建入口，符合后端不允许学员创建的范围边界。

**列表请求与状态**

- `AdminStudentsWorkspace.vue:40-50` 实际只构造 `q/home_store_id/primary_trainer_id/membership_status`，与 OpenAPI `/api/students/` 四参数一致；`storesApi.getList()` 无额外 query。`members.ts:100-108` 最终调用 `GET students/`，由 client 基础地址形成字面 `/api/students/`，没有 `/v2`。
- 但 `studentsApi.getList(params?: Record<string,string>)`（`members.ts:100-103`）在类型层仍允许任意 query；ADM18 的主要训练师仍是自由输入“编号”（workspace `:95`），不是 JWT 范围内 active trainer 名称下拉。门店是名称下拉，但 super/company 管理员拿到的完整 stores 响应包含 disabled，页面未区分查询参考项与创建可选项。
- `load()` 每次把 `loading=true` 且 `Promise.all(students,stores)`（workspace `:46-71`）：没有请求代次/latest-wins，旧请求可覆盖新筛选；“刷新”虽设置 `refreshing`，但模板不展示后台刷新且旧列表被 loading 隐藏；门店参考失败会让整个列表失败；没有清筛选动作，也没有初始 empty 与筛选 empty 的不同终点。

**直接创建的五角色事实**

- 管理端 `createStudent()`（workspace `:74-80`）一次 POST 创建账号、档案、权益和 create 审计；成功文案为整体成功，失败不声称部分成功。super_admin 才发送 `company_id`，其他管理角色省略；均发送 home store、可选 primary trainer、卡种、日期和余额。
- 范围未完整落实：super_admin 用自由“目标公司编号”，没有公司名称选择，也没有按公司过滤门店/训练师；三管理角色的主要训练师均为自由编号；创建门店未过滤 active。company_admin/store_manager 主要依赖后端 JWT 与 403/400 兜底，而非前端受控范围。
- 训练师 T05 在 `frontend/src/views/trainer/Students.vue:22-24,26-36,40-49,64-72`：有主门店时只显示并锁定该店，无主门店时展示 JWT 返回门店；请求不传 `primary_trainer_id`，后端 `create_student` 会自动设 actor 为主要训练师（`backend/application/commands/students.py:86-93`）。不过页面没有在客户端过滤 active 门店，也没有日期顺序、期限卡余额为 0、非负整数、手机号/密码的函数硬校验；失败只给统一 toast。
- student 无入口且后端拒绝；因此“可创建者”真实为四类（super/company/store/trainer），第五角色 student 为禁止。当前 UI 没有覆盖五角色创建范围矩阵的专门自动化。
- 管理端仅靠 HTML required/min 与 `Number(...)` 转换，没有函数级字段校验；成功后也不清密码内存。trainer 的 POST 使用 `{...form}`，管理端显式构造 body，但两者都缺字段级 400 白名单回填、dirty/beforeunload 和失败输入生命周期测试。

### 二、ADM19 本人/专业字段、主要训练师与档案状态

**服务端事实与字段权限**

- ADM19 首次并行读取 `GET students/{id}/`、assessments、membership-changes（workspace `:53-67`），展示账号姓名/手机号/头像/状态、档案、主门店/主要训练师、权益/审计和评估（`:101-104`）。任一子请求失败会使整页进入同一错误，无法让已成功区块独立可用。
- 管理编辑 `editProfile/saveProfile`（`:82-83,104`）把 home_store_id、primary_trainer_id、本人五字段、专业三字段以及 status 一并放进同一个 PATCH。表单没有 status 控件，却仍会回传旧 status；所有三类管理员显示相同字段，没有按 store_manager 禁止迁店做 UI 收窄。primary trainer 是自由编号，没有 `GET users/?role=trainer` 的 active 范围选择。
- 训练师 T06 在 `frontend/src/views/trainer/StudentDetail.vue:22,34-52,78-87` 仅当本人仍为当前主要训练师时开放编辑，并精确提交 `health_notes/injury_history/contraindications/training_goal/preferred_style` 五字段；身份、紧急联系人、归属、状态、权益无编辑入口，符合合同。失败为安全通用 toast，但无字段回填、dirty 和离开保护。
- 学员本人沿用已封存 G05：`frontend/src/views/common/ProfileView.vue:19,31,66-77,102-104` 精确 PATCH `gender/birth_date/emergency_contact/training_goal/preferred_style`，专业三字段只读；出生日期同时有 `max` 和函数硬校验。G05 的独立 loading、0/1/多档案、防重、字段安全和 dirty 已由 `profile-security-flow.test.ts` 覆盖，本轮未改。

**主要训练师与档案状态机缺口**

- 当前没有“更换/解除主要训练师”独立确认流程、active trainer 名称选择或进行中规划前置展示。后端 `students.py:213-230` 会以 `student_has_active_training_plan` 409 阻断，但页面仅经通用 `toAdminHttpFeedback()` 显示并由整页 retry；没有 409 后定向重读真实负责关系或终态收敛。
- ADM19 没有停用/恢复按钮，因此未实现档案 `active↔disabled` 操作。后端对进行中规划、未履约预约、未完成课时档案的三类 409（`students.py:275-289`）没有 UI 映射、动作互斥或重读；也不存在“恢复不恢复已取消业务”的明确交互。隐藏动作虽避免假调用，但任务第 5、6 条要求的 LIVE 操作闭环并未成立。
- 管理档案保存只有共享 `submitting` 单飞，资料、权益和评估动作彼此全局互斥；没有字段级 generation、后台重读、baseline 或 route leave/beforeunload。`today` 使用 `new Date().toISOString()`（workspace `:30`），不是明确按 `Asia/Shanghai` 计算。

### 三、ADM22 三种权益变更与审计刷新

**真实请求体**

- `MembershipEditorWithReason.vue:3-8` 只展示 `renew/replace/balance_correction` 与 trim 后原因门槛。`AdminStudentsWorkspace.vue:84` 的函数体构造为：renew=`membership_change_type/reason/starts_on/expires_on`；replace=再加 `kind/balance`；balance_correction=只加 `balance`。没有把 UI 的 `type/reason/kind/...` 临时键直接发给后端，路径为 `PATCH /api/students/{id}/`（`members.ts:104-106`）。
- 三类管理角色都能进入 ADM22 且显示编辑器（workspace `:37,111`）；trainer T06 与 student S13 只有只读时间线。实际范围最终由后端裁决。

**未闭环点**

- 类型切换只 emit 新 type（`MembershipEditorWithReason.vue:6,8`），不会清除隐藏日期、卡种或余额；虽然当前 payload 分支不会发送大部分隐藏值，但切回后旧值复现，不符合“切换时清隐藏值”。函数没有硬校验日期顺序、期限卡余额必须 0、余额非负整数；只检查 reason。
- 保存先消费 PATCH 响应，再 GET timeline（workspace `:84`）。若 PATCH 成功而审计 GET 失败，会落入同一 catch，页面显示整体失败但权益事实上已变更；没有以 PATCH 响应先校准并将“审计刷新失败”隔离重试，也没有请求代次。
- `MembershipChangeTimeline.vue:6-24` 将六种 kind 标题翻译为自然中文，且无编辑/删除入口；但 `snapshot()` 在 `:10-12` 直接显示 `count/month/.../stored_value` 英文枚举，违反技术枚举不进 DOM。前后快照只显示合同四字段，没有 object id 等内部字段。
- ADM22 无 dirty/beforeunload、400 字段白名单、三种稳定权益 409（未来预约排除日期、换卡、余额低于预占）专门中文映射或 409 后权威重读。通用错误解析还会渲染后端动态 message（`httpFeedback.ts:10-32`），不满足本任务的安全动态信息要求。

### 四、ADM20/21、T07/08、S09 体测权限与九图私有媒体

**读取与角色权限**

- ADM20 由三管理角色读取；只有 company_admin 看见新建入口（workspace `:36,107`）。ADM21 registry 与详情 alias 都仅允许 company_admin（`pageRegistry.ts:49`、`router/index.ts:167-168`）。这导致 super_admin/store_manager 在 ADM20 虽看到“只读查看”链接（`AssessmentTimeline.vue:4-6`），点击详情却会被路由角色守卫拒绝，未形成只读详情闭环。
- company_admin 可以新建和修正本公司记录；admin editor 显示 recorder（workspace `:109`）。super_admin/store_manager 没有写入口，且 `assessmentsApi` 无 delete 方法（`members.ts:110-123`），所有页面明确不提供删除。
- T07 仅在学员 active 且当前主要训练师为本人时显示新增（`AssessmentHistory.vue:9-18,25-36`）；T08 `editable` 同时要求当前负责，编辑时还要求 recorder 为本人（`AssessmentForm.vue:11-18`），符合训练师写权限。T06 健康页的“新建身体评估”链接却无 `canEditProfile` 条件（`StudentDetail.vue:73`），历史授课只读训练师会看到注定无写权限的入口，虽 T08 最终只读。
- S09 使用 `useCurrentStudent()` 强制列表恰好一条后读取本人 assessments（`student/AssessmentHistory.vue:8-20`、`useCurrentStudent.ts:10-24`），无 form/写/删入口；展示 recorder 与服务端指标。S09 是 registry LIVE。S13 页面也是只读，但 registry 仍为 `partial`（`pageRegistry.ts:107`），与 `pages.md:252`、`page-component-map.md:100` 的 LIVE-V2 陈述不一致；本轮按要求未改成熟度。

**字段校验与错误状态**

- admin editor 用 HTML `max/min/range`（workspace `:109`），trainer editor甚至没有 assessment_date 的 `max`（`AssessmentForm.vue:44`）；两者 save 函数都没有硬校验上海今日、height/weight>0、评分 1–10 整数。API 类型不会发送 student/company/recorder 字段，但更新发送完整 AssessmentWrite，而非仅变更字段。同日冲突及 400/403/404/409/network/5xx 只落入通用错误；没有字段白名单、失败输入分区或竞态重读。
- admin 使用 `toAdminHttpFeedback`，会优先展示后端动态 `error.message/detail`；trainer/student 使用固定中文，但没有 retry 按钮、请求代次或 background state。admin/训练师评估表均无 dirty/beforeunload。

**九图媒体生命周期**

- `PrivateImageUploader.vue:100-141` 逐文件处理，最多取剩余数量；在 `:119-129` 硬拒绝非 JPEG/PNG/WebP、0 字节、超过 10 MiB；每个合法文件独立调用 `POST media/images/`，purpose 由两页面固定为 `body_assessment`、max-count=9（admin workspace `:109`，trainer form `:44`）。只把成功且 available 的稳定 reference emit 给业务表单，部分成功有数量提示。
- uploader 在 `:143-157` 支持失败重试和显式移除；未绑定 session upload 的移除才调用 `DELETE media/images/?reference=...`。已有绑定引用由 watcher 标为 bound（`:37-52`），移除只更新业务 photos，随后应由 assessment PATCH 解绑。`PrivateMediaImage.vue:13-32,35-40` 与 uploader `:67-73` 会按 expires_at 定时重新签发，图片加载失败也可重试；没有持久化临时 URL。
- 关键缺口：uploader 暴露 `markBound()`（`:159-160`），但 admin/trainer `saveAssessment()` 都未持有组件 ref、未在 POST/PATCH 成功后调用它。成功导航卸载会在 uploader `:162-167` 对这些已被业务事务绑定的 session reference 再发通用 DELETE（后端应返回 409，catch 被吞掉），客户端生命周期不正确。绑定失败时页面内保留引用可重试/显式放弃，但没有 dirty 导航保护；直接离开会自动 discard，无法保证“保留供重试/放弃”。
- 已绑定照片通过表单移除并 PATCH 的方向正确；页面没有体测 delete 调用。但目前没有体测级自动化证明绑定成功后 markBound、PATCH 失败保留、已绑定移除、卸载不删以及访问 URL 到期全链路；现有 uploader 单元测试只证明共享组件在调用 markBound 时能够做到。

### 横切状态、错误、并发与技术信息

- 已存在：加载 spinner、基础 empty、函数级 `submitting/saving/mediaBusy` 防重复；学生本人 G05 的严格错误/dirty；共享媒体的逐项状态和安全上传错误。
- 未成立：ADM18 latest-wins、清筛选和真实后台刷新；各资料/权益/评估写入的 dirty/beforeunload；主要训练师/档案状态动作；大部分 400 字段回填；409 后权威重读；子资源失败隔离；trainer/student 列表刷新；请求竞态。
- 技术泄漏：`MembershipChangeTimeline.vue:10-12` 输出会员卡英文枚举；trainer T05/T06 在 `Students.vue:80`、`StudentDetail.vue:72` 直接显示 validity/kind 英文枚举；admin 通用错误 `httpFeedback.ts:10-32` 输出后端动态 message/detail，未知技术信息可能进入 DOM。页面没有直接展示 `API/V2/ADMxx`，体测和权益 API 路径均为 `/api/...`。

### 现有自动化与独立结果

- `frontend/tests/admin-workspaces.test.ts:240-250` 仅覆盖体测无删除/九图文案和权益三类型/原因/审计文案，没有请求体、角色、状态机、并发、dirty 或媒体绑定生命周期。
- `frontend/tests/student-api.test.ts:9-32` 仅覆盖学生、权益、评估的基础路径/body 示例及无 delete 方法；`studentsApi.getList` 使用宽泛类型的负例未覆盖。
- `frontend/tests/trainer-pages.test.ts:70-80` 仅覆盖训练师有主门店时创建门店锁定和列表带本人 trainer filter；不覆盖无主门店、创建请求、原子失败、详情字段或评估权限。
- `frontend/tests/student-pages.test.ts:80-102` 覆盖 S09 本人只读和 S13 只读权益，不覆盖 0/多档案（该部分在已封存 G05 测试）、错误恢复或媒体到期。
- `frontend/tests/private-media-uploader.test.ts` 9 项与 `media-api.test.ts` 1 项覆盖独立上传/部分失败、格式大小、临时 URL 重签、显式放弃，以及共享组件被显式 `markBound` 后不 DELETE；未证明 assessment 页面实际调用 markBound。
- `frontend/tests/profile-security-flow.test.ts` 29 项只作为 G05 本人字段/出生日期/dirty/安全错误的已封存证据；不能替代 ADM18–22、T05–08 流程测试。`router-auth.test.ts:142-150,211-213` 只证明 assessment 路由存在/复用，不证明 super/store 的只读详情可达。
- 本轮独立命令：`npm.cmd test -- --run tests/admin-workspaces.test.ts tests/student-api.test.ts tests/trainer-pages.test.ts tests/student-pages.test.ts tests/private-media-uploader.test.ts tests/media-api.test.ts tests/profile-security-flow.test.ts tests/router-auth.test.ts`；结果 **8 files / 94 tests passed**。日志仅有既有的直接 mount `onBeforeRouteLeave` Router warning，无断言失败。

### 成熟度判断与建议审查边界

- registry 当前为 ADM18–22、T05–T08、S09 LIVE，S13 partial；权威说明将 F-ADMIN-04 与 S13 基础只读能力描述为 LIVE-V2。只读事实表明底层 API 和基础展示/写入确实存在，但 14 条强制交互未闭环，因此本流程应先维持现有标记不动并由总控判定整改范围，不能在本轮自行冻结新结论。
- 最高优先缺口：受控公司/门店/训练师范围与五角色创建矩阵；主要训练师和档案状态状态机；权益切换清值/硬校验/审计失败隔离；体测函数校验与 admin 只读详情权限；assessment 页面真实 markBound；latest-wins、dirty、字段错误和技术信息隔离的专项自动化。

## Comments

- 2026-08-26：F-ADMIN-03 经两轮整改后总控复验通过，开始 F-ADMIN-04。
- 2026-08-26：总控第一次审查不通过，授权按 12 项边界整改 F-ADMIN-04；保持现有成熟度，不进入下一功能。
- 2026-08-26：第一次整改的独立定向回归 9 files / 115 tests 通过，但总控第二轮逻辑审查仍发现读取错误泄漏、未绑定图片卸载遗留及权限矩阵测试缺口，继续退回 F-ADMIN-04，不进入下一功能。

## 总控第二轮审查（2026-08-26）

结论：**不通过，继续只整改 F-ADMIN-04**。第一次整改的主状态机和精确请求体方向成立，但以下问题仍需闭环：

1. `AdminStudentsWorkspace.vue` 的列表失败以及 `load()` 外层失败仍调用 `toAdminHttpFeedback()`；该 helper 会优先把后端 `error.message/detail` 原样放入 DOM。这与本任务第 13 条及第一次整改第 11 项“动态技术 message/code/detail 不进 DOM”冲突。请为本流程的读取失败使用 HTTP/status + 稳定 code 白名单的安全文案（或安全扩展共享 helper），覆盖列表、核心详情、体测详情等实际入口；新增带 `technical-secret` 的 400/403/404/409/5xx 回归，断言技术内容不可见。
2. admin/trainer assessment 页面将 `discard-unbound-on-unmount` 固定为 `false`。绑定失败后若用户在 dirty 确认中明确离开，引用既不再可恢复，也不会被通用 DELETE，形成不可操作的临时媒体遗留；这不是“保留供重试/显式放弃”。成功绑定后的 `markBound()` 已足以阻止误删已绑定媒体。请让仍未绑定的 session 引用在用户明确放弃页面时可清理，同时保留页面内失败重试；确认离开文案需明确会放弃未保存图片，并新增真实 uploader+页面卸载测试，分别证明：失败留在页内不删、确认离开删除未绑定、成功 `markBound` 后离开不删、已有绑定移除只走 assessment PATCH。
3. `MembershipChangeTimeline.vue` 的标题仍为 `labels[item.kind]`，意外枚举会渲染空标题而不是约定的安全“未知类型”。请增加 fallback，并测试未知 kind/value 不直显原始英文值。
4. 专项测试目前只用路由 meta 证明 super/store 可进体测详情，且没有覆盖 company_admin 直接创建、trainer 历史负责关系/recorder 的页面动作矩阵。请补真实组件断言：super/store 详情只读且无上传/保存/删除；company_admin 可创建和修正；当前主要训练师可创建、仅本人 recorder 可修正，历史训练师不可新建/编辑；student 只读；company_admin 创建体按本公司范围且 exact body。保留所有角色均无 delete 调用的静态/API 断言。

完成后写回第二次整改证据，独立运行 F-ADMIN-04 定向、相关回归、全量、typecheck、build；不得提前修改 maturity 或进入 F-ADMIN-05。

## 第一次整改交接（2026-08-26）

本轮只整改 F-ADMIN-04，未进入 F-ADMIN-05、未修改 `docs/domain/**`，也未调整任何页面 maturity。

### 落盘结果

1. `frontend/src/api/modules/members.ts`：`studentsApi.getList` 参数收紧为 `q/home_store_id/primary_trainer_id/membership_status` 四字段类型。
2. `frontend/src/components/admin/AdminStudentsWorkspace.vue`：ADM18 完成名称筛选、清筛选、后台刷新、latest-wins、列表/参考数据失败隔离和两类 empty；管理端创建按 super/company/store JWT 范围过滤正常公司、门店和 active trainer，门店经理函数级锁定主门店，精确构造原子 POST，成功清密码。
3. 同一 workspace 的 ADM19 将核心档案、体测、权益审计分区加载；资料 PATCH 不再无条件回传 status/home_store/primary trainer，门店经理无迁店字段；主要训练师更换/解除和档案 active/disabled 均有确认、函数互斥、稳定冲突文案、404/409 权威重读且不乐观。
4. `frontend/src/components/admin/domain/MembershipEditorWithReason.vue` 与 workspace：三类权益切换清隐藏值，renew/replace/balance_correction 函数硬校验并构造精确 PATCH；PATCH 响应先校准，审计 GET 独立刷新/重试，刷新失败不会把已成功写入说成失败。
5. `frontend/src/components/domain/MembershipChangeTimeline.vue`：六类变更和所有权益快照卡种均白名单中文化，未知值只显示“未知类型”，仍为只读。
6. `frontend/src/router/index.ts`：admin 体测详情允许 super/company/store 三类管理角色进入；新建路由仍只允许 company_admin。super/store 页面层只读，无写或删除入口。
7. `frontend/src/views/trainer/Students.vue`：T05 完成负责学员精确筛选、latest-wins、参考失败隔离、正常门店范围、函数硬校验、原子失败、密码成功清内存和 dirty；有主门店固定，无主门店只选本公司正常门店，POST 不发送可覆盖主要训练师字段。
8. `frontend/src/views/trainer/StudentDetail.vue`：T06 角色/权益枚举中文化；非当前主要训练师不再显示必然无权的新建体测入口；专业五字段保留精确 PATCH，并增加 dirty 基线。
9. `frontend/src/views/trainer/AssessmentForm.vue` 与 admin assessment editor：按上海今日和真实日期硬校验，height/weight 大于 0、两评分为 1–10 整数；写体只含 AssessmentWrite 字段。成功消费服务端响应并立即 `markBound()` 后导航；失败保留表单和未绑定引用；同日冲突使用稳定中文，动态技术内容不进 DOM。
10. `frontend/src/components/common/PrivateImageUploader.vue`：新增页面可控的卸载保留策略。assessment 页面关闭自动放弃，确保绑定失败的未绑定引用留待重试/显式放弃；显式移除仍只 DELETE 当前 session 未绑定引用。默认行为保持不变，已绑定引用仍不会走通用 DELETE。
11. admin 创建、资料、主要训练师、权益和体测，以及 trainer 创建/资料/体测均建立函数防重和 dirty/beforeunload 基线；成功写更新基线，写失败保留输入。动态后端 message/code 不用于这些新增写流程的用户文案。
12. 新增 `frontend/tests/student-management-flow.test.ts`，共 21 项，覆盖精确列表参数/latest-wins、参考失败隔离、super/store/trainer 创建范围和请求体、原子失败、分区加载、主要训练师/状态机、资料字段白名单、三种权益 PATCH、权益成功与审计失败、三管理角色体测详情、日期硬校验、admin/trainer 实际 markBound、绑定失败保留、已绑定照片经 assessment PATCH 移除及双提交防御。共享 uploader 既有 9 项继续证明格式/大小/部分成功/重试/临时 URL/显式放弃/绑定后不 DELETE。

### 验证

- F-ADMIN-04 专项：`npm.cmd test -- --run tests/student-management-flow.test.ts` → **1 file / 21 tests passed**。
- 相关合同回归：专项加 admin/student/trainer/profile/router/media/API 共 **9 files / 115 tests passed**。
- 前端全量：`npm.cmd test -- --run` → **34 files / 346 tests passed**。
- 类型检查：`npm.cmd run typecheck` → passed。
- 生产构建：`npm.cmd run build` → passed，Vite 6.4.3，**657 modules transformed**。
- 测试日志只有既有的直接 mount `onBeforeRouteLeave` / 精简测试路由 warning；无失败、无合同阻塞。

### 遗留与审查边界

- 当前无已知实现阻塞。请总控按 12 项整改边界独立复验后决定是否封存；本轮没有提前改变 ADM18–22、T05–T08、S09/S13 的既有成熟度。

## 第二次整改交接（2026-08-26）

本轮继续只处理 F-ADMIN-04，maturity 保持原值，未进入 F-ADMIN-05，未修改 `docs/domain/**`。

### 四项整改证据

1. **读取错误安全化**
   - `frontend/src/components/admin/AdminStudentsWorkspace.vue` 新增本流程专用 `safeReadFeedback()`，列表和 `load()` 外层不再调用会透传动态 message/detail 的 `toAdminHttpFeedback()`。
   - 仅按 HTTP 状态输出稳定中文；network、400、401、403、404、409、未知/5xx 都不渲染后端 message、detail 或 code。
   - `loadCore()`、体测列表和权益审计原有固定安全文案继续保留。专项以真实列表、核心详情、体测详情入口注入 `technical-secret`，证明 DOM 不出现动态内容。

2. **assessment 未绑定媒体离开生命周期**
   - admin/trainer assessment 页面恢复 uploader 默认卸载清理，仅在页面内保存失败时保留未绑定 session reference；dirty 离开确认文案明确“离开将放弃未绑定图片”。
   - 用户取消离开时组件不卸载、不 DELETE；确认离开后 uploader 卸载并对仍未绑定的 session reference 调用通用 discard。
   - POST/PATCH 成功仍先 `markBound()` 再导航，因此成功卸载不 DELETE；已有绑定引用移除只改变 `photos` 并通过 assessment PATCH 保存，不走通用 discard。
   - 新增真实 RouterView + 真实 `PrivateImageUploader` 页面回归，分别覆盖：失败留页不删、确认离开删除未绑定、markBound 后离开不删、已有绑定移除只 PATCH。

3. **权益未知枚举安全 fallback**
   - `frontend/src/components/domain/MembershipChangeTimeline.vue` 的变更标题增加 `未知类型` fallback；快照卡种原有 fallback 保留。
   - 回归注入未知 change kind 与未知 membership kind，均只显示安全中文且不显示原始英文技术值。

4. **真实组件权限矩阵**
   - super_admin/store_manager 使用真实 `AdminStudentsWorkspace` assessment detail：只显示服务端事实和私有图片，上传器、保存、删除操作均不存在。
   - company_admin 使用真实 admin editor：可创建、可修正，创建和更新均断言完整精确 AssessmentWrite body，不含 student/company/recorder；API 对象无 delete。
   - trainer 使用真实 `AssessmentForm`/`StudentDetail`：当前主要训练师可创建；仍负责且 recorder 为本人时可修正；其他 recorder 只读；历史训练师不出现新建链接或保存动作。
   - student 使用真实 `student/AssessmentHistory.vue`：只读展示，无上传、保存、删除。
   - admin 只读视图不再渲染 disabled uploader，而改用 `PrivateMediaImage` 展示已绑定照片，避免视觉上出现不可用的上传能力。

### 第二次整改验证

- F-ADMIN-04 定向：`npm.cmd test -- --run tests/student-management-flow.test.ts` → **1 file / 37 tests passed**。
- 相关回归：F-ADMIN-04 + admin/student/trainer/profile/router/media/API → **9 files / 131 tests passed**。
- 前端全量：`npm.cmd test -- --run` → **34 files / 362 tests passed**。
- 类型检查：`npm.cmd run typecheck` → passed。
- 生产构建：`npm.cmd run build` → passed；Vite 6.4.3，**657 modules transformed**。
- 日志仍只有既有的直接 mount `onBeforeRouteLeave` 和精简路由 warning；没有失败或合同阻塞。

### 第二次整改遗留

- 当前无已知实现阻塞，状态维持 `ready-for-review / implemented-awaiting-independent-review`，等待总控独立复验和封存决定；未提前调整任何 maturity。

## 总控第二轮复验结论（2026-08-26）

第二轮四项退回点已逐项通过代码审查。总控独立验证：F-ADMIN-04 定向 **9 files / 131 tests**、前端全量 **34 files / 362 tests**、typecheck、production build 均通过；构建仍为 **657 modules**。逻辑审查通过。

封存前仅剩成熟度一致性：`docs/frontend/page-component-map.md` 与 `.scratch/mobile-ui-definition/pages.md` 均明确 S13 基础会员权益与只读审计为 `LIVE-V2`，实际 API、本人范围、审计只读及专项测试也已成立，但 `frontend/src/router/pageRegistry.ts` 仍标 `partial`。授权只把 S13 registry/catalog 的既有标记同步为 `live`，更新对应冻结测试和本任务状态为 `ready-for-human / resolved`；不得借此提升 S02–S07 等 TARGET 页面，也不得进入 F-ADMIN-05。同步后运行相关 registry/student 回归、全量、typecheck、build并写回精确结果。

## 成熟度一致性封存（2026-08-26）

- 仅将 `frontend/src/router/pageRegistry.ts` 的 S13 `/student/membership` 从 `partial` 同步为 `live`；页面组件和路由装配未改变。
- `docs/frontend/page-component-map.md`、`docs/frontend/README.md`、`docs/frontend/phase-2-5-backend-contract.md`、`.scratch/mobile-ui-definition/pages.md`、`backend-ui-input.md` 及 interaction 文档原已一致声明 S13 为 `LIVE-V2`，本轮无需改写。
- `frontend/tests/router-auth.test.ts` 新增冻结断言：S09、S13 为 `live`；S02–S08、S10–S12 仍逐路径保持 `target`，防止扩大本次成熟度范围。

### 封存验证

- registry/student 相关回归：`router-auth + student-pages + student-management-flow + global-ui-foundation` → **4 files / 82 tests passed**。
- 前端全量：`npm.cmd test -- --run` → **34 files / 363 tests passed**。
- 类型检查：`npm.cmd run typecheck` → passed。
- 生产构建：`npm.cmd run build` → passed；Vite 6.4.3，**657 modules transformed**。
- F-ADMIN-04 状态更新为 `ready-for-human / resolved`；未进入 F-ADMIN-05，未提升 S02–S07 或其他 TARGET 页面。

## 次日独立复验回归（2026-08-27）

总控在次日重新运行 `router-auth + student-pages + student-management-flow + global-ui-foundation`，结果 **3 files passed、1 file failed；81 passed / 1 failed**。唯一失败为 `student-management-flow.test.ts` 的体测 exact body 断言仍硬编码 `assess_date: 2026-08-26`，而产品按 `Asia/Shanghai` 正确生成 `2026-08-27`。这是测试跨日稳定性缺陷，不是产品日期逻辑失败。

请只修复该测试及同文件其它可能的“当前日期”硬编码：统一由上海时区 today helper 或受控 fake time 推导，保留明确历史日期的 fixture 不变。完成后重跑 F-ADMIN-04 专项、4 文件 registry/student 回归、全量、typecheck、build，写回结果并恢复 `ready-for-human / resolved`。不得进入 F-ADMIN-05。

## 次日跨日回归修复（2026-08-27）

- 仅修改 `frontend/tests/student-management-flow.test.ts`：新增与产品一致的 `Asia/Shanghai` 今日日期 helper，并将体测创建 exact body 中写死的 `2026-08-26` 改为动态上海今日。
- 同文件逐项扫描确认：`assessment.assess_date: 2026-08-20` 与权益时间线 `operated_at: 2026-08-26` 是明确历史 fixture，保持不变；没有其他代表“当前日期”的硬编码。
- 未修改产品代码、成熟度、`docs/domain/**`，未进入 F-ADMIN-05。

### 修复验证

- F-ADMIN-04 专项：`npm.cmd test -- --run tests/student-management-flow.test.ts` → **1 file / 37 tests passed**。
- registry/student 四文件回归：`router-auth + student-pages + student-management-flow + global-ui-foundation` → **4 files / 82 tests passed**。
- 前端全量：`npm.cmd test -- --run` → **34 files / 363 tests passed**。
- 类型检查：`npm.cmd run typecheck` → passed。
- 生产构建：`npm.cmd run build` → passed；Vite 6.4.3，**657 modules transformed**。
- 仅存在既有的精简测试挂载 `onBeforeRouteLeave` warning；无失败、无合同阻塞。F-ADMIN-04 已恢复 `ready-for-human / resolved`。
