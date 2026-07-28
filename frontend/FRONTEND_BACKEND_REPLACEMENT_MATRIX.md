# 前端—后端最终替换总台账

更新日期：2026-07-28
契约基线：contracts 1.10.1（安全修复 `b1e2242`，Phase 13 生产交接 `6f74086`）

Phase 13 没有改变业务接口。contracts 1.10.1 为敏感和高频操作补充正式 429 响应声明；
前端统一限流处理已经覆盖，待预生产环境完成 CORS、HTTPS 和真实账号验收。

Phase 12 及全项目后端缺口的逐路径核对、GitHub 缓存基线和后端回传模板见
`PHASE_12_BACKEND_HANDOFF.md`。

## 替换原则

1. 后端交付后先更新 `contracts/**`，执行 `npm run generate`。
2. 响应字段与前端领域模型的转换只修改 `src/backend-adapters/*.adapter.ts`。
3. 同步修改该模块 `mocks/*.handlers.ts` 和适配器测试。
4. Vue 页面、布局和领域组件原则上不因 wire 字段变化而修改。
5. 真实联调完成前不得把 `MOCK_READY` 标成 `INTEGRATED / VERIFIED`。

## 已有正式契约模块

| 模块 | 唯一真实接口入口 | Mock 位置 | 后端交付后验证重点 |
|---|---|---|---|
| 认证会话 | `backend-adapters/auth.adapter.ts` | `features/auth/mocks` | 五角色、刷新轮换、退出撤销、失效会话、修改资料/密码 |
| 用户 | `backend-adapters/users.adapter.ts` | `features/users/mocks` | 角色、门店、启停、重置密码、跨租户 404 |
| 公司 | `backend-adapters/companies.adapter.ts` | `features/companies/mocks` | 超级管理员范围、启停、关联门店、冲突 |
| 门店/场地 | `stores.adapter.ts`、`rooms.adapter.ts` | 对应 `features/*/mocks` | 公司/门店范围、容量、启停与关联冲突 |
| 课程模板 | `course-templates.adapter.ts` | `features/course-templates/mocks` | 私教容量、状态、删除冲突；封面上传仍延期 |
| 学员/会员 | `students.adapter.ts` | `features/students/mocks` | User ID 与 StudentProfile ID、门店/教练、会员类型与余额 |
| 身体评估 | `body-assessments.adapter.ts` | `features/body-assessments/mocks` | 指标空值、趋势排序、照片能力仍延期 |
| 排课 | `schedules.adapter.ts` | `features/schedules/mocks` | 周期排课、容量、截止时间、时区、删除冲突 |
| 预约 | `bookings.adapter.ts` | `features/bookings/mocks` | 本人/代预约、取消、并发重复、权益返还 |
| 考勤 | `attendance.adapter.ts` | `features/attendance/mocks` | User ID、批量动作、重复签到、统计口径 |
| 课堂记录 | `class-records.adapter.ts` | `features/class-records/mocks` | 草稿/完成、计划关联、原子批量创建 |
| 课堂媒体 | `class-media.adapter.ts` | 当前组件/测试 | 上传签名、格式/大小、删除权限、保留策略 |
| 课时模板 | `class-templates.adapter.ts` | `features/class-templates/mocks` | 个人/公司共享范围、训练师权限、课程关联 |
| 训练计划 | `training-plans.adapter.ts` | `features/training-plans/mocks` | StudentProfile ID、状态动作、记录关联与解绑 |
| 学员反馈 | `feedback.adapter.ts` | `features/feedback/mocks` | 不可修改、唯一课时反馈、自助权限、无照片 |
| 阶段报告 | `reports.adapter.ts` | `features/reports/mocks` | User ID、366 天、统计空值、出勤率 0～1 |
| 管理看板 | `dashboard.adapter.ts` | `features/dashboard/mocks` | 三类管理角色、租户/门店范围、上海时区和统计口径 |
| 提醒中心 | `reminders.adapter.ts` | `features/reminders/mocks` | 分页、仅未读、单向动作、404 隔离和站内路径白名单 |

## Phase 12 已完成替换及仍待冻结的模块

| 编号 | 能力 | 当前前端位置 | 后端必须交付 | 交付后的修改 |
|---|---|---|---|---|
| BE-FE-18 | 学员聚合首页 | `student-self-service.adapter.ts`、`StudentSelfHomePage.vue`、稳定 ViewModel 与 Mock 已完成 | contracts 1.10.0 已冻结并生成 | 已替换正式 Schema、Mock 与测试；待真实 student JWT 联调 |
| BE-FE-19 | 学员训练历史 | 列表、日期筛选、分页、详情、体式、作业、反馈入口和媒体空状态已完成 | contracts 1.10.0 已冻结并生成 | 已替换正式列表/详情映射并执行隐私裁剪；待跨学生 404 与草稿不可见联调 |
| BE-FE-20 | 学员训练计划 | 列表、状态筛选、进度卡和只读详情已完成 | contracts 1.10.0 已冻结并生成 | 已替换正式计划映射；待真实账号空状态与跨学生 404 联调 |
| BE-FE-21 | 学员完整档案 | `/student/profile` 的身份、门店、主教练、会员、目标和最近体测页面已完成 | contracts 1.10.0 已冻结并生成 | 已确认余额单位、体测范围和字段隐私；待真实 student JWT 联调 |
| BE-FE-22 | 批量课堂记录部分失败 | 当前正式契约为原子批量操作 | 若产品要求部分成功，提供失败项 `student_id/code/message/retryable` 结构和重试请求 | 扩展 batch result/adapter 后再显示定向重试；当前不伪造 |
| BE-FE-23 | 媒体/图片上传 | `AppImageUploader`、`ClassMediaPanel` | 上传凭证、MIME/大小、缩略图、病毒扫描、删除与保留规则 | 实现上传 service 并注入组件；业务页面不直接上传 |
| BE-FE-24 | 报告保存/分享/后端导出 | 当前仅实时预览与浏览器打印 | 若后续支持，冻结保存、发布、导出任务和分享链接生命周期 | 新增 report delivery adapter；当前禁用入口保持不变 |
| BE-FE-25 | 安全会话升级 | `auth.adapter.ts`、`token-storage.ts` | HttpOnly Cookie、CSRF、CSP、刷新撤销与兼容发布方案 | 按联合方案替换 token 存储；不可单方面修改 |
| BE-FE-26 | 学员账号停用与恢复 | 学员详情已有档案、会员资格和 `user.isActive` 只读状态；当前只能停用会员卡 | 冻结学员账号停用/恢复路径、角色权限、对预约/排课的影响和完整响应；不得复用永久删除 | 新增独立 student lifecycle adapter 与确认操作；不把员工用户管理接口强行用于学员 |

## Phase 11 正式交接状态（2026-07-24）

- 后端实现 `66b6dce` 已进入主线，官方提交 `a7fba3a` 将契约冻结为 1.9.0。
- BE-FE-16、BE-FE-17 的生成类型、适配器、Mock、测试和页面交互均已替换完成。
- 提醒使用正式分页和服务端 `unread_only`，动作消费完整响应，跳转执行白名单复核。
- 当前状态：`CONTRACT_READY / API_READY / UI_READY / MOCK_READY / NOT_INTEGRATED`。
- 真实角色、双租户和错误矩阵联调仍未完成；实施记录见
  `PHASE_11_FRONTEND_CONTRACT_1_9_INTEGRATION.md`。

## 每次后端交付后的固定验收

```powershell
npm run generate
npm run check:all
npm run test:e2e
```

还必须使用超级管理员、公司管理员、店长、训练师、学员五个真实账号，覆盖正常、空数据、400、401、403、404、409、500 和双租户越权。
