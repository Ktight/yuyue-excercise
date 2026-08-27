# 17 账号、角色与档案绑定命令

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 15

## 目标

实现账号创建/查询/状态、角色增删以及账号与教练/会员档案绑定解绑的应用命令，完整保护角色组合和最后正常老板不变量；不创建 HTTP API。

## 必读上下文

- `.scratch/backend-v1/issues/09-auth-model-first-migration.md`
- `.scratch/backend-v1/issues/13-people-persistence.md`
- `.scratch/backend-v1/issues/15-auth-application-foundation.md`
- `docs/architecture/backend-boundaries.md` 中账号命令边界
- `docs/architecture/transactions-concurrency.md` 中账号、角色锁序
- `docs/domain/业务规则.md` 中账号角色、档案绑定、最后老板、停用
- `docs/domain/权限矩阵.md` 中账号与角色管理

## 允许修改范围

- `backend/apps/accounts/rules.py`
- `backend/apps/accounts/selectors.py`
- `backend/apps/people/selectors.py`
- `backend/application/commands/accounts.py`
- `backend/application/queries/accounts.py`
- `backend/tests/test_account_commands.py`
- `backend/tests/test_account_queries.py`
- 本任务文件的 `Progress`、`Answer`

不得创建 API、修改模型/迁移、people/venues 文件、认证用例、总控地图或领域/架构文档。

## 实现与测试接缝

- 所有公开写命令独占事务边界，按既定类型与 ID 顺序锁定账号、角色和相关档案，锁后重校验。
- 保证至少一个角色、member 不可与其他角色组合、绑定档案前已有对应角色、移除角色前已解绑对应档案。
- 禁止停用或移除最后一个 active owner；在 PostgreSQL 并发下的最终证明留给任务 23，本任务提供可并发调用的命令接缝和普通事务测试。
- 账号停用与档案状态互不自动传播；查询通过选择器组织，不把 ORM 查询放进 API。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests\test_account_commands.py backend\tests\test_account_queries.py -q
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## Answer

### 结果摘要

已实现账号创建、状态变更、角色增删、教练/会员档案绑定解绑，以及账号管理查询；未创建 HTTP API。所有写命令使用 Django `transaction.atomic()`，先将操作者与目标账号去重后按 ID 升序加锁，再锁固定角色，最后锁相关教练或会员档案，并在锁内重新执行权限、角色组合、档案绑定和最后正常老板校验。

实现保证账号至少一个角色，`member` 不与其他角色组合，档案绑定前必须具有对应角色，移除教练/会员角色前必须先解绑对应档案；停用最后一个 active owner 或从其移除 owner 角色均返回稳定 `last_active_owner` 冲突。减少正常老板数量的路径锁定固定 owner 角色行作为 PostgreSQL 串行化锚点。账号状态变化不传播到人员档案状态。

### 改动文件

- `backend/apps/accounts/rules.py`：固定角色集合、合法角色组合和档案对应角色的纯规则。
- `backend/apps/accounts/selectors.py`：账号和固定角色的显式锁定 selector，去重后按 ID 排序并立即求值。
- `backend/apps/people/selectors.py`：教练和会员档案的显式锁定 selector，去重后按 ID 排序并立即求值。
- `backend/application/commands/accounts.py`：账号创建/状态、角色增删、教练/会员档案绑定解绑事务命令及稳定错误转换。
- `backend/application/queries/accounts.py`：老板授权的账号详情和账号列表查询，返回不可变 `AccountView`，包含状态、排序角色和档案 ID。
- `backend/tests/test_account_commands.py`：命令授权、不变量、最后老板、档案接缝、状态独立和回滚测试。
- `backend/tests/test_account_queries.py`：账号详情/列表及查询授权测试。

未修改模型、迁移、people/venues 源码、认证用例、HTTP API、领域/架构文档或总控地图。

### 验证命令与结果

工作目录 `D:\newyoga`，先清除当前 PowerShell 进程的 `DJANGO_DATABASE_URL`，使用仓库 `.venv`：

| 命令 | 结果 |
|---|---|
| `.\.venv\Scripts\python.exe backend\manage.py check` | 通过，`System check identified no issues` |
| `.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run` | 通过，`No changes detected` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests\test_account_commands.py backend\tests\test_account_queries.py -q` | `13 passed in 11.34s` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests -q` | `126 passed, 1 skipped in 57.28s` |

测试覆盖老板创建账号与密码哈希、非老板拒绝、非法 member 组合、至少一个角色、最后 active owner 的停用/移除保护、存在另一正常老板时允许变更、绑定对应角色前置、移除角色前解绑、账号和人员档案状态互不传播、失败不产生部分账号、手机号唯一冲突的精确转换、未知账号角色完整性错误原样上抛并整体回滚、四个专用绑定入口，以及查询 DTO 和停用/非老板查询拒绝。

### 设计决定

- 命令显式接收 `actor_account_id`，所有账号管理读写均要求操作者为 active owner；不存在的操作者也按权限拒绝处理，避免泄露账号存在性。
- 创建账号在保存前执行 Django 密码校验并使用 `set_password`；仅在账号保存的内层 savepoint 捕获并识别手机号唯一约束，转换为 `account_mobile_conflict`。`AccountRole` 写入和其他未知完整性错误不伪装成手机号冲突，并由外层事务整体回滚。
- 角色和状态重复变更作为业务冲突处理，不静默吞掉调用方持有的过期状态。
- 档案绑定通过无事务装饰的私有 helper 复用；教练/会员四个专用入口名称保持不变，且各自是唯一最外层 `transaction.atomic()` 公开命令。一对一数据库约束仍作为绕过命令时的最终防线。
- 查询只返回最小账号管理投影，不向接口暴露 ORM 对象或任意 QuerySet。

### 遗留问题

- 本任务按约定只在 SQLite 验证普通事务与规则；owner 角色行在 PostgreSQL 下对并发停用/移除最后老板的最终证明留给任务 23。
- 当前没有 HTTP 端点；传输字段校验、错误到 HTTP 状态的映射及路由属于后续 API 任务。

## Comments

### 2026-08-10 独立审查（窗口 1）

结论：未通过，存在 3 项需修正的问题；角色组合、档案前置/解绑前置、最后正常老板的普通事务逻辑本身未发现反例。

1. **锁定 selector 未按既定架构落位。** `application/commands/accounts.py` 的 `_locked_accounts`、`_locked_role` 以及教练/会员 `select_for_update()` 均直接定义或执行在命令模块中。`docs/architecture/transactions-concurrency.md` 第 38–48、270–280 行明确规定锁定 selector 位于事实所属应用的 `selectors.py`，命令只负责按固定类型顺序调用；当前实现绕过了该接缝。任务 17 当前允许修改范围又没有列出 `backend/apps/accounts/selectors.py` 和 `backend/apps/people/selectors.py`，因此修复前需要总控确认扩大本票允许范围，或明确修订验收约束，执行窗口不应自行越界。
2. **同一档案动作暴露了重复公开命令并形成公开命令调用。** `bind_profile`/`unbind_profile` 是无下划线且带事务装饰器的公开入口；四个教练/会员专用入口又直接调用它们。架构明确要求一个业务动作只有一个命令入口、公开命令不调用另一个公开命令、最外层公开命令独占事务边界。应将通用实现改为私有无事务 helper，并只在选定的公开入口建立 `atomic()`，或只保留一个明确公开入口。
3. **账号创建将未识别的 `IntegrityError` 全部错误转换为手机号冲突。** `create_account` 的内层 savepoint 同时包含 `account.save()` 和 `AccountRole.bulk_create()`，其 `except IntegrityError` 不检查具体约束，统一返回 `account_mobile_conflict`。并发设计第 224–228 行要求只转换已识别约束，未知约束不得伪装为普通业务冲突。应缩小捕获范围并可靠识别手机号唯一约束；角色关联或其他完整性错误应保留为未预期错误。

其余复查结果：

- 账号锁由去重 ID 集合按 `id` 排序并立即求值；实际命令中的类型顺序为账号 → 角色 → 教练/会员，没有发现逆序补锁。
- 停用 active owner 和移除其 owner 角色都会先锁固定 owner 角色行，再查询其他 active owner；SQLite 普通事务测试覆盖最后老板拒绝和存在另一正常老板时允许。PostgreSQL 竞争证明按任务约定留给任务 23，本审查未据 SQLite 声称并发成立。
- `role_combination_is_valid` 只允许 owner、coach、owner+coach、member 四种集合；空集合、未知角色和 member 混合均被拒绝。
- 绑定会在账号、角色、档案锁内重校验对应角色、档案是否已绑定及账号是否已有同类档案；移除 coach/member 前检查对应档案；解绑校验调用方预期的账号与档案当前绑定一致。
- 写查询均要求 active owner；账号详情不存在返回稳定 `NotFoundError`，不存在/停用/非老板操作者返回 `PermissionDenied`，不会向接口返回 ORM QuerySet。
- 任务实现没有修改模型、迁移、HTTP API、people/venues 源码或总控地图。

独立复验（清除 `DJANGO_DATABASE_URL`，使用仓库 `.venv`）：`manage.py check` 通过；`makemigrations --check --dry-run` 为 `No changes detected`；任务定向测试 `10 passed`；全量后端测试 `100 passed, 1 skipped`。测试全绿不覆盖上述架构接缝、重复公开入口和未知约束错误转换问题。

### 2026-08-10 返修闭环（窗口 1）

上述 3 项审查问题均已修复：

1. 任务允许范围已显式补充 `backend/apps/accounts/selectors.py` 和 `backend/apps/people/selectors.py`；账号、角色、教练、会员的全部 `select_for_update()` 已下沉到所属 app 的锁定 selector。命令模块只调用 selector，静态检查确认其中不再出现 `select_for_update`。
2. 原公开 `bind_profile`/`unbind_profile` 已改为私有 `_bind_profile`/`_unbind_profile`，且不带事务装饰；四个既定专用公开入口各自持有唯一最外层 `@transaction.atomic`，名称未改变。
3. `create_account` 的捕获范围已缩到 `account.save()` 的内层 savepoint，并只识别 SQLite 的 `accounts_useraccount.mobile` 唯一错误或 PostgreSQL 的 `accounts_useraccount_mobile_key`；`AccountRole.bulk_create()` 位于该捕获范围之外。新增测试证明重复手机号转换为 `account_mobile_conflict`，模拟的未知账号角色 `IntegrityError` 原样上抛且新账号随外层事务回滚。

返修后独立验收（清除 `DJANGO_DATABASE_URL`，使用仓库 `.venv`）：`manage.py check` 通过；`makemigrations --check --dry-run` 为 `No changes detected`；任务定向测试 `13 passed`；当时全量后端测试 `126 passed, 1 skipped`。结论：任务 17 返修通过；PostgreSQL 最后老板竞争的最终证明仍按范围留给任务 23。

### 2026-08-10 返修独立复审（窗口 3）

结论：实现层面的三项返修均确认正确，但“未知账号保存 `IntegrityError` 原样抛出”的回归测试仍有一个覆盖缺口，因此暂不对测试覆盖项签字。

已确认通过：

- `application/commands/accounts.py` 已无 `select_for_update()`；账号/角色锁定查询位于 `apps/accounts/selectors.py`，教练/会员锁定查询位于 `apps/people/selectors.py`，均对 ID 去重、排序并立即求值。
- `_bind_profile`、`_unbind_profile` 是无事务装饰的私有 helper；`bind_coach_profile`、`unbind_coach_profile`、`bind_member_profile`、`unbind_member_profile` 四个公开入口各自持有唯一外层 `@transaction.atomic`，不存在公开命令调用公开命令。
- `create_account` 只在 `account.save()` 的内层 savepoint 捕获 `IntegrityError`；只识别 PostgreSQL 约束名 `accounts_useraccount_mobile_key` 和 SQLite 的 `accounts_useraccount.mobile` 唯一错误。识别失败会裸 `raise`，`AccountRole.bulk_create()` 位于捕获块之外，因此实现满足精确映射和未知错误原样抛出的要求。
- 现有测试实际调用了教练绑定/解绑与会员绑定/解绑四个入口；重复手机号测试覆盖 `account_mobile_conflict`；账号角色写入异常测试覆盖原样抛出和外层事务回滚。

待补测试：`test_unknown_account_role_integrity_error_is_not_mislabeled` 将异常注入 `AccountRole.objects.bulk_create`，该调用已经位于 `except IntegrityError` 捕获范围之外。它不能防止未来有人把 `_is_mobile_unique_conflict()` 错误放宽、从而把 `account.save()` 阶段的未知完整性错误误标为手机号冲突。应再将 `UserAccount.save`（限定新建目标账号，避免影响 fixture）模拟为未知 `IntegrityError`，断言异常原样抛出且账号不存在；这样才能直接覆盖精确分类函数的否定分支。

独立复验：任务定向测试为 `13 passed in 0.36s`。由于仓库虚拟环境启动器绑定的 Python 路径缺失，本窗口使用可用的嵌入式 Python 和仓库 site-packages，并仅在测试进程内切换 MD5 测试哈希器；未修改项目配置、实现源码或总控地图。

### 2026-08-10 未知账号保存错误测试闭环（窗口 3）

已补齐上一条复审指出的唯一测试缺口。在老板账号 fixture 建立后，测试仅对目标新账号的 `UserAccount.save()` 注入 `IntegrityError("unexpected user-account constraint")`，从而直接进入 `create_account` 的账号保存捕获范围并覆盖 `_is_mobile_unique_conflict()` 否定分支。

断言确认未知异常类型与原始文本均原样抛出，没有被误标为 `account_mobile_conflict`；同时目标手机号账号不存在，且除既有老板关联外没有新增 `AccountRole`，证明外层事务没有留下部分写。

任务定向测试复验：`backend/tests/test_account_commands.py backend/tests/test_account_queries.py` 为 `14 passed in 0.28s`。验证仍使用可用的嵌入式 Python、仓库 site-packages 和仅限测试进程的 MD5 hasher 绕过当前解释器缺少 `pbkdf2_hmac` 的环境问题。结论：任务 17 三项返修及对应回归测试现已完整通过；未修改实现源码或总控地图。
