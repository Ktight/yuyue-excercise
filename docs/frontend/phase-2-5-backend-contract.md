# Phase 2–12 后端到前端契约

状态：已冻结；以领域基线和 `openapi/backend-v2.json` 为准。

## 身份、角色与数据边界

- 业务角色互斥：`super_admin`、`company_admin`、`store_manager`、`trainer`、`student`。
- `super_admin` 不绑定公司或门店，可管理平台范围数据。
- `company_admin` 必须绑定公司、不绑定主门店，可管理本公司数据。
- `store_manager` 必须绑定公司和主门店，只能管理主门店范围数据。
- `trainer` 必须绑定公司，主门店可空；有主门店时只能在该门店创建学员，无主门店时必须显式选择本公司门店。
- `student` 必须绑定公司和主门店，只能读取或修改后端允许的本人字段。
- 租户上下文由服务端根据登录账号/JWT 推导。前端不得传入或信任任意 `company_id` 来扩大数据范围。

## 可用 API

当前 V2 合同的实际 HTTP 基础路径为 `/api/`，不包含 `/v2` 路径段。例如登录是 `/api/auth/login/`，公司列表是 `/api/companies/`。这里的“V2”表示接口合同版本，不表示 URL 前缀；前端必须使用 `openapi/backend-v2.json` 中的字面路径，不得自行拼接 `/v2`。OpenAPI 的 `servers[0].url` 固定为 `/`，因此 `paths` 中的 `/api/...` 已是同源部署下的完整请求路径。

| 对象 | 列表/创建 | 详情操作 | 查询能力 |
|---|---|---|---|
| API 根入口 | `GET /api/` | 返回 `{name,status,base_path}` | 公开健康/入口确认，不承载业务数据 |
| 登录 | `POST /api/auth/login/` | `GET /api/auth/profile/`、`PATCH /api/auth/profile/`、`PATCH /api/auth/password/` | 无 |
| JWT | `POST /api/token/` | `POST /api/token/refresh/` | 无 |
| 租户注册入口 | `GET /api/registration-entries/{registration_slug}/` | 只读返回公司名称和正常门店 | 公开；无分页 |
| 学员注册申请 | `GET/POST /api/registration-applications/` | `GET /api/registration-applications/{application_id}/`、公开结果 `GET .../result/`、`POST .../approve/`、`POST .../reject/` | 管理列表支持 `status`、`home_store_id`、`q`、`page` |
| 私有图片 | `POST/DELETE /api/media/images/` | `GET /api/media/access/?reference={media_reference}` | 上传为 multipart；删除入口只清理当前上传人尚未绑定的引用 |
| 账号 | `GET/POST /api/users/` | 当前无独立详情端点 | `q`、`role`、`page` |
| 公司 | `GET/POST /api/companies/` | `GET/PATCH/DELETE /api/companies/{company_id}/` | `page`；无搜索筛选 |
| 门店 | `GET/POST /api/stores/` | `GET/PATCH/DELETE /api/stores/{store_id}/` | `page`；无搜索筛选 |
| 教室 | `GET/POST /api/rooms/` | `GET/PATCH/DELETE /api/rooms/{room_id}/` | `page`；无搜索筛选 |
| 课程模板 | `GET/POST /api/course-templates/` | `GET/PATCH/DELETE /api/course-templates/{template_id}/` | `q`、`category`、`status`、`page` |
| 学员 | `GET/POST /api/students/` | `GET/PATCH /api/students/{student_id}/` | `q`、`home_store_id`、`primary_trainer_id`、`membership_status`、`page` |
| 权益变更 | `GET /api/students/{student_id}/membership-changes/` | 只读，不可修改或删除 | `page` |
| 体测记录 | `GET/POST /api/students/{student_id}/assessments/` | `GET/PATCH /api/students/{student_id}/assessments/{assessment_id}/` | `page`；不支持删除 |
| 排课场次 | `GET/POST /api/schedules/` | `GET/PATCH /api/schedules/{schedule_id}/`；`POST .../publish/`、`.../cancel/`、`.../complete/` | `starts_from`、`starts_before`、`store_id`、`trainer_id`、`category`、`status`、`available=true|false`、`ordering=starts_at|-starts_at`、`page` |
| 预约 | `GET/POST /api/bookings/` | `POST /api/bookings/{booking_id}/cancel/`；学员本人空请求体 `POST .../check-in/` | `schedule_id`、`status=booked|cancelled`、`page` |
| 签到 | `GET/POST /api/attendance/` | `POST /api/schedules/{schedule_id}/attendance/batch/`；`POST /api/attendance/{attendance_id}/correct/` | 列表必须传 `schedule_id`；支持 `page` |
| 考勤统计 | `GET /api/attendance/stats/` | 只读 | 可选 `student_id`、`schedule_id`；不分页 |
| 课时档案 | `GET/POST /api/class-records/` | `GET/PATCH /api/class-records/{record_id}/`；`POST /api/class-records/batch/` | `student_id`、`schedule_id`、`trainer_id`、`status`、`date_from`、`date_to`、`ordering=class_date|-class_date`、`page` |
| 课时媒体 | `GET/POST /api/class-records/{record_id}/media/` | `PATCH/DELETE /api/class-records/{record_id}/media/{media_id}/` | 上传为单文件 multipart；列表无分页 |
| 课时模板 | `GET/POST /api/class-templates/` | `GET/PATCH/DELETE /api/class-templates/{template_id}/` | `scope`、`status`、`course_template_id`、`page` |
| 角色看板 | `GET /api/dashboard/` | 只读、按登录角色返回 management/trainer/student schema | 可选 `start_date`、`end_date`；默认当月首日至今天，结束日不晚于今天，最多 366 个自然日 |
| 智能提醒 | `GET /api/alerts/` | `POST /api/alerts/read-all/`、`POST /api/alerts/{alert_key}/read/`、`POST .../ignore/` | 可选 `disposition=all|unread|read`、`page`；已忽略始终隐藏 |

所有可增长的 V2 GET 列表使用页码分页：`page` 从 1 开始、每页固定 20 条，响应固定为 `{count,next,previous,results}`。前端不得把单页 `results.length` 当成总数，必须使用 `count` 或继续请求 `next`；没有声明的搜索、筛选或排序参数仍不得自行添加。考勤统计、看板、公开注册入口、课时媒体这类有界或非集合响应不套用该分页信封。

### 登录失败精确合同

- `POST /api/auth/login/` 登录失败固定返回 HTTP 401 和统一错误信封 `{error:{code,message,details,request_id}}`，前端不得读取或匹配 SimpleJWT 的英文 `detail` 文案。
- `error.code=invalid_credentials`：手机号不存在、正常账号密码错误、停用账号密码错误均使用此值；显示“手机号或密码错误”。
- `error.code=account_disabled`：仅在手机号存在、密码校验正确且账号状态为 `disabled` 时返回；显示“账号已停用，请联系管理员”。
- 网络失败没有 HTTP 业务响应，不属于上述两个 401 code；前端应根据断网、超时或请求未取得响应单独显示网络错误。
- `/api/token/refresh/` 和已签发 access token 在账号停用后仍返回 401，但不披露 `account_disabled`；前端只在交互式登录提交中区分停用状态。

### 学员注册申请精确合同

- `GET /api/registration-entries/{registration_slug}/` 无需登录，成功响应：`{registration_slug, company_name, stores:[{id,name}]}`；只返回合同当日有效且已启用公司的正常门店。
- `POST /api/registration-applications/` 无需登录。请求体：`registration_slug`、`home_store_id`、`name`、`mobile`、`password`。成功返回 HTTP 202：`{id,status,tracking_token,created_at}`。`tracking_token` 只在本次响应返回，前端必须保存在申请结果流程的本地受控状态中，不得写入日志或分析事件。
- `GET /api/registration-applications/{application_id}/result/` 无需登录，但必须发送请求头 `X-Registration-Token`。响应：`{id,status,company_name,home_store_name,reviewed_at,rejection_reason,can_login}`。错误凭据与不存在申请统一返回 404，不能用手机号查询或枚举申请。
- `GET /api/registration-applications/` 和详情端点需要 JWT。超级管理员只读平台范围；公司管理员查看本公司；门店经理只查看本门店；训练师和学员无权访问。列表只支持 `status`、`home_store_id`、`q`。
- `POST /api/registration-applications/{application_id}/approve/` 仅本公司公司管理员或申请门店经理。请求体：`membership_kind`、`membership_starts_on`、`membership_expires_on`、`membership_balance`、可选 `primary_trainer_id`。成功时在同一事务创建正常学员账号、学员档案、会员权益和权益新建审计，并清空申请密码哈希。
- `POST /api/registration-applications/{application_id}/reject/` 权限同批准，请求体只含非空 `reason`；成功后清空密码哈希，不创建账号、档案或权益。
- 状态值固定为 `pending`、`approved`、`rejected`；只允许 `pending -> approved | rejected`，两个终态不可逆。待审核申请不能登录，`approved` 的结果响应才返回 `can_login=true`。
- 稳定冲突码：`company_not_operational`、`home_store_disabled`、`home_store_not_operational`、`account_already_exists`、`registration_already_pending`、`registration_already_reviewed`。字段/密码/会员校验返回 400，越权返回 403，不可见或错误查询凭据返回 404，状态或唯一性冲突返回 409。

## 冻结的业务事实

### 公司、门店与教室

- 新公司只能以 `disabled` 创建，不能在创建请求中指定为启用。
- 公司具有系统生成且创建后不可修改的 `registration_slug`。
- 公司启用要求合同当前有效，且至少存在一个有效公司管理员；第一次启用会记录 `first_activated_at`。
- 曾经启用过的公司不得物理删除；禁用公司前不得存在未结束场次。
- 门店营业时间是 `weekly_business_hours` JSON，不是自由文本。键必须完整覆盖 `mon` 至 `sun`；每天为同日、合法、按时间排序且互不重叠的 `HH:MM` 区间。
- 门店只能在禁用后删除；营业时间调整不得排除已有未结束场次。
- 教室容量不得低于该教室已有未结束场次的容量；教室只能在禁用后删除。

### 课程模板

- `count_cost` 和 `stored_value_cost` 都必须为大于零的整数。
- 封面字段保存私有媒体引用，不接受 `http://` 或 `https://` 永久外链。
- 有历史引用的模板不得删除；模板必须先禁用再尝试删除。

### 学员与会员权益

- 学员直接创建要求公司合同有效且公司、门店均可运营。
- 普通学员只能编辑：性别、出生日期、紧急联系人、训练目标、偏好风格。伤病、健康、禁忌等专业字段只能由授权员工维护。
- 会员状态由到期日计算：到期日早于今天为 `expired`；早于“今天 + 7 天”为 `expiring`；其余为 `active`。
- 开始日晚于今天时会员状态为 `not_started`。训练师和学员只能查看权益及变更记录；只有平台、公司、门店管理角色可以按数据范围调整权益。
- 学员列表和详情返回 `latest_class_date`：最近一次已完成场次中，签到状态为出勤或迟到的场次开始日期；没有时为 `null`。
- 权益修改必须同时提交 `membership_change_type` 和非空 `membership_change_reason`。
- 续费只能修改日期；换卡可修改会员字段；余额修正只能修改余额。
- 有未来预约时，不得把有效期缩短到预约之前，不得把余额降至已预占以下，也不得任意切换卡类型。
- 每次权益创建或修改都会产生只增不改的审计记录。前端必须展示原因、操作人、时间、变更前后快照；不得提供编辑或删除入口。

### 学员注册审核

- 公开提交只创建注册申请并保存密码哈希；申请通过前绝不创建停用账号或不完整学员档案。
- 注册公司由不可变 `registration_slug` 解析，客户端不能提交或覆盖 `company_id`；主门店必须来自公开注册入口返回的正常门店。
- 同一标准化手机号同时最多一份待审核申请；已有账号或已有待审核申请时拒绝重复提交。
- 批准和拒绝都必须锁定申请并重新检查公司、门店、手机号和终态；重复审核返回冲突，不重复创建身份。

### 体测记录

- 体测记录归属公司，并记录录入教练 `recorder`。
- 教练只可修改自己录入、且学员当前仍由自己负责的记录。
- 体测记录不可删除；详情端点对 `DELETE` 返回 405。
- 体测照片最多 9 个，使用私有媒体引用；不得把任意外部 URL 当作照片值。

### 排课、预约与签到

- 单次排课提交 `mode=single`、`starts_at`、`ends_at`；周期排课提交 `mode=recurring` 和 `recurrence`。周期规则固定为 `start_date`、去重升序的 `weekdays`（1–7）、`weeks`（1–52）、`start_time`、`end_time` 和可选 `booking_deadline_minutes`。任一候选冲突时整批回滚；返回 `created_count` 与独立场次列表，不存在可整体编辑的永久系列。
- 创建场次从草稿开始；`publish=true` 在同一事务内发布并写状态流水。取消整场必须填写非空原因，批量取消有效预约并释放持有中的预占；学员取消自己的预约绝不能取消整场。
- 训练师只可为当前主要负责学员代预约，不能代取消预约或取消场次。管理角色按公司/门店范围代预约和代取消。学员只能操作自己。
- 预约对次卡或储值卡只建立预占，不立即扣余额；首次登记 `present` 或 `late` 才核销并扣减。`absent`、`leave`、取消预约和取消场次释放预占。
- 学员自助签到窗口为开课前 30 分钟至结束前；系统按开课后 10 分钟阈值自动返回 `present` 或 `late`，客户端提交的状态不作为自选结果。人工登记不得早于开课时间。
- Phase 12 学员端必须调用 `POST /api/bookings/{booking_id}/check-in/`，请求体为空。该动作只允许预约学员本人，服务端根据当前时间决定 `present/late`；重复签到返回同一 Attendance，不重复扣减。通用 `POST /api/attendance/` 保留给既有员工登记合同，学员 UI 不得借此发送自选状态。
- 批量签到请求体为 `entries: [{booking_id,status}]`，是单一事务；任一条失败时整批无写入，前端不得展示“部分成功”。已有签到重复提交相同状态返回原结果；不同状态必须调用更正端点并提供非空 `reason`。
- 权益预占与扣减类型稳定值为 `count`、`stored_value` 或 `null`；禁止使用旧值 `amount`。

### Phase 12 学员工作区精确读模型

- `GET /api/schedules/?available=true` 由服务端只返回已发布、尚未开始、未过预约截止且仍有容量的场次；仍可组合 `store_id/category/starts_from/starts_before/ordering`。参数只接受小写 `true/false`，重复值、非法 ID、非法类别或状态返回 400。满员或截止后的已发布场次仍可通过详情读取，但 `can_book=false`。
- 场次列表和详情固定增加 `course_description/course_cover/course_difficulty/trainer_avatar`，以及本人视角 `viewer_booking_id/viewer_booking_status`。`course_cover` 与头像仍是稳定私有媒体引用，不是永久 URL。
- `booking_availability` 固定为 `open/already_booked/full/deadline_passed/started/not_published`；`can_book` 只有在该值为 `open` 时为 true。它只表达场次结构性可预约状态，最终预约仍由写命令重新校验会员有效期、余额和时间冲突，前端不得据此跳过 409 处理。
- `GET /api/bookings/` 的每项直接包含 nullable `attendance`。存在签到时除 Attendance 字段外，还含 nullable `class_record_id/feedback_id`；只有课时档案完成后才返回 `class_record_id`，避免把训练师草稿暴露给学员。`feedback_id=null` 表示可创建本人单份反馈，非空表示进入同一反馈的修改流程。
- 学员资料详情中的 `primary_trainer` 固定含 `id/name/avatar`。个人训练统计使用 `GET /api/dashboard/` 的 student schema；档案只读使用 `/api/class-records/` 和嵌套媒体列表；报告只读使用 `/api/stage-reports/`，服务端自动只返回本人已发布版本。
- HTML 把反馈入口写成“已签到课程”，但冻结领域合同要求先存在本人 `completed` ClassRecord；因此 UI 必须以预约响应的 `attendance.class_record_id` 是否非空为入口条件，不能仅凭 `present/late` 提前开放反馈。

### 课时档案、课时媒体与课时模板

- 一份 `ClassRecord` 必须且只能绑定一条 `present` 或 `late` 的 `Attendance`；公司、场次、学员、授课训练师、门店和上课日期均由签到与场次派生。只有该场授课训练师可以创建、编辑档案或维护其媒体。
- 档案状态固定为 `draft`、`completed`。允许草稿完成；`completed` 不得退回 `draft`，档案不提供删除端点。学员只可读取本人的已完成档案；公司管理员读本公司，门店经理读主门店，超级管理员读平台范围，训练师读本人授课或当前负责学员的档案。
- `pose_sequence` 必须完整包含 `warmup`、`main`、`cooldown` 三组；每个动作严格包含 `name`、正数 `duration`、`notes`、`variations`、`assists`。评分为空或为 1–5；改进标签必须是无空值、无重复的字符串数组。
- `POST /api/class-records/batch/` 请求只含 `schedule_id`、`common_data`、可选 `student_overrides`。服务端锁定该场次并自动选择全部 `present/late` 签到；覆盖键是字符串形式 `student_id`。没有合格签到返回冲突，任一学员已有档案、字段非法或越权时整批回滚，绝不返回部分成功。
- 更正签到时，如果已有档案，不得把 `present/late` 改为 `absent/leave`，稳定冲突码为 `attendance_has_class_record`。
- 课时模板范围固定为 `personal`、`company_shared`，状态固定为 `active`、`disabled`。训练师只能创建和维护自己的个人模板；超级管理员/公司管理员只能维护公司共享模板；门店经理只读可见的公司共享模板。模板用于建档时深拷贝体式和备注，后续修改互不反向影响。
- 模板必须先停用再删除；已有来源档案时只能停用。稳定冲突码包括 `class_template_must_be_disabled`、`class_template_has_history`、`class_template_name_conflict`、`class_template_unavailable`。

### 训练规划与课时关联

- 字面路径为 `GET/POST /api/training-plans/`、`GET/PATCH/DELETE /api/training-plans/{plan_id}/`、`POST .../pause/`、`POST .../resume/`、`POST .../complete/`，以及 `POST /api/class-records/{record_id}/unlink-plan/`；不得添加 `/v2` 前缀。规划列表遵守统一 `page`/20 条分页信封；详情中的关联课时继续使用其独立的 `limit/offset` 分页结构。
- 创建必填 `student_id`、`title`、`start_date`、`end_date`、`target_frequency_per_week`、`goal_description`；`focus_tags` 可省略为 `[]`。修改只接受标题、日期、每周频次、目标和标签，至少提交一项。列表只接受 `student_id`、`trainer_id`、`status`；状态固定为 `active/paused/completed`。
- 只有学员当前主要训练师可以创建或写入规划。超级管理员、公司管理员和门店经理按平台/公司/学员主门店只读；学员只读本人；原创建训练师在负责关系变化后仍可读历史，但不可维护。
- 状态机固定为 `active ↔ paused`、`active/paused → completed`；完成不可逆。相同暂停、恢复或完成请求返回当前结果，不重复变化；动作请求体必须为空。恢复时若已有另一进行中规划返回 409。
- 同一学员最多一份 `active` 规划，由事务锁和数据库条件唯一约束共同保证。已完成规划不可删；任何已关联课时的规划不可删；只有当前主要训练师可删除未完成且从未关联课时的规划。
- 详情参数 `linked_records_limit` 为 1–100、默认 20，`linked_records_offset` 从 0 开始；返回 `linked_records.total/limit/offset/results`。学员只看到已完成关联档案。
- `progress.target_sessions = ceil((end_date-start_date+1)/7) × target_frequency_per_week`；完成数只计当前仍关联且 `completed` 的课时档案；百分比上限 100 且一位小数；平均评分忽略空值；趋势按上课日期所在周一分组。
- 建档未提供 `plan_id` 时，服务端自动关联覆盖上课日期的 `active` 规划；显式 `null` 表示不关联；显式 ID 必须同公司、同学员且覆盖日期。序号由后端锁定规划后单调分配，解除后不复用。只有草稿档案可更换或解除关联。
- 稳定冲突码包括 `active_training_plan_exists`、`training_plan_completed`、`training_plan_not_pausable`、`training_plan_not_resumable`、`training_plan_not_completable`、`training_plan_has_records`、`training_plan_period_excludes_records`、`training_plan_scope_invalid`、`training_plan_session_conflict`、`completed_record_plan_locked`、`student_has_active_training_plan`、`student_disabled`。

### 学员反馈与阶段报告

- 字面路径为 `GET/POST /api/student-feedbacks/`、`GET/PATCH /api/student-feedbacks/{feedback_id}/`；`GET/POST /api/stage-reports/`、`GET /api/stage-reports/preview/`、`GET/PATCH /api/stage-reports/{report_id}/`、`POST .../refresh/` 和 `POST .../publish/`。反馈和报告列表遵守统一 `page`/20 条分页信封；preview 和详情不是分页响应。反馈和报告均无 DELETE 端点。
- 反馈创建必填 `class_record_id`、`feeling`；感受固定为 `easy/moderate/hard`，改善感受、评价和最多 9 个 `student_feedback` 私有图片引用可选。只有档案学员本人可对自己的 `completed` 档案创建或修改，重复创建返回 409；授课训练师、当前主要训练师和授权管理角色只读。
- 反馈图片必须先逐张调用通用图片上传端点，成功后把稳定 `media:...` 引用提交给反馈。绑定时重新校验公司、上传人、用途、状态和唯一所属对象；移除图片后立即停止签发访问地址并排队删除原图与缩略图。不得提交外部 URL、存储键或他人未绑定引用。
- 反馈列表只接受 `class_record_id/student_id/trainer_id/feeling/has_photos`。`has_photos` 只接受小写 `true/false`。反馈详情返回嵌套学员与课时摘要；图片仍通过 `/api/media/access/` 获取最长 5 分钟地址。
- 报告预览必填且只接受 `student_id/start_date/end_date`；只有当前主要训练师可调用。报告创建保存独立 `draft` 版本，版本号在学员锁内单调分配。草稿修改只接受日期、训练师评语和下阶段建议；日期变化会重算快照，`refresh` 显式重算当前草稿。
- 报告状态固定为 `draft/published`。只有草稿生成者且仍为当前主要训练师时可修改、刷新或发布；发布请求体必须为空，服务端在同一事务中重新聚合并冻结快照。重复发布同一已发布报告返回当前结果；发布后不可修改、刷新、撤回、覆盖或删除，修正必须创建新版本。
- 报告列表只接受 `student_id/trainer_id/status`。超级管理员读平台，公司管理员读本公司，门店经理读主门店学员；训练师只读当前负责学员并且草稿还必须由本人生成；学员只看到自己的 `published` 报告。主要训练师变更后旧草稿仅管理角色可见，新训练师创建新版本。
- 快照字段固定包含 `schema_version/generated_at/period/total_sessions/attendance/rating_trend/assessment_comparison/feedback_distribution/trainer_comment_summary/student_feedback_summary`。训练次数只计日期区间内已完成课时档案；出勤只计已完成场次，分母为四状态合计，分母为零时 `attendance_rate=null`；评估两端分别取不晚于开始日和结束日的最新记录，缺失为 `null`；照片只保存稳定引用，不保存临时 URL。
- 稳定冲突码包括 `class_record_not_completed`、`student_feedback_exists`、`stage_report_published`、`stage_report_version_conflict`、`company_contract_inactive` 和 `student_disabled`。403 表示角色可见但无写权限；不在对象可见范围内统一表现为 404。

### 角色看板与智能提醒

- `GET /api/dashboard/` 不接收 `company_id/store_id/trainer_id/student_id`，范围完全由 JWT 身份推导。超级管理员返回平台 management，公司管理员返回本公司 management，门店经理返回主门店 management，训练师返回 trainer，学员返回 student；前端必须先按 `kind` 分支，再使用对应 OpenAPI schema。
- 区间按 Asia/Shanghai 左闭右开；请求日期均为 `YYYY-MM-DD`。默认开始日为当前月 1 日、结束日为今天；`start_date > end_date`、未来结束日或超过 366 个自然日返回 400。场次归属日以 `starts_at` 为准。
- management 固定返回 `summary/new_students_by_month/stores/trainer_ranking/membership_consumption`。门店 `utilization_rate` 的分子是非取消场次占用分钟，分母是正常教室在结构化营业时段内的可用分钟；零分母返回 `null`。会员消耗的 `count_units` 与 `stored_value_cents` 允许因更正出现净负值，不得相加或改名为营收。
- trainer 固定返回授课量、完成档案服务学员数、1–5 分平均评分/周趋势、当前负责学员正式出勤、今日课程和最近完成档案。student 固定返回本人完成档案、评分、正式出勤、下一有效预约和当前进行中规划；缺少下一预约或规划时为 `null`。
- `GET /api/alerts/` 返回 `results` 与全局 `unread_count`。四类 `type` 固定为 `membership_expiring/student_inactive/plan_expiring/class_record_draft`；严重级别固定为 `warning/danger/info`。每项含稳定 `key`、业务对象、触发窗口、后端生成文案、内部相对 `link` 和 `unread/read` 处置状态。
- 会员到期提醒发给学员本人、当前主要训练师、主门店经理和公司管理员；长期未训练、规划到期、草稿课时只发给冻结规则指定的当前训练师。超级管理员没有平台兜底提醒，不能从平台看板推导或代处置租户提醒。
- 单条 read/ignore 与 read-all 请求体必须为空。重复 read、重复 ignore 等幂；read 可以转 ignored；ignored 对当前键为终态，再 read 返回 409 `alert_ignored`。提醒事实已消失或键无效返回 404 `alert_not_active`。回执只影响当前账号，不删除或修改业务对象。
- `alert_key` 含冒号，前端放入路径前必须按单一路径段 URL 编码。不得自行重建键、正文、严重级别或跳转链接；新触发窗口以服务端新键为准，不继承旧处置。

## 写入、重复提交与冲突

- 请求必须严格使用 OpenAPI 字段；未知字段返回 400。
- 当前 Phase 2–10 写接口没有通用幂等键。前端提交期间必须禁用重复提交；唯一约束或业务冲突仍应展示后端返回的错误。Phase 11 提醒处置是明确例外：重复 read、ignore 和 read-all 由服务端按当前账号/提醒键等幂处理。
- 排课、预约和考勤当前也未开放客户端幂等键；但重复发布、重复取消和相同签到状态重放由服务端返回当前结果，不重复写状态流水或扣减。
- 业务条件不满足时通常返回 409；权限不足返回 403；资源不可见也可能按防越权策略表现为 404；字段校验失败返回 400；不支持的方法返回 405。
- 前端必须保留并展示后端业务错误信息，不能统一替换成“操作失败”。
- 更新后的资源状态以成功响应或重新查询结果为准，不得只做不可回滚的本地乐观更新。

## 页面必须覆盖的通用状态

每个真实数据页面至少覆盖：首次加载、刷新、空数据、字段校验失败、403 无权限、404 不可见、409 状态冲突、网络失败和提交中防重复。

还必须按对象显示：

- 公司/门店/教室/模板：启用、停用，以及不能停用或删除的原因。
- 公司：合同无效、缺少公司管理员、首次启用结果。
- 课程模板：费用必须大于零、封面上传中、上传失败、短期地址失效和无封面。
- 学员：`active`、`expiring`、`expired`，专业字段无权编辑。
- 权益：未来预约约束、余额不足、变更原因必填、审计时间线。
- 体测：不可删除、非本人录入不可编辑、逐张上传、部分成功、照片上传失败和短期地址失效。
- 排课：草稿、已发布、已取消、已完成；营业时段外、合同期外、教室/训练师冲突、容量低于有效预约、预约截止时间。
- 预约：已预约、已取消、容量满、预约截止、会员日期无效、余额/次数不足、学员时间冲突、重复预约、预占持有/释放/核销。
- 签到：未签到（仅派生展示）、出勤、迟到、缺席、请假；签到窗口关闭、人工登记过早、更正原因必填。批量失败必须显示“整批未写入”，不能显示部分成功。
- 课时档案：草稿、已完成；没有合格签到、签到已有档案、场次尚未开始、模板不可用、完成不可逆。批量建档失败必须显示“整批未创建”。
- 课时媒体：上传中、可用、等待删除、上传失败；单项上传失败不得抹掉其他成功项，删除失败应允许稍后重试。
- 课时模板：个人/公司共享、启用/停用；门店经理只读、训练师不能编辑共享模板、历史模板不能删除。
- 训练规划：进行中、暂停、完成、无规划；另一进行中规划冲突、主要训练师已变化、公司/学员停用、日期排除既有关联课时、关联档案导致不可删除。关联课时序号可有缺口，不得显示为数据损坏。
- 学员反馈：未反馈、已提交、图片逐项上传中/失败/可用/等待删除；重复反馈、档案未完成、非本人、学员或公司停用。提交成功后进入编辑同一份反馈，不切换成“再提交一份”。
- 阶段报告：实时预览、草稿、已发布、主要训练师已变化、空出勤率、缺少期初或期末评估；发布中防重复，发布成功后所有输入和刷新动作永久只读。
- 看板：加载、空区间、零出勤分母、零场地可用分钟、缺下一预约/当前规划、部分门店无数据；只能展示响应字段，不补零或用未完成场次替代正式指标。
- 提醒：未读、已读、已忽略后消失、业务事实已消失、已忽略终态冲突、全部已读；单条处置失败时保留该条当前显示状态并刷新服务端结果。

前端可按 `error.code` 映射以下稳定冲突：排课 `schedule_time_conflict`、`schedule_outside_business_hours`、`company_contract_inactive`、`schedule_start_in_past`、`capacity_below_bookings`、`schedule_not_editable`；预约 `schedule_not_bookable`、`booking_deadline_passed`、`schedule_full`、`student_time_conflict`、`membership_not_valid`、`membership_balance_insufficient`、`booking_already_exists`、`booking_has_attendance`；签到 `self_checkin_window_closed`、`manual_attendance_too_early`、`attendance_requires_correction`、`attendance_has_class_record`、`booking_not_active`、`schedule_not_attendable`；课时档案 `attendance_not_eligible`、`class_record_already_exists`、`class_record_completion_irreversible`、`schedule_not_started`、`no_eligible_attendance`；课时媒体 `media_limit_reached`、`media_operation_in_progress`、`media_storage_unavailable`；课时模板 `class_template_unavailable`、`class_template_name_conflict`、`class_template_must_be_disabled`、`class_template_has_history`；反馈与报告 `class_record_not_completed`、`student_feedback_exists`、`stage_report_published`、`stage_report_version_conflict`；提醒 `alert_ignored`，以及 404 `alert_not_active`。HTTP 仍按 400/401/403/404/409/413/500/503 契约处理，未知错误必须回退显示后端 `error.message`。

## 媒体限制

Phase 2–5 私有图片能力已经冻结并发布：

- `POST /api/media/images/` 每次只上传一个文件。请求使用 `multipart/form-data`，字段为 `file`、`purpose`，超级管理员代租户上传时还必须提供 `company_id`。多选图片由前端发起多个独立请求，逐个保留成功或失败结果，不得伪装成一个事务。
- `purpose` 当前支持 `avatar`、`course_template_cover`、`body_assessment`、`student_feedback`；对应上限分别为 1、1、9、9。Phase 10 已启用 `student_feedback` 的业务绑定和继承访问授权。
- 只接受内容和声明 MIME 一致的 JPEG、PNG、WebP；单文件必须大于 0 且不超过 10 MiB。超限返回 413，内容不合法返回 400，存储暂不可用返回 503。
- 上传成功同时生成最长边 512 像素的 JPEG 缩略图，响应返回稳定 `media:...` 引用、原图临时地址、缩略图临时地址和过期时间。
- `GET /api/media/access/?reference=media:...` 在重新校验对象、租户、门店/负责关系和当前媒体状态后签发新地址。临时地址有效期最长 5 分钟；前端只展示响应地址，不解析、拼接或永久保存地址。
- 本地 DEBUG 环境的临时地址由 `/api/media/content/?token=...` 提供；服务器对象存储返回预签名地址。该差异是存储适配器细节，前端不得直接构造 `/api/media/content/`。
- 业务请求只能保存上传端点签发且状态可用的引用。课程模板和体测更新中移除引用，会立即停止签发新地址，并通过两条持久化操作分别删除原图与缩略图。
- `DELETE /api/media/images/?reference=media:...` 只用于当前上传人放弃尚未绑定的成功上传，且等幂。已绑定媒体必须通过所属课程模板、体测或资料更新移除，直接删除返回 409。
- 不得使用 URL 文本框、浏览器本地路径、永久公网 URL 或任意存储键代替上传。通用图片端点不接受视频。
- 课时媒体使用 `POST /api/class-records/{record_id}/media/`，每次且只能上传一个 `file`。接受 JPEG、PNG、WebP、MP4、QuickTime，单文件大于 0 且不超过 10 MiB，每份档案最多 20 项。图片生成 JPEG 缩略图，视频当前不生成缩略图。
- 课时媒体只持久化私有存储键；列表和上传响应中的 `access_url`、`thumbnail_access_url` 最长有效 5 分钟。图片标注只接受 `version=1` 及归一化到 0–1 的 `point`、`line`、`rect`；视频禁止标注。前端可独立更新说明、标注和非负排序值。

## 可以与不可以展示的指标

列表总量必须使用分页信封的 `count`；各状态数量只有在前端读取完全部 `next` 页后才可本地汇总，禁止把当前页 `results` 当成完整集合。`GET /api/attendance/stats/` 还可以真实展示：学员出勤率、迟到次数、请假次数、连续出勤，以及场次预约数、实到数和出勤率。统计只包含已完成且未取消场次；出勤率分子为出勤加迟到，分母为出勤、迟到、缺席、请假，分母为零时返回 `null`。训练规划详情可以原样展示后端 `progress` 中的目标课次、完成课次、封顶进度百分比、平均评分和按周趋势。阶段报告只能展示当前预览响应或已保存快照中的训练次数、出勤率、评分趋势、评估对比、感受分布和评语摘要；平均评分与反馈数可分别从非空评分趋势和分布总数派生，不得跨报告周期另查后覆盖。Phase 11 看板可以原样展示响应中的范围内学员、新增、课程、预约、正式出勤、场地利用、训练师授课/服务学员/评分、会员净消耗和个人训练摘要；各字段口径以“角色看板与智能提醒”一节为准。

不得把会员净消耗宣称为营收，不得宣称提供续费率、教练绩效或阶段效果因果指标。`new_students_by_month` 是学员档案创建趋势；`trainer_ranking` 只是冻结区间授课量排序，不能改名为绩效排名。不得把未完成场次的实时签到进度冒充正式出勤率。

## 当前必须隐藏或标记未开放

- 删除体测记录。
- 创建即启用公司。
- 零费用或免费课程模板。
- 用公网永久 URL 录入模板封面或体测照片。
- 修改权益但不填写变更类型与原因。
- 编辑或删除权益审计记录。
- 候补队列、周期系列整体迁移或批量回滚、训练师代取消预约。
- Phase 8 后端与 47-path OpenAPI 已冻结，T11–T15、ADM33–ADM36 以及 Phase 12 补齐的 S06–S07 均已完成页面、权限、媒体交互与真实浏览器验收，成熟度为 `LIVE-V2`。
- Phase 9 后端与 53-path OpenAPI 已冻结；ADM32、T09–T10、S08 已在隔离 PostgreSQL 生产栈完成规划创建、暂停、恢复、关联完成课时和三角色只读/写边界验收，成熟度为 `LIVE-V2`。
- Phase 10 后端与 60-path OpenAPI 已冻结；T16–T19、ADM37–ADM40、T13 反馈区、S07、S10–S11 已完成唯一反馈、只读收件箱、报告预览/草稿/发布冻结快照及三角色读取的真实浏览器闭环，成熟度为 `LIVE-V2`。
- Phase 11 后端与 65-path OpenAPI 已冻结；G07、ADM01、T01、T20、S01 已完成平台/公司/主门店/训练师/学员范围和三类看板真实浏览器验收，成熟度为 `LIVE-V2`。`course_count` 的页面标签固定为“课程量/区间授课”，不得误称只统计已完成场次。
- Phase 12 后端与 66-path OpenAPI 已冻结；S01–S13 已完成浏览、预约、本人取消、权益释放、自助签到、档案、反馈、规划、报告和个人数据的隔离浏览器闭环，成熟度为 `LIVE-V2`。

## 视觉参考边界

`yoga-app-ui-guide (1).html` 只能作为配色、排版、间距和视觉风格参考，不能作为后端业务与交互契约。它与领域文档或 OpenAPI 冲突时，必须以后两者为准。
