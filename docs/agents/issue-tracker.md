# Issue tracker: Local Markdown

项目的需求、规格和开发任务统一保存在 `.scratch/`。

## 目录约定

- 每项功能一个目录：`.scratch/<feature>/`
- 功能规格：`.scratch/<feature>/spec.md`
- 开发任务：`.scratch/<feature>/issues/<NN>-<slug>.md`
- 每项任务单独一个文件，从 `01` 开始编号
- `Status:` 记录任务是否具备执行信息，使用 `triage-labels.md` 中的分类值
- `Progress:` 记录执行进度，使用 `open`、`claimed`、`blocked`、`resolved`
- `Blocked by:` 记录前置任务编号；前置任务未完成时不得认领
- 讨论和补充记录追加到 `## Comments` 下

## 发布任务

当技能要求发布规格或任务时，在对应的 `.scratch/<feature>/` 下创建文件。

## 读取任务

根据用户提供的文件路径或任务编号读取对应 Markdown 文件。
