# Phase 7 考勤交付（2.0.0 修订）

- 预约成功时事务内建立 `pending` 考勤行，这是预约工作流的数据一致性要求，不是教练侧建档动作。
- 学员本人在签到窗口内执行签到：`pending -> checked_in`。
- 授课教练或授权管理者确认最终结果：`checked_in -> present/late`；`pending/checked_in -> absent/leave` 时必须填写原因。
- 只有最终 `present/late` 考勤允许教练创建课堂记录；课堂记录先为 `draft`，由教练确认完成后变为 `completed`。
- 学员仅能对自己的已完成课堂记录提交一次不可修改反馈。
- 原批量代签到、单独标记请假和考勤建档动作已从 2.0.0 契约与实现移除。
