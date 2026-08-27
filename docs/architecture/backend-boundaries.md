# 后端模块边界与代码分层

## 目的与约束

后端按业务事实的所有权拆分 Django 应用，按调用方向分层。拆分的首要目标是让每项事实只有一个写入所有者，同时让排课、会员分配、停用和训练记录等跨对象操作只有一个事务协调入口。

首版采用五个持久化 Django 应用，以及两个不持有模型的外围包：

```text
backend/
├── config/                  # Django 配置、URL 装配、ASGI/WSGI
├── interfaces/api/          # HTTP/DRF 适配器
├── application/             # 用例命令、授权、事务与跨对象查询
└── apps/
    ├── accounts/            # 账号、角色、账号角色关系
    ├── people/              # 教练、会员、会员当前教练关系
    ├── venues/              # 场馆
    ├── scheduling/          # 课程及派生状态、时间可用性
    └── training/            # 训练规划、训练记录、训练记录媒体
```

`application` 和 `interfaces/api` 是普通 Python 包，不注册为 Django app，不拥有模型或迁移。实际项目根目录名称可在创建骨架时决定，但上述边界和依赖方向保持不变。

## 应用边界与对象归属

| 应用 | 拥有的事实 | 不负责的事项 |
|---|---|---|
| `accounts` | 用户账号、角色、账号角色关系、账号状态；首个老板之外的账号角色生命周期规则 | 教练或会员业务档案、对象级业务授权 |
| `people` | 教练、会员、会员当前教练 ID、个人/训练资料和档案状态 | 账号登录、历史分配记录、课程事实 |
| `venues` | 场馆资料和运营状态 | 预先保存的空闲/占用状态 |
| `scheduling` | 课程、安排状态、取消信息；基于当前时间计算的展示状态和实时可用性查询 | 训练记录内容、训练规划 |
| `training` | 训练规划、训练记录和训练记录媒体的元数据及顺序 | 文件存储实现、课程安排事实 |

领域文档中的对象全部有唯一归属：用户账号属于 `accounts`；教练和会员属于 `people`；场馆属于 `venues`；课程属于 `scheduling`；训练规划、训练记录和训练记录媒体属于 `training`。认证支持数据中的角色和账号角色关系也只属于 `accounts`。

这些边界足够小，因为账号、人员、场馆、排课和训练各自拥有独立的生命周期与规则；又没有细碎到“一模型一应用”：教练与会员共享档案和当前负责关系，训练规划、记录和媒体共享课程训练语境与权限链。课程保持为关系中心，但不因此取得其他对象的所有权。

## 分层与代码落点

### 模型与局部规则

- 模型放在拥有该事实的 `apps/<app>/models.py`；模型较多时可拆为 `models/` 包，但模型所有权不变。
- 数据库内可表达的事实约束放在模型字段、`UniqueConstraint`、`CheckConstraint` 和迁移中。
- 只依赖参数或单个所属对象的纯规则放在 `apps/<app>/rules.py`。模型可保留简单派生属性，例如课程展示状态；不得在模型方法中发起跨应用查询或开启事务。
- 跨应用外键在模型中使用字符串引用或 `settings.AUTH_USER_MODEL` 声明，避免为了关系声明导入另一个应用的模型类。

### 查询

- 单应用、无副作用、无权限含义的可复用 ORM 查询放在 `apps/<app>/selectors.py`。selector 不决定“当前用户是否可看”。
- 面向调用者、需要权限判断或跨应用组合的查询放在 `application/queries/<use_case>.py`。它返回明确的 DTO/值对象或受控 QuerySet，不把任意 ORM 能力暴露给视图。
- 时间可用性由 `scheduling` 的实时课程查询得出，不持久化占用状态。
- 视图和 serializer 禁止直接执行 ORM 查询；这保证查询语义和可见范围只有一个入口。

### 命令与跨对象协调

- 所有公开写用例放在 `application/commands/<use_case>.py`。一个业务动作只有一个命令入口；视图、管理命令和异步任务若将来需要执行同一动作，都调用同一入口。
- 命令负责按顺序完成：加载并加锁、授权、当前状态与跨对象规则校验、调用所属应用的纯规则/局部变更、保存、提交后副作用。
- 应用内部不再提供可绕过用例命令的“服务层”。必要的无 I/O 变换留在 `rules.py`，必要的低层查询留在 `selectors.py`。

跨对象写用例的唯一协调入口如下：

| 用例族 | 唯一入口所在位置 | 被改变事实的所有者 |
|---|---|---|
| 增减角色、档案绑定/解绑、账号停用 | `application/commands/accounts.py` | `accounts`，必要时协调 `people` |
| 分配、更换、解除当前教练；人员启停 | `application/commands/people.py` | `people`，并查询/锁定 `accounts`、`scheduling` |
| 场馆启停 | `application/commands/venues.py` | `venues`，并查询/锁定 `accounts`、`scheduling` |
| 创建、修改、取消课程 | `application/commands/scheduling.py` | `scheduling`，并协调账号、教练、会员和场馆 |
| 创建/修改训练规划、训练记录和媒体 | `application/commands/training.py` | `training`，并协调账号、人员和课程 |

文件可在用例增多时拆成同名子包，但一个动作不得在两个模块各有一套实现。命令可以调用所属应用 selector 和规则，不得调用另一个公开命令来拼装事务；共享的读取或纯校验应下沉为 selector、policy 或 rule，以免形成嵌套事务和隐式副作用。

### 权限校验

- DRF permission class 只做粗粒度入口检查，例如“已认证”，不承载老板、当前教练、课程教练或历史只读等业务规则。
- `accounts/policies.py` 提供账号正常、角色集合等纯判定；对象所属应用的 `policies.py` 提供基于已加载对象的纯判定。
- `application` 的命令和查询负责组合 policy，并在读取或锁定最新数据后执行对象级授权。授权失败和业务规则失败使用稳定的应用错误，不把数据库异常直接传给 API。
- 多角色账号按角色权限并集判定，但每个具体动作仍经过对应的对象级 policy。

### 事务、锁与副作用

- 只有公开写命令定义事务边界；每个命令最外层使用一个 `transaction.atomic()`，校验和保存处于同一事务。
- 需要一致性的读取由命令调用显式的锁定 selector（例如 `select_for_update()`）。锁定 selector 不自行开启事务，并只从命令层调用。
- 命令严格遵守业务基线规定的固定类型顺序：账号、角色、课程、教练、会员、训练规划、场馆、训练记录、媒体；同类型对象按 ID 升序。不可依赖 Python 调用顺序碰巧满足加锁顺序。
- 唯一约束和并发冲突由命令在最窄范围捕获并转换为应用错误，例如并发创建训练规划时转换为“该会员已有训练规划”。API 层只把应用错误映射为 HTTP 响应。
- 文件写入/删除等外部副作用通过 `application/ports.py` 定义的存储端口隔离，并使用 `transaction.on_commit()` 安排提交后的动作；实际补偿和存储方案留给媒体设计任务决定。
- SQLite 用于普通规则和用例开发；涉及行锁、时间冲突和唯一约束竞争的正确性必须在 PostgreSQL 集成测试中验证。

## 依赖规则

允许的源码依赖方向是：

```text
config ──> interfaces/api ──> application ──> apps/*
                                      └─────> application/ports
基础设施适配器 ──> application/ports
```

持久化关系的概念方向如下：

- `accounts` 不依赖其他业务应用。
- `people` 只通过账号外键依赖 `accounts`。
- `venues` 不依赖其他业务应用。
- `scheduling` 的课程关系指向 `people`、`venues` 和账号，但其规则代码不反向取得这些对象的写所有权。
- `training` 的记录关系指向 `scheduling` 和账号；训练规划指向 `people`。它不修改课程、人员或账号事实。
- `application` 可以依赖全部五个应用，并是唯一允许协调多个应用写入的层。
- `interfaces/api` 只依赖 `application` 的命令、查询、DTO 和错误，不直接依赖 ORM 模型或 selector。

以下依赖禁止出现：

- `apps/*` 依赖 `application` 或 `interfaces/api`。
- 一个应用的 model、rule 或 selector 导入另一个应用的命令。
- `people` 或 `venues` 反向依赖 `scheduling` 来判断能否停用；该判断由 `application` 协调。
- `scheduling` 或 `training` 直接修改 `accounts`、`people`、`venues` 中的对象。
- serializer、view、signal 或 `save()` override 实现跨对象业务流程。
- Django signal 承担必须同步成功的业务规则。signal 只可用于非关键、可重建的技术性观察，首版默认不用。
- 两个公开命令互相调用，或通过嵌套命令隐式扩大事务。

虽然 Django 迁移会记录外键依赖，Python 业务代码仍遵守上述方向。反向业务需要一律上提到 `application`，不得以“方便查询”为由制造 app 间循环导入。

## HTTP 适配器保持薄层

一次 API 请求只允许执行以下步骤：

1. serializer 校验传输格式并转换为命令输入 DTO；不做 ORM 查询和业务授权。
2. view 调用一个 `application` 命令或查询，并传入当前账号 ID、输入数据和显式时钟。
3. `application` 完成授权、事务、规则校验与读写。
4. view 将 DTO 或稳定应用错误映射为响应。

视图不得自行检查时间冲突、会员归属、课程状态、档案状态或角色组合，也不得捕获裸 `IntegrityError` 直接拼响应。这样，同一用例从 API、测试或将来的管理命令调用时不会出现不同规则。

## 可测试性与替换边界

- `rules.py` 和 `policies.py` 是纯函数，可用无数据库单元测试覆盖边界组合。
- `application` 命令以显式参数接收当前时间；文件存储等外部系统通过 `application/ports.py` 的小接口注入，测试可替换为 fake。
- ORM selector 与命令使用 Django 数据库测试覆盖；普通业务逻辑可在 SQLite 运行。
- PostgreSQL 测试覆盖 `transaction.atomic()`、`select_for_update()`、冲突查询、固定加锁顺序和并发唯一约束转换。事务实现不藏在 view、signal 或 repository mock 后面。
- 不为 Django ORM 建立通用 repository 抽象；只有出现真实替换需求的外部能力才定义端口，避免产生复制 QuerySet 的薄封装。

## 后续设计必须保持的检查项

- 每个新模型必须指明上述五个应用之一为唯一所有者。
- 每个写 API 必须对应一个公开命令，并明确最外层事务与锁顺序。
- 每个读 API 必须对应一个应用查询，并在其中完成可见范围授权。
- 任何需要跨应用反向查询才能变更状态的规则，都由 `application` 协调。
- 任何数据库异常对外返回前都转换为稳定应用错误。

