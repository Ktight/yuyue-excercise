# Contract Changelog

## CONTRACT-20260804-16

- Released contract version `2.0.0` as an intentional breaking correction of registration and attendance workflow claims.
- Reduced public registration to verified phone, password, display name and consent version; removed profile claiming, store applications, invitations and trainer-assignment steps from the published API.
- Added explicit attendance states `pending -> checked_in -> present/late` and scoped trainer confirmation; `absent/leave` require a confirmation reason.
- Removed staff-impersonated check-in, batch check-in, mark-leave and attendance-generation endpoints.
- Kept class records trainer-authored as draft/completed resources and student feedback restricted to one immutable response for an owned completed record.

## CONTRACT-20260728-15

- Released contract version `1.10.1` as a backward-compatible security hardening patch.
- Documented stable `429 RATE_LIMITED` responses for refresh, logout, password changes, administrator password resets, bookings and booking cancellations.
- Capped standard and training-plan linked-record page numbers at 1000 to prevent unbounded deep pagination.
- Preserved all existing success payloads, business error codes and frontend field shapes.

## CONTRACT-20260724-13

- Released contract version `1.9.1` as a backward-compatible correctness and readiness patch.
- Added the conditional `company` field required when a super administrator creates a store.
- Aligned implemented operation-level `x-status` values with the existing module `API_READY` declarations.
- Marked the partially implemented system module as `DRAFT / IN_PROGRESS`: health is API-ready while the draft version endpoint remains unavailable.
- Added validation that prevents a module from being marked `API_READY` while one of its published operations is not API-ready.
- Made bundled OpenAPI response ordering deterministic.

## CONTRACT-20260724-12

- Released contract version `1.9.0` for the Phase 11 management dashboard and reminders.
- Published only `/api/dashboards/admin/` for super administrators, company administrators and store managers; trainer and student dashboards are deferred.
- Froze the Asia/Shanghai dashboard snapshot, four management metrics, seven-day zero-filled booking trend and today's schedule summaries.
- Froze reminders as a standard paginated response with `unread_only` filtering before pagination, synchronized category/priority enums and allowlisted internal actions.
- Froze one-way idempotent read/dismiss actions returning the complete updated reminder and 404 hiding for missing, expired and other-user IDs.
- Accepted idempotent per-user state materialization on GET while requiring stable repeated-read semantics and counts.
- Added schema-valid dashboard/reminder examples and promoted dashboards/reminders to `CONTRACT_READY / API_READY` after backend PR #7 and 59 backend tests passed.
- Rebundled `openapi.yaml` exclusively from `contracts/src/**`.

## CONTRACT-20260723-11

- Released contract version `1.8.0` for immutable student feedback and live stage-report previews.
- Froze Feedback IDs, Student User IDs, ClassRecord ownership, completed-record eligibility, one-feedback-per-record uniqueness and stable 404/409 business errors.
- Added `FeedbackFeeling` (`easy / moderate / hard`) to the synchronized enum source of truth.
- Froze feedback visibility for students, teaching trainers, store managers, company administrators and super administrators; feedback modification and deletion are not published.
- Explicitly deferred feedback photos in Phase 10. Responses retain an always-empty read-only array; Base64, arbitrary URLs and media IDs are rejected by the create schema.
- Replaced draft report persistence endpoints with the implemented `GET /api/reports/` live preview, inclusive date inputs, 366-day maximum, future-date rejection and role-scoped visibility.
- Froze completed-session counts, 0–1 attendance ratio, nullable missing-data metrics, rating points, body comparison and deltas, feedback summary, trainer comments, selected overlapping plan and machine-readable empty-data reasons.
- Explicitly deferred report persistence, lifecycle state, export and sharing; no aspirational endpoints are published.
- Added the formal feedback migration, permanent Phase 10 API tests and stable demo feedback/report source data.
- Promoted feedback and reports to `CONTRACT_READY / API_READY` and removed duplicate student-self-service feedback/report placeholders.
- Rebundled `openapi.yaml` exclusively from `contracts/src/**`.

## CONTRACT-20260723-10

- Released contract version `1.7.0` for Phase 9 training plans and class-record linking.
- Replaced the obsolete `name / starts_on / ends_on / stages` candidate with the implemented StudentProfile-based plan, inclusive dates, weekly frequency, goals, focus tags and `active / completed / paused` status model.
- Froze trainer-owned CRUD, company-scoped staff reads, student/status/trainer filters, completion and pause actions, duplicate-active validation and detail-only paginated linked records.
- Froze progress as completed linked records divided by inclusive weeks times weekly frequency, capped at 100 and rounded to two decimals.
- Froze automatic active-plan association when a ClassRecord create request omits `plan`, explicit-null opt-out, plan-relative session numbering and the trainer-owned unlink action.
- Changed ClassRecord response `plan` from a nullable integer to nullable `{id, title, progress}` while retaining the nullable integer as the create-request input.
- Removed unimplemented activate, standalone progress and stage endpoints from the published contract instead of freezing aspirational behavior.
- Promoted training plans to `CONTRACT_READY / API_READY` after migration, API, permission, tenant, progress, contract and regression verification.
- Rebundled `openapi.yaml` exclusively from `contracts/src/**`.

## CONTRACT-20260722-09

- Released contract version `1.6.0` to close frontend/backend Phase 6 discovery and resource-ID alignment items.
- Added student access to `GET /api/schedules/` and schedule detail while freezing server-side tenant, publication, future-time, deadline, active-capacity, membership, time-conflict and previous-booking filters.
- Removed the superseded draft `/api/student/schedules/` placeholder; `/api/schedules/` is the single canonical discovery endpoint used by the frontend adapter.
- Defined `bookings_count` as active reservations only and added explicit `remaining_capacity` to schedule responses.
- Froze every booking and attendance `student_id` covered by Phase 6-7 as an `accounts.User` primary key, never a `StudentProfile` primary key.
- Added repeatable Phase 1-7 demo data for five roles, two tenants, valid/expired/exhausted memberships, schedule and booking states, and all attendance states.
- Restricted the fixed-credential demo-data command to DEBUG environments so it cannot run in production settings.
- Rebundled `openapi.yaml` exclusively from `contracts/src/**`.

## CONTRACT-20260722-08

- Released contract version `1.5.0` for Phase 8 class records, media uploads and reusable class templates.
- Replaced class-record, class-media and class-template draft placeholders with the implemented model, request, response, filter and permission shapes.
- Froze attendance-derived record creation, trainer-owned draft editing, one-way completion and immutable completed records.
- Froze atomic batch creation for every present/late attendance, with common content and per-student rating, notes, tags and homework overrides.
- Froze tenant-scoped media metadata CRUD, 10MB image/video upload, UUID storage paths and local 300x300 thumbnail generation.
- Froze trainer visibility to company-shared and self-owned personal templates, with company-administrator-only template writes.
- Added a formal training initial migration and dedicated Phase 8 example validation mappings.
- Promoted class records, class media and class templates to `CONTRACT_READY / API_READY` after migration, permission, rollback, upload and contract validation passed.
- Rebundled `openapi.yaml` exclusively from `contracts/src/**`.

## CONTRACT-20260722-07

- Released contract version `1.4.0` for Phase 7 attendance and statistics.
- This historical 1.4.0 workflow was superseded by the corrected 2.0.0 student-check-in and trainer-confirmation contract.
- Its staff-operated attendance mutations are no longer published or implemented.
- Froze student self check-in and own-statistics access while retaining company tenant isolation for all records and actions.
- Froze student attendance rate, late/leave counts and consecutive attendance, plus course booking/arrival counts and attendance rate.
- Excluded cancelled bookings and their stale attendance records from course booking and arrival statistics.
- Promoted attendance to `CONTRACT_READY / API_READY` after migration drift, backend tests, permission checks and Phase 7 integration scenarios passed.
- Rebundled `openapi.yaml` exclusively from `contracts/src/**`.

## CONTRACT-20260722-06

- Released contract version `1.3.0` for Phase 6 schedules and bookings.
- Replaced schedule and booking draft placeholders with the implemented date/time, recurrence, nested summary, membership validation and count-card consumption shapes.
- Froze ISO weekday recurrence (`1=Monday` through `7=Sunday`), atomic recurring creation, room/trainer collision responses, and the annotated `bookings_count` list field.
- Froze student self-booking, trainer/manager proxy booking, deadline/capacity/student-time/membership validation, duplicate protection, and count-card decrement/restore behavior.
- Published only implemented routes, including `/api/schedules/{schedule_id}/book/`, `/api/bookings/`, and DELETE cancellation routes; removed unimplemented draft publish/confirm operations.
- Promoted schedules and bookings to `CONTRACT_READY / API_READY` after migration drift, empty-database migration, 32 backend tests, and Phase 6 integration checks passed.
- Rebundled `openapi.yaml` exclusively from `contracts/src/**`.

## CONTRACT-20260722-05

- Released contract version `1.2.0` for frontend Phase 4 / feature 05 Course Templates and frontend Phase 5 / features 06–07 Students and Body Assessments.
- Added `CourseDifficulty` and `MembershipStatus` to the enum source of truth.
- Replaced student/body draft placeholders with dedicated create, update, success, list, membership, eligibility and trend schemas.
- Froze company-only course scope, list filters, private capacity validation, idempotent PATCH status and deferred cover upload.
- Froze tenant/role visibility, membership calculation, sensitive data policy, assessment units, score range, trend null policy, deferred photo upload and admin-only assessment deletion.
- Promoted system health, users, organization, course templates, students and body assessments to `CONTRACT_READY / API_READY` after empty-database migrations, backend tests and three contract validators passed.
- Rebundled `openapi.yaml` exclusively from `contracts/src/**`.

## CONTRACT-20260721-04

- 契约版本提升为 `1.1.0-draft`，冻结 Phase 3 的 Company、Store、Room 和 Phase 4 的 CourseTemplate 数据边界。
- 用资源专用的 Create、Update、Success 和 ListSuccess Schema 替换通用 Draft 占位类型。
- 对齐后端实际字段：公司合同日期、门店营业时间及嵌套场地、场地设施数组、课程容量与封面 URL。
- 冻结 `/api/companies/`、`/api/stores/`、`/api/rooms/`、`/api/course-templates/` 的列表、创建、详情、部分更新和删除操作。
- 按当前权限类标注角色与租户范围；状态启停通过 PATCH `status` 完成，不发布尚未实现的 activate/deactivate 动作。
- 四个模块标记为 `CONTRACT_READY / IN_PROGRESS`：模型、路由和租户查询已实现，但非列表成功响应尚未统一为 `{code, message, data}`，跨租户写入校验仍需补强，通过后方可标记 `API_READY`。

## CONTRACT-20260721-03

- 对齐前端实际读取的环境变量名 `VITE_API_BASE_URL`，明确无 Vite 代理时的本地联调配置。
- 实现并冻结 `POST /api/auth/logout/`，注销时撤销当前用户的 Refresh Token。
- 实现 `POST /api/users/{user_id}/reset-password/`，沿用用户租户隔离与管理员权限。
- Auth 模块提升为 `CONTRACT_READY / API_READY`。
- Users 因真实 Store 归属校验依赖 Phase 3，继续保持 `DRAFT / IN_PROGRESS`。

## CONTRACT-20260721-02

- 契约版本：`1.0.0-draft`
- 发起人：后端与契约负责人
- 原因：按全项目一次性交付任务书建立模块化契约、构建产物、状态和校验工具。
- 影响范围：Phase 1～13、前端功能 00～20 所需后端接口。
- 旧定义：Phase 2 单文件草案、裸成功响应/DRF 分页/旧 Token 字段和重复认证路径。
- 新定义：统一 `code/message/data`、`items/page/page_size/total`、
  `code/message/errors/request_id`、`access_token/refresh_token` 和 `/api/.../` 路径。
- 是否破坏兼容：是。
- 后端完成提交：待用户批准提交后填写。
- 前端完成提交：待联调。
- 计划合入时间：待双方确认。

### 状态说明

- 已实现且测试通过的 Phase 2 operation 单独标记 `x-status: API_READY`。
- auth/users 模块因 logout、重置密码和 Store 归属校验尚未完成，整体仍为 DRAFT/IN_PROGRESS。
- Phase 3～13 路径均为 DRAFT，API 为 NOT_STARTED，不得据此真实联调。
- 未确认候选枚举不写入 `enums.json`，避免把建议误当成冻结事实。

## CONTRACT-20260721-01

- 建立 7 组已确认枚举的唯一事实来源和 Phase 2 初版草案。
## CONTRACT-20260728-12

- Released contract version `1.10.0` for the read-only student self-service surface used by the current frontend adapter.
- Froze self-scoped home, profile archive, completed class-record list/detail and training-plan list/detail responses.
- Removed draft-only duplicate student booking and body-assessment history routes; existing booking APIs remain the source of truth.
- Redacted internal trainer notes and sensitive profile/assessment fields, and explicitly returns unknown body-fat percentage as null rather than inferring health data.
- Promoted student self-service to `CONTRACT_READY / API_READY` after role, own-object, cross-student, draft-record and response-shape tests passed.
