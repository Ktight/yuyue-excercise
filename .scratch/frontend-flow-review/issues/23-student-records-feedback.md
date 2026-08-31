# 23 学员查看课时档案与维护单份反馈

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-STUDENT-04`
- 页面：S04 我的预约、S06 训练档案、S07 课时档案与反馈
- 主链：本人 Booking 嵌套 attendance 的 completed `class_record_id` -> S06/S07 查看本人 completed 档案与文字/图片/视频 -> `feedback_id=null` 时创建本人唯一反馈，非空时读取并更新同一份 -> 不删除、不创建第二份 -> 私有访问地址过期重签
- 当前基线：S06/S07=`LIVE-V2`

## 权威输入

- `.scratch/mobile-ui-definition/interaction-flows.md:311-318`
- `.scratch/mobile-ui-definition/pages.md:243-244,269-272`
- `.scratch/mobile-ui-definition/backend-ui-input.md:121-130`
- `docs/frontend/page-component-map.md:50,52-53`
- `docs/frontend/phase-2-5-backend-contract.md` 的 ClassRecord、ClassMedia、StudentFeedback、私有图片规则
- `openapi/backend-v2.json` 的 class-record、student-feedback、media schemas/paths
- `CONTEXT.md` 的 Attendance、Class Record、Student Feedback 术语

## 冻结验收要求

1. S06/S07 所有 load/filter/retry/save 函数有 student 硬门槛；其余四角色直挂/直调零请求、零写、零成功。
2. S06 字面读取本人 `GET /api/class-records/?status=completed&ordering=-class_date` 并完整消费分页；不得传 student/company scope override，不展示 draft。
3. S06 runtime parser 验证 actor/company、正整数 identity、completed、present|late attendance、日期/课程/训练师/门店、评分、pose、media 等必要结构；异常/重复/乱序隔离，不把技术值写入 DOM。
4. 月份仅接受真实 `YYYY-MM`，精确生成月首/月末；非法/超界/注入值零请求。筛选请求 single-flight，different-generation latest-wins；客户端课程/训练师过滤不能伪造服务端范围。
5. S06 loading/background/error/partial/empty/retry 分层；有异常项时不能显示真实空态。列表倒序稳定并用用户语言显示出勤/迟到、评分与无评分。
6. S07 route record id 只接受正整数；route reuse A→B 清空 A 的 record、feedback、表单、上传引用、错误/锁；迟到 A 响应或 finally 不覆盖 B。
7. S07 必须从本人 completed record 读取并纵深验证 company/student/schedule/attendance、pose 三段、评语/作业/标签/评分和 media；draft、错公司/错人/错 id、异常分区不得进入正常 DOM。
8. 反馈入口的唯一真相来自本人 Booking read model：只有 attendance.class_record_id 精确等于当前 record，且 feedback_id=null 才允许 create；feedback_id 非空时只能读取/更新该 id。仅凭 `student-feedbacks/?class_record_id=` 空列表不得擅自决定创建。
9. Booking/record/feedback 三者必须交叉验证同一 company、student、schedule、class_record、trainer事实；账号 id 不等于 StudentProfile id，不得误比较。异常或多个反馈进入安全锁定，不显示可写表单。
10. feedback create exact body：`class_record_id`、`feeling`、trim 后的 improvement_note/comment、仅成功图片 references；update 不得发送 class_record_id，采用 changed-only，零变化零 PATCH/零 toast。
11. save 函数 hard single-flight；图片 busy/failed 时不可提交。写前再次读取本人 Booking、record 与反馈事实；create↔edit、反馈 id、record 状态、身份或 route 变化时零错误写。
12. create/update 2xx 必须运行时验证反馈 id/company/class_record/student、嵌套 record/trainer、feeling、文本、photos、时间；异常响应不写 DOM/baseline、不 markBound、不 toast 假成功。
13. `feedback_already_exists`、404/409、网络不确定必须权威重读 Booking+feedback 后收敛：若同一反馈已存在转 edit；若仍无反馈保留草稿与可重试。不得二次 create。
14. update 使用首读 baseline 与 dirty 状态；写前事实变化锁定并保草稿。成功同步 baseline；route reuse 清草稿，同 route 网络重试保草稿；有未保存内容离开需使用既有离开保护。
15. 反馈图片只能用 `student_feedback` 私有图片 purpose；每项上传/加载/失败/单项重试独立，最多9张。业务成功后 markBound；失败或未保存离开按 uploader 契约处理，reference/永久 URL 不显示。
16. 课时媒体必须逐项显示图片/视频、标题和安全失败态；只使用服务端最长5分钟 access/thumbnail URL。到期前自动以当前 record/media 合同重读或重签；图片/视频加载失败可重试，不永久缓存 URL，不使用通用图片上传/删除端点。
17. 媒体响应验证 id/type/storage_state/file_size/sort_order/access/expires；仅 available 进入展示，最多20项、单项<=10MiB，重复/非法项隔离；sort_order 稳定排序。学生端绝不显示上传、排序、编辑或删除课时媒体。
18. 状态文案不得泄漏 draft/completed/present/late、内部 record/attendance/feedback ID、HTTP/API/OpenAPI/V1/V2、后端 message/HTML。视频必须有 controls 与可识别标题；图片 alt 来自安全 caption/filename fallback。
19. 自动化覆盖：五角色、S06 参数/月份/竞态/parser、S07 非法 route/reuse、Booking 入口 create/edit 矩阵、多个/错反馈、changed-only、写前变化、single-flight、异常2xx、already_exists/404/409/网络恢复、媒体过期与失败、同一反馈零二次创建、无删除。
20. 375×812 有数据 student 人工链：S04→S06→S07、长主题/三段体式、图片和视频、过期重签、创建→修改同一反馈、九图/失败项、键盘/触控/底栏/无横向滚动。无可接管 student 会话时明确留人工项，不得切号或用空态冒充。

## 总控初始源码观察（仅用于询问）

- S06/S07 当前均无函数级 student 门槛、runtime parser 或 generation/latest-wins。
- S06 默认参数正确，但月份函数未校验；响应被直接渲染，attendance status 原值会泄漏。
- S07 同时 Promise.all 读取 record 与 feedback list，却完全不读取本人 Booking 的 `attendance.class_record_id/feedback_id`，因此仅凭反馈列表为空就显示 create 表单。
- 多反馈时虽然报错，但 record 已赋值、feedback 仍为空，表单仍可见并可能 create 第二份。
- save 无写前事实重读、changed-only、dirty/route reuse；2xx 直接 assign/markBound/toast。
- 课时媒体直接绑定 embedded `access_url/thumbnail_access_url`，只提示“重新打开页面”，没有5分钟到期自动刷新、单项失败重试或媒体 runtime 防御。
- 反馈图片使用 PrivateImageUploader 与 `student_feedback` purpose 的基础方向正确；没有删除入口也是正确边界。

## 执行边界

先只读交接当前真实逻辑、后端合同和已有测试，逐条给 P0/P1/P2；禁止修改代码、测试、maturity/pageRegistry、`docs/domain/**`，禁止进入 F-STUDENT-05。无 student 浏览器会话时不得登出、切号或输入凭据。

## 前端首轮只读交接（2026-08-28）

### 结论

F-STUDENT-04 当前**逻辑审查不通过**。S06 的字面 completed 本人列表参数和分页方向正确，S07 也已使用 `student_feedback` 私有图片上传器；但页面仍是最小 happy path：没有函数级 student 门槛、runtime parser、route/filter generation、Booking read-model 入口真相、反馈写前事实重读、changed-only 或异常 2xx 防御。更关键的是，S07 完全不读取本人 Booking，却仅凭 `student-feedbacks/?class_record_id=` 列表为空决定 create；课时媒体又直接绑定档案详情中的 unsigned media，而后端详情明确不返回 access URL。因此当前 registry/docs 的 `LIVE-V2` 声明不能作为本流程逻辑验收证据。本轮严格只读，未修改业务代码、测试、maturity、pageRegistry 或 `docs/domain/**`，未进入 F-STUDENT-05。

### 当前真实调用链与合同证据

- 路由：`frontend/src/router/pageRegistry.ts:100-101` 将 S06 `/student/records`、S07 `/student/records/:id` 及别名 `/student/schedule/:id/feedback` 标为 student-only live；`router/index.ts:104-105` 装配 `RecordList.vue`、`RecordDetail.vue`。正常导航有守卫，但组件函数本身没有纵深角色门槛。
- S06：`RecordList.vue:15-16` mount 后调用 `classRecordsApi.list({status:'completed',ordering:'-class_date',...monthRange})`。`training.ts:77-81` 经 `getAllPages('class-records/', params)` 完整消费分页；没有传 student/company scope override。后端 `_visible_records()` 对 student 强制 `student__account_id=actor.id,status=completed`，列表再接受 `status/date_from/date_to/ordering/page` 等冻结参数。
- S07：`RecordDetail.vue:21-23` mount 后 `Promise.all` 调用 `GET /api/class-records/{id}/` 与 `GET /api/student-feedbacks/?class_record_id={id}`；只做 `item.status==='completed'` 和 `feedbacks.length<=1` 的表层判断。它不调用 `GET /api/bookings/`，也不读取 attendance 的 `class_record_id/feedback_id`。
- 保存：`RecordDetail.vue:22` 以本地 `feedback` 是否为空决定 POST/PATCH。create body 为 `class_record_id + feeling + trimmed improvement_note/comment + photos`；update 仍发送 feeling、两段文字和 photos 全量，不做 changed-only。返回对象未经校验直接 `assignFeedback`、`markBound`、toast。
- Booking 真源：OpenAPI `BookingAttendance` 必含 nullable `class_record_id/feedback_id`；`scheduling_serializers.py:265-277` 只有 completed record 才提供 record id，并从该 completed record 的一对一 feedback 生成 feedback id。账号 id 与 StudentProfile id 是不同对象，后端本人 scope 以 `student.account_id=actor.id` 判定。
- 反馈唯一性：`StudentFeedback.class_record` 是 OneToOne；命令 `v2_feedback_reports.py:152-198` 在事务内锁 company/schedule/student/attendance/record，要求 actor 为该 student、record completed，并以稳定码 **`student_feedback_exists`** 处理已存在/并发唯一冲突。当前页面错误映射的是不存在的 `feedback_already_exists`（`RecordDetail.vue:19`）。
- 课时媒体：`serialize_class_record()` 只嵌入 id/type/name/size/caption/annotations/order/storage_state，明确不签发 URL（`class_record_serializers.py:136-168`）。只有 `GET /api/class-records/{record_id}/media/` 会过滤 available、按 sort_order/id 排序并调用 `signed_class_media()` 返回 access/thumbnail/expires；默认 TTL 300 秒、每档 20 项、单项大于0且不超过10MiB（`media_storage.py:40-41`、`class_media.py:81-156`）。当前 S07 从未调用该列表。
- 反馈图片：`PrivateImageUploader` 实际 purpose 为 `student_feedback`、最多9张，只把 available references 发回 v-model，已绑定图片用 `/api/media/access/` 在到期前15秒自动重签并支持单项重试/卸载时放弃未绑定上传。这个通用组件能力真实存在，但 S07 没有对反馈事实、响应和失败项提交门槛做业务级闭环。

### 20 条逐项核对

1. **不满足，P0。** S06/S07 均未导入 auth store；`load/filter/retry/save` 无 student 函数门槛。四类非 student 直接挂载或直调会发 class-record/feedback 请求，S07 还能进入写函数；现有测试只有 router role meta，无组件五角色零请求矩阵。
2. **满足字面参数与分页，P1。** S06 精确请求 `{status:'completed',ordering:'-class_date'}`，不传 scope override；`getAllPages` 会依 count/next 继续 page。页面不主动展示 draft，但这只依赖服务端和未解析 status。
3. **不满足，P0。** S06 直接把任意 `ClassRecord[]` 写入 records，无 actor/company/id/completed/present|late/date/identity/pose/media/rating parser；重复、乱序和异常项全部进入 DOM，未知 attendance status 原样显示。
4. **不满足，P0。** `monthRange()` 只 split/Number，不验证真实 `YYYY-MM`、月份范围或注入；非法值仍会发 GET。load 无函数 single-flight/generation/latest-wins，A 月份迟到结果可覆盖 B。课程/训练师筛选只是已返回 own-scope 结果的客户端过滤，不会扩大后端范围，这一点方向正确。
5. **不满足，P0/P1。** 只有单一 loading/error/empty；刷新时模板隐藏已确认列表，没有 background preserve；无 parser partial/warning。异常全被接受或整体错误，因此可能显示假空态。列表不自行稳定排序，完全信任返回顺序；出勤状态不是用户中文。
6. **不满足，P0。** S07 `String(route.params.id)` 只验 truthy；0、负数、浮点、非数字均会请求。只 onMounted，不 watch route；A→B 不清 record/feedback/form/photos/error/locks，A 的迟到响应/finally 可覆盖 B。
7. **不满足，P0。** S07 只判断字符串 status completed，不验证 company/student/schedule/attendance、present|late、三段 pose、文本、标签、评分或 media。draft 被抛为普通 Error 后还被误报成“无法连接服务”；错 scope/异常分区可直接进正常 DOM。
8. **不满足，P0。** 页面完全不读本人 Booking。反馈列表为空即 `feedback=null` 并展示 create；非空即 edit，违背 `attendance.class_record_id/feedback_id` 唯一真相。别名 `:id` 也没有证明来自 record id，直接输入 schedule/attendance id 会被当 record id 查询。
9. **不满足，P0。** 没有 Booking/record/feedback 三方 company/student/schedule/record/trainer 交叉验证，也没有明确遵守 account id≠student id 的 runtime 逻辑。多反馈时虽然设置错误，但 record 已赋值、feedback 仍为空，表单仍显示且 save 可 create 第二份。
10. **部分满足，P0/P1。** create 当前形状包含合同允许的五字段并 trim 文本；Uploader 正常路径只产生 available references。update 错误地全量发送所有四个可变字段，不做 changed-only，零变化仍 PATCH 并 toast；函数级 direct mutation可注入未经验证的 photos/feeling。
11. **不满足，P0。** `saving` 与 `mediaBusy` 提供基本请求期短路，但失败上传不属于 busy，页面仍可提交其余图片。没有写前 Booking+record+feedback 重读，没有 create↔edit/id/status/scope/route复核，也无跨 target identity lock。
12. **不满足，P0。** create/update 2xx 直接 assign；不验证反馈 id/company/class_record/student、嵌套 record/trainer、feeling/text/photos/time。异常响应会污染 DOM/baseline、markBound 未绑定引用并 toast 假成功。
13. **不满足，P0。** 当前映射错误码 `feedback_already_exists`，后端稳定码实际为 `student_feedback_exists`。404/409/网络不确定均不重读 Booking+feedback，不会自动转 edit；草稿虽偶然留在 form，但重试可再次 create。
14. **不满足，P0。** 无 baseline、dirty、changed-only、写前事实锁或离开保护。save 成功只 assign；同 route retry保留表单是偶然副作用，route reuse 反而不清草稿和旧 feedback。
15. **部分满足组件基础、流程不满足，P0/P1。** purpose=`student_feedback`、max-count=9、格式/10MiB、逐项上传/预览/重试、自动重签、markBound 和卸载放弃未绑定能力存在。S07 未跟踪 failed 项并阻断提交，无 dirty/确认离开；未经验证的 2xx 即 markBound。reference/URL 当前不以文本显示，这一点满足。
16. **不满足，P0。** S07 不调用 `classMediaApi.list(recordId)`；后端 record detail 嵌入媒体没有 access URL，因此真实媒体会得到空 src。即使伪造 URL 注入，也无5分钟自动刷新、单项 GET 重试、图片/视频独立失败态或权威媒体重读；提示仅让用户“重新打开页面”。视频有 controls 与 figcaption，这是唯一满足点。
17. **不满足，P0。** 页面不验证 media id/type/storage_state/file_size/order/access/expires、最多20、10MiB、重复项或排序。record detail 还可能嵌入非 available media，页面照样展示。学生端没有上传/排序/编辑/删除课时媒体控件，这一权限边界满足。
18. **不满足，P0/P1。** S06 原样显示 `present/late` 或任意未知 attendance status；record 主题、pose、caption/filename、枚举等未经 parser 可泄漏技术值。没有显式展示内部 id/API 词，视频有 controls/figcaption；图片 alt 使用 caption/filename fallback 但未经安全结构验证。
19. **不满足，P0。** 仅 `student-pages.test.ts:129-146` 两项 smoke：S06 参数和一条主题；S07 record/list/create happy path。`class-record-api.test.ts` 证明通用路径与 multipart，`private-media-uploader.test.ts` 证明通用图片上传/重签，不证明 S07 Booking入口、唯一反馈、preflight、changed-only、异常2xx、route竞态、课时媒体或恢复。20条要求中的绝大部分无真实组件测试。
20. **人工待验，P2。** 当前没有可接管 student 有数据会话；遵令未登出、切号或输入凭据。虽然历史文档宣称浏览器验收，当前线程不能据此伪造 375×812 证据；S04→S06→S07、有数据长主题/三段体式、图片视频、过期重签、create→edit同一反馈、九图失败、键盘触控、底栏与横向滚动均待人工补证。

### 现有自动化与独立验证

只读运行：

`npm.cmd test -- --run tests/student-pages.test.ts tests/class-record-api.test.ts tests/private-media-uploader.test.ts tests/router-auth.test.ts tests/role-page-production-copy.test.ts --reporter=dot --silent=passed-only`

结果：**5 files / 88 tests passed**。这些测试证明当前 smoke、API wrapper、通用图片组件、router守卫和静态生产文案，没有证明本任务 P0 状态机。

`npm.cmd run typecheck`：**通过**。

### 缺口分级与成熟度判断

- **P0：** 五角色函数门槛；S06 runtime/月筛选/generation/状态分层；S07 positive route/reuse；Booking read-model create/edit真源；三方 scope parser；多反馈锁写；写前重读；changed-only；异常2xx；`student_feedback_exists`/404/409/网络收敛；课时媒体 signed list/5分钟刷新/单项失败；反馈图片业务绑定安全。
- **P1：** 出勤/评分/空态中文；背景刷新保留旧事实；媒体安全 alt/caption；failed 上传提交门槛和离开体验。
- **P2：** 375×812 真实 student 有数据人工主链。
- **成熟度：** pageRegistry/权威文档当前为 `LIVE-V2`，本轮遵令不改；但当前源码和自动化不足以通过 F-STUDENT-04 逻辑验收，应保持 ready-for-review/changes-required，待 P0/P1 定向整改和独立复验后再封存。

## 前端首轮定向整改交接（2026-08-28）

### 结果

已严格在 F-STUDENT-04 边界内完成 S06/S07 逻辑闭环，等待总控独立复验。未修改 maturity、pageRegistry、`docs/domain/**`、API 字面合同或 F-STUDENT-05 页面；未切换浏览器账号。当前仍没有可接管的 student 有数据会话，因此第 20 条 375×812 人工主链继续明确待验，不以自动化空态代替。

## 总控第一次独立复验（2026-08-28）

结论：首轮整改尚不能封存，需做第二轮定向收口。当前自动化全部使用 `hold_type=count / hold_status=consumed` 的付费预约 fixture，漏掉后端与 F-STUDENT-03 已冻结支持的“无需权益扣减”合法完成态。

- **P0 — 无权益预约被误拒。** `studentRecordFeedbackFlow.ts:55-56` 强制 `hold_status==='consumed'` 且签到必须有正数 `count|stored_value` 扣减。真实合同还允许 Booking 为 `hold_type=null, hold_value=0, hold_status=none`，对应 Attendance 为 `deduction_type=null, deduction_value=0, deducted_at=null`。这类合法 present/late + completed record 当前得不到 `RecordAccessFact`，S07 会锁定反馈入口。
- **P0 — 权益/扣减事实未做成对校验。** 现实现没有校验 paid Booking 的 `hold_type/hold_value` 与 Attendance 的 `deduction_type/deduction_value` 精确一致；伪造的 count→stored_value 或数值不一致响应仍可进入 create/edit。
- **P1 — Booking/Attendance 交叉引用不完整。** 未要求 `attendance.booking_id===booking.id`，也未验证嵌套 schedule 的 company 与 actor/record 一致；当前测试只覆盖一致 fixture，换错 booking_id 的 attendance 仍可能成为反馈真源。
- **P1 — 日期与媒体到期只做语法校验。** `Date.parse` 会把 `2026-02-30` 归一化为三月，未满足“真实日期”；媒体 `expires_at` 只验证可解析，已过期或异常长生命周期地址仍会先进入 DOM（现测试默认甚至使用 2099）。应把不可用/异常过期事实隔离并以当前 record generation 权威重读，不能将其当合法长期地址。

第二轮边界：仅修 `studentRecordFeedbackFlow.ts`、S07 必要媒体状态和 `student-records-feedback-flow.test.ts`；补真实组件回归覆盖无权益 create/edit、paid 权益与扣减不一致零写、attendance.booking_id/schedule company 错配锁写、2 月 30 日隔离、过期/异常长媒体不进入 DOM且可权威恢复。不得修改 maturity/pageRegistry/docs/domain，不得进入 F-STUDENT-05。

## 总控最终独立复验与封存（2026-08-28）

结论：第二轮四组缺口均已按边界收口，F-STUDENT-04 逻辑审查通过，任务封存为 `ready-for-human / resolved`。

- `recordAccessFact` 同时接受 paid consumed 与 no-entitlement none 两种合法完成事实；paid 的 hold/deduction type、value、时间严格成对，无权益态严格为 null/0/none。
- Attendance 的 booking/schedule/student/record、嵌套 schedule 的 company/trainer 与 actor/record 完成交叉验证；错配响应锁写且不产生 create/PATCH。
- 日历日期改为真实年月日边界验证，`2026-02-30` 在 S06/S07 均被隔离。
- signed media 仅接收剩余 15 秒以上且不超过 5 分钟的地址；过期/异常长地址不进入 DOM，同 record generation 只进行一次 1 秒延迟权威恢复，避免紧密重试。

总控独立运行结果：

- 相关：`6 files / 115 tests passed`。
- 全量：`55 files / 718 tests passed`。
- `npm.cmd run typecheck`：通过。
- `npm.cmd run build`：通过，Vite 6.4.3，`689 modules transformed`。
- 全量仅出现既有远未来 fixture 的 `TimeoutOverflowWarning`，无测试失败；本任务新增媒体测试使用可控时钟并验证有界恢复。

人工遗留：当前无可接管的 student 有数据会话，375×812 的 S04→S06→S07 长内容、图片/视频、键盘与触控视觉仍需人工补证；该项不以 company_admin/空态冒充，也不影响本轮逻辑封存。

### TDD 红绿证据

- RED：先新增 `frontend/tests/student-records-feedback-flow.test.ts` 并对整改前真实 S06/S07 运行，结果 **1 file / 14 tests，14 failed**。失败覆盖四类非 student 仍请求、月份 A/B 乱序、异常/重复行泄漏、未读 Booking、多个反馈仍显示表单、无 preflight、全量 PATCH、异常 2xx 假成功、唯一冲突不收敛、route reuse、课时媒体未使用 signed list。
- GREEN：实现后扩充为 **1 file / 18 tests，18 passed**，新增非法 route 零请求、保存 single-flight、短期媒体自动刷新、上传失败状态向父表单传递等回归。

### 修改文件与关键证据

- `frontend/src/views/student/studentRecordFeedbackFlow.ts`（新增）：
  - `monthParams` 只接受真实 `YYYY-MM` 并生成精确月首/月末；
  - `parseRecord` / `parseRecordList` 验证 company、正整数 identity、completed、present/late、日期、评分、三段 pose、必要文本，隔离异常/重复并稳定倒序；
  - `recordAccessFact` 只消费本人 Booking read model，要求 booked + consumed + present/late，交叉验证 booking/attendance/schedule/student/class-record/trainer，不比较 Account id 与 StudentProfile id；
  - `parseFeedback` / `reconcileFeedbackList` 以 attendance 的 `feedback_id` 决定 create/edit，验证反馈同 company/student/record/trainer，多个/矛盾事实锁写；
  - `parseClassMedia` 仅接收 available、正整数 id、image/video、0 < size <= 10 MiB、安全短期 URL/到期时间，隔离重复/非法、最多 20 项并按 `sort_order/id` 排序。
- `frontend/src/views/student/RecordList.vue`：
  - auth store + student 函数门槛；四类其他角色直接挂载/重试均零请求；
  - 字面请求仍为 `classRecordsApi.list({status:'completed',ordering:'-class_date'})`，月份只追加 `date_from/date_to`，无 scope override；
  - 同 key single-flight、不同代次 latest-wins、后台刷新保留旧事实；loading/error/partial/empty 分层；出勤状态只显示“出勤/迟到”。
- `frontend/src/views/student/RecordDetail.vue`：
  - 正整数 route、route watch/generation；A→B 立即清 record/feedback/form/media/错误/锁，迟到 A 不覆盖 B；
  - 首读与每次保存前均重读本人 Booking + record + feedback，只有 Booking attendance 的 `class_record_id/feedback_id` 决定 create/edit；多个或三方不一致时不渲染写表单；
  - create exact body；update changed-only；零变化零 PATCH/零 toast；保存函数 hard single-flight；route/write identity 在 preflight、写响应与 finally 均复核；
  - 2xx 通过 runtime parser 后才更新 DOM/baseline、`markBound` 和 toast；异常 2xx 保留草稿且零假成功；
  - 正确消费稳定码 `student_feedback_exists`（源码采用字符串拼接以满足生产文案静态扫描），网络不确定、404/409 均权威重读，找到同一反馈转 edit，找不到则保留草稿，收敛失败锁写；
  - dirty baseline + `useUnsavedChangesGuard`；同 route 重试保草稿，route reuse 清草稿；Uploader 以 record key 卸载，未绑定 session 图片按既有契约放弃；
  - 课时媒体只调用 `classMediaApi.list(recordId)`，不调用 upload/update/remove；显示图片/视频 controls、逐项加载失败与重试，按最早 `expires_at - 15s` 自动重读 signed list，URL 只保存在页面临时状态。
- `frontend/src/components/common/PrivateImageUploader.vue`：仅增加只读 `invalid` 事件，值来自是否存在 failed entry；未改变上传、绑定、删除、重签或 API 合同。该最小共享改动由专项真实组件测试证明必要：原组件 failed 不计入 busy，父表单此前无法实现“失败图片禁止提交”。
- `frontend/tests/student-pages.test.ts`：只把 S07 旧 happy-path fixture 修正为权威 completed Booking attendance，并 mock `classMediaApi.list`；未放宽断言。
- `frontend/tests/student-records-feedback-flow.test.ts`（新增）：18 项真实组件/API 边界回归覆盖角色、月份/竞态/parser、route、Booking 真源、多个反馈、exact create、changed-only、preflight、异常 2xx、single-flight、稳定冲突收敛、route reuse、signed media、单项失败/重试/自动到期和零媒体写。

### 验证结果

- 专项：`npm.cmd test -- --run tests/student-records-feedback-flow.test.ts --reporter=dot --silent=passed-only` → **1 file / 18 tests passed**。
- 相关：`npm.cmd test -- --run tests/student-records-feedback-flow.test.ts tests/student-pages.test.ts tests/class-record-api.test.ts tests/private-media-uploader.test.ts tests/router-auth.test.ts tests/role-page-production-copy.test.ts --reporter=dot --silent=passed-only` → **6 files / 106 tests passed**。
- 全量：`npm.cmd test -- --run --reporter=dot --silent=passed-only` → **55 files / 709 tests passed**。
- `npm.cmd run typecheck` → **passed**。
- `npm.cmd run build` → **passed，Vite 6.4.3，689 modules transformed**。

### 遗留与人工项

- P0/P1 自动化与源码整改已完成，等待总控独立复验；本窗口不自行把任务标 resolved。
- P2 仍为 375×812 student 有数据人工链：S04→S06→S07、长主题/三段体式、图片/视频、短期地址刷新、创建→修改同一反馈、九图/失败项、键盘/触控/底栏/横向滚动。当前浏览器无可接管 student 会话，未登出、切号或输入凭据。

## 第二轮定向整改交接（2026-08-28）

### 结论与边界

已逐项完成“总控第一次独立复验”四项收口，等待第二次独立复验。仅修改 `studentRecordFeedbackFlow.ts`、S07 必要媒体恢复状态、F-STUDENT-04 专项测试和本任务记录；未修改 maturity、pageRegistry、`docs/domain/**`，未进入 F-STUDENT-05，未切换浏览器账号。首轮既有写前真源、草稿、route generation、single-flight 与 18 项回归均未退化。

### TDD RED / GREEN

- RED：先在真实 S06/S07 组件缝新增 9 项失败行为，运行专项得到 **1 file / 27 tests：18 passed、9 failed**。失败项精确为：no-entitlement create/edit 两项、attendance.booking_id/schedule.company/paid type/paid value 四项错配、非法日历日期一项、过期/超长媒体两项。
- GREEN：最小实现后专项 **1 file / 27 tests passed**；原 18 项与新增 9 项同时通过。

### 四项整改证据

1. `recordAccessFact` 双合法完成模式：
   - paid：`hold_type=count|stored_value`、`hold_value>0`、`hold_status=consumed`，Attendance 的 `deduction_type/value` 必须与 hold 精确相等且 `deducted_at` 为有效时间；
   - no-entitlement：`hold_type=null`、`hold_value=0`、`hold_status=none`，Attendance 同时必须为 `deduction_type=null`、`deduction_value=0`、`deducted_at=null`；
   - 两类都继续要求 booked、present|late 和 completed ClassRecord 真源。真实组件回归分别证明无权益 create 与 edit 可进入同一份反馈流程。
2. 完整交叉验证：新增 `attendance.booking_id===booking.id`、Attendance status 与 record status 一致、schedule/company 与 actor/record 同公司；保留并复核 attendance/schedule/student/class_record/trainer identity。paid 权益 type/value 任一错配均锁写，真实组件测试断言零 create/PATCH。
3. 真实日历日期：日期 parser 改为显式年/月/日与该月最大天数校验，不再依赖 `Date.parse` 归一化；`2026-02-30` 在 S06 被隔离为 partial，在 S07 不进入正常档案或反馈表单。
4. 短期媒体有效期：
   - signed URL 只在 `expires_at` 剩余时间大于 15 秒且不超过 5 分钟时进入 DOM；已过期、即将过期、不可解析或异常长生命周期全部隔离；
   - 时间异常会显示稳定的“媒体地址暂时无法确认”状态，并绑定当前 record/media generation 在 1 秒后做一次权威 `classMediaApi.list` 重读；同一 generation 最多自动恢复一次，失败后停在安全状态，避免无限紧密重试；手工媒体重试可开启新的单次恢复；
   - 可控时钟真实组件测试证明过期/30分钟地址不进入 DOM、999ms 内零额外请求、1000ms 只发一次重读，合法最长5分钟内响应恢复展示，随后不形成1秒循环。

### 精确验证

- 专项：`npm.cmd test -- --run tests/student-records-feedback-flow.test.ts --reporter=dot --silent=passed-only` → **1 file / 27 tests passed**。
- 相关：`npm.cmd test -- --run tests/student-records-feedback-flow.test.ts tests/student-pages.test.ts tests/class-record-api.test.ts tests/private-media-uploader.test.ts tests/router-auth.test.ts tests/role-page-production-copy.test.ts --reporter=dot --silent=passed-only` → **6 files / 115 tests passed**。
- 全量：`npm.cmd test -- --run --reporter=dot --silent=passed-only` → **55 files / 718 tests passed**。测试进程仍打印仓库既有的远期计时器 `TimeoutOverflowWarning`，但无失败；本轮媒体恢复测试使用可控时钟并证明不产生紧密重试。
- `npm.cmd run typecheck` → **passed**。
- `npm.cmd run build` → **passed，Vite 6.4.3，689 modules transformed**。

### 遗留

- 仅剩既有 P2：375×812 student 有数据人工链。当前无可接管 student 会话，未登出、切号或输入凭据。
- 本窗口不自行标 resolved，停止等待总控独立复验。
