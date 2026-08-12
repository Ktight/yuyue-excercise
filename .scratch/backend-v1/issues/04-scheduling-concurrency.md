# 04 排课事务与并发设计

Status: ready-for-agent
Progress: resolved
Type: design
Blocked by: 03

## 目标

把排课、取消、停用、训练记录创建和会员教练变更的并发规则转换为明确的事务用例。

## 必读上下文

- `docs/architecture/backend-boundaries.md`
- `docs/architecture/data-model.md`
- `docs/domain/业务规则.md`
- `docs/domain/数据字典.md`

## 交付物

- `docs/architecture/transactions-concurrency.md`

## 验收标准

- 每个并发敏感写操作均列出锁定对象、固定顺序、重校验和失败结果。
- 明确 PostgreSQL 行锁实现位置。
- 明确哪些测试必须在 PostgreSQL 执行，不能由 SQLite 结果替代。
- 不引入业务文档没有要求的复杂基础设施。

## Answer

### 结果摘要

- 新增事务与并发设计，把业务并发规则转换为 Django 公开命令、PostgreSQL 行锁、锁内重校验和稳定失败结果。
- 覆盖课程创建/修改/取消，人员与场馆停用，会员当前教练分配/更换/解除，训练规划、训练记录和媒体写入，以及最后正常老板保护。
- 明确资源行是排课串行化点，时间冲突仍从正常课程实时查询，不新增占用表或 PostgreSQL 专属排斥约束。
- 明确 PostgreSQL 行锁位于事实所属应用的内部 locking selector，事务边界与跨对象协调只位于 `application/commands`。
- 列出必须由真实 PostgreSQL、独立连接和真实事务验证的竞争场景，并明确 SQLite 不能签字的结论。

### 改动文件

- `docs/architecture/transactions-concurrency.md`：新增事务接口、锁实现位置、固定顺序、各用例矩阵、失败转换、PostgreSQL 测试矩阵和实现检查清单。
- `.scratch/backend-v1/issues/04-scheduling-concurrency.md`：记录任务状态与完整交接。
- `.scratch/backend-v1/map.md`：同步任务状态并追加设计决策摘要。

### 验证命令与结果

- `rg -n "^### (创建课程|修改课程|取消课程|停用教练、会员或场馆|分配、更换或解除会员当前教练|创建训练记录|修改训练记录和管理媒体|修改会员训练资料与创建/修改训练规划|账号角色、档案绑定和最后老板保护)$|select_for_update|PostgreSQL 专项测试|SQLite|失败结果|固定锁顺序" -- docs/architecture/transactions-concurrency.md`
  - 结果：全部并发敏感用例、行锁实现、失败结果、固定顺序和数据库验证边界均可定位。
- PowerShell 逐行检查 `docs/architecture/transactions-concurrency.md` 的尾随空白和 Git 冲突标记。
  - 结果：`TEXT_CHECK=PASS`。
- 本任务只产生设计文档，尚无 Django 实现或 PostgreSQL 环境，因此未虚构或执行不存在的项目测试命令。

### 设计决定

- 按 `codebase-design` 的深模块原则，公开命令是调用者和行为测试共用的唯一 interface；事务、锁定 selector 和重校验保持为实现内部 seam，不向视图暴露。
- V1 使用 PostgreSQL 默认 `READ COMMITTED` 加显式 `select_for_update()`；不使用 `SERIALIZABLE`、分布式锁、advisory lock、`skip_locked`、`nowait` 或自动重试。
- 固定类型锁顺序为账号、角色、课程、教练、会员、训练规划、场馆、训练记录、媒体；同类型 ID 去重并升序，QuerySet 必须立即求值。
- 新建课程以教练、会员和场馆行为锁锚点；修改课程锁定课程以及修改前后全部资源；冲突查询不锁课程候选行，允许与取消并发时保守拒绝但不允许错误放行。
- 时间敏感命令在取得必要锁后从注入时钟采样当前时间，避免锁等待后使用过期时间判断。
- 会员当前教练变更输入携带预期原教练 ID，用于在锁内发现并发归属变化，避免静默覆盖。

### 遗留问题

- 实际 Django locking selector、公开命令和稳定应用错误名称应由后续实现任务按本文落地。
- PostgreSQL 主版本、测试数据库建立方式和实际测试命令尚未建立，应由环境实现任务执行成功后写入运行手册。
- 媒体物理文件删除不属于数据库事务；失败补偿方案留给媒体实现任务，不在本任务引入队列或分布式事务。
- 当前工作区没有 `.git` 元数据，无法执行 `git diff --check`；文本级检查已经通过。
