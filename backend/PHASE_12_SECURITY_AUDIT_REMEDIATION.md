# Phase 12 安全审计整改复核

> 复核日期：2026-07-28
> 输入报告：`backend/security_audit_report.md`
> 整改契约：`1.10.1`
> 适用提交：本文件所在提交

## 1. 交付结论

审计报告列出的 20 项已逐项核实。确认的安全缺口已完成代码、测试和
OpenAPI 同步；误报、已存在控制或不适合直接实施的架构建议已记录处置理由。

本轮不修改前端源码，不改变现有成功响应字段，也不移除前端依赖的稳定业务
错误码。新增的客户端可见行为仅包括安全限流可能返回
`429 / RATE_LIMITED`，以及页码超过 1000 时返回
`400 / VALIDATION_ERROR`。

## 2. 已完成整改

| 审计项 | 处置 |
|---|---|
| 登录用户枚举时序 | 不存在账号时执行一次真实密码哈希，使路径成本与密码错误路径接近；公开错误仍统一为 `INVALID_CREDENTIALS`。 |
| Refresh、退出、修改密码、管理员重置密码限流 | 新增按 IP 或认证用户维度的独立限流，并保留 `Retry-After`。 |
| 预约和取消限流 | 对排课动作、Booking 创建和取消入口统一按认证用户限流。 |
| 请求体内存上限 | JSON 请求和内存文件阈值默认限制为 10 MiB；上传接口继续执行单文件 10 MiB 硬限制。 |
| 深分页 | 标准分页和训练计划关联课时页码最大值均为 1000，契约同步声明。 |
| 日志配置 | 增加标准输出日志、环境化日志级别和 `django.security` 警告日志，适配容器采集。 |
| Host 影响媒体 URL | 不再从请求 Host 构造持久化 URL；相对存储 URL 只与可信的 `DJANGO_MEDIA_PUBLIC_BASE_URL` 拼接。生产配置强制使用无凭据 HTTPS 地址。 |
| 跨租户角色转换 | 超级管理员将教练转换为门店经理时，门店必须属于目标用户现有公司。公司管理员目标公司也执行显式二次校验。 |
| `company_id` 字符串比较 | 课程模板筛选先执行正整数解析，再进行类型安全比较。 |
| 图片解压炸弹 | 显式配置最大 5000 万像素，所有图片验证和缩略图读取均使用同一限制。 |
| 安全响应头 | 显式配置 `SECURE_REFERRER_POLICY = "same-origin"`。 |
| 密码最小长度 | Django 密码验证器显式设为至少 8 位，与 Serializer 保持一致。 |
| HSTS preload | 基础配置和生产配置默认关闭，只有部署方明确设置环境变量后才开启。 |
| 手机号限流缓存键 | 从裸 SHA-256 改为以 Django Secret Key 为密钥的 HMAC-SHA256，降低缓存泄露后的离线枚举风险。 |
| 错误语言不一致 | 门店租户校验统一为中文且不区分“不存在”和“不属于目标公司”。 |
| Booking 隐式硬删除 | 额外审查发现 Router 暴露了未入契约的详情 DELETE；现已强制返回 405，预约只能通过取消动作恢复次卡与审计状态。 |

## 3. 未按原建议直接修改的项目

### 3.1 Model Manager 全局隐式租户过滤

报告将 `TenantManager` 未读取当前请求列为严重漏洞，但当前 API 查询入口已在
View/ViewSet 和服务层显式携带 `company_id`，现有跨租户回归测试覆盖用户、
课程、预约、训练、考勤和学生自助范围。

不在 Manager 中读取线程本地“当前请求公司”。该实现对 ASGI、后台任务、
管理命令和测试不安全，且超级管理员跨租户操作语义不明确。本轮改为提供
`objects.for_company(company_id)` 显式助手；调用者缺少租户参数时直接失败。
后续新增数据入口仍必须通过权限审查和跨租户测试。

### 3.2 同步缩略图处理

同步处理本身不是越权或数据泄露漏洞。现有单文件 10 MiB、媒体类型校验和
5000 万像素限制已为 CPU/内存建立上界。迁移到 Celery 属于容量演进，需要
任务队列、幂等、失败清理和可观测性设计，不应作为本轮安全热修复临时引入。

### 3.3 其他误报或已存在控制

- 管理员创建用户返回 `PHONE_ALREADY_EXISTS` 是认证后的业务冲突，不是公开
  注册枚举入口；保留该稳定契约码。
- `db.sqlite3` 已被 `*.sqlite3` 忽略，未进入 Git。
- `finally` 恢复上传文件指针属于正确的资源状态恢复。
- 预约使用事务锁、唯一约束和 `IntegrityError` 映射处理并发竞争，是正确的
  数据一致性防线。
- UUID 原文件名已不可预测；固定缩略图后缀不会扩大未授权访问能力。
- `SECURE_BROWSER_XSS_FILTER` 对现代浏览器已无有效保护，不新增失效配置。

## 4. 生产部署新增要求

生产环境必须配置：

```text
DJANGO_MEDIA_PUBLIC_BASE_URL=https://media.example.com
```

可按容量调整但不得取消：

```text
DJANGO_DATA_UPLOAD_MAX_MEMORY_SIZE=10485760
DJANGO_FILE_UPLOAD_MAX_MEMORY_SIZE=10485760
DJANGO_MEDIA_MAX_IMAGE_PIXELS=50000000
DJANGO_TOKEN_REFRESH_THROTTLE_RATE=30/minute
DJANGO_CREDENTIAL_ACTION_THROTTLE_RATE=10/minute
DJANGO_BOOKING_ACTION_THROTTLE_RATE=30/minute
DJANGO_LOG_LEVEL=INFO
```

仅在域名及全部子域确认满足 preload 条件时，才设置：

```text
DJANGO_SECURE_HSTS_PRELOAD=true
```

网关必须覆盖客户端传入的转发头，并由应用 `ALLOWED_HOSTS`、TLS 和
`SECURE_PROXY_SSL_HEADER` 配置共同验证真实入口。

## 5. 最终验证证据

- 后端全量回归：77 项通过。
- Django 生产部署检查：0 个问题。
- OpenAPI：66 paths、103 operations、12 组同步枚举、268 个有效示例。
- Bandit：中高危 0。
- Python 与 npm 生产依赖：0 个已知漏洞。
- 前端只读回归：类型、Lint、Prettier、461 文件边界检查、177 项单测、
  18 项 Chromium E2E、生产构建与 Bundle Budget 全部通过。
- 前端源码和生成类型：零修改。
