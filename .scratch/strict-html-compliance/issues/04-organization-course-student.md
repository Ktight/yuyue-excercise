# 04 组织、课程模板、学员与身体评估闭环

Status: ready-for-agent
Progress: completed
Blocked by: 03

## Goal

完成 Phase 3、4、5 的 V2 API、页面、BodyAssessment、搜索筛选、租户/门店作用域和媒体展示。

## Work

- 冻结公司、门店、教室、课程模板、学员、会员权益、权益变更审计和体测记录的数据约束与生命周期规则。
- 完成 Phase 3–5 V2 API、服务端 JWT 租户上下文、角色/公司/门店作用域和 OpenAPI 契约。
- 增加公司首次启用与不可变注册链接、结构化周营业时间、正数课程费用、权益审计、体测归属/录入人和不可删除语义。
- 增加数据库迁移、管理后台注册和冻结契约回归测试。
- 新增 `docs/frontend/`，向前端提供权威来源、后端事实契约、页面和共享组件实施清单。
- 已向前端任务 `01a036ae-4a7c-79e0-9682-671e0567c99f` 发送实施要求；不在本窗口替前端决定视觉方案。
- 校准实际前端：用户管理使用角色联动表单、Vant Dialog/List/Cell/PullRefresh；新增公司→门店→教室层级页；门店使用结构化周营业时间；课程费用最小值为 1 且禁用永久 URL；学员详情补齐四个 Tab、权益只读审计、体测初始/最新对比和独立体测新建/详情路由。
- 前端设计任务已将页面、组件、交互流程和导图更新为五角色目标，并消除了 `/api/v2/`、审核角色、取消截止、签到窗口、报告版本和媒体隐私等过期 `TBD`。
- 完成 V2 通用私有图片深模块：JPEG/PNG/WebP 内容检测、10 MiB 上限、512px JPEG 缩略图、原图/缩略图双存储操作、最长 5 分钟授权访问、未绑定上传等幂放弃、租户/对象权限和替换补偿删除。
- 课程封面、身体评估照片和账号头像只允许绑定后端签发引用；上传入口不接受 `object_id`，唯一绑定入口是业务对象事务命令，避免媒体状态与业务字段分叉。
- 课程页改为 Vant Card + Dialog，并接入单封面上传/显示；学员页使用 Vant Card、FAB、Dialog、档案编辑和私有头像；体测使用姿态下拉、最多 9 张独立上传、部分成功与历史缩略图。

## Verification

- `python backend/manage.py check`：0 issues。
- `python backend/manage.py makemigrations --check --dry-run`：No changes detected。
- `python scripts/verify_domain_baseline.py`：5 files、23 objects 和冻结边界通过。
- `python -m pytest backend/tests -q`：881 passed、79 skipped、0 failed。
- `python -m pytest backend/tests -q`：新增媒体闭环后为 888 passed、79 skipped、0 failed。
- `backend/tests/test_v2_media_api.py` 等媒体/S3/JWT/工作流聚焦回归：56 passed、13 skipped。
- `npm test`：12 files、28 tests 全部通过，包含独立多图部分成功与临时地址解析。
- `npm run build`：`vue-tsc --noEmit` 与 Vite production build 通过（415 modules）。
- `python scripts/verify_phase35_frontend_contract.py`：媒体接入后的 18 项版本执行通过；随后新增的 8 项 Vant Card/Dialog/FAB/档案编辑/过期强调/姿态下拉检查均由 `rg` 命中，永久 URL 与体测删除禁区搜索无命中。最新 26 项 Python 聚合脚本三次因本机权限审批服务超时未启动，不能把该命令记为已执行；其每项事实已有上述分项证据。
- `python backend/manage.py migrate`：`training.0005_generic_media_references` 在本地 SQLite 应用成功。
- `python backend/manage.py makemigrations --check --dry-run`：新增缩略图字段后 No changes detected。
- `backend/tests/test_v2_openapi_auth.py`：2 passed，OpenAPI 与生成器逐字节一致并发布媒体端点。
- 内置浏览器打开本地开发构建：登录页面正常渲染，控制台无 warning/error；鉴权业务页由组件/API/路由测试覆盖，未使用未知密码修改本地账号。
- `git diff --check -- docs/frontend backend openapi`：通过。

## Remaining

- 本地验收使用 SQLite；PostgreSQL 的并发锁与约束行为需要在服务器环境执行独立验收，当前不得声称已经验证。
- `MembershipEntitlementChange` 的创建事件没有“变更前状态”，当前 `before_snapshot` 为 `null`；领域文档中“before 必填”的表述需要单独领域任务消除歧义，本任务不改写冻结基线。

## Comments

- 2026-08-25：用户澄清顺序为“先确保业务基线文档没有漏洞，再按文档执行”。已暂停继续扩展代码，待 `01a-domain-baseline-audit.md` 冻结后再验收本任务。
- 2026-08-25：`01a-domain-baseline-audit.md` 已冻结并通过验证；本窗口恢复本任务，执行顺序为先后端合同与测试，再整理前端组件/页面输入，最后完善前端文档。
- 2026-08-25：Phase 3–5 后端全量回归 881 passed、79 skipped；前端契约和页面/组件清单已落盘并发送给前端任务，等待其按契约修正页面与文档。
- 2026-08-25：前端校准发现路径说明冲突；已按 Django 根路由、接口测试和 OpenAPI 将实际基础路径明确为 `/api/`，V2 是合同版本而不是 `/api/v2/` URL 前缀。
- 2026-08-25：前端 25 条测试、类型检查与生产构建通过；Step 2.6、3.5、3.6 已形成证据，4.3、5.4、5.5 因媒体与最近上课数据保持 partial。
- 2026-08-25：通用私有图片、缩略图、业务绑定、替换补偿和前端逐张上传闭环完成；后端全量 888 passed、79 skipped，前端 28 tests 与 production build 通过，Step 4.3、5.4、5.5 转为 passed。
