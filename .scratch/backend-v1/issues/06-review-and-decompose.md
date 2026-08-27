# 06 技术设计总审查与首阶段拆分

Status: ready-for-agent
Progress: resolved
Type: planning
Blocked by: 01, 02, 03, 04, 05

## 目标

检查五份技术设计能否共同实现业务基线，并把“项目骨架与可运行环境”拆成单窗口可完成的小任务。

## 必读上下文

- `.scratch/backend-v1/map.md`
- `docs/architecture/` 中 01-05 产生的全部设计文件
- `docs/domain/` 五份业务基线，仅在核验具体问题时按需读取

## 交付物

- 在 `.scratch/backend-v1/issues/` 新增下一阶段任务文件。
- 更新 `.scratch/backend-v1/map.md` 的任务、依赖和 Decisions so far。
- 必要时在原设计任务的 Comments 中提出返工项。

## 拆分要求

- 每个任务应能在一个独立窗口内完成并验证。
- 每个任务列出精确的必读上下文、允许修改的范围和验收命令。
- 不把多个无关模块塞进同一任务。
- 后续阶段继续滚动拆分，不一次创建整个项目的全部票据。

## Answer

### 结果摘要

已审查 `backend-boundaries.md`、`api-auth-permissions.md`、`data-model.md`、`transactions-concurrency.md`、`testing-and-environments.md` 及两份已接受 ADR，并按需核验五份业务基线。五份设计在事实所有权、角色/对象权限、模型约束、事务锁顺序、稳定错误和测试层级之间没有发现需要返工的业务语义冲突。

审查发现的实施闭环缺口均已转化为下一阶段任务：项目目录尚未落盘；当前机器没有可从 PATH 调用的 Python；Django 自定义用户必须早于首次迁移；首个老板缺少部署启动入口；Docker daemon 与 PostgreSQL 环境尚未得到真实验证。已新增任务 07-11，严格限定为“项目骨架与可运行环境”，未拆分后续业务 API 或完整项目。

### 一致性审查结论

- 路径闭环：五应用、`application`、`interfaces/api` 的设计路径一致，但仓库尚无代码。任务 08 将源码根固定为 `backend/` 并建立精确包结构。
- 认证启动闭环：Session/CSRF 契约、`UserAccount.status` 派生 `is_active` 和自定义用户模型一致；实施必须先建骨架但禁止迁移，再由任务 09 设置 `AUTH_USER_MODEL` 并独占项目第一次迁移。任务 10 单独提供首老板部署入口，不把它伪装成普通业务 API。
- 模型/事务闭环：数据库只保证行内与唯一事实，跨行角色、归属、状态迁移和排课冲突由公开命令在 PostgreSQL 锁内保证；SQLite 不能签字并发结论，五份设计表述一致。
- 环境/测试闭环：测试层级与模型和事务设计匹配，但当前没有项目 Python，Docker daemon 也未验证。任务 07 建立可重复 Python/依赖入口，任务 11 真实启动 PostgreSQL并在成功后才写运行手册。
- API 闭环：资源路径、身份状态、401/403/404/409 和薄 HTTP 适配器与应用层边界一致。公开登录和业务端点不属于当前骨架阶段，未提前创建实现票据。

### 新增任务

- `.scratch/backend-v1/issues/07-python-toolchain.md`：项目 Python、依赖清单和运行时 ADR。
- `.scratch/backend-v1/issues/08-django-skeleton.md`：Django 路径、五应用空骨架、Session/CSRF/DRF 与配置烟雾测试；明确禁止迁移。
- `.scratch/backend-v1/issues/09-auth-model-first-migration.md`：自定义账号、角色、账号角色和项目第一次迁移。
- `.scratch/backend-v1/issues/10-first-owner-bootstrap.md`：首老板部署管理命令与 Session 认证基础烟雾测试。
- `.scratch/backend-v1/issues/11-postgres-and-runbook.md`：真实 PostgreSQL Compose 环境、双数据库配置和经实际执行的本地运行手册。

### 改动文件

- 新增上述五个任务文件。
- 更新 `.scratch/backend-v1/map.md`：任务 06 resolved，新增阶段 1、依赖、决策和 Fog。
- 更新本任务文件的进度与完整 Answer。
- 未修改 `docs/domain/`、五份架构设计、ADR 或任何业务代码。

### 验证命令与结果

使用 PowerShell 对任务 01-05 的 `Progress`、任务 07-11 的编号/进度/依赖、必读上下文路径、允许修改范围、验收命令和 Answer 占位进行结构检查；确认 map 中任务 06 为 resolved、任务 07 为 open、任务 08-11 为 blocked，任务路径均存在且依赖链为 `06 → 07 → 08 → 09 → 10 → 11`。

环境探测结果：`python`、`pip`、`uv`、`poetry` 不可用，`py -0p` 返回未安装 Python；Codex 内部 Python 3.12.13 仅用于确认兼容候选，明确禁止写入项目运行入口。Docker CLI 29.6.2 可找到，但当前默认权限无法连接 Docker daemon。这两项不是本设计审查可静默绕过的问题，已分别写入任务 07 和 11 的阻塞规则。

本任务不创建代码，因此未运行 Django、迁移或测试命令。

### 设计决定

- 实施源码根固定为 `backend/`，不再把实际项目根留给各窗口自行决定。
- 下一阶段采用严格串行依赖，避免在默认用户迁移后再切换 `AUTH_USER_MODEL`。
- 运行时目标为 CPython 3.12 与 Django 5.2 LTS；实际补丁版本和 pip 依赖解析由任务 07 成功安装后写入固定 ADR/依赖记录。
- 首老板启动命令和 PostgreSQL 环境属于“可运行”的必要前提，但公开登录 API、账号管理 API 和其他业务模块继续滚动拆分，不在本阶段提前展开。

### 遗留问题

- 任务 07 可能需要用户授权安装 CPython 3.12；未获得项目可用运行时前不得领取任务 08。
- 任务 11 可能需要 Docker daemon 权限或启动外部应用；真实 PostgreSQL 未运行前不得声称迁移或并发环境可用。
- 媒体存储、部署方式和媒体限制仍未决定，按业务基线继续延期，不阻塞项目骨架。
