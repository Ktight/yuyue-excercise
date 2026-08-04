# 对象模型、数据库严格性与重复记录审计

> 日期：2026-08-04
> 代码范围：`backend/apps/*/models.py`
> 数据范围：`D:\yuyue\backend\db.sqlite3`（只读）
> 重要限制：本机 PostgreSQL 18.1 已通过 SCRAM 认证和 SQL 版本查询；本文的实际记录数与重复统计仅代表当前旧 SQLite，尚未把该旧数据迁移到 PostgreSQL 项目库。

## 1. 结论

- 代码中共有 22 个领域模型、193 个普通属性、59 个对象关系、9 个具名数据库约束。
- 模型类直接定义的领域方法只有 3 个：`StoreInvitation.clean`、`CourseBooking.can_book`、`StudentProfile.save`。`UserManager` 另有 `create_user` 和 `create_superuser`。整体属于偏贫血模型，大部分业务行为位于 services、serializers 和 views。
- 当前 SQLite 完整性检查为 `ok`，外键违规 0。
- 当前 SQLite 共 45 条领域记录；按已定义业务键检查，重复组 0、重复多余记录 0；排除主键和审计时间后的完全相同记录也为 0。
- 数据库尚未达到“任何写入路径都不能产生不合格对象”的严格程度。正常 API 路径经过 Serializer、权限、事务和领域服务，质量较高；但 raw SQL、管理脚本或直接 ORM `.save()` 仍可能绕过一部分规则。
- 当前 SQLite 未应用最新迁移，不能作为 2.0.0 Schema 的最终验收数据库。
- 本机 PostgreSQL 客户端与服务端均为 18.1，认证 SQL 成功；Redis 5.0.14.1 PING 成功。

## 2. 对象、属性、关系与方法

| 对象 | 主要属性 | 主要关系 | 类内直接方法 | 数据库级保证 |
| --- | --- | --- | --- | --- |
| `accounts.User` | phone、name、role、account_status、consent | company、store、groups、permissions | 无；Manager 提供创建方法 | phone 唯一 |
| `VerificationChallenge` | phone、purpose、code/token digest、expiry、attempts、consumed | 无 | 无 | 索引；无状态组合约束 |
| `StoreInvitation` | code digest、expiry、max/used count、revoked | company、store、created_by | `clean` | code digest 唯一；公司/门店一致性仅 `clean` |
| `StoreApplication` | status、reviewed_at、reason | student、company、store、reviewed_by | 无 | 每个学生至多一个 pending |
| `TrainerAssignment` | started/ended、version | student、trainer、assigned_by | 无 | 每个学生至多一个 active |
| `SecurityAuditEvent` | event_type、outcome、request_id、metadata | actor、company | 无 | 索引；无枚举约束 |
| `Company` | name、联系人、合同日期、status | 无 | 无 | 无名称唯一约束 |
| `Store` | name、address、phone、hours、status | company | 无 | company + name 唯一 |
| `Room` | name、capacity、facilities、status | store | 无 | store + name 唯一 |
| `CourseTemplate` | name、category、duration、capacity、difficulty、status | company | 无 | company + name 唯一；私教容量为 1 |
| `CourseSchedule` | date、start/end、capacity、deadline、mode、status | company、store、room、course、trainer | 无 | 相同开始时间唯一；不防时间段重叠 |
| `CourseBooking` | booking_time、status | company、schedule、student | `can_book` | schedule + student 唯一 |
| `StudentProfile` | phone/name、claim、会员、健康与训练字段 | company、user、home_store、trainer | `save` | user 一对一；余额和归属无 DB Check |
| `BodyAssessment` | date、height/weight、姿态、评分、photos | student | 无 | 评分 validators 仅应用层；同日可重复 |
| `TrainingPlan` | title、dates、frequency、goal、tags、status | company、student、trainer | 无 | 每个学生至多一个 active |
| `ClassRecord` | date、theme、session、动作、笔记、评分、status | company、attendance、schedule、student、trainer、store、plan | 无 | attendance 一对一；多方归属无复合约束 |
| `UploadedMediaAsset` | media_type、storage_name、URLs | company、uploader | 无 | storage_name、file_url 唯一 |
| `ClassMedia` | type、URLs、caption、annotations、sort | class_record、upload_asset | 无 | upload_asset 一对一；URL 不唯一 |
| `ClassTemplate` | name、scope、pose、notes、active | company、trainer、course_template | 无 | 无名称/范围唯一约束 |
| `Attendance` | check_in、status、confirmed_at、note | company、booking、schedule、student、checked_by、confirmed_by | 无 | booking 一对一；状态和多方归属无 DB Check |
| `StudentFeedback` | feeling、note、comment、photos | company、class_record、student | 无 | class_record 一对一；student/record 一致性仅服务层 |
| `ReminderState` | source_key、read/dismissed | user | 无 | user + source_key 唯一 |

## 3. 当前 SQLite 实际对象数

| 表 | 记录数 |
| --- | ---: |
| `accounts_user` | 9 |
| `companies` | 2 |
| `companies_store` | 2 |
| `companies_room` | 1 |
| `course_templates` | 1 |
| `course_schedules` | 9 |
| `course_bookings` | 6 |
| `student_profiles` | 4 |
| `body_assessments` | 2 |
| `training_plans` | 1 |
| `attendances` | 4 |
| `class_records` | 2 |
| `student_feedbacks` | 2 |
| `class_media` | 0 |
| `class_templates` | 0 |
| **合计** | **45** |

## 4. 重复记录结果

以下业务键均为 0 个重复组、0 条多余记录：

- 用户手机号。
- 公司名称、公司联系电话。
- 公司 + 门店名称、门店 + 教室名称。
- 公司 + 课程模板名称。
- 教室 + 日期 + 开始时间。
- 教练 + 日期 + 开始时间。
- 排课 + 学员预约。
- StudentProfile 对应 User。
- 学员 + 体测日期。
- 学员 + 训练计划状态。
- Attendance 对应 Booking。
- ClassRecord 对应 Attendance。
- 排课 + 学员 + 课堂日期。
- Feedback 对应 ClassRecord。

排除 `id`、密码、创建/更新时间等技术字段后，没有发现完全相同的重复业务行。

`phone_normalized` 无法在当前 SQLite 统计，因为对应最新会员迁移尚未应用；PostgreSQL 项目库迁移完成后必须重新检查。

## 5. 为什么还不能称为严格数据库

1. Django `choices` 主要是应用层校验，不会自动生成所有状态值的 PostgreSQL CheckConstraint。
2. `MinValueValidator`、`MaxValueValidator` 在直接 `.save()` 或 raw SQL 时可被绕过，例如会员余额、体测评分、课堂完成评分。
3. 考勤的 booking、schedule、student、company 必须属于同一业务链，但数据库没有复合外键或触发器保证。
4. 课堂记录同时关联 attendance、schedule、student、trainer、store、company，当前一致性主要依赖服务层。
5. 排课唯一约束只防相同开始时间，不能防止 `10:00-11:00` 与 `10:30-11:30` 重叠。
6. 会员余额没有 `>= 0` CheckConstraint，也没有不可变权益流水作为最终事实源。
7. JSONField 只保证是 JSON，不保证动作、照片、标注等内部结构满足业务 Schema。
8. 当前本地数据库落后于最新迁移，尚未具备注册、确认考勤、对象存储等完整列和约束。

## 6. 建议的数据库严格化顺序

### P0

- 在 PostgreSQL 18 应用全部迁移后重跑对象数、外键、空值、枚举和重复审计。
- 为会员余额、课程/排课容量、日期顺序、评分范围、邀请使用次数添加 CheckConstraint。
- 为 Attendance、ClassRecord、Feedback 增加集中一致性写服务和迁移前脏数据扫描。
- 使用 PostgreSQL `ExclusionConstraint` 防止教室和教练时间段重叠。

### P1

- 为所有关键状态字段增加数据库 CheckConstraint。
- 建立会员不可变流水，禁止直接把余额作为唯一事实。
- 为关键 JSONField 增加版本化 Schema 校验。
- 为管理员补签、更正和课堂记录修订建立不可变事件/版本对象。

## 7. 下一次合格判定条件

只有同时满足以下条件，才可以回答“每个生成对象合格”：

1. PostgreSQL 18 认证连接成功，全部迁移应用完成。
2. 迁移前重复与脏数据扫描为 0，或有已审计修复记录。
3. API、ORM 直接写、管理命令和 raw SQL 负向测试均无法写入非法状态或跨租户关系。
4. 并发预约、签到确认、反馈和会员扣次在 PostgreSQL 下通过。
5. CI 对上述数据库约束和集成测试形成持续门禁。
