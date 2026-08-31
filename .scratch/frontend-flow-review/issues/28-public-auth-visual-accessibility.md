# 28 公开认证页视觉与可访问性复审整改

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 范围

- 页面：G02 `/login`、G03 `/register/:registrationSlug`、G04 `/register/result/:applicationId`
- 依据：`yoga-app-ui-guide (1).html`、`分步开发实施方案 (2).html`、现有 `frontend-flow-review` 合同与本轮 375×812 真实截图。
- 只处理本任务列出的视觉/可访问性问题；不修改 API 字面路径、业务成熟度、领域文档或其他角色页面。

## 已确认问题

1. P1：G03 空表单提交后焦点仍停在提交按钮，首个错误可能在视口之外；失败字段缺 `aria-invalid` 与 `aria-describedby`。
2. P1：G03 在 375px 下标题“加入你的瑜伽训练空间”的“间”形成单字孤行。
3. P1：G02/G03 辅助文字与 placeholder 对比度不足。保持现有蓝灰色相，但普通小文本应达到 4.5:1；不得仅因为旧指南写了 `#8E93A3` 就继续作为小字号正文色。
4. P2：G03 真实性确认的整行点击目标约 21px 高，应至少 44px，并保持键盘/标签语义。

## 证据

- 报告：`.scratch/frontend-flow-review/visual-rerun-2026-08-28.md`
- 截图目录：`.scratch/frontend-flow-review/browser-audit-2026-08-28-rerun/`
- 复现视口：375×812。

## 验收

- 使用既有真实组件/路由 seam，按 TDD 逐项新增失败回归再整改。
- 本地与服务端字段错误均复用稳定错误 id；失败后聚焦/滚动首错；只对失败字段设置 ARIA 关联。
- 375px 标题无单字孤行、无横向滚动。
- 小字号普通文本和 placeholder 对白底达到 4.5:1；不破坏既有品牌层级。
- checkbox 的 label 行实际点击高度不少于 44px。
- 定向测试、前端全量、typecheck、production build 全部通过。
- 写回 RED/GREEN 证据、修改文件和遗留人工验证边界。

## Comments

- 2026-08-28：总控根据真实浏览器复审创建任务，等待前端窗口认领。
- 2026-08-28：前端窗口认领；确认测试 seam 为真实 `Login.vue` / `RegistrationView.vue` 组件、真实内存路由，以及既有 SFC 视觉合同读取，不修改 API、路由成熟度、领域文档或其他角色页。

## 实现结果（2026-08-28）

### RED

- `npm.cmd test -- --run tests/student-registration-flow.test.ts`：24 项中 1 项失败；空表单提交后 `document.activeElement` 仍是提交按钮，不是首错门店选择器，准确复现 G03 首错未聚焦/滚动的问题。
- `npm.cmd test -- --run tests/public-auth-pages.test.ts`：6 项中 1 项失败；真实 G03 DOM 不存在受保护的标题尾部，CSS 也没有 44px agreement 行或可验证的认证页辅助色/placeholder token。

### GREEN 与源码

- `frontend/src/views/auth/RegistrationView.vue`
  - 建立固定错误顺序与 `focusFirstError()`；本地校验和服务端 `details.fields` 均在 `nextTick` 后聚焦并平滑滚动到首错。
  - registration code、门店、手机号、姓名、密码、确认密码和真实性确认使用稳定错误 id；只对当前失败字段设置 `aria-invalid=true` 和对应 `aria-describedby`。
  - 标题将语义完整的“训练空间”作为不可拆分尾部，手机断点使用 26–30px 字号并保护横向溢出，避免 375px 单字孤行。
  - 真实性确认仍为原生 checkbox + label，整行 `min-height:44px`，保留键盘与标签点击语义。
  - 小字号正文使用蓝灰 `#5f6677`（对白 5.75:1），placeholder 使用 `#667085`（对白 4.97:1）。
- `frontend/src/views/auth/Login.vue`
  - 不改变登录逻辑；品牌副标提升到 11px，副标题、注册说明与 placeholder 改用同一组可访问蓝灰 token。
- `frontend/tests/student-registration-flow.test.ts`
  - 新增本地首错 focus/scroll/ARIA 回归；新增 HTTP 400 白名单字段错误复用稳定 ARIA、只标记失败字段的真实组件回归。
- `frontend/tests/public-auth-pages.test.ts`
  - 新增真实 G03 标题尾部、44px agreement 行，以及 G02/G03 两组颜色对白达到 4.5:1 的回归。

### 最终验证

- 定向：`login-view.test.ts` + `public-auth-pages.test.ts` + `student-registration-flow.test.ts`，3 files / 47 tests 全通过。
- 全量：60 files / 833 tests 全通过。
- `npm.cmd run typecheck` 通过。
- `npm.cmd run build` 通过，Vite 6.4.3，694 modules transformed。

### 人工边界

- 本轮遵守指令，未切换现有五角色浏览器标签、未登出、未输入任何浏览器凭据。自动化已锁定 375px 断点所需 DOM/CSS 合同；实体触屏、200% 缩放和屏幕阅读器朗读顺序仍属于后续人工设备复核。
