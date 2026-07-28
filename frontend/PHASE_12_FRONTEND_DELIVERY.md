# Phase 12 学员端前端交付

## 交付结论

Phase 12 已达到：

`CONTRACT_READY / API_READY / UI_READY / MOCK_READY / FRONTEND_VERIFIED`

尚未达到：

`REAL_API_VERIFIED / FULLY_VERIFIED`

官方 Phase 12 提交 `df2db2a` 与 contracts 1.10.0 已合并，类型、适配器、Mock 和测试已经完成正式契约适配。尚未使用真实 student/admin/trainer JWT 完成跨角色、跨学生和空数据矩阵，因此不标记真实 API 验证完成。

## 已交付范围

1. 课程浏览：门店、课程类型、起止日期筛选。
2. 课程详情：训练师、时间、地点、容量、剩余名额和预约截止。
3. 课程预约：确认、防重复、满员/非发布禁用、资格错误反馈。
4. 我的日程：状态筛选、预约详情、取消预约、签到状态入口。
5. 我的考勤：统计、本人签到、成功刷新，不暴露管理操作。
6. 我的反馈：历史列表；从允许反馈的训练记录进入反馈表单。
7. 我的档案：会员、门店、训练师、目标与最新评估。
8. 训练历史：列表、详情、体式、课后练习和学员可见媒体。
9. 训练计划：列表、详情、进度和练习重点。
10. 阶段报告：当前会话身份预览及浏览器打印/导出。
11. 导航与权限：桌面和移动端入口、学员角色守卫、403/404/会话恢复。

## 模块边界

- 页面只依赖各功能公开 `index.ts` 或稳定 API/ViewModel。
- 预约、考勤、反馈、报告复用对应领域能力，没有复制训练师端代码。
- 学员自助 wire 字段只存在于 `backend-adapters/student-self-service.adapter.ts`，并直接引用生成 Schema。
- Mock 数据只存在于功能 Mock 文件，不写入 Vue 页面。
- 未修改 `backend/**`、`contracts/openapi.yaml` 或 `contracts/enums.json`。

## 验证证据

- `npm run check:all`：通过（contracts 1.10.0）。
- TypeScript、ESLint、Prettier：通过。
- 模块边界：496 个源文件通过。
- 登录限流、重置密码和学生自助适配器定向测试：25 项通过。
- Chromium E2E：25/25 通过。
- 生产构建与 Bundle budget：通过。

## 已完成的 contracts 1.10.0 替换

1. `src/backend-adapters/student-self-service.adapter.ts`
2. 对应功能 `api/` 与 `model/` 的契约 Mapper
3. 功能自己的 MSW handlers 和契约测试

本次已经确认：

- 学员首页、档案、历史和训练计划使用 6 个正式自助接口；
- 已删除草案 `/api/student/bookings/**` 和 `/api/student/body-assessments/`，预约继续复用正式 Bookings/Schedules；
- 管理员重置密码提交 `admin_password + new_password`；
- 登录 429 保留 `Retry-After` 并展示倒计时，倒计时期间禁止重复提交；
- 学员页面不展示固定为空的内部教练备注，不展示固定为 `null` 的体脂率；
- 柔韧评分按正式 1–10 范围展示，余额继续按分转换为元。

仍需真实 API 联调确认 401、403、404、跨学生、草稿不可见、空状态和日期范围 400。
