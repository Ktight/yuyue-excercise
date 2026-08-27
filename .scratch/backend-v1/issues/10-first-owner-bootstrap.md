# 10 首个老板启动入口与 Session 认证烟雾验证

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 09

## 目标

提供部署管理员创建第一个正常老板账号的受控管理命令，并证明自定义账号状态与 Django Session 认证基础设施能够闭环；不实现公开登录 API。

## 必读上下文

- `.scratch/backend-v1/issues/09-auth-model-first-migration.md`
- `docs/architecture/api-auth-permissions.md`
- `docs/architecture/data-model.md`
- `docs/architecture/testing-and-environments.md`
- `docs/adr/0002-use-server-side-session-authentication.md`
- `docs/domain/业务规则.md` 中“账号与角色”部分

## 允许修改范围

- `backend/apps/accounts/management/commands/` 中首老板启动命令
- `backend/apps/accounts/` 中该命令必需且不扩大公开业务面的局部辅助代码
- `backend/tests/` 中启动命令、认证 backend 和 session 烟雾测试
- 本任务文件的 `Progress`、`Answer`

不得实现 `/api/v1/auth/session` 或其他业务 API，不得实现普通账号/角色管理命令，不得修改 `docs/domain/`、架构设计或 `map.md`。

## 实施要求

- 管理命令只用于无老板状态下创建第一个老板；在单一事务中创建正常账号、哈希密码和 `owner` 角色关系。
- 密码必须通过交互式隐藏输入或标准输入安全读取，不得作为普通命令行参数、日志或 Answer 文本出现。
- 命令必须在事务内锁定固定 `owner` 角色行后检查老板是否存在；已存在任何老板角色账号时安全拒绝，不能被当成新增普通老板的旁路。SQLite 测试只覆盖顺序重复调用；并发串行化结论必须留给真实 PostgreSQL 验证，不能由本任务冒充通过。
- 测试证明正确密码可建立 Django 认证身份和 session，错误密码失败，账号停用后旧的认证身份不能在新请求中继续通过；此处只验证 Django 基础设施，不替代后续 HTTP/CSRF 契约测试。

## 交付物

- 首个老板管理命令及其测试。
- 自定义账号认证与 Session 基础设施烟雾测试。

## 验收命令

在 PowerShell、工作目录 `D:\newyoga` 执行：

```powershell
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe -m pytest backend\tests -q
.\.venv\Scripts\python.exe backend\manage.py help bootstrap_owner
```

全部命令必须退出 0。测试必须覆盖首次成功、重复拒绝、密码哈希、角色绑定、active/disabled 认证和 session 失效语义；验收不得在日志或提交文件中保存真实密码。

## Answer

### 结果摘要

已实现部署管理员专用的 `bootstrap_owner` Django 管理命令。命令仅接受首个老板手机号，密码通过终端隐藏输入并二次确认，不存在普通密码命令行参数，也不把密码写入标准输出、错误信息或日志。

启动操作在单一 `transaction.atomic()` 中执行：先用 `select_for_update()` 锁定固定 `owner` 角色行，再检查是否已有任何账号绑定老板角色；只在无老板关系时创建 `active` 账号、调用 Django `set_password()` 路径保存密码哈希并创建 `AccountRole`。即使现有老板账号已停用，重复初始化也会以受控 `CommandError` 拒绝，不能作为新增普通老板的旁路。

认证与 Session 烟雾测试证明：正确凭证可经 Django 默认认证 backend 建立身份和 session，错误凭证失败；账号停用后无法重新认证，已有 session 在下一次请求中恢复为匿名身份。未实现公开登录 API、CSRF HTTP 契约、普通账号/角色管理命令或其他业务模块。

### 改动文件

- `backend/apps/accounts/bootstrap.py`：首老板局部事务入口及重复初始化异常；不扩大公开业务命令面。
- `backend/apps/accounts/management/__init__.py`：Django 管理命令包标记。
- `backend/apps/accounts/management/commands/__init__.py`：命令包标记。
- `backend/apps/accounts/management/commands/bootstrap_owner.py`：部署期首老板命令、隐藏密码输入和受控错误转换。
- `backend/tests/test_bootstrap_owner.py`：首次成功、重复拒绝、密码哈希、owner 角色绑定、active/disabled 认证和旧 session 失效测试。
- `.scratch/backend-v1/issues/10-first-owner-bootstrap.md`：任务状态和本交接记录。

未修改 `map.md`、`docs/domain/`、架构设计、Django 配置或数据库迁移。

### TDD 证据

测试接缝为管理命令公共接口，以及 Django `authenticate`/测试客户端 session 请求恢复行为；测试使用真实 Django 模型和 SQLite 测试数据库，不 mock 内部账号协作者。

1. 首次创建测试先运行，因 `bootstrap_owner` 不存在而退出 1；实现隐藏输入、事务、角色锁和首次创建后，测试退出 0。
2. 重复初始化测试先运行，因第二个老板仍会被创建而退出 1；加入锁后关系检查和受控异常后，两个命令测试均通过。
3. 认证/session 烟雾测试在任务 09 已建立的自定义账号与 Django Session 基础设施上直接通过，无需新增认证 backend。

测试凭证均在测试运行时生成，仅用于临时测试数据库，没有保存或输出真实密码。

### 验收命令与结果

工作目录为 `D:\newyoga`，全部命令使用仓库 `.venv`：

| 命令 | 退出码 | 结果 |
|---|---:|---|
| `.\.venv\Scripts\python.exe backend\manage.py check` | 0 | `System check identified no issues (0 silenced).` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests -q` | 0 | `19 passed in 6.56s`，SQLite 测试数据库 |
| `.\.venv\Scripts\python.exe backend\manage.py help bootstrap_owner` | 0 | 帮助正常展示；唯一业务参数为必填 `--mobile`，没有密码参数 |

专项 TDD 运行：

- 首次创建红灯：1 failed，退出 1；实现后：1 passed，退出 0。
- 重复初始化红灯：1 failed，退出 1；实现后：2 passed，退出 0。
- active/disabled 认证与旧 session 测试：1 passed，退出 0。

### 覆盖结果

- 首次成功：命令创建唯一正常账号。
- 密码哈希：数据库值不等于运行时输入，`check_password()` 成功。
- 角色绑定：新账号只绑定固定 `owner` 角色。
- 重复拒绝：已有任意 owner 关系时拒绝；已有账号即使是 `disabled` 也不能再次初始化。
- active 认证：正确凭证认证成功并可由 Django 客户端建立 session。
- 错误凭证：认证失败。
- disabled 认证：停用后新认证失败。
- session 语义：停用前的旧 session 在后续新请求中不能恢复已认证身份。
- 密码保密：管理命令帮助无密码参数，成功输出不包含运行时密码。

### 设计决定

- `bootstrap_owner` 是部署期一次性入口，不复用为普通账号/角色管理命令。
- 交互输入发生在事务开始前，避免部署管理员输入密码期间长期持有数据库锁；真正写入时再进入事务、锁 owner 角色并重新检查。
- 以“存在任何 owner 角色关系”作为命令已消费条件，不因账号停用而允许再次初始化。
- 局部辅助函数只接收内存中的密码并调用账号 manager；不记录、不返回、不格式化密码。
- 继续使用 Django 默认 `ModelBackend` 和 Session 基础设施；自定义账号的派生 `is_active` 已能让停用账号在每次 session 恢复时失效，无需额外认证 backend。

### 遗留问题

- SQLite 的 `select_for_update()` 不具备 PostgreSQL 行级锁语义。本任务只验证顺序重复调用；两个部署进程并发初始化能否由 owner 角色行串行化，必须在真实 PostgreSQL 专项验证中证明，本任务未声明该结论通过。
- 当前任务只验证 Django 认证/session 基础设施，不包含 `/api/v1/auth/session`、CSRF、Cookie 响应或统一 HTTP 错误映射；这些仍属于后续公开 API 任务。
