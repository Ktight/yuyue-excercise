# 07 Python 工具链与依赖基线

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 06

## 目标

为后端建立可重复调用的项目 Python 环境和最小依赖清单，使后续窗口不依赖 Codex 内部运行时或未记录的全局包。

## 必读上下文

- `docs/architecture/backend-boundaries.md`
- `docs/architecture/api-auth-permissions.md`
- `docs/architecture/testing-and-environments.md`

## 允许修改范围

- `.gitignore`
- `.python-version`
- `requirements/`
- `docs/adr/0003-python-312-django-52-pip-toolchain.md`
- 本任务文件的 `Progress`、`Answer`

不得创建 Django 项目、应用、模型或业务代码，不得修改 `docs/domain/` 或 `map.md`。

## 实施要求

- 使用 CPython 3.12 最新可用补丁版本和 Django 5.2 LTS 最新补丁版本；Django 与 DRF 必须是官方支持的组合。
- 使用标准 `venv + pip`，项目虚拟环境固定为 `.venv/` 并加入 `.gitignore`。
- 依赖至少覆盖 Django、Django REST framework、PostgreSQL 驱动、环境变量/数据库 URL 读取、pytest 与 pytest-django；生产依赖和开发依赖分文件，直接依赖使用受控版本范围。
- 安装成功后记录实际解析版本；不得把 Codex 缓存目录中的 Python 路径写入项目文件或运行手册。
- 当前机器 `python`、`pip` 不在 PATH，`py` 也未发现已安装 Python。若无法在获得用户授权后提供可长期调用的 CPython 3.12，则将本任务标记为 `blocked`，唯一阻塞条件写为“缺少项目可用的 CPython 3.12”，不得以内部文档运行时冒充项目环境。
- 将跨任务运行时与依赖管理决定写入 ADR，后续任务只依赖 `.venv` 和已提交依赖清单。

## 交付物

- 可用但不提交的 `.venv/`。
- `.python-version`、依赖清单和必要的锁定/解析版本记录。
- 忽略虚拟环境、Python 缓存、本地数据库、`.env` 和测试缓存的 `.gitignore`。
- `docs/adr/0003-python-312-django-52-pip-toolchain.md`，记录运行时、框架系列和依赖管理决定。

## 验收命令

在 PowerShell、工作目录 `D:\newyoga` 执行：

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements\dev.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import django, rest_framework, psycopg, pytest; print(django.get_version(), rest_framework.VERSION, psycopg.__version__, pytest.__version__)"
```

验收必须记录每条命令的退出码和实际版本。不得在命令未成功时编写“已可运行”的结论。

## Answer

### 结果摘要

已建立可长期调用的项目 Python 工具链。机器安装了 Python Software Foundation 官方签名的用户级 64 位 CPython 3.12.10，Windows Launcher 可通过 `py -3.12` 找到该解释器；项目 `.venv/` 由该解释器使用标准 `venv` 创建，不依赖 Codex 内部运行时。

生产与开发直接依赖已分离并使用受控系列范围；当前完整精确解析记录在 `requirements/resolved.txt`。最终安装版本为 Django 5.2.16、Django REST framework 3.17.1、Psycopg 3.2.13、django-environ 0.12.1、pytest 9.1.1、pytest-django 4.12.0，`pip check` 无破损依赖。

CPython 3.12.13 是当前 3.12 安全源码版本，但官方不再提供该版本的 Windows 二进制安装器；3.12.10 是最新官方可安装的 Windows 3.12。Django 5.2.17 的安全发布说明已于当天公布，但 PyPI/实际 pip 索引尚未发布该包，当前最新可安装补丁为 5.2.16；该差异已记录在 ADR。

### 改动文件

- `.gitignore`：忽略 `.venv/`、Python 与测试缓存、本地 SQLite 数据库和 `.env`，保留未来的 `.env.example`。
- `.python-version`：固定 `3.12.10`。
- `requirements/base.txt`：Django、DRF、Psycopg 3 binary 与 django-environ 生产直接依赖范围。
- `requirements/dev.txt`：引用生产依赖并追加 pytest、pytest-django。
- `requirements/resolved.txt`：本次 Windows x64 / CPython 3.12.10 成功环境的精确完整解析。
- `docs/adr/0003-python-312-django-52-pip-toolchain.md`：记录运行时、Django/DRF 系列、venv + pip、依赖文件职责和更新规则。
- `.scratch/backend-v1/issues/07-python-toolchain.md`：任务状态和本交接记录。

本地另有未提交的 `.venv/`。用户级 CPython 安装位于系统用户程序目录，不把其绝对路径写入项目依赖文件或运行手册。未创建 Django 项目、应用、模型或业务代码；未修改 `map.md` 或 `docs/domain/`。

### 验收命令与结果

工作目录均为 `D:\newyoga`，命令通过获批的系统环境执行。

| 命令 | 退出码 | 关键结果 |
|---|---:|---|
| `py -3.12 --version` | 0 | `Python 3.12.10` |
| `py -3.12 -m venv .venv` | 0 | 创建 `.venv/` |
| `.\.venv\Scripts\python.exe -m pip install --upgrade pip` | 0 | pip 从 25.0.1 升级到 26.2 |
| `.\.venv\Scripts\python.exe -m pip install -r requirements\dev.txt` | 0 | 成功安装全部生产和开发依赖 |
| `.\.venv\Scripts\python.exe -m pip check` | 0 | `No broken requirements found.` |
| `.\.venv\Scripts\python.exe -c "import django, rest_framework, psycopg, pytest; print(django.get_version(), rest_framework.VERSION, psycopg.__version__, pytest.__version__)"` | 0 | `5.2.16 3.17.1 3.2.13 9.1.1` |

为保证记录真实，验收过程中还出现并处理了两次非最终失败：

1. 初次使用 `Django>=5.2.17,<5.3` 安装退出码 1；pip 明确列出的最高 5.2 补丁为 5.2.16。核对 PyPI 发布历史后将范围调整为 `Django>=5.2.16,<5.3`，再次执行同一验收命令退出码 0。
2. 首次在受限沙箱直接执行 `.venv` 的 `pip check` 退出码 1，原因是沙箱拒绝调用仓库外的用户级基础解释器；按系统批准流程执行完全相同命令后退出码 0。该失败不是 Python 或依赖错误。

额外执行 `.\.venv\Scripts\python.exe -m pip freeze`，退出码 0；输出已逐项写入 `requirements/resolved.txt`。

### 实际精确版本

```text
Python==3.12.10
pip==26.2
asgiref==3.12.1
colorama==0.4.6
Django==5.2.16
django-environ==0.12.1
djangorestframework==3.17.1
iniconfig==2.3.0
packaging==26.2
pluggy==1.6.0
psycopg==3.2.13
psycopg-binary==3.2.13
Pygments==2.20.0
pytest==9.1.1
pytest-django==4.12.0
sqlparse==0.5.5
typing_extensions==4.16.0
tzdata==2026.3
```

### 设计决定

- 项目使用官方 Windows CPython 3.12.10、标准 `.venv` 和 `python -m pip`；后续任务不得使用 Codex 内部解释器或未记录的全局包。
- Django 保持 5.2 LTS 系列，DRF 保持 3.17 系列；直接依赖用同系列范围控制，精确成功解析另行记录。
- `requirements/base.txt` 是生产入口，`requirements/dev.txt` 是开发测试入口，`requirements/resolved.txt` 是本次完全复现入口。
- PostgreSQL 驱动选择 Psycopg 3 binary；环境变量与数据库 URL 读取选择 django-environ。
- 同系列依赖升级必须在全新 `.venv` 重新安装、`pip check` 和运行项目测试后更新解析记录；跨当前上限需新 ADR。

### 遗留问题

- Django 5.2.17 已发布安全说明但尚未出现在本任务实际可用的 PyPI 索引。可用后应优先在独立依赖更新任务中重新解析、执行 `pip check` 和完整测试，再更新 `requirements/resolved.txt`。
- CPython 3.12.13 没有官方 Windows 二进制安装器。若必须采用该安全源码版本，需要建立受支持的源码构建/制品流程，或另行决策升级 Python 系列；本任务未引入非官方 Python 发行物。
- 当前尚无 Django 项目和测试代码，因此本任务只验证工具链与依赖导入，没有可运行的 Django system check 或 pytest 用例；由后续项目骨架任务补充。
