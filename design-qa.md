# Frontend V1 Design QA

final result: passed

## 已验证页面

1. 移动端登录：视觉语言与旧会员移动端一致；主操作完整可见，无水平滚动。证据：`design-qa/frontend-v1/01-mobile-login.png`。
2. 后台登录：已与旧门店后台解耦，表达为单公司私教管理入口；表单层级清楚。证据：`design-qa/frontend-v1/02-admin-login.png`。
3. 移动端插画介绍：390×844 下插画、说明和“开始使用”均完整可见。证据：`design-qa/frontend-v1/03-login-illustration.png`。
4. 移动端登录表单：点击按钮后准确横移一屏，登录表单完整可见，可返回插画页。证据：`design-qa/frontend-v1/04-login-form-slide.png`。
5. 极简插画首屏：插画铺满背景，图片卡片和说明性副标题已移除。证据：`design-qa/frontend-v1/05-minimal-background-intro.png`。
6. 无边登录表单：表单容器无描边、无阴影、无独立底色，输入框改为下划线，两屏使用同一背景色。证据：`design-qa/frontend-v1/06-borderless-login.png`。
7. 教练工作台：一比一复用旧版欢迎区、任务卡、双列入口和六等分导航比例；真实教练账号登录通过，未开放的签到入口显示底部提示。证据：`design-qa/frontend-v1/07-coach-home-port.png`。
8. 会员首页：一比一复用旧版欢迎区、课程卡、练习日历、数据区和六等分导航比例；真实会员账号登录通过，课程、训练记录和训练规划数据接入当前后端。证据：`design-qa/frontend-v1/08-member-home-port.png`。

## 当前结论

- P0：无。
- P1：已修复短视口下移动登录按钮可能被截断的问题。
- P1：已将插画与登录表单从拥挤的同屏布局拆为可横向滑动的两个完整页面。
- P1：已去除插画图片边界、登录卡片边界、阴影和全部说明性副标题，统一登录流程底色。
- P2：后台管理端不在本次“搬回会员端与教练端”的范围内，后续单独验收。

## 后续验收

会员端和教练端已建立旧版视觉基线；后续页面调整在这套比例和导航结构上继续，不再改动启动插画、登录和注册三页。
