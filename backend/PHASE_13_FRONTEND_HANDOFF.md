# Phase 13 Step 13.2 后端生产配置与前端交接

## 1. 交付基线

- 交付日期：2026-07-28
- GitHub 仓库：`Ktight/yuyue-excercise`
- 分支：`codex/contracts-phase-11`
- 后端实现提交：`6f74086`
- Django：`4.2.30`
- Gunicorn：`26.0.0`
- 生产数据库：PostgreSQL
- 生产缓存：Redis

本阶段只涉及后端生产配置、数据库索引和查询性能优化，没有修改前端代码、API 路径、请求字段、响应字段、权限模型或错误码。

## 2. 前端影响结论

前端不需要因本阶段修改业务代码或适配器。已有 API 调用方式保持不变。

前端/部署人员需要完成以下配置协作：

1. 提供实际生产前端 HTTPS Origin，例如 `https://app.example.com`。
2. 后端运维将该 Origin 加入 `DJANGO_CORS_ALLOWED_ORIGINS`。
3. 如果使用 Cookie 或浏览器 CSRF 流程，同时将其加入 `DJANGO_CSRF_TRUSTED_ORIGINS`。
4. 前端生产环境的 API Base URL 必须使用 HTTPS，并指向 `DJANGO_ALLOWED_HOSTS` 中配置的后端域名。
5. 不得在前端添加 `Access-Control-Allow-*` 响应头，也不得通过通配符或关闭浏览器安全策略绕过 CORS。

## 3. 不变的接口契约

以下主要联调端点路径和响应契约没有变化：

- `GET /api/health/`
- `POST /api/auth/login/`
- `GET /api/students/`
- `GET /api/schedules/`
- `GET /api/class-records/`

本阶段仅减少列表接口产生的数据库查询：

| 接口 | 生产配置实测状态 | 单次请求查询数 |
|---|---:|---:|
| `/api/students/` | HTTP 200 | 3 |
| `/api/schedules/` | HTTP 200 | 2 |
| `/api/class-records/` | HTTP 200 | 3 |

查询数通过 Django `CaptureQueriesContext` 测量。生产环境未安装、也不应启用 Django Debug Toolbar。

## 4. 后端生产环境变量

以下变量由后端部署环境注入，禁止写入前端构建产物、Git 仓库或公开日志：

| 环境变量 | 必填 | 说明 |
|---|---:|---|
| `DJANGO_SETTINGS_MODULE` | 是 | 固定为 `config.settings.prod` |
| `DJANGO_SECRET_KEY` | 是 | 高熵随机密钥 |
| `JWT_SIGNING_KEY` | 是 | 与 Django Secret Key 分离的 JWT 签名密钥 |
| `DJANGO_ALLOWED_HOSTS` | 是 | 逗号分隔的明确后端域名，禁止 `*` |
| `DATABASE_URL` | 是 | PostgreSQL URL |
| `REDIS_URL` | 是 | Redis URL |
| `DJANGO_CORS_ALLOWED_ORIGINS` | 是 | 逗号分隔的前端 HTTPS Origin |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | 否 | 默认复用 CORS Origin |
| `DJANGO_MEDIA_PUBLIC_BASE_URL` | 是 | HTTPS 媒体公开基础地址 |
| `DJANGO_STATIC_ROOT` | 否 | 静态文件收集目录 |
| `POSTGRES_SSLMODE` | 否 | 默认 `require` |
| `POSTGRES_CONN_MAX_AGE` | 否 | 默认 60 秒 |
| `REDIS_PROTOCOL` | 否 | 默认 RESP3；旧 Redis 可设置为 `2` |
| `DJANGO_SECURE_HSTS_PRELOAD` | 否 | 域名确认满足预加载条件后再启用 |

`DJANGO_CORS_ALLOWED_ORIGINS` 和 `DJANGO_CSRF_TRUSTED_ORIGINS` 只接受没有路径、查询参数和片段的 HTTPS Origin。

## 5. 后端部署顺序

```bash
pip install -r backend/requirements.txt
export DJANGO_SETTINGS_MODULE=config.settings.prod
python backend/manage.py check --deploy
python backend/manage.py migrate --noinput
python backend/manage.py collectstatic --noinput
cd backend
gunicorn --config python:config.settings.prod config.wsgi:application
```

Gunicorn 运行在 Linux/Unix 生产环境；Windows 本地联调使用 Django 开发服务器。反向代理必须正确设置 `X-Forwarded-Proto: https`。

数据库迁移包含：

- `attendance.0002_phase13_performance_indexes`
- `courses.0004_phase13_performance_indexes`
- `members.0003_phase13_performance_indexes`
- `training.0005_phase13_performance_indexes`

迁移新增 8 个复合索引，覆盖租户、状态、日期、会员卡到期、预约容量和考勤统计查询。迁移已在 PostgreSQL 18 上实际应用并核对。

## 6. 前端联调验收清单

前端人员在预生产环境按以下顺序确认：

1. 从正式 HTTPS 前端域名访问 `/api/health/`，响应为 HTTP 200。
2. 使用真实角色账号登录，确认登录、刷新 Token 和退出流程不变。
3. 分别打开学员、排课和课堂记录列表，确认分页、筛选和详情跳转不变。
4. 在浏览器 Network 面板确认允许的 Origin 存在正确 CORS 响应头。
5. 使用未加入白名单的测试 Origin 发起请求，确认浏览器阻止跨域访问。
6. 验证 401、403、404 和业务冲突响应仍由现有统一错误处理展示。
7. 确认前端构建产物中不存在 `DJANGO_SECRET_KEY`、`JWT_SIGNING_KEY`、`DATABASE_URL` 或 `REDIS_URL`。

完成真实环境验证前，前端状态应标记为 `READY_FOR_INTEGRATION`，不能提前标记为 `PRODUCTION_VERIFIED`。

## 7. 后端验收证据

- Django 全量测试：`77 passed`
- `manage.py check --deploy`：0 问题
- `makemigrations --check --dry-run`：无模型/迁移漂移
- PostgreSQL 迁移：成功，迁移计划为空
- PostgreSQL 索引核对：8/8 存在
- 静态文件：152 个文件成功收集和哈希处理
- Bandit：0 个高危、0 个中危；5 个既有低危字面量提示
- 依赖漏洞审计：41 个已解析依赖，0 个已知漏洞
- `git diff --check`：通过
- 前端目录：本阶段无修改

测试报告和安全扫描结果保存在开发机 `D:\yuyue\.tmp`，不进入生产镜像。

## 8. 回滚和故障边界

- 应用回滚：切回 `6f74086` 之前的后端镜像。
- 数据库索引迁移可以反向执行，但普通应用回滚不要求立即删除索引；保留索引不会改变 API 语义。
- 若出现跨域失败，先核对浏览器请求 Origin 与 `DJANGO_CORS_ALLOWED_ORIGINS` 的完整匹配，禁止临时改为通配符。
- 若 Redis 版本不支持 RESP3，将 `REDIS_PROTOCOL=2`，无需修改前端。
- 若 HTTPS 重定向循环，检查反向代理的 `X-Forwarded-Proto`，不要关闭 `SECURE_SSL_REDIRECT`。

## 9. 双方确认项

前端回传以下信息即可推进预生产验收：

```text
生产前端 Origin：
预生产前端 Origin：
生产 API Base URL：
预生产 API Base URL：
登录/刷新/退出：通过 / 未通过
学生列表：通过 / 未通过
排课列表：通过 / 未通过
课堂记录列表：通过 / 未通过
CORS 正向验证：通过 / 未通过
CORS 反向验证：通过 / 未通过
敏感变量前端泄漏检查：通过 / 未通过
前端验收人员：
验收时间：
```
