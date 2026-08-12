# 05 测试、环境与验证策略

Status: ready-for-agent
Progress: resolved
Type: design
Blocked by: 01

## 目标

定义每类后端逻辑的验证层级，以及项目真正运行起来后必须交付的环境变量和运行手册。

## 必读上下文

- `docs/architecture/backend-boundaries.md`
- `docs/domain/系统范围.md`
- `docs/domain/业务规则.md`

## 交付物

- `docs/architecture/testing-and-environments.md`

## 验收标准

- 区分单元、服务、API、数据库约束和 PostgreSQL 并发测试。
- 每个后续实现任务都有可判定的测试要求。
- 规定 `.env.example` 只能包含代码实际读取的完整变量清单。
- 规定 `docs/runbook/local-development.md` 必须由实际成功命令生成，不能写教科书式通用原则。
- 此任务不虚构尚未存在的启动命令或环境变量。

## Answer

### 结果摘要

- 新增后端 V1 测试、环境与验证策略，区分单元、服务、API、数据库约束和 PostgreSQL 并发五个验证层级。
- 提供按变更内容选择测试层级的判定表，使后续实现任务可以明确测试要求和完成证据。
- 规定 SQLite 只验证普通业务逻辑，PostgreSQL 专门验证生产约束、行锁和并发竞争，并列出 V1 必测并发场景。
- 规定 `.env.example` 只收录代码实际读取的完整变量清单，且必须与配置读取入口双向核对。
- 规定 `docs/runbook/local-development.md` 只能记录在当前仓库实际成功执行的命令、环境和结果；本任务未虚构启动命令、测试命令或环境变量。

### 改动文件

- `docs/architecture/testing-and-environments.md`：新增测试层级、测试选择矩阵、环境职责、配置示例与运行手册交付规则、发布前验证门槛。
- `.scratch/backend-v1/issues/05-verification-environment.md`：记录任务进度和交接结果。
- `.scratch/backend-v1/map.md`：同步任务状态并追加设计决策摘要。

### 验证命令与结果

- `rg -n "^### [1-5]\\.|\\.env\\.example|local-development\\.md|SQLite|PostgreSQL|后续任务如何确定测试要求|发布前验证门槛" -- docs/architecture/testing-and-environments.md`
  - 结果：五个测试层级、后续任务判定规则、SQLite/PostgreSQL 边界、`.env.example`、运行手册和发布门槛均可定位。
- `git diff --check -- docs/architecture/testing-and-environments.md .scratch/backend-v1/issues/05-verification-environment.md`
  - 结果：首次执行退出码为 0，无空白错误；Git 仅提示工作区后续可能进行 LF/CRLF 转换。最终复核时工作区 `.git` 已不存在，命令无法再次执行。
- PowerShell 逐行检查三个交接文件的尾随空白和 Git 冲突标记。
  - 结果：`TEXT_CHECK=PASS`。

### 设计决定

- 测试层级按被验证的边界划分，不要求每个任务机械运行全部测试；任务命中多个变更类型时取测试层级并集。
- ORM、事务和数据库约束使用真实数据库验证，不以 ORM mock 证明持久化或并发正确性。
- PostgreSQL 并发测试使用独立连接、真实事务和屏障等确定性同步，不用 `sleep` 猜测竞争时序。
- 普通服务和 API 测试可使用 SQLite，但任何依赖行锁、隔离级别、专用约束或并发竞争的结论必须由 PostgreSQL 测试证明。
- 外部文件存储未确定前使用端口和 fake 验证命令行为；真实适配器出现后再补充实际变量、集成和补偿测试。

### 遗留问题

- 当前尚未建立 Django 项目、测试入口或 PostgreSQL 测试环境，因此本文只定义交付门槛，没有可记录到运行手册的真实启动或测试命令。
- PostgreSQL 兼容主版本、环境变量名称和运行方式应由实际建立环境的后续任务确定并验证。
- 文件存储方案、媒体限制和外部副作用补偿策略留给后续媒体设计与实现任务。
- 最终复核时 `D:\newyoga\.git` 不存在，Git 无法识别该工作区；这不影响本任务设计产物，但总控需确认仓库元数据是否正由其他窗口迁移或恢复。
