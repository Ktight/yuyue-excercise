# ADR 0003：CPython 3.12、Django 5.2 与 pip 工具链

Status: accepted
Date: 2026-08-04

## 背景

后端后续任务需要一个不依赖 Codex 内部运行时、可由 Windows Python Launcher 长期发现的项目 Python，并需要在实现 Django 项目前固定框架系列和依赖管理入口。

截至 2026-08-04，CPython 3.12.13 是 3.12 系列最新安全源码版本，但 Python 官方已停止为 3.12 的安全阶段版本提供二进制安装器；3.12.10 是最后且最新可用于 Windows 官方安装器的完整维护版本。Django 5.2 是 LTS 并官方支持 Python 3.12。Django 5.2.17 的安全发布说明已在当天公布，但本任务实际使用的 pip 索引尚未提供 5.2.17，最新可解析版本为 5.2.16。Django REST framework 3.17.1 支持当前 Django/Python 组合。

参考：

- https://www.python.org/downloads/release/python-31213/
- https://www.python.org/downloads/release/python-31210/
- https://docs.djangoproject.com/en/5.2/releases/5.2.17/
- https://www.django-rest-framework.org/community/release-notes/

## 决定

- Windows 项目运行时使用 Python Software Foundation 官方签名的 64 位 CPython 3.12.10 用户级安装，通过 `py -3.12` 调用；`.python-version` 记录精确版本 `3.12.10`。
- 项目虚拟环境固定为仓库根目录 `.venv/`，用标准库 `venv` 创建，并始终通过 `.venv\Scripts\python.exe -m pip` 管理依赖。
- 框架固定在 Django 5.2 LTS 系列，直接依赖范围为 `Django>=5.2.16,<5.3`；DRF 固定在已验证的 3.17 系列。待 5.2.17 在项目使用的包索引可用后，应按下述同系列更新规则重新解析和验证。
- PostgreSQL 使用 Psycopg 3 的 `binary` extra，环境变量和数据库 URL 解析使用 `django-environ`。
- `requirements/base.txt` 只列生产直接依赖和受控系列范围；`requirements/dev.txt` 引用生产依赖并追加 pytest、pytest-django；`requirements/resolved.txt` 记录本任务真实成功安装后的完整精确解析版本。
- `.venv/`、Python/测试缓存、本地 SQLite 数据库和 `.env` 文件不提交；`.env.example` 若后续出现则明确保留。
- 不使用 Poetry、Pipenv、uv 或 Conda，也不把 Codex 缓存目录中的解释器、site-packages 或路径写入项目文件。

## 依赖更新规则

同一受控系列内升级时，在全新 `.venv` 中安装 `requirements/dev.txt`，运行 `pip check` 和项目测试，再更新 `requirements/resolved.txt`。跨越 Python、Django 或 DRF 的当前上限属于兼容性决策，必须先审查发布说明并以新 ADR 取代本决定。

生产环境只安装 `requirements/base.txt`；开发和测试环境安装 `requirements/dev.txt`。需要完全复现本次解析时可安装 `requirements/resolved.txt`，但后续任务不得手工只改解析文件而不更新直接依赖来源和重新验证。

## 结果

- 后续窗口只需系统 `py -3.12` 和仓库 `.venv`，不依赖未记录的全局包。
- 直接依赖允许同系列安全/修复补丁，精确解析文件保留本次可工作的版本证据。
- CPython 3.12 在 Windows 上无法取得 3.12.13 官方二进制这一限制被显式记录；若项目要求该安全源码补丁，需建立受支持的源码构建/制品流程或升级 Python 系列，而不能静默替换来源。
