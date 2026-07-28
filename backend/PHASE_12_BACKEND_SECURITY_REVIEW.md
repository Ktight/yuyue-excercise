# Phase 12 后端安全复核与交接结论

> 复核日期：2026-07-28
> 当前代码基线：`4bd342e`（已与 `origin/main` 对齐后叠加本轮修改）
> 契约版本：`1.10.1`
> 产物位置：全部位于 `D:\yuyue`

## 1. 本轮结论

已同步交接文档声明的 GitHub 基线，并以最新前端学生自助适配器作为只读调用依据。没有手工修改前端文件。

Phase 12 学生自助不再是草案：已实现前端实际调用的 6 个只读接口，契约状态已提升为
`CONTRACT_READY / API_READY`：

- `GET /api/student/home/`
- `GET /api/student/profile/`
- `GET /api/student/class-records/`
- `GET /api/student/class-records/{record_id}/`
- `GET /api/student/training-plans/`
- `GET /api/student/training-plans/{plan_id}/`

草案中的重复预约接口和独立体测历史接口已从学生自助契约删除。预约继续复用现有
`/api/bookings/`、`/api/schedules/{id}/book/` 和取消接口，避免两套权限、幂等和退款规则分叉。

## 2. 已修复的安全问题

### 生产配置

- 生产环境必须提供 `DJANGO_SECRET_KEY`，不再使用硬编码密钥。
- 生产数据库默认使用 PostgreSQL；SQLite 仅由开发配置显式启用。
- PostgreSQL 使用 Psycopg 3 binary extra，避免部署镜像遗漏 `libpq` 导致应用无法启动。
- Allowed Hosts、CORS、数据库连接、HTTPS/HSTS 和安全 Cookie 均由环境变量控制。
- `CorsMiddleware` 已调整到会生成响应的中间件之前。
- 示例配置写入 `backend/.env.example`，不含真实凭据。

### 认证与会话

- 登录同时按客户端 IP 和手机号限流，429 使用稳定业务码 `RATE_LIMITED` 并返回
  `Retry-After`。
- 管理员重置下属密码必须提交自己的当前密码重新认证。
- 修改或重置密码后撤销目标用户已有 Refresh Token。
- 未过期 Access Token 最长仍可存活 30 分钟；若产品要求立即踢下线，应在下一阶段加入
  用户令牌版本或密码变更时间校验。

### 租户、并发与输入

- 关键公司、门店、房间、课程和排课序列化器改为显式字段白名单。
- 考勤服务增加显式 `company_id`/`student_id` 边界，并在自动建考勤流程中加行锁。
- 上传文件在落盘前同时校验扩展名、声明 MIME 类型和实际图片/视频签名。
- 未处理异常会记录 request ID，但 API 不返回 traceback 或配置细节。

## 3. 学生自助隐私与越权边界

- 所有接口只允许 `role=student`，且 student/company 只能从 JWT 用户推导，不接收覆盖参数。
- 课时只返回当前学生、当前公司且 `status=completed` 的记录；草稿不可见。
- 他人或跨租户对象统一返回 404，降低 ID 枚举风险。
- `trainer_notes` 当前是内部字段，模型没有“学生可见”标志，因此响应固定为空字符串。
- 档案不返回健康备注、伤病史、禁忌、体测备注、照片等敏感字段。
- 数据模型没有体脂率字段，API 固定返回 `body_fat_percentage: null`，不推断健康数据。
- 体测柔韧性沿用后端真实范围 1–10，不采用 Mock 中缺乏模型依据的 0–100 语义。

## 4. 对原审计报告的校正

| 审计项 | 复核结论 |
|---|---|
| CRIT-01 固定密钥 | 成立，代码已修复；部署时仍须轮换历史密钥。 |
| CRIT-03 登录无限尝试 | 成立，已增加 IP + 手机号双维度限流；分布式攻击仍需网关/WAF。 |
| CRIT-04 生产 SQLite | 成立，已改为生产 PostgreSQL、开发 SQLite。 |
| CRIT-05 重置密码无复核 | 成立，已增加管理员密码复核与 Refresh Token 撤销。 |
| HIGH-02 `__all__` | 成立，相关序列化器已改为白名单。 |
| HIGH-03 TenantManager 空操作 | 架构风险成立。公开入口当前仍显式做租户过滤；必须持续保留双租户回归。 |
| HIGH-04 缩略图失败删除原图 | “数据丢失”定性不准确：接口未返回成功时删除失败上传属于回滚。仍建议生产增加恶意软件扫描和独立媒体域。 |
| MED-03 学员评估查询 | 是一次性预取全部历史导致的内存放大，不是传统 N+1；后续可用 Subquery 优化最近体测。 |
| MED-05 考勤服务越权 | 视图原有租户过滤，但服务层边界不足；已纵深修复。 |
| MED-06 缺少行锁 | 原 `check_in` 已有行锁，真正缺锁的是自动建考勤流程；已修复。 |
| LOW-01 DELETE 204 | 不成立。正式契约要求 `200 EmptySuccessResponse`，已保持契约行为。 |

## 5. 验证证据

- 完整后端测试：`77 passed in 46.22s`
- 学生自助专项：`3 passed`
- Django production deploy check：0 issues
- `makemigrations --check --dry-run`：No changes detected
- OpenAPI：66 paths、103 operations
- 枚举同步：12
- 契约示例校验：268
- Python 依赖审计：0 known vulnerabilities
- npm 生产依赖审计：0 low / moderate / high / critical
- Bandit 应用源码扫描：0 medium / high findings
- 前端只读验证：类型、Lint、Prettier、模块边界全部通过
- 前端单元测试：60 files / 177 tests passed
- 前端生产构建与 bundle budget：通过
- Chromium E2E：18 passed
- `git diff --check`：无空白错误

测试依赖、缓存、临时数据库/介质和 JUnit 报告均位于 `D:\yuyue\.tmp`，未创建 C 盘产物。

## 6. 合法合规边界

代码层面已经落实最小必要、角色/租户访问控制、健康数据降暴露、TLS/安全 Cookie、日志不回显敏感信息等措施。
但“正式上线合法合规”不能仅由源代码证明，经营主体上线前仍必须完成：

1. 集中、醒目且易访问的个人信息处理规则，说明处理者、目的、方式、种类、保存期限和个人权利渠道。
2. 对健康备注、伤病史、禁忌、体测等敏感个人信息取得单独同意，并告知必要性及对个人权益的影响。
3. 开展并留存个人信息保护影响评估，明确访问、导出、删除、备份和委托处理边界。
4. 建立数据分类分级、最小权限复核、日志留存、备份恢复、漏洞处置和数据安全事件通知预案。
5. 核实等保、数据本地化、跨境传输、未成年人信息和第三方媒体授权是否适用于真实部署。

主要依据：

- [《个人信息保护法》](https://www.npc.gov.cn/WZWSREL25wYy9jMi9jMzA4MzQvMjAyMTA4L3QyMDIxMDgyMF8zMTMwODguaHRtbD9yZWY9aW1i)
  第 28–30 条：健康信息属于敏感个人信息，处理须具有充分必要性、严格保护并取得单独同意。
- 《个人信息保护法》第 51、55、57 条：安全措施、影响评估以及泄露/篡改/丢失时的补救与通知义务。
- [《数据安全法》](https://sdca.miit.gov.cn/zwgk/fgbz/art/2026/art_ce88eeb3d3744672a54923061c125885.html)
  第 27–29 条：全流程安全制度、技术措施、风险监测和事件处置。
- [《网络数据安全管理条例》](https://www.cac.gov.cn/2024-09/30/c_1729384452307680.htm)
  第 9–12、20–22 条：访问控制、认证、备份、事件预案、委托处理记录、投诉渠道和告知规则。

因此本次结论是：**源代码达到生产候选交付标准；实际生产上线须在上述组织性与法律门禁签字完成后进行。**
本文不是律师出具的正式法律意见。

## 7. 下一步

1. 前端基于 `contracts/openapi.yaml` 重新生成类型；这一步会修改前端生成文件，应由前端负责人或获得明确授权后执行。
2. 用真实 API 完成学生首页、历史、计划和档案联调，再将项目级状态提升为 `INTEGRATED / VERIFIED`。
3. 在 PostgreSQL 环境执行并发预约/考勤压力测试；SQLite 单机测试不能证明生产锁语义。
4. 若要向学生展示教练评语，先新增独立的 `student_visible_notes` 或可见性标志和数据迁移，禁止直接暴露现有内部备注。
5. 生产部署补充 Redis 限流缓存、网关/WAF、媒体恶意软件扫描、密钥轮换和备份恢复演练。

## 8. 2026-07-28 安全审计增量

针对 `backend/security_audit_report.md` 的 20 项复核已完成，确认问题已通过
契约 `1.10.1` 修复。新增控制包括登录时序缓解、敏感操作和预约限流、请求体
内存上限、最大页码、可信媒体公共基址、图片像素限制、租户门店转换校验、
控制台安全日志、HSTS preload 显式开关及手机号缓存键 HMAC。

完整逐项结论、未采纳建议的风险理由和生产环境变量见
`backend/PHASE_12_SECURITY_AUDIT_REMEDIATION.md`。
