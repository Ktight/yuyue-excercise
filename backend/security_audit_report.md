# 后端安全审计与潜在问题报告

> 审计日期: 2026-07-28 | 审计范围: `D:\yuyue\backend` 所有 Python 源码

---

## 目录

1. [严重漏洞](#1-严重漏洞)
2. [高危问题](#2-高危问题)
3. [中危问题](#3-中危问题)
4. [低危问题 / 代码异味](#4-低危问题--代码异味)

---

## 1. 严重漏洞

### 1.1 用户枚举 (User Enumeration)

| 位置 | 问题 |
|---|---|
| `apps/accounts/serializers.py:182-188` | `UserCreateSerializer.validate_phone()` 返回明确错误 `"该手机号已被使用"`，攻击者可枚举已注册手机号 |
| `apps/accounts/serializers.py:61-71` | `LoginSerializer.validate()` 先查用户是否存在再校验密码，响应时间差异可用于枚举 |
| `apps/accounts/serializers.py:299-311` | `_validate_store_tenant()` 对 `Store` 存在与否返回不同错误信息（英文 vs 中文） |

**建议**: 统一返回模糊错误信息，如 `"手机号或密码错误"`。

### 1.2 租户隔离未在 Model Manager 层实施（可能的数据泄露）

| 位置 | 问题 |
|---|---|
| `core/mixins.py:14-17` | `TenantManager.get_queryset()` 注释写着 "Phase 3: filter this queryset by the active request company" 但未实现，仅返回 `super().get_queryset()` |

当前所有 ViewSet 手动在 `get_queryset()` 中过滤了 `company_id`，但如果未来有新的 ViewSet 继承 `TenantModelMixin` 却忘记覆盖 `get_queryset()`，将导致**跨租户数据泄露**。

**建议**: 在 `TenantManager.get_queryset()` 中实现全局租户过滤，或通过 `django-tenants` 等库实现强制隔离。

---

## 2. 高危问题

### 2.1 关键接口缺少速率限制

| 位置 | 接口 | 风险 |
|---|---|---|
| `apps/accounts/urls.py:11-15` | `refresh/`, `logout/`, `change-password/` | 可被暴力调用 |
| `apps/accounts/user_urls.py:12-17` | `reset-password/` | 管理员密码重置接口无限制 |
| `apps/courses/views.py:239-253` | `book/`, `cancel/` | 预约/取消接口无限制 |

**建议**: 为所有写操作端点添加 `UserRateThrottle` 或自定义节流。

### 2.2 请求体大小限制缺失

| 位置 | 问题 |
|---|---|
| `config/settings/base.py` | 未设置 `DATA_UPLOAD_MAX_MEMORY_SIZE` 和 `FILE_UPLOAD_MAX_MEMORY_SIZE` |

即使 `FileUploadView` 有单文件 10MB 限制，其他 JSON 接口可接收超大请求体，导致内存耗尽风险。

**建议**: 在 settings 中添加：
```python
DATA_UPLOAD_MAX_MEMORY_SIZE = 10485760  # 10MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 10485760
```

### 2.3 分页参数未限制上限（DoS 风险）

| 位置 | 问题 |
|---|---|
| `core/pagination.py:53-59` | `_positive_integer()` 仅检查 `< 1`，未设上限。超大 `page` 值可触发数据库深度分页 |
| `apps/training/serializers.py:527-538` | `TrainingPlanSerializer._positive_page_value()` 同理 |

`page_size` 有 `max_page_size=100` 限制，但 `page` 参数无上限。

**建议**: 对 `page` 参数也设上限（如 `max_page = 1000`），或对深度分页做偏移限制。

### 2.4 日志系统未配置

| 位置 | 问题 |
|---|---|
| `config/settings/base.py` | 没有任何 `LOGGING` 配置 |
| `core/exceptions.py:169-173` | `logger.error()` 有日志调用但默认日志配置不会输出到文件 |

生产环境无法追踪错误、安全事件和审计日志。

**建议**: 添加结构化日志配置：
```python
LOGGING = {
    'version': 1,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': 'INFO'},
}
```

---

## 3. 中危问题

### 3.1 Host Header Injection 导致文件 URL 错误

| 位置 | 问题 |
|---|---|
| `apps/training/views.py:508` | `request.build_absolute_uri(storage.url(saved_name))` 依赖请求的 `Host` 头 |

攻击者可操纵 `Host` 头生成指向恶意服务器的文件 URL，该 URL 会被存入数据库（`UploadedMediaAsset.file_url`）。

**建议**: 使用 `settings.MEDIA_URL` 拼接绝对 URL，或配置 `SECURE_PROXY_SSL_HEADER` 并验证 Host。

### 3.2 角色转换校验可能绕过

| 位置 | 问题 |
|---|---|
| `apps/accounts/serializers.py:252-282` | `UserUpdateSerializer.validate()` 中 StoreManager↔Trainer 的角色转换未校验 `company_id` 一致性 |

`SUPER_ADMIN` 将一个 Trainer 转为 StoreManager 时，代码没有验证 `company_id` 是否一致。虽然当前角色有限制，但逻辑不够严谨。

### 3.3 租户隔离检查不一致

| 位置 | 问题 |
|---|---|
| `apps/accounts/views.py:198-204` | `ensure_target_is_manageable()` 仅检查角色，未验证 `company_id` |
| `apps/courses/views.py:48-49` | 使用 `str(requested_company) != str(user.company_id)` 字符串比较，而非整数 |
| `apps/accounts/views.py:112` | `queryset.filter(company_id=...)` 使用 `user.company_id`，若为 `None` 则返回空 |

**建议**: 统一使用类型安全的整数比较，并添加 company_id 交叉验证。

### 3.4 缩略图生成使用同步阻塞 I/O

| 位置 | 问题 |
|---|---|
| `utils/storage.py:64-76` | `Image.open()` + `image.save()` 在主线程同步执行 |

大图片处理会阻塞请求线程，影响并发能力。

**建议**: 将缩略图生成改为异步任务（Celery / Django Q）或使用流式处理。

### 3.5 无图片尺寸 / 解压炸弹保护

| 位置 | 问题 |
|---|---|
| `utils/media_validation.py:22` | 捕获 `DecompressionBombError` 但未设置 `Image.MAX_IMAGE_PIXELS` |
| `utils/storage.py:64` | 直接 `Image.open()` 处理上传图片 |

**建议**: 在 settings 中添加 `Image.MAX_IMAGE_PIXELS = 100000000`（约 1 亿像素）。

### 3.6 安全检查头缺失

| 位置 | 问题 |
|---|---|
| `config/settings/base.py` | 缺少 `SECURE_REFERRER_POLICY` 和 `SECURE_BROWSER_XSS_FILTER` 显式配置 |

虽然 Django 4.x 有合理默认值，但显式声明可避免默认值变更带来的风险。

**建议**: 添加：
```python
SECURE_REFERRER_POLICY = 'same-origin'
```

---

## 4. 低危问题 / 代码异味

### 4.1 数据库文件在版本控制中

`db.sqlite3` 文件存在于项目根目录，如果未被 `.gitignore` 排除，开发数据会被提交到仓库。

### 4.2 LoginPhoneRateThrottle 的 Cache Key 安全性

| 位置 | 问题 |
|---|---|
| `apps/accounts/throttles.py:22-29` | SHA-256 摘要用于缓存键，而非防碰撞哈希 |

这是合理的做法，但需要注意的是，如果 Redis 缓存泄露，摘要是可逆的（穷举手机号前缀）。

### 4.3 错误信息语言不一致

| 位置 | 问题 |
|---|---|
| `apps/accounts/serializers.py:304` | 英文错误 `"Store does not exist."` |
| 其他位置 | 全部中文错误 |

**建议**: 统一为中文或实现国际化。

### 4.4 FileUploadView 中 `finally` 与 `return` 混用

| 位置 | 问题 |
|---|---|
| `apps/training/views.py:548-549` | `finally` 块中的 `uploaded_file.seek(0)` 在正常情况下执行，但如果 `return` 在 `try` 中提前发生，`finally` 仍然会执行 |

这不是 bug，但 `finally` 中修改文件指针可能影响调用方的预期。

### 4.5 密码验证未显式指定最低长度要求

| 位置 | 问题 |
|---|---|
| `config/settings/base.py:116-129` | AUTH_PASSWORD_VALIDATORS 使用 Django 默认配置，但未设置 `MIN_LENGTH` |
| `apps/accounts/serializers.py:135` | `min_length=8` 由 Serializer 层面保证 |

**建议**: 在 `AUTH_PASSWORD_VALIDATORS` 中添加 `MinimumLengthValidator` 的参数：
```python
{
    'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    'OPTIONS': {'min_length': 8},
}
```

### 4.6 `SECURE_HSTS_PRELOAD` 默认启用

| 位置 | 问题 |
|---|---|
| `config/settings/base.py:148` | `SECURE_HSTS_PRELOAD = True` 默认开启 |

HSTS preload 是一个不可逆操作，如果是测试环境配置不当，可能导致域名被永久列入 HSTS preload 列表。

**建议**: `SECURE_HSTS_PRELOAD` 只在确认需要时在生产环境启用。

### 4.7 Thumbnail 生成路径可预测

| 位置 | 问题 |
|---|---|
| `utils/storage.py:56-59` | 缩略图路径基于原始文件路径和固定文件名模式 |

虽然原始文件已使用 UUID 防猜测，但缩略图路径模式固定（`{stem}_thumbnail.jpg`），无额外安全风险。

### 4.8 并发预约的竞态条件处理

| 位置 | 问题 |
|---|---|
| `apps/courses/services.py:148-156` | `create_booking()` 依赖 `IntegrityError` 回退处理并发的重复预约 |

虽然 `select_for_update()` + `IntegrityError` 捕获可以保证数据一致性，但会导致用户体验上的不确定性（返回 409 而非成功）。

---

## 总结

| 级别 | 数量 |
|---|---|
| 严重 | 2 |
| 高危 | 4 |
| 中危 | 6 |
| 低危 | 8 |
| **总计** | **20** |

**最优先修复项**:
1. 修复用户枚举漏洞（模糊化错误信息）
2. 实现 Model 层的强制租户隔离
3. 为关键接口添加速率限制
4. 配置日志系统
5. 添加请求体大小限制
