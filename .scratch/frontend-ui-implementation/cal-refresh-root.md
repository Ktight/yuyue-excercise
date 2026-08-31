# 全量 Cal UI 刷新 — 总控交接

Status: complete

## 范围

- G01–G07 全局页面与共享状态组件。
- 全局 tokens、按钮、输入、卡片、表格、公共页面、路由动效兼容。
- Admin/Trainer/Student 布局整合。
- ADM01–ADM40、T01–T20、S01–S13 三窗口产物整合。

## 冻结边界

- 未改变 API 字面路径、请求体、权限、状态机、成熟度或路由动效合同。
- 后端与 Docker 配置未修改；仅重建隔离预览栈的 frontend 服务。

## 验证

- `npm.cmd run typecheck`: passed。
- `npm.cmd test -- --run`: 60 files / 830 tests passed。
- `npm.cmd run build`: passed，694 modules。
- 浏览器桌面逐页：40 ADM + 20 T + 13 S，无横向溢出。
- 浏览器 375px 逐页：40 ADM + 20 T + 13 S，无横向溢出。
- G02–G07 375px：无横向溢出；G01 为短暂启动恢复页，由自动化覆盖。
- 代表性 admin/trainer/student/login 页面控制台错误：0。
- 最终计算样式复核：先发现 14 个管理路由仍有 18px 主容器、2 个 TARGET 页仍有骨架渐变；已定点收口并重跑。最终 40 ADM + 20 T + 13 S + G02–G07 为 0 渐变、0 旧蓝/珊瑚主背景、0 超过 16px 的主容器；ADM21 另以 company_admin 会话验证。
- 严格控件色彩复核：全部管理与训练师路由无饱和蓝色主按钮；学员/公共页代表状态同样只保留黑色主操作、白色次操作与语义状态色。
- 全局最终渲染字体栈显式固定为 Inter / 中文系统字体回退，避免 Vant 默认字体覆盖。

## 视觉证据

- `browser-audit-2026-08-28/cal-all-pages-admin-comparison.png`
- `browser-audit-2026-08-28/cal-all-pages-mobile-samples.png`
- 项目根 `design-qa.md`: `final result: passed`。
