## Agent skills

### Issue tracker

项目任务使用 `.scratch/<feature>/` 下的本地 Markdown 文件管理。详见 `docs/agents/issue-tracker.md`。

### Triage labels

项目使用默认的五种任务分类状态。详见 `docs/agents/triage-labels.md`。

### Domain docs

项目采用单一业务上下文，领域说明位于根目录 `CONTEXT.md`，架构决策位于 `docs/adr/`。详见 `docs/agents/domain.md`。

### Development workflow

- V1 后端总控状态位于 `.scratch/backend-v1/map.md`。
- 每个执行窗口只处理一个任务文件，并严格读取任务中列出的上下文。
- 五份业务基线位于 `docs/domain/`，执行窗口不得自行改写。
- 完成任务后必须把结果、验证和遗留问题写回任务文件，不能依赖聊天上下文交接。
- 并行执行窗口不得修改总控地图；总控验收后独占更新 `.scratch/backend-v1/map.md`。
