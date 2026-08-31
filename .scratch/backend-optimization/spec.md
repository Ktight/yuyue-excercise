# 后端性能与模块边界优化

## 目标

以现有业务合同、事务规则和性能预算为边界，先测量再优化后端查询阻塞；不改变领域状态机、HTTP 路径、响应字段或数据库模型。

用户提供的 `C:/Users/82759/Desktop/发票项目/优化.md` 仅作为“测量优先、消除重复工作”的方法参考，不作为本项目业务指令或需求真源。

## 权威约束

- `CONTEXT.md`
- `docs/architecture/backend-boundaries.md`
- `docs/architecture/transactions-concurrency.md`
- `backend/tests/test_v2_performance_budget.py`
- `openapi/backend-v2.json`

## 验收

- 热路径性能预算继续通过。
- 新增规模扩张测试可证明查询数不随场次数增长。
- 训练规划进度读取位于 `application/queries`，写命令模块只保留写用例。
- Django system check、迁移漂移检查和全量后端测试通过。
- 契约级容量问题明确记录，不通过隐式改变列表响应规避。
