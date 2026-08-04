# 课时记录图片提交修复与交接

> 日期：2026-07-29
> 后端范围：已完成

## 已完成的后端修复

- `POST /api/upload/` 仅允许 `trainer` 角色上传课时媒体；管理员、店长和超级管理员不再能够创建无法绑定的孤立上传资源。
- 上传文件必须由同一训练师绑定到其本人拥有的草稿课时记录。这样可防止同公司其他训练师猜测或取得 URL 后关联他人图片。
- 上传接口增加按用户限流，默认 `30/hour`，可通过 `DJANGO_CLASS_MEDIA_UPLOAD_THROTTLE_RATE` 调整。
- 无法解析请求体时，后端现在返回明确的 `400 / VALIDATION_ERROR` 与 multipart 提示，不再返回笼统的“请求处理失败”。
- OpenAPI 源契约已将上传角色修正为 `trainer`，并声明了 `429` 响应。

## 前端交接：必须修改

图片提交实际失败的直接原因是前端公共 HTTP 客户端为所有请求固定设置了：

```ts
'Content-Type': 'application/json'
```

这会使浏览器发出的 `FormData` 上传请求携带与 multipart 不兼容的内容类型。Django 会拒绝该请求；旧版统一错误包装将它显示为“请求处理失败”。本次后端修复后，界面会显示明确的 `415 不支持的请求内容类型`。

前端应在 `frontend/src/shared/api/http-client.ts` 中删除全局 `Content-Type` 默认值，让 Axios 自动处理：普通对象请求使用 JSON，`FormData` 请求自动附带带 boundary 的 `multipart/form-data`。不要手工设置 `multipart/form-data`，否则可能丢失 boundary。

建议新增回归测试：调用 `uploadClassMedia(new File(...))` 时，断言请求头以 `multipart/form-data; boundary=` 开头，且 `/api/upload/` 能读取 `file` 与 `media_type`。

## 前端界面联调发现

- 训练师登录、课时记录列表与草稿记录详情已在独立的本地测试数据库中验证。
- 本次修复前，图片提交界面只显示“请求处理失败”；修复后同一错误会明确显示 `415 不支持的请求内容类型`，便于前端定位请求头问题。
- 课时档案筛选器会以训练师身份调用 `GET /api/users/?role=trainer`。该接口的冻结权限是 `super_admin`、`company_admin`，因此训练师界面显示“筛选选项加载失败”。不能为此放宽用户列表权限，否则会越过契约暴露租户员工目录。前端应在训练师视图隐藏“教练”筛选，或仅展示当前训练师；如确需可选教练列表，需先新增一个最小字段、训练师可见范围明确的新契约接口。

## 图片能力接口清单

### 已支持实际上传

| 接口 | 用途 | 权限与限制 |
|---|---|---|
| `POST /api/upload/` | 上传图片或视频二进制文件 | 仅 `trainer`；`multipart/form-data`；单文件不超过 10 MiB；图片支持 `gif/jpeg/jpg/png/webp`；校验真实格式、像素上限并生成缩略图。 |
| `POST /api/class-records/{record_id}/media/` | 将上传结果绑定到课时记录 | 仅课时所属训练师；仅草稿记录；必须是同一训练师、同一公司的未绑定上传资源。 |
| `PATCH /api/class-records/{record_id}/media/{media_id}/` | 修改已绑定媒体的说明、排序或标注 | 仅课时所属训练师；不接收二进制文件。 |
| `DELETE /api/class-records/{record_id}/media/{media_id}/` | 删除媒体绑定元数据 | 仅课时所属训练师；对象存储的孤立文件清理由运维策略负责。 |

读取接口 `GET /api/class-records/{record_id}/media/`、`GET /api/class-records/{record_id}/media/{media_id}/` 和学生端的已完成课时历史仅返回既有媒体 URL，不上传文件。

### 有图片字段但当前未支持上传

| 领域/接口 | 当前状态 |
|---|---|
| 课程模板 `cover_image`（`POST/PATCH /api/course-templates/`） | 只读展示字段；封面上传在契约中明确延期。 |
| 身体评估 `photos`（`POST/PATCH /api/body-assessments/`） | 只读且由服务端保持为空；上传延期。 |
| 学员反馈 `photos`（`POST /api/feedback/`） | 请求不接受 `photos`，响应固定为空数组；上传延期。 |
| 用户/学员头像 `avatar`（`PATCH /api/auth/me/`、学员创建） | 可保存外部 URL 引用，不存在头像二进制上传接口。 |
| 通用前端 `AppImageUploader` 组件 | 仅是等待注入上传服务的 UI 占位；没有后端媒体契约时会提示“图片上传服务尚未配置”。 |

## 部署/运维交接：需相应权限

- 部署环境设置 `DJANGO_CLASS_MEDIA_UPLOAD_THROTTLE_RATE`（默认 `30/hour`）；按业务量调整，但不得取消限流。
- 生产环境继续配置受信任的 `DJANGO_MEDIA_PUBLIC_BASE_URL`（HTTPS）和对象存储的非可执行媒体策略。
- 若需要恶意文件扫描，应由运维提供 ClamAV 或云存储扫描能力后再接入；本次没有部署或配置外部扫描服务。
- 当前上传/绑定是两个请求。上传成功但绑定失败时会保留未绑定资产，需由运维按保留期配置对象存储生命周期规则，或后续开发受控的孤立资产清理任务。
