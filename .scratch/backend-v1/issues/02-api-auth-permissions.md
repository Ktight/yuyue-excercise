# 02 认证、权限与 API 契约

Status: ready-for-agent
Progress: resolved
Type: design
Blocked by: 01

## 目标

确定登录认证、角色权限、资源级授权、API 命名和统一错误契约。

## 必读上下文

- `docs/architecture/backend-boundaries.md`
- `docs/domain/文档对象.md`
- `docs/domain/权限矩阵.md`
- `docs/domain/业务规则.md`

## 交付物

- `docs/architecture/api-auth-permissions.md`

## 验收标准

- 老板、教练、会员及老板加教练的权限组合可直接实现。
- 区分认证失败、无权限、资源不存在和业务冲突。
- 明确列表与详情接口的数据可见范围。
- 不提前设计暂不支持功能。

## Answer

### 结果摘要

完成认证、角色权限、对象级授权、API 命名、列表/详情可见范围和统一错误契约设计。

首版采用 Django 服务端 session、`HttpOnly` Cookie 和 CSRF 防护，不签发 JWT。多角色账号不切换身份，而是对每个用例按完整角色授权分支取并集；对象关系、账号状态和业务档案状态仍必须满足。资源查询先应用当前账号作用域：不可见资源与不存在资源统一返回 404，可见但动作不允许返回 403，认证失败返回 401，状态/并发业务冲突返回 409。

API 使用 `/api/v1/`、复数 kebab-case 路径和 snake_case JSON 字段。文档列出账号、人员、场馆、课程、训练规划、训练记录与媒体的首版端点，并明确老板、教练、会员、老板加教练在列表、详情和写操作上的范围。

### 改动文件

- 新增 `docs/architecture/api-auth-permissions.md`：认证会话、角色并集、资源隐藏、列表/详情作用域、写权限、端点命名和错误模型。
- 新增 `docs/adr/0002-use-server-side-session-authentication.md`：记录服务端 Session、Cookie 与 CSRF 的认证选择。
- 更新 `.scratch/backend-v1/issues/02-api-auth-permissions.md`：任务状态和完整交接结果。
- 更新 `.scratch/backend-v1/map.md`：任务状态、决策摘要和任务路径。

未修改 `docs/domain/` 业务基线，未开始其他任务，也未创建业务代码。

### 验证命令与结果

执行：

```powershell
$files = @(
  'docs/architecture/api-auth-permissions.md',
  'docs/adr/0002-use-server-side-session-authentication.md'
)
$files | ForEach-Object { Get-Item -LiteralPath $_ }
rg -n "老板加教练|角色并集|列表与详情可见范围|resource_not_found|authentication_required|permission_denied|409|JWT|暂不|不支持|/api/v1/" docs/architecture/api-auth-permissions.md
rg -n "Status: accepted|Session|CSRF|HttpOnly|JWT|停用账号" docs/adr/0002-use-server-side-session-authentication.md
```

结果：两份交付物存在；架构文档覆盖四种角色组合、列表与详情作用域、401/403/404/409 区分、完整首版资源路径和不支持范围；ADR 状态为 `accepted`，包含 Session 生命周期、CSRF、Cookie 安全和停用账号会话失效要求。

### 设计决定

- 使用 Django 服务端 session；认证信息仅通过 `HttpOnly` Cookie 传递，所有非安全方法校验 CSRF。
- 缺少/失效身份返回 401，CSRF 或已识别身份的动作拒绝返回 403；停用账号旧 session 不再认证。
- 老板加教练按授权分支并集工作，不接受客户端 `acting_role`，且老板角色不能代替教练修改训练规划、记录或媒体。
- 列表、详情和嵌套资源共享作用域构造器；越权 ID 与不存在 ID 均返回 404，防止资源枚举。
- 统一错误外壳为 `error.code/message/details/request_id`；客户端依据稳定 snake_case code 分支，数据库异常不得直接对外暴露。
- API 使用 `/api/v1/`、复数 kebab-case 路径、snake_case JSON、字符串资源 ID、UTC RFC 3339 时间和游标分页。
- 取消课程使用不可恢复的 cancellation 子资源；训练规划和一课一档使用其天然单例子资源；不提供通用业务对象删除接口。

### 遗留问题

- 账号登录凭证在数据库中的具体字段和规范化规则由数据模型/实现任务依据业务数据字典固定；HTTP 层统一称为 `login`。
- 媒体文件类型、大小限制和存储实现未在本任务决定，端点只固定 `multipart/form-data` 与授权语义。
- OpenAPI 的字段级 schema、筛选白名单和具体分页游标编码需在实现对应 DTO 后生成，不得改变本任务的路径、作用域和错误语义。
