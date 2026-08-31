# 01 当前严格符合性结论

Status: ready-for-human
Progress: resolved
Blocked by: none

## Verdict

当前结论：**not strictly compliant**。

后端主业务链已经覆盖五角色、租户、组织、课程、排课、预约、签到、课时档案、媒体、规划、反馈、阶段报告、看板、提醒以及 PostgreSQL/Docker，但仍有明确规格缺口和仓库标准违反；前端也有数个规格要求只实现了数据或文字版本，未实现指定闭环/可视化。

## Spec findings

1. **分页合同缺失（Step 2.2）**：规格明确要求全局 `DEFAULT_PAGINATION_CLASS` 与 `PAGE_SIZE=20`；当前 `REST_FRAMEWORK` 未配置分页，冻结前端合同明确核心列表“不分页”。这是明确合同差异。
2. **训练师历史授课学员不可从学员列表查看（Step 5.3）**：规格要求“主要训练师为本人 + 上过课的学员”；当前 trainer scope 只过滤 `primary_trainer_id=actor.id`。
3. **学员详情四 Tab/课时历史闭环不完整（Step 5.4、8.6）**：当前训练师学员详情按区块展示，规划使用外链，未提供规格要求的详情内课时历史闭环。
4. **排课页面不是要求的月/周日历（Step 6.5）**：当前是日期范围筛选后的按日卡片列表，不是 Vant Calendar 或月/周网格。
5. **阶段报告页面部分实现（Step 10.4）**：报告数据、快照、打印已经存在；缺最近 4 周/8 周/全部快捷周期，评分趋势与反馈分布仍为文字列表，不是折线图/饼图。
6. **看板页面部分实现（Step 11.2）**：后端已经返回门店、趋势、排行和出勤数据，但管理看板缺门店对比图，训练师看板未完整展示学员出勤排行与评分趋势。
7. **学员底栏与 Step 1.4/12.4 不一致**：规格固定 4 项；当前实现 6 项（首页、课程、日程、记录、数据、我的）。功能更多但不属于严格按规格实现。
8. **旧严格矩阵证据失真**：`.scratch/strict-html-compliance/matrix.md` 声称学员 4 项底栏、四 Tab 和 64 项全部 passed，与当前源码不一致，不能继续作为严格验收签字。

## Standards findings

1. **HTTP 层直接 ORM 和自行授权**：V2 多个 view 直接查询模型并重复角色/租户裁剪，违反 `backend-boundaries.md` 关于查询与授权进入 `application/queries`、HTTP 适配器保持薄层的硬约束。
2. **V2 排课命令锁序不符合标准**：`v2_scheduling.py` 的创建/修改先锁 Store 后锁账号，操作者读取也未使用 `select_for_update`；与冻结的账号→课程→资源固定顺序及锁内重校验不一致。
3. **IntegrityError 过度转换**：组织和学员命令把未识别的完整性异常一律映射为名称/手机号冲突，违反“只转换已识别约束”的规则，可能掩盖数据一致性故障。

## Positive evidence

- 后端全量：963 passed，86 skipped，0 failed（工作区 `--basetemp`）。
- 当前前端复跑：50 files / 592 tests passed；typecheck passed；production build passed，675 modules transformed。
- OpenAPI：66 paths。
- 生产配置强制 PostgreSQL，Compose 包含 PostgreSQL、Redis、MinIO、Gunicorn 后端和 nginx 前端。
- 私有媒体短期授权、不可逆终态、批量事务等实现比 HTML 草案更安全，不判为偏离失败。

## Gate to strict compliance

1. 冻结是否恢复全局分页；若不恢复，必须由老板明确批准“替代规格”，否则 Step 2.2 永远不能判通过。
2. 修复训练师历史授课学员只读范围，并补租户与权限回归。
3. 补齐四项前端功能差距，或获得明确的等价替代批准并更新验收规格。
4. 修复排课锁序/锁内授权和异常转换，逐步收敛接口层 ORM。
5. 重建严格符合矩阵，逐条链接可重复测试或浏览器证据；禁止继续引用与源码矛盾的旧 `passed`。

## Comments

- 2026-08-27：只读审计完成；未修改业务代码、OpenAPI、前端页面或原严格矩阵。
