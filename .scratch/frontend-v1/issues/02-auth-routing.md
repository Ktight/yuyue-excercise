# 02 Session、CSRF、身份与角色路由

Status: ready-for-agent
Progress: claimed
Blocked by: 01

## 目标

实现登录、登出、会话恢复、改密及角色入口选择，不保留旧 JWT 状态。

## Comments

- 已实现 Session 登录、会话恢复、登出、CSRF 预取和按角色进入会员/教练/后台。
- 待完成：老板兼教练的显式入口切换、改密页面、真实后端联调测试。
- 登录入口已改为插画介绍与登录表单两屏横滑结构；390×844 实测页面宽度 390、两屏滚动宽度 780、无页面级横向溢出。
- 移动登录生产构建通过；视觉证据为 `design-qa/frontend-v1/03-login-illustration.png` 和 `04-login-form-slide.png`。
- 根据用户反馈完成第二轮精简：插画改为页面背景层；人物按原比例小尺寸居中，不使用 `cover`；移除全部说明性副标题；登录卡片改为无边框、无阴影、透明背景。
- 实测插画四角与上下边缘色约为 RGB `(254, 252, 251)`，两屏统一使用 `#fefcfb`，以消除图片画布边界。
- 390×844 实测：页面宽度 390，无页面级横向溢出；登录容器 `border-style: none`、`box-shadow: none`。视觉证据为 `05-minimal-background-intro.png` 和 `06-borderless-login.png`。
