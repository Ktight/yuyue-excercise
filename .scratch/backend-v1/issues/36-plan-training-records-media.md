# 36 阶段 5 训练记录与媒体拆分

Status: ready-for-agent
Progress: resolved
Type: planning
Blocked by: 35

## 目标

根据五份业务基线和已验收的课程闭环，把“一课一档训练记录、图片/视频媒体元数据、角色访问、课程联动和并发一致性”拆成可由独立窗口实现、复审和验收的小任务。

## 必读上下文

- `.scratch/backend-v1/map.md`
- `.scratch/backend-v1/issues/29-plan-scheduling.md`
- `.scratch/backend-v1/issues/32-course-commands-queries.md`
- `.scratch/backend-v1/issues/35-stage4-integration-review.md`
- `docs/architecture/backend-boundaries.md`
- `docs/architecture/api-auth-permissions.md`
- `docs/architecture/data-model.md`
- `docs/architecture/transactions-concurrency.md`
- `docs/architecture/testing-and-environments.md`
- `docs/domain/系统范围.md`
- `docs/domain/文档对象.md`
- `docs/domain/数据字典.md`
- `docs/domain/权限矩阵.md`
- `docs/domain/业务规则.md`
- `backend/apps/training/`、`backend/apps/scheduling/`、`backend/application/`、`backend/interfaces/api/` 及相关测试

## 允许修改范围

- `.scratch/backend-v1/issues/` 中新增阶段 5 任务文件
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得修改 `.scratch/backend-v1/map.md`、业务代码、迁移、架构设计或 `docs/domain/`。总控验收后独占更新地图。

## 拆分边界

- 只覆盖训练记录及其媒体：一节课程最多一份训练记录；一份记录可有多条图片/视频媒体元数据。
- 训练记录必须绑定课程，不重复保存教练、会员、场馆或课程时间等可由课程推导的事实。
- 严格遵循课程状态、课程教练、账号状态、教练档案状态及老板/会员只读边界；不得自行增加老板代填、历史纸质记录导入、草稿/提交/审批、动作库或课包功能。
- 明确训练记录创建/修改、媒体添加/排序/删除与课程取消/修改之间的真实事务边界、锁顺序、唯一约束和 PostgreSQL 并发反例。
- 媒体阶段必须区分“数据库媒体元数据”和“实际文件对象”。生产文件存储厂商尚未确定，不得擅自选择；规划应给出不阻塞核心训练记录开发的接缝，并明确媒体正式上线前必须关闭的配置、格式、大小、数量和清理补偿事项。
- 不允许用数据库级联删除历史训练记录；若基线未授权删除训练记录，首版不提供删除命令。
- 每个实现任务应独占紧密相关文件，标明串并行关系；training 子路由已由真实根 URLConf 挂载，因此 API 任务扩展子路由即真实可达，末尾任务只读核对单次挂载并独占跨角色集成、真实 PostgreSQL 竞争及文件接缝验收。

## 验收标准

- 从任务 35 的真实代码状态出发给出无循环依赖图，避免并行任务共享核心文件。
- 持久化、纯规则/selector、应用命令/查询、HTTP API、媒体文件接缝及阶段整体验收分层清楚。
- 每项任务均列出精确必读上下文、允许修改范围、业务反例和可执行的 SQLite/PostgreSQL 验收命令。
- 数据库唯一约束保证“一课最多一档”；媒体排序、访问和删除语义不产生重复业务事实或孤儿引用。
- PostgreSQL 并发测试精确覆盖：同课双创建；创建记录分别与课程取消、课程修改竞争；媒体 add/sort/delete-request 分别与课程教练账号停用、教练档案停用竞争；同记录公开命令实际可达的账号行串行，以及通过真实 selector/命令组合观测 TrainingRecord 锚点和 Media 行锁。已取消课程媒体写只做普通锁后 `course_cancelled` 拒绝，不构造非法 media-vs-cancel 竞争。
- 明确哪些工作可在未选定生产文件存储前完成，哪些事项会阻塞媒体功能正式上线。
- 不扩张到历史导入、课包、财务、通知、动作库或前端。

## Answer

### 结果摘要

已从任务 35 验收后的真实代码状态出发，把阶段 5 拆为任务 37–43：

1. [任务 37](37-training-record-media-persistence.md)：训练记录与媒体元数据模型、增量迁移、约束和索引。
2. [任务 38](38-training-record-rules-selectors.md)：记录内容/权限纯规则、统一作用域及记录/媒体锁定 selector。
3. [任务 39](39-training-record-commands-queries.md)：训练记录创建/修改命令与角色查询。
4. [任务 40](40-course-training-record-guard.md)：以真实记录事实替换课程修改/取消的 fail-closed 探测。
5. [任务 41](41-training-media-commands-storage-port.md)：媒体元数据命令/查询及厂商中立文件端口与 fake 契约。
6. [任务 42](42-training-record-media-api.md)：扩展已经挂载的 training 子路由，完成训练记录和媒体薄 HTTP API。
7. [任务 43](43-stage5-integration-review.md)：只读核对根路由单次挂载，并独占跨角色 Session/CSRF、真实 PostgreSQL 竞争和文件接缝整体验收。

无循环依赖图为：

```text
36 → 37 → 38 → 39 ─┬→ 40 ─┐
                    └→ 41 ─┴→ 42 → 43
```

任务 40 与 41 在任务 39 resolved 后可并行：40 独占 `application/commands/scheduling.py`，41 串行接管 `application/commands/training.py`/`queries/training.py` 并新增 `application/ports.py`，生产文件不重叠。其余任务按依赖串行；任务 42 修改已挂载的 training 子路由后立即真实可达，任务 43 只拥有阶段级测试，不拥有或修改根 URLConf。

### 真实代码起点与边界决定

- `training` 当前只有 TrainingPlan；`application/commands/training.py` 和查询文件已被规划功能占用，因此记录与媒体命令不能安排成并行写同一核心文件，已拆为任务 39→41 串行。
- `application/commands/scheduling.py` 当前 `_require_no_training_record()` 在 TrainingRecord 模型出现后固定返回 `training_record_check_unavailable`。任务 40 专门替换该过渡接缝，并保留课程行为所有权，不让 training app 反向修改课程。
- 根 API 当前已 include `interfaces.api.training.urls`；任务 42 扩展该子路由后新端点立即从 `/api/v1/` 可达。任务 43 仅以真实根 URLConf 验证单次挂载/无遮蔽，没有虚假的“末尾才装配”步骤或根文件写权限。
- TrainingRecord 只保存 Course 一对一关系与五项内容；教练、会员、场馆、课程时间/状态均由 Course 推导。TrainingRecordMedia 只保存文件定位元数据与顺序，物理字节不进数据库。
- 训练记录没有删除任务或端点。媒体 record/uploaded_by 使用 PROTECT；同一 sort_order 合法，读取稳定次序为 `sort_order, uploaded_at, id`。媒体行是当前唯一保存 `storage_key` 的事实，在持久可重试补偿尚未设计前 DELETE 必须 fail closed、保留行/键且不调用文件端口，不能先删行再丢失清理定位。
- 创建/修改记录及媒体写入统一遵守 `账号 → 课程 → 教练 → 训练记录 → 媒体`，同类型 ID 去重升序；创建记录和添加媒体分别用课程行、记录行作为“不存在/尚无媒体行”时的串行锚点。

### 反例与验证分配

- 任务 37 双数据库精确验证一课一档、三类内容至少一项、媒体类型/非负大小/非负排序、索引，以及真实三类 PROTECT（record→course、media→record、media→uploaded_by）来源，不接受任意 IntegrityError或虚构第四类关系。
- 任务 38–42 分层覆盖 owner/coach/member/owner+coach、当前/原教练、正常/停用账号和档案、future/in-progress/finished/cancelled、范围外 404、只读边界、严格 JSON/query/multipart、排序完整集及事务回滚。
- 任务 43 使用真实 PostgreSQL 独立连接、不同 backend PID、数据库 blocker 观测和有限 timeout，分别签字：同课双创建；创建记录 vs 取消；创建记录 vs 修改；add/sort/delete-request 分别 vs 账号停用及教练停用。两条同课程媒体公开命令必先争用同一课程教练 Account 行，因此只把该行认作公共命令的真实 blocker；TrainingRecord 添加锚点和 Media ID 升序另用“测试事务持有目标 selector 锁 + 公共命令等待”及反向 selector 输入验证，绝不以上游账号锁冒充下游锁证明。每项均断言精确结果、最终数据库事实与端口调用次数。
- 每张任务均包含可直接执行的 SQLite 与 PostgreSQL 命令；持久化和末尾验收另含 `check` 与迁移漂移命令。规划任务没有业务代码变化，未运行后端测试。

### 媒体文件接缝与上线阻塞

在未选择生产存储前，可完成：媒体数据库模型/约束/排序、作用域与权限、元数据事务命令/查询、中性存储端口、可观察 fake、读取/排序接口，以及上传和删除端点对未配置存储/补偿的稳定 fail-closed 行为。删除失败必须保持媒体行和唯一 `storage_key`，文件端口调用为零。

媒体实际图片/视频功能正式上线前必须另行关闭并真实验收：

- 生产存储厂商或部署形态、真实适配器、访问 URL/授权与代码实际读取的配置；
- 图片/视频允许格式与内容识别方式、单文件大小、每记录数量和总量限制；
- 上传暂存、数据库回滚、提交后写入失败，以及仍持久保存 `storage_key`、可幂等重试的删除补偿事实和可观测机制；
- 真实适配器端口契约、上传/读取/删除、失败补偿集成测试，并同步 `.env.example` 与只记录真实成功命令的运行手册。

规划没有擅自选择本地磁盘、对象存储或云厂商，也没有虚构环境变量。任务 41/43 明确禁止把 fake 通过写成生产媒体上线通过。

### 修改文件

- 新增 `.scratch/backend-v1/issues/37-training-record-media-persistence.md`
- 新增 `.scratch/backend-v1/issues/38-training-record-rules-selectors.md`
- 新增 `.scratch/backend-v1/issues/39-training-record-commands-queries.md`
- 新增 `.scratch/backend-v1/issues/40-course-training-record-guard.md`
- 新增 `.scratch/backend-v1/issues/41-training-media-commands-storage-port.md`
- 新增 `.scratch/backend-v1/issues/42-training-record-media-api.md`
- 新增 `.scratch/backend-v1/issues/43-stage5-integration-review.md`
- 更新本任务的 `Progress` 与 `Answer`

未修改 `.scratch/backend-v1/map.md`、任何业务代码/迁移、配置、架构设计或 `docs/domain/`。

### 验证与遗留问题

- 已确认任务 35 为 `resolved`，任务 36 的 `Blocked by` 已解除后才认领。
- 静态核对 7 张任务均包含精确上下文、允许修改范围、业务反例、SQLite/PostgreSQL 命令和 Answer/Comments 交接区。
- 依赖图无循环；唯一可并行的任务 40/41 不共享生产文件；任务 42 等待二者并独占已挂载 training 子路由文件，任务 43 仅独占阶段验收测试，所有任务允许文件无重叠并发写。
- 范围搜索确认任务中未加入历史导入、课包、财务、通知、动作库、前端或老板代填。
- 遗留问题仅为业务基线已经明确“待确定”的媒体生产存储、格式/大小/数量与清理补偿；这些不阻塞训练记录核心和媒体元数据开发，但阻塞实际文件上传功能正式上线。

## Comments

### 独立审查（窗口 1，2026-08-11）

结论：**暂不通过。** 依赖图、一课一档事实、角色权限和范围控制总体正确，但当前任务 37–43 仍有 4 项 Standards 可执行性问题与 2 项 Spec 缺口。以下均为规划文件问题；本次未修改子任务、业务源码或总控地图。

#### Standards Findings

1. **[P1] 任务 41 的媒体删除失败契约在当前持久化形态下不可安全实现。** `41-training-media-commands-storage-port.md` 要求先提交数据库媒体行删除，再通过 `on_commit` 清理 `storage_key`，同时要求存储异常不能伪装为数据库成功。提交后数据库删除已不可回滚，而被删除行是唯一保存 `storage_key` 的事实；若存储端口抛错，物理对象仍存在、数据库键已丢失，后续命令无法定位或幂等重试。最小反例：fake 的 delete 抛错，HTTP 返回失败，但媒体行已不存在且文件仍在。任务 41/42 必须在规划中二选一：引入明确、持久且可重试的补偿事实与稳定“已提交但清理待处理”语义；或在真实补偿方案落地前让物理删除 fail closed/保持上线阻塞，不能把 `on_commit` 异常描述成可回滚的事务失败。
2. **[P2] training 路由所有权描述与真实挂载状态不一致。** 真实 `backend/interfaces/api/urls.py` 已 include `interfaces.api.training.urls`；任务 42 直接修改现有 `training/urls.py` 后，新端点会立即从真实 `/api/v1/` 可达。因而“任务 42 不装配根路由”只能表示“不修改根文件”，任务 43 已不存在新的 training include 可独占；但任务 43 的目标和允许范围仍写“独占训练根路由装配”并允许同时修改 `backend/interfaces/api/urls.py`、`backend/config/urls.py`。最小反例：任务 42 完成后直接使用真实根 URLConf 请求新端点即可命中。应明确由任务 42 承担“扩展已挂载 training 子路由”，任务 43 只验证单次挂载并移除无必要的根路由写权限；或另建未挂载子 URLConf，真正把 include 留给任务 43。
3. **[P2] 任务 37 要求了不存在的第四类 PROTECT 关系。** 权威 `data-model.md` 与任务 37 的目标模型只有三条新 PROTECT：`TrainingRecord.course`、`TrainingRecordMedia.record`、`TrainingRecordMedia.uploaded_by`。任务 37 却要求“四类 PROTECT 证据必须隔离”。最小反例：执行窗口只能证明三类；为满足“四类”将被迫扩张模型或测试无关关系。应改为逐名验证上述三类。
4. **[P2] 任务 43 的媒体竞争矩阵、锁点和精确结果仍不够可执行。** “媒体添加/排序/删除分别与课程状态变化、账号停用、教练停用竞争”可被解释为三条代表用例，也可被解释为 3×3；未逐场景指定双方不同 actor/backend PID、真实最早共享锁、`pg_blocking_pids` 证据、允许的精确错误/终态以及删除清理调用次数。最小反例：只实现 add×cancel、sort×account-disable、delete×coach-disable 三例，仍可声称字面覆盖，却遗漏其余组合；失败方返回任意 `ApplicationError` 也可能未被禁止。应像任务 35 最终并发票一样逐项列出实际需要的矩阵、真实 blocker、稳定错误、终态和外部副作用次数。

#### Spec Findings

1. **[P1] 任务 43 未明确要求 `update_course` 与 `create_training_record` 的真实 PostgreSQL 竞争。** 任务 40 只做普通双数据库守卫测试并明确把真并发留给任务 43；任务 43 只明确展开“创建记录与取消课程竞争”，末尾“课程 update/cancel 与记录存在性回归”没有要求 update 竞争的独立连接、真实课程锁 blocker、稳定结果或最终状态。权威 `transactions-concurrency.md` 明确要求“修改/取消课程与创建训练记录竞争”。最小反例：把 `update_course` 的训练记录存在性检查错误移到课程锁外；任务 40 普通测试和当前明确的 cancel 竞争仍可全绿，却可能并发形成课程已修改且记录按旧课程事实创建。应分别冻结 create-record vs update-course、create-record vs cancel-course，沿用任务 35 的不同连接/PID、数据库 blocker、有限 timeout、精确结果与合法终态。
2. **[P1] “媒体写入与课程状态变化/取消竞争”不是合法生命周期中的真实双成功候选。** 媒体操作前必须已有 TrainingRecord；记录只能在 `now >= starts_at` 后创建。课程 update/cancel 则只允许待上课且无训练记录。只要媒体存在，公开 update/cancel 必然因课程已开始或已有记录拒绝，无法构造双方原本都有成功资格的真实业务竞争；使用非法 ORM 状态或互相矛盾的注入时钟不能作为生产并发签字。最小反例：删除媒体命令对 Course 的行锁，仅保留课程已开始/已有记录时 cancel 必拒绝，所谓 media-vs-cancel 测试仍可能全绿。应把该项改为已取消课程媒体写的普通锁后稳定拒绝；真实 PostgreSQL 媒体竞争聚焦业务基线明确的 media write vs account disable、media write vs coach disable，以及同记录媒体操作/反向媒体 ID 锁序。课程状态竞争由上一项 create-record vs update/cancel 闭合。

#### 已通过核对

- 依赖图 `36→37→38→39→(40||41)→42→43` 无循环；40/41 的生产文件不重叠，39→41 避免并发修改 training commands/queries。
- TrainingRecord 使用 Course 一对一且只保存五项记录内容；未重复教练、会员、场馆、课程时间或状态。一课一档有数据库唯一约束任务。
- 创建/修改仅课程教练可写，账号正常、教练在职、课程已开始且未取消；owner/member 只读，owner+coach 不能借 owner 分支代填，原课程教练可维护自己的历史记录。
- 没有训练记录 DELETE、老板代填、历史纸质记录/课程导入、草稿审批、动作库、课包、财务、通知或前端扩张。
- 媒体元数据与物理文件端口已分离，未选择生产厂商或虚构配置；厂商/部署、格式识别、大小/数量、授权、上传与删除补偿、真实适配器、`.env.example` 和运行手册均明确列为正式上线阻塞。
- 任务 37–42 均列出 SQLite 与 PostgreSQL 专项命令；任务 43 列出双数据库全量、迁移漂移和 PostgreSQL 并发专项。规划未改业务代码，因此本次未运行后端测试。

修正以上规划缺口后再独立复审；当前不签字通过。

### 独立审查返修（窗口 3，2026-08-11）

已只修改任务 36–43 的规划文件，逐项关闭本轮 4 项 Standards 与 2 项 Spec 缺口：

1. 任务 41 不再要求先提交媒体行删除再 `on_commit` 清理。生产补偿未就绪时 DELETE 稳定 `media_storage_unavailable`，媒体行和唯一 `storage_key` 保留、端口零调用；未来上线必须先有持久、幂等、可重试且保留键的清理事实或经真实适配器证明等价安全的契约。
2. 任务 42 明确扩展当前已经挂载的 `interfaces.api.training.urls`，完成即从真实 `/api/v1/` 可达；任务 43 移除两个根 URLConf 的写权限，只读验证单次挂载。
3. 任务 37 将错误的“四类 PROTECT”修正为逐名验证三类真实关系：TrainingRecord.course、TrainingRecordMedia.record、TrainingRecordMedia.uploaded_by。
4. 任务 43 明列 add/sort/delete-request 分别与账号停用、教练停用的矩阵；同课程公开媒体命令只按实际可达的 Account 行串行验收精确终态。TrainingRecord 锚点和反向 Media ID 锁序另由独立测试持锁事务与 selector/公共命令组合观察目标行真实阻塞，不以上游 Account 锁替代下游证明；全部要求不同 backend PID、`pg_blocking_pids` 等证据、精确结果/error code、最终事实和端口调用次数。
5. 单独加入 `update_course` vs `create_training_record` 真 PostgreSQL 竞争。记录先提交时 update 必拒绝；update 先提交时记录方必须锁后按新课程/新教练事实成功或精确拒绝，禁止留下旧课程关系语义。
6. 删除不合法的“媒体写 vs 课程取消双成功竞争”假设：已有媒体必然已有记录，而取消要求待上课且无记录，因此只保留已取消课程媒体写的普通锁后稳定拒绝；真并发集中到账号/教练停用和同记录媒体操作。

重新核对后的依赖仍为 `36→37→38→39→(40||41)→42→43`，无循环；40/41 是唯一并行分支且生产文件不重叠。42 独占 training API 子路由，43 只拥有三个阶段测试文件。任务 36 保持 `resolved`；未修改总控 map、业务源码、迁移、架构或 `docs/domain/`。本次是规划返修，没有运行后端测试；已通过静态逐文件核对验证依赖、允许范围、反例和双数据库命令仍完整。

### 独立最终复审（窗口 1，2026-08-11）

结论：**仍暂不通过。** 上次六项问题中四项已真实关闭，但剩余两个最小反例：

1. `.scratch/backend-v1/issues/36-plan-training-records-media.md` 的总体验收标准仍写“媒体写入与课程/教练状态变化”的 PostgreSQL 竞争必验，与同文件后文及任务 43 明确“media vs cancel 不作为真并发签字”直接矛盾。最小反例：执行窗口仍可依据该总体验收文字，用非法 ORM 状态或矛盾时钟构造 media-vs-cancel 并声称满足规划。应精确改为：同课双创建、创建记录分别 vs 课程取消/修改、媒体写 vs 账号/教练停用及同记录媒体操作；已取消课程媒体写只做普通锁后拒绝。
2. `.scratch/backend-v1/issues/43-stage5-integration-review.md` 的同记录 add×add、sort×sort、sort×delete-request、delete-request×delete-request 要求“真实记录/媒体 blocker”并据此证明反向媒体 ID 无死锁，但合法媒体写只能由该 Course 唯一课程教练账号执行。两条公开命令必然先锁同一个 actor Account 行，第二事务会在账号锁处提前串行，不可能并发到 TrainingRecord/Media 锁。最小反例：破坏媒体 selector 的 ID 升序，当前公共命令竞争仍可能因共享账号行锁全部通过。应把公共命令场景的真实 blocker 明确为共享 Account 行并验证精确终态；TrainingRecord 添加锚点和媒体 ID 升序应由 selector/立即求值/静态排序测试冻结，不能宣称公共命令形成真实媒体锁交错，除非领域另行授权同一课程存在多个合法教练账号。

本轮仅写入任务 36 Comments，未修改子任务、业务源码或总控地图。关闭上述两处后再签字。

### 最终复审反例返修（窗口 3，2026-08-11）

已只修改任务 36–43 规划文件关闭最后两项：

1. 任务 36 总体验收不再含糊要求“媒体写与课程状态变化”竞争，现精确列为：同课双创建、创建记录分别 vs update/cancel、媒体写分别 vs 账号/教练停用，以及同记录实际可达锁证据；media-vs-cancel 明确仅做已取消课程普通拒绝。
2. 同课程媒体公开命令只能由唯一课程教练账号执行，必先在同一 Account 行串行。任务 43 现在如实把公共命令 blocker 认定为 Account 行，不再声称由此证明 TrainingRecord/Media 锁交错；另设真实 PostgreSQL 目标锁测试，由独立测试事务直接持有 training selector 取得的 TrainingRecord/Media 行锁，公共命令在完成上游锁后必须真实阻塞于目标行，并以 `pg_blocking_pids`、精确命令结果和最终事实验收。媒体 ID 升序/无死锁由两个独立 selector 事务以相反输入取得同一媒体集合，观察真实 Media blocker 后均返回 ID 升序证明。

依赖图和允许文件未变化；任务 43 仍只修改阶段测试文件，测试可调用公开命令与 app 所属 selector，不修改实现。任务 36 保持 `resolved`，未修改源码、map、架构或领域文档。

### 独立最终签字（窗口 1，2026-08-11）

**通过。** 最后两个反例均已真实关闭，未发现剩余最小反例：

- 任务 36 的 PostgreSQL 矩阵已删除含糊的“媒体写 vs 课程状态变化”，精确限定为记录创建分别 vs update/cancel、媒体写分别 vs 账号/教练停用及同记录合法操作；任务 41/43 明确 media-vs-cancel 不是真并发候选，已取消课程 add/sort/delete-request 只做普通锁后 `course_cancelled` 拒绝，并断言元数据、行/键及端口调用不变。
- 同课程公共媒体命令如实承认会先在唯一课程教练 Account 行串行：各 worker 使用独立 backend PID，以数据库 blocker 只证明 Account 等待，不再冒充 TrainingRecord/Media 锁交错，并冻结 add×add、sort×sort、sort×delete-request、delete-request×delete-request 的精确结果、最终事实和端口次数。
- TrainingRecord 锚点由独立测试事务只持 training selector 取得的目标记录行锁，公共 add 完成上游锁后必须由 PostgreSQL blocker 证据证明等待该目标行；释放后精确成功并核对唯一新增媒体及无其他变化。
- Media 行锁分别通过公共 sort/delete-request 等待独立 selector 持锁事务验证；反向 media ID 锁序由两个独立 selector 事务对同一媒体集合传入正序/反序 ID，观察真实 Media blocker 后在有限 timeout 内均返回相同 ID 升序、无死锁且无数据变化。
- 任务 43 统一要求独立连接/PID、`pg_blocking_pids` 或等价数据库证据、有限 lock/test timeout、无 sleep/同连接模拟/mock 行锁，以及每方精确返回、最终数据库事实和文件端口调用次数。

本次为规划静态复审，没有业务代码可运行；仅追加任务 36 Comments，未修改子任务、业务源码或总控地图。任务 36–43 在本次限定复审范围内正式签字通过。
