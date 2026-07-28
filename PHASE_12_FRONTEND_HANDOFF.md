# Phase 12 前端联调交接

> 交接日期：2026-07-28
> Git 分支：`codex/contracts-phase-11`
> 后端基线：`4bd342e` + Phase 12 安全与学生自助提交
> OpenAPI：`contracts/openapi.yaml`
> 契约版本：`1.10.1`
> 模块状态：`student_self_service = CONTRACT_READY / API_READY`

## 1. 本次可联调范围

以下接口已经实现并通过角色、本人对象、跨学生、草稿记录、分页和隐私回归测试：

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | `/api/student/home/` | 学生首页聚合 |
| GET | `/api/student/profile/` | 隐私裁剪后的本人档案 |
| GET | `/api/student/class-records/` | 本人已完成课时历史 |
| GET | `/api/student/class-records/{record_id}/` | 本人已完成课时详情 |
| GET | `/api/student/training-plans/` | 本人训练计划列表 |
| GET | `/api/student/training-plans/{plan_id}/` | 本人训练计划详情 |

所有接口：

- 只允许 `role=student`。
- student/company 由 JWT 用户推导，前端不要传 `student_id` 或 `company_id`。
- 他人、跨租户、草稿或不存在的详情统一返回 404。
- 成功响应统一为 `{ "code": "OK", "message": "...", "data": ... }`。
- 错误响应统一包含 `code`、`message`、`errors`、`request_id`。

## 2. 前端适配器映射

现有 `student-self-service.adapter.ts` 的 6 个调用路径与后端实现一致，不需要改变业务页面调用方式。

需要由前端负责人执行并审查：

```powershell
cd D:\yuyue\frontend
npm run generate:api-types
npm run typecheck
npm run lint
npm test -- --run
npm run build:verified
npm run test:e2e -- --project=chromium
```

重新生成类型会修改 `frontend/src/generated/api-types.ts`。本次后端提交遵守前端权限边界，没有代替前端负责人提交该生成文件。

## 3. 已冻结的重要字段语义

### 首页

- `next_class`：当前学生已预约、未来、已发布排课中最早一节；没有则为 `null`。
- `attendance_rate`：本人非取消预约的考勤中，`present + late` 所占比例，范围 0–1。
- `current_streak_days`：从最近考勤向前连续“出席/迟到”的不同上课日期数，遇到首次缺席/请假停止。
- `completed_sessions`：本人 `status=completed` 的课时记录数。

### 课时详情

- 只返回 `completed` 记录。
- `trainer_notes` 当前固定为空字符串。现有数据库字段属于内部教练备注，没有学生可见标志，前端不得尝试从其他管理接口补取。
- `poses` 由 `warmup/main/cooldown` 扁平化，只包含 `name`、`duration_minutes`、`notes`。
- 媒体只返回当前本人课时已关联的 image/video 元数据。

### 档案

- 不返回 `health_notes`、`injury_history`、`contraindications`、体测备注、体测照片。
- 数据模型没有体脂率字段，`body_fat_percentage` 固定为 `null`，前端不得估算或展示伪造值。
- `flexibility_score` 的真实范围为 1–10。
- 储值卡 `balance_cents` 单位为分；次卡使用 `remaining_sessions`。

## 4. 不再实现的草案接口

不要接入以下已删除草案：

- `/api/student/bookings/**`
- `/api/student/body-assessments/`

预约继续复用正式接口：

- `GET /api/bookings/`
- `POST /api/schedules/{schedule_id}/book/`
- `DELETE /api/bookings/{booking_id}/cancel/`

学生档案首页只展示 `profile.latest_assessment`；若产品需要完整体测历史，必须重新走契约与敏感信息合规评审。

## 5. 认证变更

- 登录可能返回 HTTP 429、业务码 `RATE_LIMITED`，并包含 `Retry-After`。
- 管理员重置下属密码请求新增必填字段 `admin_password`：

```json
{
  "admin_password": "当前管理员密码",
  "new_password": "目标用户的新密码"
}
```

- 修改或重置密码会撤销目标用户 Refresh Token。Access Token 最长仍可能存活 30 分钟。

## 6. 隐私与合规前端门禁

上线前，产品/法务/前端必须共同确认：

- 隐私规则页面集中展示处理者、目的、信息种类、保存期限和用户权利渠道。
- 收集健康、伤病、禁忌、体测数据前提供单独同意，不与基础服务同意捆绑。
- 学生可撤回同意、申请查阅/更正/删除，并有明确联系方式。
- 敏感信息不得写入埋点、URL、控制台、错误上报、截图或离线缓存。
- 头像和课时媒体展示前核实授权、有效期与删除策略。

前端不得把“接口返回成功”视为已取得同意；同意证据和隐私文本须由真实运营主体提供。

## 7. 联调验收清单

- [ ] 使用真实 student JWT 验证 6 个接口。
- [ ] 使用 trainer/admin JWT 验证统一 403。
- [ ] 使用学生 A 请求学生 B 的记录/计划 ID，确认 404。
- [ ] 验证草稿课时不可见。
- [ ] 验证空首页、无计划、无体测、空媒体等 null/空数组状态。
- [ ] 验证 `date_from > date_to` 返回 400。
- [ ] 验证 429 倒计时和重试交互。
- [ ] 确认 UI 不展示或缓存内部教练备注及敏感档案字段。
- [ ] 生成类型后确认 `git diff -- frontend/src/generated` 只包含契约预期变化。
- [ ] 真实 API 联调通过后，再把项目状态提升为 `INTEGRATED / VERIFIED`。

## 8. 后端验收证据

- 后端：77 tests passed
- Django production deploy check：0 issues
- OpenAPI：66 paths / 103 operations / 268 examples
- Python 与 npm 生产依赖漏洞：0 known vulnerabilities
- Bandit：0 medium/high findings
- 前端只读验证：177 unit tests、18 Chromium E2E、生产构建与 bundle budget 全部通过

详细安全与合规边界见 `backend/PHASE_12_BACKEND_SECURITY_REVIEW.md`。

## 9. 安全补丁 1.10.1 增量

本轮安全整改不修改现有成功响应结构或字段类型。前端只需补充以下通用处理：

- Token 刷新、退出、修改密码、管理员重置密码、预约和取消可能返回
  `429 / RATE_LIMITED`；应读取 `Retry-After`，禁用重复提交并提示稍后重试。
- 所有标准列表页和训练计划的 `linked_records_page` 最大为 1000；超过上限
  返回 `400 / VALIDATION_ERROR`。
- 上传成功返回的 `file_url` 与 `thumbnail_url` 改由可信媒体域名生成，不再
  随请求 Host 改变；字段名称和 URL 类型保持不变。
- 前端无需修改手机号冲突、登录失败、权限失败等既有业务码映射。

详细处置见
`backend/PHASE_12_SECURITY_AUDIT_REMEDIATION.md`。
