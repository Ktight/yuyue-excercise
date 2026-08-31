# NewYoga Phase 2–12 后端到 UI 输入基线

Status: frozen-phase-2-12
Updated: 2026-08-26
Source task: 后端

## 1. 权威来源

冲突时按以下顺序处理：

1. `docs/domain/系统范围.md`、`业务规则.md`、`数据字典.md`、`权限矩阵.md`、`文档对象.md`。
2. `openapi/backend-v2.json`。
3. `docs/adr/`。
4. `docs/frontend/phase-2-5-backend-contract.md`。
5. `docs/frontend/page-component-map.md`。
6. `yoga-app-ui-guide (1).html` 只负责视觉参考。

## 2. 当前冻结且可调用范围

认证使用 JWT Bearer：访问令牌 30 分钟，刷新令牌 7 天并在刷新时轮换。

基础路径固定为 `/api/`，不包含 `/v2`。例如 `/api/auth/login/`、`/api/users/`、`/api/companies/`；“V2”表示接口契约和产物版本，不表示 URL 前缀。前端严格使用 OpenAPI 字面路径，不自行拼接 `/v2`。

| 对象 | 当前能力 | 查询能力 |
| --- | --- | --- |
| 登录/资料/密码 | 登录、读取/修改本人资料、修改密码、刷新令牌 | 无 |
| 私有图片 | 单文件上传、重新签发访问地址、放弃未绑定引用 | `purpose` 固定四值；访问与删除按 `reference` |
| 账号 | 列表、创建；当前无独立详情端点 | `q`、`role`、`page` |
| 公司 | 列表、创建、详情、修改、删除 | `page`；无搜索/筛选 |
| 门店 | 列表、创建、详情、修改、删除 | `page`；无搜索/筛选 |
| 教室 | 列表、创建、详情、修改、删除 | `page`；无搜索/筛选 |
| 课程模板 | 列表、创建、详情、修改、删除 | `q`、`category`、`status`、`page` |
| 学员 | 列表、创建、详情、修改 | `q`、`home_store_id`、`primary_trainer_id`、`membership_status`、`page` |
| 权益审计 | 按学员只读列表 | `page` |
| 体测 | 按学员列表、创建、详情、修改；不可删除 | `page` |

可增长列表统一采用 `page` 页码、固定每页 20 条和 `{count,next,previous,results}` 信封；前端必须消费完整分页或明确呈现加载更多。没有声明的搜索、筛选和排序能力不得自行添加。

## 3. 当前仍未开放

排课、预约、签到、课时档案/媒体/模板、训练规划、反馈、阶段报告、五角色看板、智能提醒和 Phase 12 学员旅程已经进入 66-path `openapi/backend-v2.json`。ADM01、ADM32、ADM37–ADM40、T01、T09–T10、T16–T20、S01–S13、G07 已完成真实页面与隔离生产栈跨角色浏览器验收，成熟度为 `LIVE-V2`。

- 对应目标页面可以保留在全局页面清单中。
- 当前实现必须隐藏，或显示“暂未开放”。
- 不得使用静态数据、假提交或假成功提前完成流程。

## 4. 账号与数据范围

- 五类角色互斥：`super_admin`、`company_admin`、`store_manager`、`trainer`、`student`。
- 普通租户角色的公司上下文由后端根据登录身份推导，前端不得传任意 `company_id` 扩大范围；`super_admin` 执行租户写操作时必须显式选择目标公司。
- `super_admin` 不绑定公司或门店。
- `company_admin` 必须绑定公司，不绑定主门店。
- `store_manager` 必须绑定公司和主门店。
- `trainer` 必须绑定公司；有主门店时只能在该门店创建学员，无主门店时必须显式选择本公司门店。
- `student` 必须绑定公司和主门店。

## 5. 对象专项规则

### 5.1 公司

- 新公司只能以 `disabled` 创建。
- 创建请求不得传 `active` 或 `status`。
- `registration_slug` 由系统生成，创建后不可修改。
- 启用要求合同当前有效且至少存在一个有效公司管理员。
- 第一次启用后记录 `first_activated_at`。
- 曾启用过的公司不能物理删除。
- 存在未结束场次时不能停用。

### 5.2 门店

- 营业时间必须使用 `weekly_business_hours` JSON。
- 必须完整包含 `mon`–`sun`。
- 每段必须是同日、合法、按时间排序且互不重叠的 `HH:MM` 区间。
- 不得使用自由文本营业时间。
- 只有停用后的门店才允许删除。
- 修改营业时间不能排除已有未结束场次。

### 5.3 教室

- 容量为正整数。
- 不得低于该教室已有未结束场次容量。
- 只有停用后的教室才允许删除。

### 5.4 课程模板

- 默认时长为大于 0 的整数分钟。
- 私教 `private` 默认容量固定为 1；小班课 `small_group` 和团课 `group` 默认容量必须大于 1。
- `count_cost` 与 `stored_value_cost` 都必须为最小值 1 的正整数；`stored_value_cost` 单位为人民币分。
- 封面保存私有媒体引用，不接受永久公网 URL。
- 封面通过 `POST /api/media/images/` 逐张上传，`purpose=course_template_cover`，最多 1 张；上传成功后只把 `media:...` 引用写入模板。
- 有历史引用的模板不能删除；模板必须先停用再尝试删除。

### 5.5 学员与会员权益

- 直接创建学员要求公司合同有效且公司、门店可运营。
- 直接创建必须在一个事务内创建正常学员账号、学员档案、当前权益和 `create` 权益审计；任一步失败全部回滚。
- 普通学员只能编辑性别、出生日期、紧急联系人、训练目标和偏好风格。
- 伤病、健康、禁忌等专业字段只允许授权员工维护。
- 会员状态直接使用后端返回的 `not_started / active / expiring / expired`。
- 权益修改类型只允许 `renew / replace / balance_correction`，并必须提交去空白后非空的 `membership_change_reason`。
- `renew` 只改日期；`replace` 可改会员字段；`balance_correction` 只改余额。次卡余额为次数，储值卡余额为人民币分，月卡/季卡/年卡余额固定为 0。
- 未来预约会限制缩短有效期、降低余额或切换卡型。
- 权益审计只增不改，必须显示原因、操作人、时间和前后快照，无编辑或删除入口。

### 5.6 体测

- 记录必须显示录入账号 `recorder`；录入者只能是本公司管理员或学员当前主要训练师。
- 教练只可编辑自己录入且当前仍由自己负责的记录。
- 不提供删除，DELETE 返回 405。
- 评估日期不得晚于当前日期，同一学员同一日期最多一条；身高和体重大于 0；柔韧与核心力量评分均为 1–10 的整数。
- 照片最多 9 个，只允许 JPEG/PNG/WebP，单文件不超过 10 MiB，保存私有媒体引用。
- 体测照片通过 `POST /api/media/images/` 独立上传，`purpose=body_assessment`；逐张展示成功/失败，业务请求只保存成功引用。

### 5.7 媒体统一限制

- `POST /api/media/images/` 使用 `multipart/form-data`，每个请求只上传 1 个大于 0 且不超过 10 MiB 的 JPEG、PNG 或 WebP；文件声明 MIME 必须与内容一致。
- `purpose` 只允许 `avatar / course_template_cover / body_assessment / student_feedback`，数量上限依次为 1 / 1 / 9 / 9。超级管理员代租户上传必须显式提交目标 `company_id`；其他角色不得用该字段扩大范围。
- 客户端不得提交 `object_id`。上传响应返回稳定 `media:...` 引用、原图地址、最长边 512 像素 JPEG 缩略图地址和过期时间；业务对象只保存稳定引用。
- `GET /api/media/access/?reference=media:...` 重新鉴权并签发最长 5 分钟的原图和缩略图地址。前端不解析、拼接、永久保存，也不直接构造 `/api/media/content/`。
- 多选必须发送多个独立上传请求，逐张保留成功或失败；允许明确的部分成功，不伪装成单一事务。400 表示内容/格式无效，413 表示超限，503 表示存储暂不可用。
- `DELETE /api/media/images/?reference=media:...` 只用于当前上传人等幂放弃尚未绑定的成功引用。已绑定引用必须通过头像、课程模板或体测业务更新移除；直接删除返回 409。
- 绑定只发生在 profile、course-template、assessment 等业务事务中。业务提交失败后，前端可放弃仍未绑定的成功上传；业务提交成功后不得再调用通用删除端点。
- 通用图片端点不接受视频。课时图片/视频必须使用 `/api/class-records/{record_id}/media/`，不得借用通用图片 `purpose`；单项 10 MiB、每档最多 20 项，图片生成缩略图，访问地址最长 5 分钟。

### 5.8 Phase 12 学员旅程

- `GET /api/schedules/?available=true` 服务端筛选已发布、未来、截止时间未过且有余位场次；支持门店、类型和时间范围组合筛选。响应直接包含课程说明/难度/私有封面、训练师头像、本人预约 ID/状态和结构性 `booking_availability/can_book`。
- `GET /api/bookings/` 每项带 nullable `attendance`；签到存在时进一步带 nullable `class_record_id/feedback_id`。只有完成档案才返回 class record ID，反馈入口不得只凭“已签到”显示。
- 学员自助签到固定调用空请求体 `POST /api/bookings/{booking_id}/check-in/`；客户端不能提交或选择考勤状态，服务端按冻结窗口返回 `present/late`，重复调用等幂。
- S06/S07 使用本人 completed 档案和嵌套媒体；S08 只读本人规划；S10/S11 只读本人 published 报告；S12 使用 student dashboard。以上均已真实接入并完成浏览器验收，成熟度为 `LIVE-V2`。

## 6. 写操作与错误

- 未知字段返回 400；请求必须严格使用 OpenAPI 字段。
- 当前无通用幂等键，提交期间必须禁用重复提交。
- 400：字段校验；403：无权限；404：不可见/不存在；405：不支持方法；409：业务或状态冲突。
- 保留后端可操作错误原因，不能统一替换为“操作失败”。
- 更新成功后使用响应或重新查询结果，不执行不可回滚的本地乐观更新。

## 7. Phase 2–5 页面状态

每个真实页面必须覆盖：首次加载、刷新、空数据、字段错误、403、404、409、网络失败、提交中防重复。

专项状态：

- 公司：合同无效、缺公司管理员、首次启用、不可停用/删除。
- 门店/教室：启停状态、未结束场次阻塞、容量冲突。
- 模板：费用最小 1、封面上传/失败/短链失效、历史引用阻塞删除。
- 学员：档案 `active / disabled`；会员 `not_started / active / expiring / expired`；专业字段按角色只读。
- 权益：变更类型、原因、未来预约约束、审计时间线。
- 体测：不可删除、非本人录入只读、逐张上传与部分成功。

## 8. 当前指标限制

- 可以对当前完整列表响应做客户端数量和状态统计。
- `GET /api/dashboard/` 已提供服务器范围化的学员、课程、预约、正式出勤、场地利用、授课/服务学员/评分、会员净消耗和个人训练摘要；日期、零分母和角色 scope 必须原样遵守后端合同。
- 不得把会员净消耗称为营收，不得把授课排序称为教练绩效；不得宣称支持续费率或阶段效果因果指标。
- `GET /api/alerts/` 及 read/ignore/read-all 已开放；G07、三套工作区入口、未读徽标与横幅已经验收，当前成熟度为 `LIVE-V2`。提醒仍必须使用服务端事实，不得以静态数据替代。
