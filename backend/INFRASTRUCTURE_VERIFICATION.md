# 基础设施验证

## 为什么原 CI 没有验证 PostgreSQL/Redis

旧工作流只声明了连接环境变量，没有 `services`，因此 CI 虚拟机中并不存在 PostgreSQL 或 Redis。与此同时，`pytest.ini` 指向 `config.settings.dev`，测试实际使用 SQLite，缓存也没有强制连接 Redis。生产配置检查只解析设置，不会建立数据库、缓存、短信或对象存储连接。

## 现在的 CI 门禁

- 启动 `postgres:18-alpine` 与 `redis:8-alpine` 服务容器并执行健康检查。
- 使用 `config.settings.test`，强制 PostgreSQL 与 Redis；不允许静默降级。
- 执行迁移、全量 pytest，并断言 PostgreSQL 主版本为 18、Redis 可真实写入/读取。
- 启动 MinIO，使用 Django S3 Storage 完成建桶、写入、读取、URL 和删除测试。
- 通过本地 HTTP 测试网关发出真实 JSON 请求，验证短信适配器的鉴权头、字段与超时边界。
- 生产设置要求 HTTPS 短信网关、独立 API Token、模板 ID，以及 HTTPS S3 兼容对象存储配置。

真实短信供应商的沙箱投递仍需要供应商提供 endpoint、token、sender/template。仓库不会内置或伪造这些密钥；拿到供应商参数后直接配置 `.env` 中的 `DJANGO_SMS_HTTP_*` 即可。

## 本机 D 盘服务验证

```powershell
$env:YUYUE_POSTGRES_PASSWORD='本机 postgres 密码'
& 'D:\yuyue\backend\scripts\verify_local_infrastructure.ps1'
```

脚本默认检查 `D:\postgresSQL\bin` 和 `D:\Redis for Windows`，并且不仅检查端口，还会执行 PostgreSQL SQL 查询和 Redis `PING/INFO`。
