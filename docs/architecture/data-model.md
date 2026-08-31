# Django 数据模型与约束设计

> V2 更新（2026-08-25）：以下 V1 章节保留用于兼容迁移。新增实现以
> `Company → Store → Room`、`StudentProfile → MembershipEntitlement` 和
> `CourseTemplate → CourseSchedule → Booking → Attendance` 为主链。`UserAccount.platform_role`
> 是 V2 唯一授权角色，取值为 `super_admin`、`company_admin`、`store_manager`、`trainer`、
> `student`；旧 `Role/AccountRole` 仅供 V1 接口过渡读取，不得用于新增 V2 授权。迁移后仍由
> V1 流程创建的账号其 `platform_role` 暂为空，V2 命令一律拒绝，避免错误继承超级管理员权限。

## V2 核心实现边界

| 应用 | V2 模型 | 一致性边界 |
|---|---|---|
| `venues` | `Company`、`Store`、`Room` | 公司是租户边界；门店同公司唯一；教室同门店唯一且容量为正数 |
| `accounts` | `UserAccount.platform_role/company/primary_store` | 一个非空平台角色；超级管理员无租户；其他账号具有公司范围；门店经理必须有主门店 |
| `people` | `StudentProfile`、`MembershipEntitlement` | 学员账号一对一；权益一对一；公司、门店、训练师归属由命令和模型校验 |
| `scheduling` | `CourseTemplate`、`CourseSchedule`、`Booking`、`Attendance` | 场次保存模板快照；同场次同学员唯一预约；一预约唯一签到；状态与取消/预占/扣减字段由检查约束保护 |

V1 `Venue`、`Member`、`Course` 和 `CourseParticipant` 暂不删除。V1 学员取消时只取消自己的
`CourseParticipant`，只有管理端取消才改变整个 `Course`，并批量取消仍有效的参与关系。
迁移 `accounts.0003_v2_identity_scope` 会为旧训练师和学员建立 `Legacy V1` 公司/门店范围，
保证旧数据进入 V2 后不会成为无租户业务数据。

## 目的与建模约定

本文把领域对象映射为 Django 模型，并明确事实所有权、数据库约束、删除行为、索引意图和迁移依赖。模型仍遵守五个持久化应用的边界；`application` 与 `interfaces/api` 不持有模型。

通用实现约定如下：

- 主键统一使用 Django `BigAutoField`，由数据库生成且全表唯一。
- Django 开启时区支持；所有日期时间使用 aware datetime，业务展示时区为 `Asia/Shanghai`。
- 核心对象保存 `created_at = DateTimeField(auto_now_add=True)` 与 `updated_at = DateTimeField(auto_now=True)`。训练记录媒体的 `uploaded_at` 是其唯一创建时间事实，不再另存同义的 `created_at`。
- 状态和类型使用 `TextChoices`，同时增加数据库 `CheckConstraint`；`choices` 只负责 Python/表单校验，不能替代数据库约束。
- 可选文本统一保存为空字符串而不是 `NULL`；可选关系和日期时间使用 `NULL`。
- 模型不通过 `save()` override、signal 或跨应用查询实现业务流程。跨对象写入均由 `application/commands` 在事务中协调。
- 下文的字符串长度是 V1 数据库实现上限，不新增格式类业务规则；手机号、联系方式、文件类型等格式校验仍由后续输入校验设计决定。

## 事实所有权总览

| 应用 | 模型 | 唯一持有的事实 |
|---|---|---|
| `accounts` | `UserAccount`、`Role`、`AccountRole` | 登录账号、账号状态、角色字典、账号角色集合 |
| `people` | `Coach`、`Member` | 教练档案、会员档案、会员当前教练、当前训练资料 |
| `venues` | `Venue` | 场馆资料与运营状态 |
| `scheduling` | `Course` | 课程安排、课程取消信息 |
| `training` | V1/V2 `TrainingPlan`、`TrainingRecord`/`ClassRecord`、媒体与课时模板 | 兼容旧规划/档案，并承载 V2 历史规划、一人一课一档、私有媒体元数据与模板 |
| `feedback` | `StudentFeedback`、`StageReport` | 一课一份学员反馈，以及不可覆盖的草稿/已发布阶段报告快照 |
| `analytics` | `AlertReceipt` | 看板与提醒均实时派生；只持久化账号对稳定提醒键的已读/已忽略回执 |

以下事实不持久化：课程的待上课/进行中/已结束展示状态、教练/会员/场馆的空闲或占用状态、教练会员分配历史、训练规划内容的逐次修订版本、媒体物理文件内容。V2 暂停和完成的规划行本身会作为业务历史保留；未保存的是每次字段修改的版本快照。

## `accounts` 应用

### `UserAccount`

自定义认证模型基于 `AbstractBaseUser` 与 `PermissionsMixin`，并在首次迁移前配置 `AUTH_USER_MODEL`。业务登录名是手机号。

| 字段 | Django 类型 | 说明 |
|---|---|---|
| `id` | `BigAutoField(primary_key=True)` | 账号 ID |
| `mobile` | `CharField(max_length=32, unique=True)` | 登录手机号；保存规范化后的值，唯一索引由 `unique` 提供 |
| `password` | `AbstractBaseUser` 字段 | Django 密码哈希，不另建凭证表 |
| `status` | `CharField(max_length=16, choices=...)` | `active`、`disabled` |
| `last_login` | `AbstractBaseUser` 字段 | Django 认证支持数据 |
| `created_at`、`updated_at` | 日期时间 | 通用时间戳 |

`status` 是账号启停的唯一持久化事实。认证所需的 `is_active` 由 `status == active` 派生，不再保存第二个可冲突的布尔字段。老板角色与 Django 的 `is_superuser` 不是同一概念；业务授权只读取 `AccountRole`。

数据库约束：

- `accounts_user_mobile_uniq`：由 `mobile.unique` 实现精确值唯一。
- `accounts_user_status_valid`：`status IN ('active', 'disabled')`。

删除策略：业务层不提供账号删除命令。`AccountRole.account` 使用 `PROTECT`，且正常业务保证账号至少一个角色，因此 ORM 硬删除会被阻止；历史课程取消人和媒体上传人也以 `PROTECT` 阻止删除。数据库无法单靠行内约束保证“账号始终至少一个角色”，该不变量仍由加锁的账号命令维护。

### `Role`

| 字段 | Django 类型 | 说明 |
|---|---|---|
| `id` | `BigAutoField(primary_key=True)` | 角色 ID |
| `code` | `CharField(max_length=16, unique=True)` | `owner`、`coach`、`member` |

数据库约束：

- `accounts_role_code_uniq`：由 `code.unique` 实现。
- `accounts_role_code_valid`：`code IN ('owner', 'coach', 'member')`。

三个角色由数据迁移创建。`AccountRole.role` 使用 `PROTECT`，业务接口不提供角色增删改。

### `AccountRole`

| 字段 | Django 类型 | 说明 |
|---|---|---|
| `id` | `BigAutoField(primary_key=True)` | 关系 ID，便于锁定和管理 |
| `account` | `ForeignKey(UserAccount, on_delete=PROTECT)` | 所属账号 |
| `role` | `ForeignKey(Role, on_delete=PROTECT)` | 所属角色 |
| `created_at` | `DateTimeField(auto_now_add=True)` | 关系建立时间；不代表角色历史审计 |

数据库约束：

- `accounts_account_role_uniq`：`UniqueConstraint(account, role)`。

数据库不能通过当前三张表的普通检查约束保证允许的角色组合、至少一个角色、档案绑定前置条件或至少一个正常老板。这些规则由 `application/commands/accounts.py` 按既定锁顺序保证。

## `people` 应用

### `Coach`

| 字段 | Django 类型 | 说明 |
|---|---|---|
| `id` | `BigAutoField(primary_key=True)` | 教练 ID |
| `account` | `OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=PROTECT)` | 可选账号绑定；数据库唯一 |
| `name` | `CharField(max_length=100)` | 姓名 |
| `avatar` | `CharField(max_length=1024, blank=True, default='')` | 文件地址或存储键 |
| `contact` | `CharField(max_length=100, blank=True, default='')` | 联系方式 |
| `bio` | `TextField(blank=True, default='')` | 简介 |
| `status` | `CharField(max_length=16, choices=...)` | `active`、`disabled` |
| `created_at`、`updated_at` | 日期时间 | 通用时间戳 |

数据库约束：`people_coach_status_valid` 限定状态值。`account` 的唯一性保证一个账号最多绑定一个教练档案；账号是否具有教练角色由账号命令在服务层保证。

删除策略：不提供教练硬删除；账号绑定使用 `PROTECT`，课程和会员当前教练反向关系也使用 `PROTECT`。解除账号绑定和停用是显式命令，不通过删除产生。

索引意图：状态用于后台筛选，可建立 `Index(fields=['status'], name='people_coach_status_idx')`；是否保留该低基数索引由 PostgreSQL 查询计划验证。

### `Member`

| 字段 | Django 类型 | 说明 |
|---|---|---|
| `id` | `BigAutoField(primary_key=True)` | 会员 ID |
| `account` | `OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=PROTECT)` | 可选账号绑定；数据库唯一 |
| `current_coach` | `ForeignKey(Coach, null=True, blank=True, on_delete=PROTECT, related_name='current_members')` | 当前教练；不保存分配历史 |
| `name` | `CharField(max_length=100)` | 姓名 |
| `avatar` | `CharField(max_length=1024, blank=True, default='')` | 文件地址或存储键 |
| `contact` | `CharField(max_length=100, blank=True, default='')` | 联系方式 |
| `training_goal` | `TextField(blank=True, default='')` | 训练目标 |
| `current_condition` | `TextField(blank=True, default='')` | 当前情况 |
| `precautions` | `TextField(blank=True, default='')` | 注意事项 |
| `status` | `CharField(max_length=16, choices=...)` | `active`、`disabled` |
| `created_at`、`updated_at` | 日期时间 | 通用时间戳 |

数据库约束：`people_member_status_valid` 限定状态值。`current_coach` 可空表达未分配；同一教练对应多名会员由普通外键表达。

删除策略：不提供会员硬删除；账号和当前教练均使用 `PROTECT`。解除当前教练必须显式将字段置空并经过课程检查，不能依赖级联或 `SET_NULL` 隐式改变业务事实。

索引意图：

- `Index(fields=['current_coach', 'status'], name='people_member_coach_status_idx')` 支持教练查询当前会员。
- `account` 的一对一唯一索引和 `current_coach` 的外键索引由 Django 创建，不重复声明同义单列索引。

## `venues` 应用

### `Venue`

| 字段 | Django 类型 | 说明 |
|---|---|---|
| `id` | `BigAutoField(primary_key=True)` | 场馆 ID |
| `name` | `CharField(max_length=200)` | 名称；V1 不假设名称唯一 |
| `address` | `CharField(max_length=500)` | 地址 |
| `location_info` | `CharField(max_length=500, blank=True, default='')` | 地图或导航信息 |
| `contact` | `CharField(max_length=100, blank=True, default='')` | 联系方式 |
| `status` | `CharField(max_length=16, choices=...)` | `active`、`disabled` |
| `created_at`、`updated_at` | 日期时间 | 通用时间戳 |

数据库约束：`venues_venue_status_valid` 限定状态值。删除策略为不提供硬删除；历史课程以 `PROTECT` 阻止删除。

索引意图：后台主要按状态筛选，可建立 `Index(fields=['status'], name='venues_venue_status_idx')`，并以 PostgreSQL 查询计划决定是否保留。

## `scheduling` 应用

### `Course`

| 字段 | Django 类型 | 说明 |
|---|---|---|
| `id` | `BigAutoField(primary_key=True)` | 课程 ID |
| `coach` | `ForeignKey(people.Coach, on_delete=PROTECT)` | 课程教练 |
| `member` | `ForeignKey(people.Member, on_delete=PROTECT)` | 课程会员 |
| `venue` | `ForeignKey(venues.Venue, on_delete=PROTECT)` | 课程场馆 |
| `starts_at` | `DateTimeField()` | 左闭右开时间段起点 |
| `ends_at` | `DateTimeField()` | 左闭右开时间段终点 |
| `schedule_status` | `CharField(max_length=16, choices=...)` | `scheduled`、`cancelled` |
| `cancelled_at` | `DateTimeField(null=True, blank=True)` | 取消时间 |
| `cancelled_by` | `ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=PROTECT)` | 取消人账号 |
| `cancellation_reason` | `TextField(blank=True, default='')` | 取消原因 |
| `created_at`、`updated_at` | 日期时间 | 通用时间戳 |

数据库约束：

- `scheduling_course_time_order`：`starts_at < ends_at`。
- `scheduling_course_status_valid`：`schedule_status IN ('scheduled', 'cancelled')`。
- `scheduling_course_cancel_fields`：仅允许以下两种组合：
  - `scheduled` 且 `cancelled_at IS NULL`、`cancelled_by IS NULL`、`cancellation_reason = ''`；
  - `cancelled` 且 `cancelled_at IS NOT NULL`、`cancelled_by IS NOT NULL`，取消原因可为空字符串。

已取消不得恢复、创建时间不得早于当前时间、只有待上课且无训练记录才可修改或取消，都依赖旧状态、当前时间或其他行，必须由课程命令在锁内保证，不能由行内检查约束完整表达。

删除策略：课程不提供硬删除。教练、会员、场馆和取消人全部使用 `PROTECT`，保证历史关系不因关联对象停用或误删而消失。

索引意图：

- `Index(fields=['coach', 'schedule_status', 'starts_at'], name='sched_course_coach_time_idx')`
- `Index(fields=['member', 'schedule_status', 'starts_at'], name='sched_course_member_time_idx')`
- `Index(fields=['venue', 'schedule_status', 'starts_at'], name='sched_course_venue_time_idx')`
- `Index(fields=['member', '-starts_at'], name='sched_course_member_hist_idx')` 支持会员课程时间线；教练和场馆历史索引只有在真实查询计划需要时再增加。

前三个索引用于把正常课程的时间冲突候选集收窄到单个资源和起始时间范围；`ends_at > 新开始时间` 仍需过滤，不能把索引描述为排他性保证。时间重叠规则不保存额外占用记录，也不增加重复的可用性表。

## `training` 应用

### Legacy V1 `TrainingPlan`

| 字段 | Django 类型 | 说明 |
|---|---|---|
| `id` | `BigAutoField(primary_key=True)` | 规划 ID |
| `member` | `OneToOneField(people.Member, on_delete=PROTECT, related_name='training_plan')` | 一名会员最多一份当前规划 |
| `content` | `TextField()` | 规划内容 |
| `created_at`、`updated_at` | 日期时间 | `updated_at` 是领域中的规划更新时间 |

`member` 的一对一唯一约束是并发创建的最终数据库防线。应用命令捕获该约束冲突并转换为稳定业务错误。规划不提供删除；会员关系使用 `PROTECT`。

以上是兼容旧 `/api/training-plans/{member_id}/` 会话接口的 V1 形态，不是 V2 规划合同。共享表通过 `model_version=legacy/v2` 和形态检查约束隔离两套字段，V2 查询必须显式过滤 `model_version=v2`。

### V2 `TrainingPlan`

V2 行使用 `company`、`student`、`trainer`、`title`、`start_date`、`end_date`、`target_frequency_per_week`、`goal_description`、`focus_tags`、`status` 和 `next_session_number`；`member` 为空。状态为 `active/paused/completed`，同一 `StudentProfile` 最多一份 `active`，由条件唯一约束 `training_plan_one_active_student` 保证。

一个学员可以保留多份已暂停或已完成历史规划。`ClassRecord.plan` 可空；有关联时必须同公司、同学员且规划日期覆盖 `class_date`，`session_number` 与规划组成条件唯一键。序号从锁定规划的 `next_session_number` 分配并只增不减，解除关联不会回收。

### `TrainingRecord`

| 字段 | Django 类型 | 说明 |
|---|---|---|
| `id` | `BigAutoField(primary_key=True)` | 记录 ID |
| `course` | `OneToOneField(scheduling.Course, on_delete=PROTECT, related_name='training_record')` | 一课最多一档 |
| `action_teaching` | `TextField(blank=True, default='')` | 动作教学 |
| `exercise_rationale` | `TextField(blank=True, default='')` | 运动思路 |
| `diet_guidance` | `TextField(blank=True, default='')` | 饮食指导 |
| `completion_notes` | `TextField(blank=True, default='')` | 完成或掌握情况 |
| `follow_up_advice` | `TextField(blank=True, default='')` | 后续建议 |
| `created_at`、`updated_at` | 日期时间 | 通用时间戳 |

数据库约束：

- `course` 的一对一唯一约束保证一课一档。
- `training_record_content_present`：`action_teaching != '' OR exercise_rationale != '' OR diet_guidance != ''`。

输入层必须先去除仅由空白字符组成的值；普通跨数据库检查约束不能可靠地把所有 Unicode 空白字符串视为“未填写”。课程已开始、未取消、操作者是课程教练且账号/档案正常等规则由训练命令在锁内保证。

记录不提供删除，课程关系使用 `PROTECT`。

### `TrainingRecordMedia`

| 字段 | Django 类型 | 说明 |
|---|---|---|
| `id` | `BigAutoField(primary_key=True)` | 媒体 ID |
| `record` | `ForeignKey(TrainingRecord, on_delete=PROTECT, related_name='media_items')` | 所属训练记录 |
| `media_type` | `CharField(max_length=16, choices=...)` | `image`、`video` |
| `storage_key` | `CharField(max_length=1024)` | 文件地址或存储键；不保存文件内容 |
| `original_filename` | `CharField(max_length=255)` | 原始文件名 |
| `file_size` | `BigIntegerField()` | 字节数 |
| `uploaded_by` | `ForeignKey(settings.AUTH_USER_MODEL, on_delete=PROTECT)` | 上传人账号 |
| `uploaded_at` | `DateTimeField(auto_now_add=True)` | 唯一上传/创建时间事实 |
| `updated_at` | `DateTimeField(auto_now=True)` | 排序或元数据更新时间 |
| `sort_order` | `PositiveBigIntegerField(default=0)` | 非负排序值 |

数据库约束：

- `training_media_type_valid`：`media_type IN ('image', 'video')`。
- `training_media_size_nonnegative`：`file_size >= 0`。
- `training_media_order_nonnegative`：`sort_order >= 0`。即使 Django 字段校验已限制正数，仍显式保护直接数据库写入。

不对 `(record, sort_order)` 增加唯一约束，因为业务只要求排序而未要求连续或无重复；稳定展示顺序为 `sort_order, uploaded_at, id`。`Index(fields=['record', 'sort_order', 'uploaded_at'], name='training_media_order_idx')` 支持按记录读取媒体。

媒体行允许通过媒体管理命令删除；所属记录和上传人使用 `PROTECT`。数据库删除与物理文件删除不是同一事务，命令按媒体设计约定在提交后调用存储端口；本模型只保存一份文件定位事实。

## `feedback` 应用

`StudentFeedback` 以 `class_record` 一对一保证每份已完成 V2 课时档案最多一份反馈，冗余保存同公司的 `student` 便于租户查询；跨对象一致性由反馈命令在公司、场次、学员、签到和档案锁内重校验。照片字段只保存最多 9 个已绑定 `student_feedback` 私有媒体引用，移除引用创建持久化清理操作，模型不保存永久访问 URL。

`StageReport` 保存公司、学员、生成人、单调版本、日期范围、聚合快照、训练师报告评语、下阶段建议和 `draft/published` 状态。`(student, version)` 唯一，日期和发布字段形态受数据库约束保护。发布时重新聚合并同时写入快照和 `published_at`；已发布行没有修改、刷新、撤回或删除命令。

报告快照包含固定 schema 版本、生成时间、周期、已完成课时数、完成场次四状态出勤与出勤率、1–5 分趋势、期初/期末评估、反馈感受分布、课时训练师评语和学员反馈摘要。评估照片只保存稳定引用；临时授权 URL 永不进入快照。

## `analytics` 应用

经营、门店、训练师和学员看板都是从学员、排课、预约、签到、权益变更、训练规划和课时档案实时计算的读模型，不建立可变聚合表。统计区间统一使用 Asia/Shanghai 左闭右开时间边界，权限范围在查询源头按平台、公司、主门店、训练师或学员本人收窄。

`AlertReceipt` 只保存 `account`、稳定 `alert_key`、`read/ignored` 状态和处置时间，不复制提醒正文、严重级别或跳转链接。`(account, alert_key)` 唯一；状态受数据库检查约束，稳定键格式由模型和处置命令验证。提醒事实消失后列表实时消失，但历史回执继续保留；新业务触发窗口生成新键，不继承旧回执。

## 数据库可保证与服务层必须保证的边界

### 数据库约束负责

- 单行状态/类型枚举、非负文件大小和排序、课程开始早于结束。
- 课程状态与取消字段的合法组合。
- 账号手机号、角色编码、账号角色组合的唯一性。
- 一个账号最多绑定一个教练档案和一个会员档案。
- Legacy V1 一名会员最多一份文本规划；V2 一名学员最多一份进行中规划，但可保留暂停/完成历史；一节 V1 课程最多一份旧训练记录。
- 训练记录三类教学内容至少一个非空字符串。
- 通过外键与 `PROTECT` 保留历史关联，阻止被引用对象硬删除。

### `application` 命令负责

- 账号角色允许组合、至少一个角色、档案绑定前置条件、最后一个正常老板保护。
- 会员当前教练变更时的权限、状态、原归属和未结束课程检查。
- 创建或修改课程时的当前时间、对象状态、会员归属、时间重叠与排除自身。
- 已取消课程不可恢复，以及课程仅在待上课且无记录时可修改/取消的状态迁移。
- 训练规划、训练记录和媒体的操作者权限、账号/档案/课程状态及课程开始时间。
- 手机号等输入的规范化、文本 trim、媒体格式/数量/大小上限；其中尚未由业务基线确定的限制不得由模型擅自补充。
- 所有依赖其他行当前状态或“不存在”事实的规则；命令在同一事务内按固定顺序锁定、校验和保存，并把 `IntegrityError` 转换为稳定应用错误。

## SQLite 与 PostgreSQL 的能力边界

两种数据库都执行本设计中的普通唯一约束、外键和检查约束，因此 SQLite 可覆盖字段映射、普通状态规则和大多数用例测试。但以下差异决定了它不能作为并发正确性的验收环境：

- PostgreSQL 的 `SELECT ... FOR UPDATE` 提供真正的行级锁；SQLite 不提供等价的行锁语义，Django 在 SQLite 上的 `select_for_update()` 不能证明并发写入已串行化。
- PostgreSQL 可通过锁定账号、课程、教练、会员和场馆，把“先查无冲突再写入”置于可靠事务序列中；SQLite 的数据库级写锁和时序不同，无法代表生产环境的排课竞争。
- 两者都会在唯一约束竞争时拒绝重复训练规划或训练记录，但异常时机、锁等待和事务恢复行为不同；错误转换和竞争场景必须在 PostgreSQL 集成测试中验证。
- PostgreSQL 可使用范围类型和 exclusion constraint 表达单一资源的时间排斥，SQLite 没有等价能力。V1 为保持同一模型集合且不重复保存占用事实，不引入 PostgreSQL 专属排斥约束，而采用“锁定资源行 + 查询正常重叠课程 + 写入”的应用命令方案，并在 PostgreSQL 专项测试中验证。
- PostgreSQL 原生保存带时区时间；SQLite 由 Django 适配层保存和恢复。代码必须始终使用 aware datetime，不能依赖数据库会话本地时区或裸字符串比较。

因此，SQLite 测试通过只表示普通逻辑可用；排课重叠、最后老板、训练规划唯一竞争、取消课程与创建训练记录竞争等验收结论必须来自 PostgreSQL。

## 迁移顺序

迁移按外键依赖拆分，避免应用间循环：

1. `accounts.0001_initial`：创建自定义 `UserAccount`、`Role`、`AccountRole` 及约束；项目从第一次 `migrate` 前即设置 `AUTH_USER_MODEL`。
2. `accounts.0002_seed_roles`：幂等创建 `owner`、`coach`、`member` 三个固定角色；反向迁移只删除未被引用的种子记录。
3. `people.0001_initial`：依赖 `migrations.swappable_dependency(settings.AUTH_USER_MODEL)`，创建 `Coach`、`Member`。
4. `venues.0001_initial`：创建 `Venue`；与第 3 步无数据依赖，但编号顺序用于说明部署执行意图。
5. `scheduling.0001_initial`：依赖 `accounts` 的用户初始迁移、`people.0001_initial` 和 `venues.0001_initial`，创建 `Course`、检查约束和时间查询索引。
6. `training.0001_initial`：依赖 `accounts` 的用户初始迁移、`people.0001_initial` 和 `scheduling.0001_initial`，创建 `TrainingPlan`、`TrainingRecord`、`TrainingRecordMedia` 及约束和索引。
7. `training.0008_alter_trainingplan_options_trainingplan_company_and_more`：在保留 legacy 行的前提下把共享表改名为 `training_plans`，增加 V2 规划字段、索引、形态/日期检查与条件唯一 active 约束；依赖 V2 学员、账号和公司迁移。
8. `feedback.0001_initial`：依赖 `training.0008`、V2 学员、账号与公司迁移，创建学员反馈和阶段报告、状态/日期/发布形态约束、单份反馈唯一键及报告版本唯一键。
9. `analytics.0001_initial`：依赖账号迁移，创建提醒回执、账号与提醒键唯一约束、处置状态检查和账号状态时间索引；不创建看板聚合或提醒正文表。

首版不存在旧业务数据迁移。若实际骨架已经产生迁移文件，实施时必须保持上述依赖关系和自定义用户首迁移原则，不能通过跨应用直接导入模型来绕开历史模型或迁移依赖。
