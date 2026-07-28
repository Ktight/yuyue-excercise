# Phase 12 及全项目后端缺口交接

## 1. 使用范围与核对基线

本文用于前端与后端协作者对齐“当前确实缺失”“已有草案但未实现”“已有实现但尚未真实联调”三种状态。

- 核对日期：2026-07-28
- 契约版本：`1.9.1`
- 本地前端分支：`fix/commercial-readiness-audit`
- GitHub 仓库：`Ktight/yuyue-excercise`
- GitHub 最新 `origin/main`：`4bd342e`（Merge pull request #11）
- GitHub 实时复核：2026-07-28 已通过 `git fetch origin` 和 GitHub API 同时确认提交 SHA 为 `4bd342e8f09b57dd2b31c0b4286b66267dc5dc0c`。

唯一事实来源仍是 `contracts/src/**`、生成后的 `contracts/openapi.yaml` 与 `contracts/status.json`。前端不会把本文当作新的接口契约。

## 2. 结论摘要

`contracts/status.json` 当前明确写明：

- Auth、Users、Companies、Stores、Rooms、Course Templates、Students、Body Assessments、Schedules、Bookings、Attendance、Class Records、Class Media、Class Templates、Training Plans、Feedback、Reports、Dashboards、Reminders：`CONTRACT_READY / API_READY`。
- System：`DRAFT / IN_PROGRESS`。
- Student Self Service：`DRAFT / NOT_STARTED`。

因此目前真正阻塞 Phase 12 真实联调的主要后端缺口，是学员自助模块，而不是通用课程、预约、考勤、反馈或报告预览。

## 3. A 类：契约已有草案，但 GitHub 后端未找到实现

以下路径存在于 `contracts/src/paths/student-self-service.yaml`，全部标记 `x-status: DRAFT`；GitHub 最新 `origin/main` 中未找到 `/api/student/` URL include、URL pattern 或对应 View：

| 编号 | 方法与路径 | 当前契约 | GitHub 后端 | 前端现状 | 后端交付要求 |
|---|---|---|---|---|---|
| BE-P12-01 | `GET /api/student/home/` | DRAFT / DraftListSuccessResponse | 未找到 | 聚合首页、稳定 ViewModel、适配器保护和 MSW 已完成 | 冻结专用 Schema；定义下一节课、统计、活跃计划、最近记录、空状态和 Asia/Shanghai 时间口径 |
| BE-P12-02 | `GET /api/student/bookings/` | DRAFT | 未找到 | “我的日程”当前复用正式 `/api/bookings/` | 决定是否保留专用端点；若保留，冻结分页、筛选、排序及 Booking 摘要 Schema |
| BE-P12-03 | `POST /api/student/bookings/` | DRAFT / DraftWriteRequest | 未找到 | 学员预约当前复用正式 `/api/schedules/{id}/book/` | 决定是否删除重复草案；若保留，明确与正式自助预约端点的唯一关系和幂等语义 |
| BE-P12-04 | `POST /api/student/bookings/{booking_id}/cancel/` | DRAFT / DraftWriteRequest | 未找到 | 学员取消当前复用正式 `DELETE /api/bookings/{id}/cancel/` | 统一 HTTP 方法、权益返还、截止时间和重复取消结果；避免同时保留两套语义 |
| BE-P12-05 | `GET /api/student/profile/` | DRAFT / DraftListSuccessResponse | 未找到 | 完整档案 UI、适配器和 MSW 已完成 | 冻结身份、门店、主教练、会员单位、目标、最近体测、敏感字段和空值语义 |
| BE-P12-06 | `GET /api/student/body-assessments/` | DRAFT | 未找到 | 当前档案只显示最近评估摘要 | 决定是否交付学员专用历史；明确本人权限、隐私字段、排序、照片可见性和分页 |
| BE-P12-07 | `GET /api/student/class-records/` | DRAFT | 未找到 | 历史列表、日期筛选、分页、详情入口和 MSW 已完成 | 冻结只读摘要、排序、反馈资格、媒体可见范围及内部评语排除规则 |
| BE-P12-08 | `GET /api/student/training-plans/` | DRAFT | 未找到 | 计划列表/详情、进度卡和 MSW 已完成 | 冻结只读计划摘要、详情、进度口径、状态可见范围和空状态 |

### A 类必须先做的契约整理

1. 将 Draft 请求/响应替换为专用 Schema。
2. 确认学员专用 Bookings 是否必要；若通用 API 已能严格按当前学员过滤，建议删除重复草案，避免双事实源。
3. 每个端点补齐 `x-roles: [student]`、`x-tenant-scope: self`、示例、错误码和分页规则。
4. 契约合入后将模块状态改为 `CONTRACT_READY`；后端实现和测试完成后再标 `API_READY`。

## 4. B 类：前端页面已使用，但 OpenAPI 和 GitHub 后端都没有找到路径

以下两个详情路径目前只存在于前端 `student-self-service.adapter.ts` 和 MSW；`student-self-service.yaml` 仅定义了列表端点：

| 编号 | 前端当前路径 | 缺失事实 | 建议 |
|---|---|---|---|
| BE-P12-09 | `GET /api/student/class-records/{record_id}/` | OpenAPI 未定义；GitHub 后端未找到 | 在学员自助契约新增只读详情，返回学员可见体式、课后任务、下次重点和媒体；禁止返回内部教练评语 |
| BE-P12-10 | `GET /api/student/training-plans/{plan_id}/` | OpenAPI 未定义；GitHub 后端未找到 | 新增只读计划详情；定义进度、目标、关注标签和状态，不开放编辑/暂停/完成动作 |

这两项是确定的契约缺口。后端未补契约前，前端只在 Mock 演示中使用，不能进入真实联调。

## 5. C 类：产品需要，但目前没有正式接口或完整契约

这些不是“后端漏做现有 API”，而是需要双方先决定是否纳入后续版本：

| 编号 | 能力 | 当前事实 | 前端处理 | 后端/契约建议 |
|---|---|---|---|---|
| BE-P12-11 | 课程列表返回门店展示名称 | Schedule 只有 `store` ID、`room_name`，没有 `store_name` | 筛选暂显示稳定的“门店 #ID” | 若产品要求名称，向正式 Schedule 摘要新增只读 `store_name`，不可让学员调用管理端门店列表绕权限 |
| BE-P12-12 | 反馈资格及不可提交原因 | 学员历史草案尚未冻结；正式 Feedback 仅负责读写反馈 | 仅在草案 `has_feedback=false` 时显示入口 | 冻结 `can_feedback`、`has_feedback`、不可提交原因和时间窗口，或定义资格查询端点 |
| BE-P12-13 | 学员已分享报告列表/详情 | 正式 `/api/reports/` 仅实时预览 | 当前提供预览和浏览器打印 | 若需要历史报告，冻结已发布报告列表、详情、快照、有效期和本人权限 |
| BE-P12-14 | 报告保存、发布、后台导出、安全分享 | OpenAPI 未定义 | 按钮禁用并标明等待契约 | 决定异步导出任务、分享 Token 生命周期、撤销、访问审计和过期规则 |
| BE-P12-15 | 课程模板封面上传 | 正式课堂媒体上传不等于课程封面上传 | 公共上传 UI 已准备，不调用错误端点 | 定义封面资源类型、裁剪尺寸、所有权、替换/删除和保留规则 |
| BE-P12-16 | 身体评估照片上传 | Body Assessment 契约未提供照片写入 | 不伪造图片字段 | 定义正/侧/背面类型、隐私权限、压缩、删除和保留规则 |
| BE-P12-17 | 管理看板之外的训练师专属看板 API | 正式契约只有 `/api/dashboards/admin/` | 训练师页面使用已有业务模块组合 | 如需聚合接口，另行冻结训练师指标、门店范围和时区；否则明确“不做聚合接口” |
| BE-P12-18 | `/api/version/` | System 契约为 DRAFT；GitHub `config.api_urls.py` 只找到 `/api/health/` | 当前不依赖版本接口 | 若 Phase 13 需要客户端兼容判断，再实现版本、契约版本和构建信息响应 |

## 6. D 类：GitHub 已找到实现，不应误报为后端缺失

下列能力在 GitHub 最新 `origin/main` 中已经找到 URL/View，且 contracts 1.9.1 标记 `API_READY`：

- `/api/health/`
- 认证、刷新、退出、当前用户、修改资料、修改密码
- 用户列表/详情/创建/修改/重置密码
- 公司、门店、场地
- 课程模板、排课、通用预约和取消
- 学员档案管理、会员、资格、身体评估及趋势
- 考勤、单人签到、批量签到、请假、自动建档和统计
- 课堂记录、课堂媒体、课时模板、训练计划
- 学员反馈
- 阶段报告实时预览
- 管理看板
- 提醒列表、已读和忽略

这些项目当前应标为“已有实现、待真实联调”，不能标为“GitHub 没有”。前端仍需使用五类真实账号验证正常、空数据、401、403、404、409、500 和双租户隔离。

## 7. E 类：实现存在，但需要后端确认商业规则

以下问题不能靠前端推断：

1. 学员预约失败的稳定业务码：名额已满、会员无效、预约截止、日程冲突、重复预约。
2. 取消预约后的次数卡/储值/权益返还规则和并发幂等结果。
3. 学员签到开放时间、迟到判定、重复签到以及是否允许本人签到。
4. 反馈提交时间窗口、重复提交和是否允许撤回。
5. 学员历史中内部评语、媒体和身体评估的隐私可见范围。
6. 报告的统计时区、出勤率范围、缺失指标使用 `null` 的规则。
7. HttpOnly Cookie、CSRF、刷新 Token 撤销、CSP 和多端登录策略。
8. 批量课堂记录若需要部分成功，必须提供失败项 `student_id/code/message/retryable`；当前正式契约仍是原子操作。

## 8. 后端建议的一次性交付顺序

1. 先决定是否保留 `/api/student/bookings/**`，消除与正式通用预约 API 的重复。
2. 将 Student Self Service 的 Draft Schema 全部替换为专用 Schema，并新增历史详情、计划详情。
3. 提供标准成功/失败示例、测试账号、双租户数据和错误码矩阵。
4. 实现 `/api/student/**`，补 URL、权限、服务层和后端测试。
5. 更新 `contracts/status.json`，提供契约提交号和后端实现提交号。
6. 前端重新生成类型，只修改 `student-self-service.adapter.ts`、对应 Mock 和测试。
7. 双方执行真实 API 联调后，才把 Phase 12 标记为 `INTEGRATED / VERIFIED`。

## 9. 后端回传模板

```markdown
### Phase 12 后端交付

- 契约版本：
- 契约提交：
- 后端提交：
- 已实现端点：
- 明确不实现/删除的草案端点：
- 测试账号与角色：
- 公司/门店双租户测试数据：
- 预约错误码矩阵：
- 签到开放与迟到规则：
- 反馈资格规则：
- 学员隐私字段范围：
- 报告范围：
- 后端测试命令与结果：
- 已知问题：
```

## 10. 前端承诺的接入边界

- 不修改 `backend/**` 和官方 contracts。
- 不在 Vue 页面猜测 wire 字段。
- 后端交付后优先只修改 `src/backend-adapters/student-self-service.adapter.ts`、Mock 和测试。
- 若接口变化迫使多个页面同时改字段，先修正适配层，不在页面堆兼容分支。
- 真实联调前保持 `UI_READY / MOCK_READY / REAL_API_NOT_FULLY_VERIFIED`。
