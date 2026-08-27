# 09 自定义账号模型与首次迁移

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 08

## 目标

在数据库第一次迁移前实现 `UserAccount`、`Role`、`AccountRole` 和角色种子迁移，设置 `AUTH_USER_MODEL`，完成 SQLite 首次迁移与数据库约束验证。

## 必读上下文

- `.scratch/backend-v1/issues/08-django-skeleton.md`
- `docs/architecture/data-model.md`
- `docs/architecture/api-auth-permissions.md`
- `docs/architecture/testing-and-environments.md`
- `docs/domain/数据字典.md`
- `docs/domain/业务规则.md` 中“账号与角色”部分

## 允许修改范围

- `backend/apps/accounts/`
- `backend/config/` 中 `AUTH_USER_MODEL` 和认证模型所必需的配置
- `backend/tests/` 中账号模型、迁移和数据库约束测试
- `.env.example`、`.gitignore`，仅在真实配置读取变化时同步
- 本任务文件的 `Progress`、`Answer`

不得实现账号业务命令、HTTP 登录端点、人员/场馆/排课/训练模型，不得修改 `docs/domain/` 或 `map.md`。

## 实施要求

- 按 `data-model.md` 实现 `AbstractBaseUser + PermissionsMixin` 自定义账号、固定角色和账号角色关系；实现 `USERNAME_FIELD = 'mobile'`、可用 manager、状态派生 `is_active` 和设计中明确的约束。
- `accounts.0001_initial` 必须包含自定义用户与两个角色支持模型；`accounts.0002_seed_roles` 幂等创建 `owner`、`coach`、`member`。
- 在任何 `migrate` 前配置 `AUTH_USER_MODEL`。若已存在由默认 `auth.User` 产生的本地数据库，先停止并记录返工，不得在同一数据库上硬切换用户模型。
- 测试覆盖手机号唯一、角色编码/状态检查、账号角色组合唯一、密码哈希和停用账号不能通过 Django 默认认证后端认证。
- 约束测试在 SQLite 执行；不得声称已验证 PostgreSQL 并发行为。

## 交付物

- `accounts` 模型、manager、首次 schema 迁移和角色数据迁移。
- 自定义用户配置与 SQLite 数据库约束测试。

## 验收命令

在 PowerShell、工作目录 `D:\newyoga` 执行：

```powershell
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe backend\manage.py migrate --noinput
.\.venv\Scripts\python.exe backend\manage.py showmigrations accounts
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

全部命令必须退出 0；`showmigrations` 必须显示账号初始迁移和角色种子迁移均已应用。Answer 必须注明这是项目第一次 `migrate`，并记录实际数据库路径。

## Answer

### 结果摘要

已实现 `accounts` 持久化层：自定义 `UserAccount`、`Role`、`AccountRole`、`UserAccountManager`、数据库检查/唯一约束、`0001_initial` 和幂等的 `0002_seed_roles`。`AUTH_USER_MODEL = "accounts.UserAccount"` 在任何迁移前完成配置。

已使用仓库 `.venv` 对 `D:\newyoga\backend\db.sqlite3` 执行项目第一次 `migrate`。首次迁移成功应用 Django contenttypes/auth/sessions 与 accounts 两个迁移；数据库中存在 `accounts_useraccount`，明确不存在默认 `auth_user` 表。固定角色为 `owner`、`coach`、`member`。

未实现账号业务命令、HTTP 登录、普通角色管理、人员/场馆/排课/训练模型，未修改 `map.md`、`docs/domain/` 或架构设计。

### 改动文件

- `backend/config/settings.py`：首次迁移前设置 `AUTH_USER_MODEL`。
- `backend/apps/accounts/managers.py`：自定义账号 manager，支持密码哈希的普通账号和技术 superuser 创建，不隐式分配业务角色。
- `backend/apps/accounts/models.py`：三个账号模型、枚举、关系和约束。
- `backend/apps/accounts/migrations/0001_initial.py`：自定义账号、固定角色、账号角色关系及 schema 约束。
- `backend/apps/accounts/migrations/0002_seed_roles.py`：幂等创建三个固定角色；反向迁移只删除未被引用的种子角色。
- `backend/tests/test_accounts_models.py`：账号、认证、种子和 SQLite 约束测试。
- `backend/tests/test_project_smoke.py`：改为断言自定义用户已配置，并兼容 pytest-django 的共享内存 SQLite 测试库。
- `.scratch/backend-v1/issues/09-auth-model-first-migration.md`：任务进度和本交接记录。

`.env.example` 与 `.gitignore` 无需变化：本任务没有新增配置读取，SQLite 文件已由既有忽略规则覆盖。

### 首次迁移前检查

- 领取任务时确认任务 08 为 `resolved`、仓库 `.venv\Scripts\python.exe` 存在、`backend/db.sqlite3` 不存在。
- 写入模型和 `AUTH_USER_MODEL` 后，首次 `manage.py check` 通过。
- `makemigrations` 连接 SQLite 时产生了一个 0 字节空文件；只读检查确认表清单为 `[]`，没有 `django_migrations`、`auth_user` 或任何其他表。随后删除该空文件并再次确认路径不存在，才执行真正的首次 `migrate`。
- 因此不存在默认 `auth.User` 已迁移数据库，也没有在旧数据库上硬切换用户模型。

### 验证命令与结果

工作目录为 `D:\newyoga`，全部 Python/Django 命令均使用仓库 `.venv`；受限沙箱无法访问 `.venv` 的用户级基础解释器时，按批准流程以相同 `.venv` 重跑，没有改用 Codex 内部 Python。

| 命令 | 退出码 | 结果 |
|---|---:|---|
| `.\.venv\Scripts\python.exe backend\manage.py check` | 0 | `System check identified no issues` |
| `.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run` | 0 | `No changes detected` |
| `.\.venv\Scripts\python.exe backend\manage.py migrate --noinput` | 0 | 第一次执行时全部迁移 `OK`；最终复验为 `No migrations to apply` |
| `.\.venv\Scripts\python.exe backend\manage.py showmigrations accounts` | 0 | `[X] 0001_initial`、`[X] 0002_seed_roles` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests -q` | 0 | `16 passed in 3.76s`，SQLite 测试数据库 |

额外只读数据库核验：

- 实际数据库：`D:/newyoga/backend/db.sqlite3`。
- `auth_user_present = False`。
- accounts 表包括 `accounts_useraccount`、`accounts_role`、`accounts_accountrole` 及 PermissionsMixin 的两个关联表。
- 检查到 `accounts_user_status_valid`、`accounts_role_code_valid`、`accounts_account_role_uniq` 和两个外键约束。
- 角色种子按编码排序为 `coach`、`member`、`owner`。

测试覆盖手机号唯一、用户状态检查、角色编码唯一和合法值检查、账号角色组合唯一、密码哈希、正常账号认证、停用账号被 Django 默认认证后端拒绝、三个角色种子、`PROTECT` 删除行为和 manager 的非空手机号要求。

### 设计决定

- `UserAccount` 使用 `AbstractBaseUser + PermissionsMixin`，登录字段固定为 `mobile`，数据库只保存 `status`；`is_active` 从 `status == active` 派生，避免重复状态事实。
- `UserAccountManager` 只负责底层账号和密码建立，不自动分配业务角色；账号至少一个角色、合法角色组合和最后老板保护仍由后续公开账号命令保证。
- 账号与角色通过显式 `ManyToManyField(..., through=AccountRole)` 访问，关系事实只保存在 `AccountRole`；账号和角色外键均使用 `PROTECT`。
- 字段 `unique=True` 保证手机号和角色编码唯一；显式命名检查约束保证状态/角色取值，显式命名唯一约束保证账号角色组合。
- `0002_seed_roles` 使用历史模型和 `get_or_create` 保持前向幂等；反向只删除未被账号引用的固定角色。

### 遗留问题

- 允许角色组合、账号至少一个角色、最后一个正常老板和档案绑定前置条件不是当前模型可独立保证的行内事实，按设计留给后续事务命令实现。
- 首个老板尚未创建；任务 10 将提供部署管理命令和 Session 认证烟雾验证。
- 本任务只在 SQLite 验证普通模型与约束，没有声明 PostgreSQL 竞争、行锁或并发正确性已通过。
