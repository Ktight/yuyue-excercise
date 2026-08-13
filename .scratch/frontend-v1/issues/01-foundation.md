# 01 工作区骨架、共享视觉与 API 基础

Status: ready-for-agent
Progress: resolved
Blocked by: -

## 目标

建立可持续开发的 Vue/TypeScript 前端工作区，迁入经过筛选的移动端视觉资产，并以当前 OpenAPI 为唯一接口依据。

## 范围

- `frontend/` 工作区配置。
- `apps/mobile` 与 `apps/admin` 基础入口。
- `packages/ui` 的视觉令牌和移动公共组件。
- `packages/api-client` 的 fetch、错误外壳、Cookie/CSRF 基础设施。
- 基础类型检查、构建和测试命令。

## 不包含

- 业务页面完整实现。
- 复制旧后台。
- 旧 JWT、预约、签到、课包、体测和报表接口。

## 验收

- 两个应用可独立构建。
- 共享包不依赖具体页面。
- API 客户端使用 `credentials: include`，写请求能够附加 CSRF。
- 视觉令牌和公共移动组件成功迁入。

## Comments

- 2026-08-12：已根据用户确认开始执行。
- 2026-08-12：完成 npm workspace、mobile/admin 两应用、共享 UI/API 包及旧视觉资产筛选迁移。
- 验证：`npm.cmd run build` 通过，移动端 1575 modules、后台 41 modules 成功构建。
- 视觉验证：移动登录页与后台登录页已在真实浏览器中检查，证据位于 `design-qa/frontend-v1/`。
