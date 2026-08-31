# 03 Vue 前端基础、登录与角色布局

Status: ready-for-agent
Progress: resolved
Blocked by: 02

## Goal

完成 Step 1.2、1.4、1.5、1.7、2.4 的 Vue 3、TypeScript、API 客户端、token 管理、路由守卫、三类布局和公共状态组件。

## Test Seams

- 前端单元测试、生产构建和浏览器登录/刷新/角色跳转。

## Work

- [x] 重建前端工作区并锁定依赖。
- [x] 实现认证、路由、布局和公共状态。
- [x] 运行浏览器 E2E 并回写矩阵。

## Result

- 按方案重建单一 `frontend/` Vue 3 + TypeScript + Vite 工作区，安装并锁定 Vue Router、Pinia、Axios、Vant、Vitest。
- 实现 JWT access/refresh 持久化、刷新后资料恢复、完整退出清理，以及 401 会话失效与 500 统一提示。
- 登录表单使用 11 位手机号校验和密码必填校验；成功后按五角色映射到管理端、训练师端或学员端首页。
- 实现管理员侧边栏、训练师 6 项底部导航、学员 4 项底部导航；跨角色路由自动纠正到当前角色首页。
- 前端枚举与后端真实值一致；浏览器验收发现并修正 `superadmin`/`super_admin` 自证错误。
- 实现 LoadingSpinner、EmptyState、ConfirmDialog、ImageUploader 以及待发布 API 的无调用占位模块。

## Verification

- 前端单元行为：5 files、15 tests passed。
- `vue-tsc --noEmit` 与 Vite production build：通过，375 modules transformed。
- `npm audit --audit-level=high`：0 vulnerabilities；已将存在 critical 公告的 happy-dom 18 升级到 20.11.6。
- 浏览器真实 JWT：未登录 `/trainer/home` → `/login?redirect=/trainer/home`；超级管理员登录 → `/admin/home`；刷新后仍为管理首页。
- 浏览器三布局：管理员 6 项侧边栏、训练师 6 项底栏、学员 4 项底栏均真实渲染；训练师访问 `/admin/home` 被纠正至 `/trainer/home`。
- 浏览器控制台：上述路径无 error/warning。
- 开发代理使用 `/api/` → `127.0.0.1:8000`；生产仍接受 `VITE_API_BASE`，未调用 V2 OpenAPI 未发布端点。

## Remaining Issues

- Step 2.6 用户管理页面在任务 04 以前仍未实现；本任务只提供导航占位，不得标记该 Step 完成。
- 公司、课程等模块只保留编译接缝，等待对应 V2 OpenAPI 发布后再添加 HTTP 方法。
- 浏览器验收期间本机 8000 发现未知旧 V1 服务端口复用；验收临时隔离到 8001，仓库默认配置仍保持方案要求的 8000。

## Comments

- 2026-08-25：严格完成 Step 1.2、1.4、1.5、1.7、2.4；旧多应用前端由方案要求的单一 `frontend/src` 工作区取代。
