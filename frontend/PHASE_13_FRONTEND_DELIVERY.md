# Phase 13 前端接收与预生产交付记录

更新时间：2026-07-28

## 交付基线

- 后端安全修复：`b1e2242`
- 后端生产配置：`6f74086`
- 后端交接文档：`f0f3ab0`
- 契约版本：contracts `1.10.1`
- 当前前端状态：`READY_FOR_INTEGRATION / FRONTEND_VERIFIED / PRODUCTION_NOT_VERIFIED`

## 前端影响

Phase 13 Step 13.2 本身没有修改 API 路径、字段、权限模型或错误码，前端业务页面和
适配器不需要为生产配置返工。

Phase 13 之前的安全修复将 contracts 从 1.10.0 升级为 1.10.1。重新生成类型后，以下
既有操作增加正式 `429 RateLimited` 响应声明：

- 登录、刷新 Token、修改密码；
- 创建与取消预约；
- 创建与取消排课预约；
- 管理员重置用户密码。

前端在 Phase 12 已实现统一 `Retry-After` 解析、`RATE_LIMITED` 错误处理和登录倒计时，
因此本轮不需要在业务页面重复增加限流逻辑。生成类型必须随 contracts 1.10.1 提交。

## 本地验证证据

- `npm run check:all`：通过；
- TypeScript、ESLint、Prettier：通过；
- 模块边界：496 个源文件通过；
- Vitest：74 个测试文件、215 项测试全部通过；
- 生产构建：944 个模块构建成功；
- 包体门禁：最大 JS 分块 320.9 KiB，总 JS 827.4 KiB，通过。

这些证据只证明前端代码与 contracts 1.10.1 的本地一致性，不代表预生产或生产联调完成。

## 预生产配置边界

前端部署时只允许注入公开运行配置：

```text
VITE_API_BASE_URL=https://<backend-host>/api
VITE_ENABLE_MOCK=false
VITE_APP_TITLE=瑜悦练
```

以下后端变量禁止进入前端环境文件、构建参数、静态产物或日志：

- `DJANGO_SECRET_KEY`
- `JWT_SIGNING_KEY`
- `DATABASE_URL`
- `REDIS_URL`

前端不添加 `Access-Control-Allow-*` 响应头。CORS 与 CSRF Origin 白名单由后端部署环境
配置，前端只提供最终 HTTPS Origin。

## 仍待真实环境填写

```text
生产前端 Origin：待部署确认
预生产前端 Origin：待部署确认
生产 API Base URL：待部署确认
预生产 API Base URL：待部署确认
登录/刷新/退出：未验证
学生列表：未验证
排课列表：未验证
课堂记录列表：未验证
CORS 正向验证：未验证
CORS 反向验证：未验证
敏感变量前端泄漏检查：未验证
前端验收人员：待填写
验收时间：待填写
```

上述项目全部完成前不得标记为 `PRODUCTION_VERIFIED`。
