# 瑜悦练商业化代码审查与加固进度

记录时间：2026-07-24
工作树：`C:\Users\82759\Desktop\reporteveryday\projects\yoga\yuyue-commercial-fixes`
分支：`fix/commercial-readiness-audit`
基线提交：`2a1b881`（PR #10 合并提交）

## 当前结论

- 本轮在独立工作树和独立分支内进行，原开发分支未被直接修改。
- 当前改动尚未提交、尚未推送、尚未创建 PR，也未合入 `main`。
- 前端全量静态检查、单元测试和生产构建已通过。
- 后端全量 pytest、迁移漂移检查和 production deploy check 已通过。
- contracts 1.9.1 候选变更已经过确定性生成、OpenAPI、枚举和示例校验。
- 18 项 Playwright E2E 尚未完成：项目要求的 Chromium 未安装成功，本次下载被中断；不得记录为通过。
- 当前准确状态：`IMPLEMENTED_LOCALLY / STATIC_AND_UNIT_VERIFIED / E2E_PENDING / NOT_COMMITTED / NOT_INTEGRATED`。

## 今日已完成

### 1. 后端生产安全

- 生产环境不再使用硬编码 Django Secret Key，新增独立 production settings 和环境变量示例。
- JWT 签名密钥与 Django Secret Key 分离，生产模式增加 HTTPS、Secure Cookie、HSTS 等部署检查。
- 登录增加按 IP 和手机号分别限流；手机号限流键使用哈希，不把原手机号写入缓存键。
- 登录和刷新响应的有效期从 SimpleJWT 配置读取，避免代码中的重复常量漂移。

### 2. 后端业务完整性与租户边界

- 学员手机号使用统一校验器。
- 排课创建校验所选人员必须是训练师角色。
- 活跃训练计划增加数据库唯一约束，避免并发请求产生多个活跃计划。
- 公司、门店、教室删除统一返回 `204 No Content`。
- 超级管理员创建门店时必须显式指定公司；公司管理员只能在本公司操作。
- 店长可读取自己所属门店，但不能借此获得公司管理员写权限。
- 媒体上传增加真实文件签名校验、上传资产登记和同租户来源校验；课堂媒体只能关联由上传接口登记且尚未被占用的资源。

### 3. 契约与生成链路

- contracts 候选版本提升为 `1.9.1`。
- StoreCreateRequest 增加超级管理员场景需要的可选 `company` 字段。
- 已实现接口的 `x-status` 与模块状态对齐，保留尚未实现的系统版本和学员自助草案。
- 契约校验器新增模块状态与 operation 状态一致性检查。
- OpenAPI bundle 改为确定性响应顺序，两次连续生成 SHA256 一致。
- 前端 API 类型和枚举已由本地契约重新生成，没有手工维护 DTO。

### 4. 前端正确性与商业体验

- 修复 `datetime-local` 与 ISO 时间之间的时区转换，避免中国时区固定偏移错误。
- 修复阶段报告 28/56 天范围的包含首尾日计算和 UTC 日期偏移。
- 考勤切换排课、筛选或分页时清理选择；批量提交前再次限制为当前排课的可见记录。
- Service Worker 不再缓存或返回 HTML 给 `/api/` 请求，API 离线时明确失败。
- 用户创建、编辑和重置密码能力按当前操作者角色集中计算，页面不再展示后端不会接受的动作。
- 训练师端和学员端补齐移动端菜单、抽屉和遮罩。
- 未保存表单保护覆盖“提交期间发起跳转”的竞态：成功后继续目标路由，失败后留在原页并保持脏状态。
- 确认弹窗增加焦点陷阱、Escape、背景 inert、滚动锁定和触发点焦点恢复。
- MSW 对无效 Access/Refresh Token 和未处理 API 请求采取失败策略，不再自动伪造训练师身份。
- 关联选择器通过共享分页收集器加载完整数据，消除默认 20/100 条造成的静默截断。
- Windows 行尾与 Prettier 门禁冲突已在配置层兼容处理，没有批量改写数百个历史文件。

### 5. 自动化门禁

- 新增 GitHub Actions：
  - 后端测试、迁移漂移、production deploy check；
  - contracts bundle、校验与生成漂移检查；
  - 前端 `check:all`、生成文件漂移和 Playwright E2E。
- Playwright 配置改用项目锁定的 Chromium，不再依赖机器上预装的 Edge。

## 已通过的验证

### 前端

- `npm.cmd run check:all`：通过。
- TypeScript：通过。
- ESLint：通过。
- Prettier：通过。
- 模块边界：461 个源文件通过。
- Vitest：60 个测试文件、176 项测试通过。
- 生产构建：897 个模块转换成功。
- 包体门禁：最大 JS 分块 320.9 KiB，总 JS 784.8 KiB。

### 后端

- `python -m pytest -q`：65 项测试通过。
- `manage.py makemigrations --check --dry-run`：无模型漂移。
- production `manage.py check --deploy`：0 个问题。

### 契约

- OpenAPI：67 条路径、105 个操作通过校验。
- 枚举同步：12 组通过。
- 示例：268 个通过 Schema 校验。
- OpenAPI 两次连续生成结果一致：
  `FAEAD3F8FF5326A89D07777C6EF7EC4C405988F234025E6B40ADBB8432C8944B`。

## 尚未完成

1. Playwright 所需 Chromium 尚未安装完成。
2. 18 项 E2E 尚未获得有效执行结果；本次 18 项失败均发生在浏览器启动前，原因是可执行文件不存在，不代表业务断言失败，也不代表测试通过。
3. 尚未执行最终 `git diff --check`、逐文件差异复核和提交拆分。
4. 尚未提交、推送或创建 PR。
5. 尚未用真实生产配置、五个真实角色和双租户数据完成浏览器联调，因此不能标记 `INTEGRATED / VERIFIED`。

## 下次继续的第一步

在本工作树中执行：

```powershell
cd "C:\Users\82759\Desktop\reporteveryday\projects\yoga\yuyue-commercial-fixes\frontend"
npx.cmd playwright install chromium
npm.cmd run test:e2e -- --project=chromium
```

E2E 通过后再执行：

```powershell
cd "C:\Users\82759\Desktop\reporteveryday\projects\yoga\yuyue-commercial-fixes"
git diff --check
git status --short
git diff --stat
```

完成最终差异审查后，才决定是否拆分为“后端安全与规则”“contracts 1.9.1”“前端正确性与 CI”三个提交。未经审阅不要执行 `git add .`。
## 2026-07-27 最终回归补充

当前状态：`LOCALLY_VERIFIED / MOCK_E2E_VERIFIED / NOT_COMMITTED / NOT_INTEGRATED`

- 后端 pytest：67 项通过；迁移漂移检查无变化；production `check --deploy` 为 0 个问题。
- contracts：67 条路径、105 个操作、12 组枚举、268 个示例通过校验。
- 前端：461 个源文件模块边界、60 个测试文件、177 项测试、897 个构建模块及包体门禁通过。
- Playwright：18 项 E2E 全部通过，覆盖五角色入口、权限隔离、排课预约、学员自助、提醒、响应式与未保存表单保护。
- 修复演示排课日期写死后跨周导致教练周视图为空的问题；Mock 排课改用本地当天日期。
- 公司、门店和场地操作增加执行中保护和错误反馈；场地加载期间不再保留旧操作按钮。
- 图片内容校验、PostgreSQL/Redis 生产配置、角色转换边界和关联选择器分页完整性均已补强。
- 当前改动尚未提交、推送或创建 PR。
- 真实生产配置、五个真实角色、双租户和完整错误矩阵尚未验收，不得标记整个项目 `INTEGRATED / VERIFIED`。
- 对象存储、上传资产清理、Android APK、iOS Archive 和 Docker 镜像仍需对应部署环境验证。
