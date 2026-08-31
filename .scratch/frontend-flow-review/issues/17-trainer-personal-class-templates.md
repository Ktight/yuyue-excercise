# 17 教练个人课时模板

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-TRAINER-05`
- 页面：T14 个人课时模板列表、T15 个人模板新建/编辑/启停/删除；并核对 T12 从模板复制内容的快照语义
- 主链：`T14 查看个人与可用公司共享模板 -> T15 只维护本人个人模板 -> T12 选用模板复制内容`；公司共享模板只读，模板后续变化不得反向修改既有课时档案
- 当前基线：T14/T15 为 `LIVE-V2`
- 不在本任务：ADM35/ADM36 公司共享模板管理、T11–T13 档案生命周期重新整改、T16–T20、修改 pageRegistry/maturity/docs/domain

## 权威输入

- `CONTEXT.md`
- `docs/frontend/phase-2-5-backend-contract.md` 的课时模板/课时档案合同与错误信封
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-TRAINER-05`
- `.scratch/mobile-ui-definition/interaction-map.md`
- `openapi/backend-v2.json`
- 已封存 task 16 的 T12 模板来源防注入与档案快照事实；必须重新核对当前源码和测试，不得只引用旧结论
- 用户手机稿只作 375px 视觉层级参考，不作权限、数据或 API 合同证据

## 必须成立的流程

1. T14/T15 组件函数级仅 trainer；非 trainer 直接挂载也对 templates/course templates 零读写。列表响应纵深只保留本人 personal 与本公司可用 company_shared，异常他人 personal、跨公司 shared 或未知 scope/status 不进可操作 DOM。
2. T14 默认同时展示本人个人模板与当前公司可用共享模板，清楚区分范围、状态、关联课程；个人模板可管理，共享模板仅查看/使用，绝无编辑、启停、删除入口。
3. 列表 scope/status/course-template 筛选只发送 OpenAPI 声明参数；课程筛选必须使用真实可见课程选择，不向用户暴露内部“课程编号”输入、内部模板 ID、HTTP/API/OpenAPI/V1/V2 字样。
4. 核心列表与课程引用分区 loading/background/error/retry/latest-wins；一类失败不抹掉另一类或已成功列表。快速筛选/route 变化旧响应不得覆盖新结果；空态区分无模板与筛选无结果。
5. T15 create 固定创建 `scope=personal`，不得发送/允许覆盖 company_id、creator_id、status 或 company_shared；名称、结构化体式、评语模板、关联课程严格按合同构造 exact body。
6. 新建/编辑函数硬校验：名称 trim 后非空及长度、体式分组/名称/时长/文本边界、notes_template 长度；关联课程只接受当前响应中可用且本公司可见的 course template，注入/停用/跨公司值零写。
7. T15 edit 首次和每次保存前重读 template；必须 route id 匹配、scope=personal、creator_id=当前训练师、company_id=当前公司。共享模板、他人模板、跨公司模板、对象消失或权限变化均零 PATCH，并转稳定只读/错误。
8. 编辑建立服务端 baseline，PATCH 只发送相对最新权威模板发生变化的白名单字段，至少一项；零变化零 PATCH。scope/company/creator/id/created_at 不进入 update body；保存失败保留输入。
9. 启用/停用从 T14/T15 发起时均在写前重读模板并复核本人 personal；共享单飞锁防重复。404/409 后重读列表/详情并收敛权威状态，不先乐观显示成功。
10. 删除仅本人 personal 且服务端事实为 disabled；确认后写前再次 GET。active、company_shared、他人、跨公司零 DELETE；历史引用冲突显示稳定不可删且保留模板，取消确认零请求。
11. 模板被档案引用时仅限制删除，不得让编辑模板反向改写已存在档案。T12 选择模板时复制允许的 pose_sequence/notes 内容到当前表单，创建 body 仅记录 source_template_id 与当前快照；模板后续 PATCH 不触发任何 record PATCH，既有档案展示不从模板实时回填。
12. T12 只列当前本人 active personal 与本公司 active company_shared；disabled、他人 personal、跨公司 shared、未知状态/scope 均不可选择。选中模板后用户可以编辑复制出的内容，切换/清除模板语义明确且不制造反向绑定。
13. T15 覆盖 dirty/离开保护、route reuse：模板 A→B 或 edit→new 先清 A 的 form/status/baseline/pose；同 route 事实重试保留未保存草稿与 dirty。成功清 dirty，失败保留；所有写函数有硬防重。
14. 401/403/404/409/network/5xx 与稳定 code 使用安全中文；400 只映射白名单字段。未知 message/details/HTML、技术 code、内部 ID 不进 DOM；loading/disabled/cancelled 状态不制造假成功。
15. 自动化至少覆盖：non-trainer 零读写、异常响应隔离、personal/shared 权限矩阵、筛选 exact params/latest-wins/分区失败、create exact body/注入拒绝、edit 写前复核/changed-only、启停/删除写前事实/冲突、单飞/dirty/route A→B、模板到档案快照且无反向更新、安全文案。最后跑专项、相关、全量、typecheck、build。
16. 375×812 真实训练师有数据浏览器覆盖 T14→T15 新建/编辑/启停/删除冲突、共享只读、T12 套用后可编辑副本、返回链和无横向滚动；无可接管会话时只列人工补证，不登出/切换账号、不输入凭据，不以源码、空态或参考图冒充。

## 首轮请求

请前端窗口先只读核对，暂不修改业务代码、测试、pageRegistry、maturity 或 `docs/domain/**`，逐项写明：

- T14/T15 路由、组件、maturity、API 字面路径、query/body、响应类型与真实权限门槛；
- personal/company_shared 的可见、可用、可编辑、启停、删除矩阵及异常响应防御；
- create/edit/status/delete 的首次与写前事实、exact/changed-only payload、防重复、404/409 收敛；
- T12 套用模板的可信来源、复制字段、source_template_id 和“无反向更新”的真实代码/后端证据；
- loading/empty/background/error/retry/latest-wins、dirty、route reuse、安全错误和移动端现状；
- 现有测试能证明与不能证明的分支，及是否存在可接管的真实有数据训练师浏览器会话。

## Comments

- 2026-08-27：F-TRAINER-04 经两轮整改和总控独立复验通过并封存；开始 F-TRAINER-05，只授权只读交接，未授权修改代码或成熟度。

## 前端首轮只读交接（2026-08-27）

### 结论

**当前实现不满足 F-TRAINER-05 的 16 条验收要求。** T14/T15 已接入真实 `/api/class-templates/` 端点，路由和页面均标记 `LIVE-V2`；基础的训练师角色入口、个人/共享文案、个人模板创建、全字段更新、列表启停与停用后删除已经存在。T12 也会把当前已加载模板的体式和评语复制到档案表单，并在创建请求中记录 `source_template_id`，后端有深拷贝测试证明后续模板变化不会改写既有档案。

但当前 T14/T15 仍主要信任后端正常响应与最终写拒绝：没有列表纵深隔离、真实课程选择、分区读取/latest-wins、写前详情复核、changed-only PATCH、404/409 权威收敛、字段白名单、dirty 或 route reuse 清理。T14 还直接向用户暴露“课程编号”。因此 registry/docs 中的 `LIVE-V2` 是当前冻结标记，不等于本次逻辑审查通过；本轮遵照授权未修改 maturity。

### 页面、路由与 API 事实

- T14 为 `frontend/src/views/trainer/ClassTemplateList.vue`，T15 为 `frontend/src/views/trainer/ClassTemplateForm.vue`；懒加载位于 `frontend/src/router/index.ts:92-93`。registry 分别是 `/trainer/class-templates` 与 `/trainer/class-templates/:id?/edit`，均为 trainer-only、`live`，T15 depth 2（`frontend/src/router/pageRegistry.ts:85-86`）。静态新建入口 `/trainer/class-templates/new` 单独映射同一 T15 组件，meta 仍为 trainer/live（`router/index.ts:199-200`）。
- API 客户端基址为 `/api/`（`frontend/src/api/client.ts:30-32`），没有 `/v2`。`frontend/src/api/modules/training.ts:104-115` 拼出：`GET/POST /api/class-templates/`、`GET/PATCH/DELETE /api/class-templates/{template_id}/`。
- OpenAPI 的 GET list 只允许 `scope/status/course_template_id`，返回非分页 `{results: ClassTemplate[]}`；前端类型与之一致（`training.ts:49-68,104-115`）。POST `ClassTemplateWriteRequest` 只允许可选 `company_id`、必填 `name/scope/pose_sequence`、可选 nullable `course_template_id` 与 `notes_template`；PATCH 只允许 `name/course_template_id/pose_sequence/notes_template/status`。
- 后端训练师可见集合是本人全部 personal 加本公司 active company_shared（`backend/interfaces/api/v2/class_record_views.py:80-94`）；query 白名单和枚举校验位于 `:212-236`。训练师只能创建 personal；更新/删除只有本人 personal 可写（`backend/application/commands/v2_class_records.py:459-477,501-510`）。删除必须 disabled，且受历史档案 PROTECT 约束（`:543-553`）。
- 结构化体式必须精确包含 `warmup/main/cooldown`，每项精确为 `name/duration/notes/variations/assists`，名称非空、时长为正数且其余字段为字符串（`backend/application/commands/v2_class_records.py:40-65`）。OpenAPI 名称最大 120；notes_template 未声明最大长度。

### 16 条逐项核对

1. **组件函数 trainer 门槛部分通过，响应纵深不通过。** T14 `load/setStatus/remove` 和 T15 `load/save` 都检查 trainer（`ClassTemplateList.vue:17-20`、`ClassTemplateForm.vue:15-22`），直接挂载非 trainer 不会主动读写。不过现有测试只覆盖 company_admin 与 student，未覆盖 super_admin/store_manager。T14 将响应原样写入 `items`，未过滤 company、creator、scope、status；异常他人 personal、跨公司 shared、disabled shared、未知 scope/status 均可进入 DOM，跨公司但 creator_id 恰好为本人时甚至会出现写操作。
2. **默认 personal/shared 展示部分通过。** 默认 GET `{}` 正常依赖后端返回本人 personal（含 active/disabled）与本公司 active shared；行内显示范围、状态和关联课程名称，共享模板因 `mayManage()` 为 false 显示“只读”（`ClassTemplateList.vue:16-17,24-27`）。正常响应下共享无编辑/启停/删除入口。但异常响应没有纵深，未知 scope 被误标成“公司共享”，未知 status 被误标成“停用”。
3. **筛选 query 合法，但课程筛选 UI 不通过。** `load()` 只构造 OpenAPI 声明的三个参数（`ClassTemplateList.vue:11,17`）；scope/status 是受控下拉。课程筛选却是用户可编辑的“课程编号”数字框（`:25`），没有读取真实可见课程、没有名称下拉，也没有选择值的公司/active 防御；内部编号直接暴露。页面未显示模板内部 ID，也没有 `/v2`/HTTP/API/OpenAPI 文案。
4. **读取分区、竞态与空态不通过。** T14 只有一套 `loading/errorMessage`，无课程引用事实、background 状态、retry generation 或 route/filter watch；并发筛选旧响应可覆盖新响应（`ClassTemplateList.vue:10-20`）。刷新失败后旧列表虽未被赋空，但加载期间整体隐藏，且没有明确“保留旧事实/重试”状态。空态统一为“暂无符合条件”，未区分首次无模板与筛选无结果（`:26-27`）。T15 课程和详情在同一 try 中串行耦合，任一失败共用一个错误（`ClassTemplateForm.vue:20`）。
5. **create scope/body 基本精确。** T15 新建时函数只允许 trainer，固定发送 `scope:'personal'`，body 为 `name/course_template_id/pose_sequence/notes_template/scope`，不发送 company_id、creator_id、status 或 shared（`ClassTemplateForm.vue:15-17,21`）。UI 没有 scope/company/creator/status 输入。当前没有 exact-body 组件测试；`pose_sequence` 直接传 reactive 对象，虽然 Axios 可序列化，但未显式生成纯数据快照。
6. **函数硬校验不足。** 名称只检查 trim 非空，没有 120 字符上限；pose 检查名称、有限正时长，但没有函数层验证精确三组/精确字段/其余文本均为字符串；notes_template 没有合同最大值，故无可冻结长度上限。课程请求只带 `{status:'active'}`，保存只检查返回项 id/status，不核对 `company_id===auth.user.company_id`，异常跨公司 active 项可被 POST/PATCH（`ClassTemplateForm.vue:19-21`）。缺 400 白名单字段定位。
7. **edit 首次边界不完整、写前复核缺失。** 首次 GET 后仅核对 `scope==='personal'` 与 creator，本身不核对响应 id 等于 route id、company 等于当前公司或合法 status（`ClassTemplateForm.vue:20`）。每次保存前不重新 GET；对象被转移、消失、scope/owner/company 改变时仍会 PATCH，依赖后端拒绝。共享/他人模板的正常响应会转只读且零 PATCH，这一小项成立。
8. **changed-only 不通过。** T15 没有服务端 baseline；编辑保存始终 PATCH `name/course_template_id/pose_sequence/notes_template/status` 全部五字段，零变化也发请求（`ClassTemplateForm.vue:21`）。immutable 字段没有进入 update body；失败不会主动覆盖当前输入，因此“失败保留”偶然成立，但无自动化证明。
9. **启停写前事实与冲突收敛不通过。** T14 直接根据当前列表 item PATCH `{status:next}`，不先 GET；成功后才整表 `load()`（`ClassTemplateList.vue:18`）。单一 `busyId` 能阻止列表动作重复，但 next 没有运行时枚举硬校验。T15 把 status 混在全字段保存中，同样无写前 GET。404/409 仅显示错误，不重读详情/列表、不以权威状态收敛；PATCH 已成功但后续列表 GET 失败时也没有“写成功、刷新失败”的分离表达。
10. **删除可见矩阵部分通过，写前事实不通过。** T14 仅本人 personal 且列表事实 disabled 才显示/执行删除，active/shared 在正常 DOM 无删除；取消确认会清 busy 且零 DELETE（`ClassTemplateList.vue:16,19,27`）。但确认后不重新 GET，无法防确认期间重新启用、转移或对象变化；跨公司同 creator 异常项仍可能删除。`class_template_has_history`、`must_be_disabled` 有稳定中文，但 404/409 后不权威重读。
11. **T12 快照语义在代码和后端成立，前端合同测试不足。** T12 `loadTemplate()` 深拷贝 `pose_sequence` 并把 `notes_template` 复制为当前 `trainer_notes`（`RecordForm.vue:59`）；创建 body同时发送当前表单快照及 `source_template_id`（`:45,60`）。模板 API 与 record API 之间没有任何反向更新调用，编辑既有档案也不再显示模板选择。后端 `_record_values()` 对模板默认值执行 deepcopy（`backend/application/commands/v2_class_records.py:128-149`），`backend/tests/test_v2_class_record_api.py:54-74` 明确证明修改模板后 record pose 不变。现有前端测试没有证明套用后的 exact snapshot、模板后续 PATCH 零 record PATCH。
12. **T12 可选集合防御较好，但切换/清除语义缺证据。** `loadTemplates()` 请求唯一合法 `{status:'active'}`，再过滤 active、当前 company、本人 personal 或 company_shared；保存前 `templateSelectionValid()` 再校验（`RecordForm.vue:40,51,60`），因此 disabled、他人 personal、跨公司 shared、未知 scope/status 不可提交。选中后副本可继续编辑。切换模板会用新模板覆盖体式与评语；清空选择只清 `source_template_id`，保留已复制内容，页面没有说明这一语义，也没有测试证明清除/切换行为。
13. **dirty 与 route reuse 不通过。** T15 没有 `useUnsavedChangesGuard`、baseline、beforeunload 或离开确认；成功/失败也没有 dirty 生命周期。组件仅 `onMounted(load)`，没有 route watch（`ClassTemplateForm.vue:22`）；edit A→B 或 edit→new 复用时会保留 A 的 loaded/form/status/pose。手工同 route 重试会直接以服务端值覆盖未保存草稿。save 有 `saving` 硬锁；列表状态/删除共用 `busyId`，但删除锁只在组件当前实现中成立，缺并发测试。
14. **安全错误部分通过，状态/字段处理不完整。** 两页只映射少量稳定 code 并使用固定 fallback，不会把 unknown message/details/HTML 或技术 code 直接写进 DOM（`ClassTemplateList.vue:13`、`ClassTemplateForm.vue:18`）。但 400 没有白名单字段回填；401/403/404/network/5xx 没有分层中文与恢复动作；未知 scope/status 被错误翻译成正常共享/停用事实。没有 cancelled 状态合同，页面未自行制造该状态；成功提示均在请求完成后，无乐观假成功。
15. **自动化覆盖严重不足。** `frontend/tests/class-record-api.test.ts:8-16` 只证明 list 的字面相对路径与两个 query；没有 GET detail、POST、PATCH、DELETE 或请求类型负例。`frontend/tests/trainer-phase8-pages.test.ts:161-177` 只证明 company_admin/student 直接挂载的部分零请求，以及正常三行列表中 active personal 无删除、disabled personal 有删除、shared 只读；没有实际点击 status/delete，也没有 T15 create/edit 测试。`router-auth.test.ts:261-279` 只证明 T14/T15 专属组件、live meta 和新建路由。任务要求的响应隔离、课程选择、latest-wins、分区错误、exact create、注入拒绝、写前复核、changed-only、冲突重读、dirty/route reuse、T12 snapshot/无反向更新和安全错误均没有真实组件回归。
16. **375×812 未取证。** 当前没有已确认、可接管且具有真实模板/课程/档案数据的训练师会话；未登出或切换现有账号，未输入凭据，也未用空态、源码或参考图冒充 T14→T15→T12 主链。人工待补：个人/共享混合列表、课程名称筛选、新建/编辑/启停、删除历史冲突、共享只读、T12 套用并编辑副本、返回链、键盘和横向溢出。

### 现有自动化与独立运行

前端只读专项：

```text
cd D:\newyoga\frontend
npm.cmd test -- --run tests/class-record-api.test.ts tests/trainer-phase8-pages.test.ts --reporter=dot
```

结果：**2 files / 13 tests passed**。运行中只有现有测试挂载产生的 Vue Router warning，无失败。该数字仅证明上述基础 smoke，不抵消流程缺口。本轮未运行全量、typecheck 或 build，因为授权是只读现状核对。

另尝试独立运行后端两项权威测试：

```text
.\.venv\Scripts\python.exe -m pytest backend/tests/test_v2_class_record_api.py::test_record_creation_deep_copies_template_and_student_only_sees_completed backend/tests/test_v2_class_record_api.py::test_template_scope_permissions_and_history_safe_delete -q
```

当前仓库 `.venv` 记录的解释器 `C:\Users\82759\AppData\Local\Programs\Python\Python312\python.exe` 不可创建进程，因此本轮没有伪报后端通过数字；后端合同证据以当前源码、OpenAPI 和既有测试内容为准。

### 缺口分级与成熟度判断

- **P0**：T14 响应按本人 personal/本公司 active shared 做纵深隔离；T15 edit 首次与每次写前核对 route id/scope/creator/company；status/delete 确认后写前重读；404/409 以权威详情/列表收敛。
- **P0**：T15 建立服务端 baseline、changed-only PATCH、零变化零写；补完整函数硬校验和课程响应公司/active 防注入；修复 edit A→B/edit→new route reuse 串写风险。
- **P1**：T14 用真实课程名称下拉替换内部编号，拆分列表/课程引用 loading-background-error-retry/latest-wins，区分首次空态与筛选空态。
- **P1**：补 dirty/beforeunload、400 白名单、稳定状态/错误中文、写成功与刷新失败分离、共享动作单飞及完整真实组件回归。
- **P1**：补 T12 模板切换/清除文案与 exact snapshot/无反向 record PATCH 的前端合同回归；当前后端深拷贝事实已经成立。
- **成熟度**：T14/T15 的冻结标记仍保持 `LIVE-V2`，本轮未修改；但按本次 16 条流程审查，当前实现不能视为逻辑验收通过，须由总控决定后续定向整改与再次复验。

## 总控第一次审查（2026-08-27）

结论：**不通过，只整改 F-TRAINER-05。** 现有 `2 files / 13 tests passed` 只证明基础 API/list smoke；T12 的后端深拷贝语义成立，但不能抵消 T14/T15 的响应越界、串写、写前事实和 changed-only 缺口。不得进入 F-TRAINER-06，不得修改 T14/T15 maturity、pageRegistry 或 `docs/domain/**`。

1. T14/T15 所有读取和写函数保留 trainer 硬门槛，并补全五角色直接挂载测试；非 trainer 对 class templates 和 course templates 零读写。
2. T14 列表响应落状态前只保留：当前公司、本人 creator 的合法 personal（active/disabled），以及当前公司 active company_shared。异常他人 personal、跨公司、disabled shared、未知 scope/status 全部不进 DOM；未知值不得被翻译成正常“共享/停用”。
3. T14 将“课程编号”自由输入替换为当前公司可见且 active 的真实课程名称选择；选项响应须按 company/status 防御过滤。发给模板列表的 query 仍只能是 `scope/status/course_template_id`，无内部 ID 或技术字样泄漏。
4. T14 将模板列表与课程引用拆成独立 loading/background/error/retry/generation；任一失败不清另一类或已成功列表。快速筛选、课程选择和 route/query 变化 latest-wins；首次无模板与筛选无结果文案分开。
5. T15 create 固定 exact body：`name/scope:'personal'/course_template_id/pose_sequence/notes_template`，不发送 company_id/creator/status/shared；提交前生成普通数据快照，不直接把响应对象或可变引用作为业务事实提交。
6. T15 函数层硬校验 name trim 后 1–120；pose_sequence 必须精确三组，每项只含并验证 name、正有限 duration、notes/variations/assists 字符串；课程只接受当前公司 active 响应选项。notes_template 仅按合同已有约束，不自行发明长度。
7. T15 edit 首次读取必须核对响应 id=route id、company=当前公司、scope=personal、creator=当前 trainer、status 合法；任一不符转稳定只读/错误且零 PATCH。
8. 每次 edit 保存前重新 GET template，复核同一组 id/company/scope/creator/status 事实。保留用户草稿，在权威复核后比较；对象消失、转移、改 scope/creator/company 或读取失败均锁定旧写态、零 PATCH。
9. 建立服务端 baseline；PATCH 只发送相对最新权威模板发生变化的 `name/course_template_id/pose_sequence/notes_template/status` 白名单字段，至少一项。零变化零 PATCH；immutable 字段永不进入 body。
10. T14 启用/停用点击后在共享单飞锁内先 GET，确认本人 personal、同公司、route/list id 一致及合法状态，再只 PATCH `{status}`。404/409 或更新后列表刷新失败要分离表达并重读权威详情/列表，不以旧状态冒充成功或失败。
11. 删除仅本人同公司 personal 且写前 GET 的最新状态为 disabled；确认取消零 GET/DELETE，确认后才重读并决定是否 DELETE。active/shared/他人/跨公司/读取失败零 DELETE；history/must-disabled/404/409 后保留行并权威重读。
12. 所有列表写继续共用可靠 single-flight，函数入口防并发；T15 save 也保持硬锁。禁止重复 toast、重复 PATCH/DELETE 或成功后旧请求覆盖新列表。
13. T15 加 dirty/离开保护。跨 route identity（edit A→B、edit→new、new→edit）先清 A 的 loaded/form/status/course/pose/baseline/errors，再加载 B；同 route 事实重试保留草稿与 dirty。成功更新/清 baseline，失败保留输入。
14. 读取与写错误使用安全中文：401/403/404/409/network/5xx 和四个稳定模板 code 分层；400 只把 name/course_template_id/pose_sequence/notes_template/status 映射到字段。未知 message/details/HTML/code、HTTP/API/OpenAPI/内部 ID 不进 DOM。
15. T12 保持当前 active personal/本公司 active shared 双层过滤；补选中/切换/清除模板的明确文案：复制后是可独立编辑的当前档案副本，清除来源不自动清空已复制内容。不得把模板对象作为实时绑定。
16. 增加 T12 真实组件回归：选择模板后深拷贝 pose 与 notes，用户编辑副本，create exact body 同时含当前快照与 source_template_id；随后 template PATCH 不触发 record PATCH，也不改变已保存/已加载 record 内容。
17. 新增真实组件专项覆盖：异常列表隔离、课程真实选择及注入拒绝、分区失败/latest-wins、create exact body、edit 写前复核/changed-only/零变化、status/delete 写前事实和冲突重读、取消确认、single-flight、dirty/route A→B、T12 快照/无反向写、安全文案。先留失败证据，再修到绿；跑专项、相关、全量、typecheck、build并写回。
18. 375×812 只在存在可接管真实有数据训练师会话时验证 T14→T15→T12、共享只读、课程下拉、启停/删除冲突、模板副本、返回链与无横向滚动。无会话继续人工待验，不登出、不切换、不输入凭据、不以空态或源码冒充；逻辑整改不得擅自改变 maturity。

完成后把修改文件、红绿证据、精确验证数字和遗留写回本任务，交回总控后停止。

## 前端第一次整改交接（2026-08-27）

### 结论与边界

F-TRAINER-05 的 18 项定向整改已经完成，等待总控独立复验。T14/T15 的既有 `LIVE-V2` maturity、`pageRegistry`、`docs/domain/**` 均未修改；未进入 F-TRAINER-06，也未修改 ADM35/ADM36。没有可接管且已确认具有真实数据的训练师会话，因此 375×812 主链仍明确保留为人工待验，没有登出、切换账号、输入凭据或用空态冒充证据。

### 修改文件

- `frontend/src/views/trainer/ClassTemplateList.vue`
- `frontend/src/views/trainer/ClassTemplateForm.vue`
- `frontend/src/views/trainer/RecordForm.vue`（仅 T12 模板复制/清除与快照语义）
- `frontend/src/components/training/PoseSequenceEditor.vue`（补齐注入只读状态的函数硬门槛和测试选择器）
- `frontend/tests/trainer-class-template-flow.test.ts`（新增 F-TRAINER-05 真实组件专项）
- `frontend/tests/class-record-api.test.ts`（补模板 GET/POST/PATCH/DELETE 字面路径与 exact body）
- `frontend/tests/trainer-phase8-pages.test.ts`（为新增的独立课程参考读取补稳定夹具）

### 18 项整改结果

1. T14/T15 所有读写入口均以 `platform_role === 'trainer'` 硬短路；专项对 super_admin、company_admin、store_manager、student 逐个证明 class-template/course-template 零读写。
2. T14 响应落状态前按当前公司、scope、creator 和 status 防御过滤：仅保留本人合法 personal（active/disabled）与本公司 active company_shared；异常归属、disabled shared 和未知枚举不进 DOM。
3. T14 已用当前公司 active 课程名称下拉替代自由“课程编号”；模板列表只构造 `scope/status/course_template_id`，注入值不会进入请求。
4. 模板列表和课程参考采用独立 loading/background/error/retry/generation；latest-wins 阻止旧响应覆盖，失败保留另一分区与同分区旧事实，首次空态和筛选空态分开。
5. T15 create 仅发送普通数据快照的 `name/scope:'personal'/course_template_id/pose_sequence/notes_template`，不发送 company_id、creator_id、status 或 shared。
6. 函数硬校验覆盖名称 trim 后 1–120、精确 warmup/main/cooldown 三组、每个动作精确五字段、非空名称、正有限时长和三个字符串字段；课程必须来自当前公司 active 响应。未自行发明 notes_template 长度。
7. edit 首读验证响应 id、company、scope、creator、status；不一致转稳定锁定/错误，零 PATCH。
8. 每次 edit 保存前重新 GET 并复核同一组权威事实；草稿先保存为 plain snapshot，对象消失、转移或读取失败锁住旧写态并保留输入。
9. 已建立服务端 baseline；PATCH 仅发送相对最新权威模板真正改变的五个白名单字段，零变化零 PATCH，immutable 字段不会进入 body。
10. T14 启停在共享动作锁内先 GET，再仅 PATCH `{status}`；消费写响应，写成功与列表刷新失败分开提示。404/409 通过详情/列表重读收敛，无法确认时不覆盖旧行。
11. 删除先确认，取消时零 GET/DELETE；确认后重读并只允许同公司本人 personal 且最新状态 disabled 的对象 DELETE。历史引用、must-disabled、404/409 均安全提示并保留/重读行。
12. 列表状态和删除共用 `busyId` 单飞，函数入口也防并发；T15 save 有函数硬锁。latest-wins 防止成功后的旧列表请求回写。
13. T15 使用 dirty baseline、route-leave/beforeunload 保护；跨 identity（A→B、edit↔new）完整清旧事实、表单、体式、课程、baseline 和错误，同 route 重试保留草稿与 dirty，成功更新 baseline。
14. 401/403/404/409/network/5xx 与稳定模板 code 映射为固定安全中文；400 仅回填 name/course_template_id/pose_sequence/notes_template/status 白名单。未知 message/details/HTML/code 和技术术语不写入 DOM。
15. T12 继续只接纳本人 active personal 与本公司 active company_shared；选择时明确说明复制为当前档案的独立副本，清除来源时明确保留已复制内容。
16. T12 组件回归证明 pose/notes 深拷贝、用户可编辑副本、create exact body 同含 `source_template_id` 与当前快照；模板随后 PATCH 不触发 record PATCH，也不改变当前副本。
17. 新专项覆盖五角色门槛、异常响应隔离、真实课程/latest-wins/分区失败、create exact body、edit preflight/changed-only/零变化、status/delete preflight/取消、dirty/route reuse、T12 快照与无反向写；API 合同测试补齐四类方法。
18. 375×812 真实有数据训练师链路仍待人工补证，原因仅是没有可接管且身份/数据已确认的训练师会话；未用源码或空态替代。

### TDD 红绿证据

- RED：首次运行 `tests/trainer-class-template-flow.test.ts` 为 **1 file / 12 tests：4 passed、8 failed**。红灯稳定覆盖异常响应泄漏、课程参考分区/latest-wins、exact create 与注入、edit changed-only/preflight、所有权变化锁定、status/delete preflight、route reuse/dirty、T12 复制/清除/无反向更新。
- GREEN：同一专项修复后为 **1 file / 12 tests passed**。
- 相关回归：`trainer-class-template-flow + class-record-api + trainer-phase8-pages + trainer-one-session-record-hardening + trainer-record-route-reuse` 为 **5 files / 36 tests passed**。

### 最终验证

在 `D:\newyoga\frontend` 执行：

```text
npm.cmd test -- --run --reporter=dot
npm.cmd run typecheck
npm.cmd run build
```

结果：

- 全量测试：**47 files / 549 tests passed**。
- TypeScript：`vue-tsc --noEmit` 通过。
- 生产构建：Vite 6.4.3，**672 modules transformed**，构建通过（7.08s）。
- 相关回归里存在既有 Vue Router 浅挂载 warning，但无测试失败、类型错误或构建错误。

### 遗留

- 仅剩 375×812 真实有数据训练师人工浏览器验收：T14→T15→T12、个人/共享混合、课程名称筛选、启停、删除历史冲突、模板副本可编辑、返回链和横向溢出。需要后续提供或保留可接管的真实训练师会话后执行。
- 无合同阻塞，无新增后端决定；本轮不申请 maturity 变更。

## 总控第二次审查（2026-08-27）

结论：**相关 5 files / 36 tests 与 typecheck 独立通过，但仍有一项 P0 并发覆盖风险和两项未覆盖的状态一致性缺口，暂不封存。** 继续只整改 F-TRAINER-05，不改 maturity/pageRegistry/docs/domain，不进入 F-TRAINER-06。

1. **P0：零 PATCH 分支错误更新 `serverBaseline`，下一次保存可能把并发服务端变化回滚。** `ClassTemplateForm.vue save()` 在用户相对旧 baseline 没有变化、但写前 GET 读到服务端已变化时，会把 `serverBaseline` 更新为 latest，却保持旧 form/baseline。随后用户只改另一个字段，旧 form 中从未由用户修改的字段会被误判为相对新 serverBaseline 的用户变化，并 PATCH 回旧值。修复为正确三方收敛：零 patch 时用 latest 权威事实同步未修改字段/表单与两套 baseline；若用户草稿已等于 latest，也应清除相应 dirty。补真实组件回归：初始 name=A；外部变为 B；用户先零变化保存；再只改 notes；最终 PATCH 必须只有 notes，绝不能发 name=A，页面/baseline 显示 B。
2. **P1：课程选项失效与列表请求未协调，可能出现筛选控件为“全部课程”但列表仍是旧课程过滤结果。** T14 在已选课程被 `loadCourses()` 新响应移除时只清 `courseTemplateId`，没有使在途旧 course-id 列表请求失效或触发无课程重读。让课程失效清理与 list generation 协调：旧筛选响应不得落状态，最终控件和列表使用同一组筛选事实。补 deferred 回归：选中 31，课程刷新移除 31，同时旧 `course_template_id=31` 请求后返回；最终必须是无 course id 的最新列表且 UI 为全部课程。
3. **P1：写响应仍被直接信任。** T14 `setStatus()` 直接把 PATCH 响应 splice 入列表并 toast；T15 edit 直接 `hydrate(saved)`。若响应 id/company/scope/creator/status 与操作目标不一致，可能短暂显示越界行或误报保存成功，尤其后续刷新失败时会保留。对 status/edit 写响应复用和首读相同的 id/company/scope/creator/status 防御；异常响应不进入 DOM/baseline、不 toast 成功，锁定或权威重读。补两条组件回归，断言异常写响应不进入 UI且不会假成功。

完成上述三项后跑新增专项、相关、全量、typecheck、build，更新精确数字并交回总控；375×812 会话边界保持不变。

## 前端第二次整改交接（2026-08-27）

### 结论与修改边界

总控第二次审查的三项缺口均已完成并具备真实组件回归，等待独立复验。本轮仅修改：

- `frontend/src/views/trainer/ClassTemplateForm.vue`
- `frontend/src/views/trainer/ClassTemplateList.vue`
- `frontend/tests/trainer-class-template-flow.test.ts`

未修改 T14/T15 maturity、`pageRegistry`、`docs/domain/**`、ADM35/ADM36，也未进入 F-TRAINER-06。375×812 真实训练师会话边界保持不变。

### 三项整改证据

1. **T15 零 PATCH 三方收敛**：增加统一的服务端值转换；零 PATCH 时以写前 GET 的 latest 权威事实重新 hydrate 表单，同时更新 `serverBaseline` 和 dirty baseline。A→B 并发回归证明：初始名称 A、服务端并发改成 B、第一次零变化保存后页面显示 B；随后只改评语，第二次 PATCH **精确为 `{notes_template:'只改评语'}`**，没有回写 `name:A`。
2. **T14 课程失效/列表请求协调**：课程刷新移除当前选择时，先清空筛选值并使旧 list generation 失效，再用无 course id 的当前筛选事实自动重读列表。deferred 回归证明旧 `{course_template_id:31}` 响应即使最后返回也不能落状态，最终控件为“全部课程”，列表来自最新 `{}` 请求。
3. **异常写响应防御**：
   - T14 status PATCH 响应必须再次满足操作目标 id、当前 company、personal、当前 creator 和目标 status；异常响应不 splice、不 toast，随后权威重读并显示“写入结果无法确认”。
   - T15 edit PATCH 响应必须满足首读同一组 id/company/scope/creator 合同，status 还必须等于本次预期终态；异常响应不 hydrate、不更新 baseline、不 toast、不导航，并锁定当前草稿等待重新核对。
   - 两条组件回归分别注入跨对象/跨公司异常响应，证明“越界响应”不进入 DOM、原行或用户草稿保留、成功提示为零。

### TDD 红绿证据

- RED：加入四条组件回归后，专项为 **1 file / 16 tests：12 passed、4 failed**；四个失败逐一对应 baseline 并发覆盖、课程失效竞态、T14 异常 status 响应、T15 异常 edit 响应。
- GREEN：修复后同一专项为 **1 file / 16 tests passed**。
- 相关回归：`trainer-class-template-flow + class-record-api + trainer-phase8-pages + trainer-one-session-record-hardening + trainer-record-route-reuse` 为 **5 files / 40 tests passed**。

### 最终验证

在 `D:\newyoga\frontend` 执行：

```text
npm.cmd test -- --run --reporter=dot
npm.cmd run typecheck
npm.cmd run build
```

结果：

- 全量测试：**47 files / 553 tests passed**。
- TypeScript：`vue-tsc --noEmit` 通过。
- 生产构建：Vite 6.4.3，**672 modules transformed**，构建通过（5.32s）。
- 输出仅含既有 Vue Router 浅挂载 warning，无失败、类型错误或构建错误。

### 遗留

- 仍只有 375×812 真实有数据训练师人工浏览器链路待验；当前没有可接管且身份/数据已确认的训练师会话，未登出、切换账号或输入凭据。
- 无合同阻塞，无新增后端决定，本轮不申请 maturity 变更。

## 总控最终独立复验（2026-08-27）

结论：**F-TRAINER-05 逻辑审查通过并封存。** 第二轮三项均经源码和真实组件回归独立确认：T15 零 PATCH 会以 latest 权威模板同步 form、serverBaseline 与 dirty baseline，后续只改 notes 不会回滚并发更新的名称；T14 课程选项失效会废弃旧 course-id 列表 generation 并自动无课程重读；T14 status 与 T15 edit 的异常写响应不进入 DOM/baseline，也不产生成功 toast。

独立验证：

- F-TRAINER-05 相关回归：**5 files / 40 tests passed**。
- 前端全量：**47 files / 553 tests passed**。
- `npm.cmd run typecheck`：通过。
- `npm.cmd run build`：通过，Vite 6.4.3，**672 modules transformed**。

当前唯一未自动封闭项仍是 375×812 真实有数据训练师会话的 T14→T15→T12 人工视觉证据。没有可确认可接管的训练师会话，因此未登出、切换账号或输入凭据，也未以空态、源码或参考图代替权限/数据证据；该人工补证不改变本次逻辑封存结论。后续不得在未建立新任务的情况下继续修改本流程。
