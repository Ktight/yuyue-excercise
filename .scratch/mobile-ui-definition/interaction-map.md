# NewYoga V2 全局交互导图

Status: complete-target-inventory
Updated: 2026-08-26

本文是 [interaction-flows.md](interaction-flows.md) 的可视化索引。页面编号对应 [pages.md](pages.md)。`TARGET-V2` 表示业务语义已确定但页面闭环尚未通过 LIVE 验收；后端 API 可能已经存在。

## 1. 五角色全局入口

```mermaid
flowchart TB
    START([启动]) --> TOKEN{访问令牌有效?}
    TOKEN -- 否 --> REFRESH{刷新令牌可轮换?}
    REFRESH -- 否 --> LOGIN[G02 登录]
    REFRESH -- 是 --> ROLE{单一 V2 角色}
    LOGIN --> AUTH{登录成功?}
    AUTH -- 否 --> LOGIN
    AUTH -- 是 --> ROLE
    TOKEN -- 是 --> ROLE

    LOGIN --> APPLY[G03 学员注册申请·LIVE-V2]
    APPLY --> RESULT[G04 凭据化审核结果·LIVE-V2]
    RESULT --> LOGIN

    ROLE -- super_admin --> PA[/admin/organizations·当前落点]
    ROLE -- company_admin --> CA[/admin/users·当前落点]
    ROLE -- store_manager --> SA[/admin/users·当前落点]
    ROLE -- trainer --> TA[/trainer/students·当前落点]
    ROLE -- student --> ST[/student/profile·当前落点]

    PA --> PAD[ADM01 平台管理工作台·LIVE-V2]
    CA --> CAD[ADM01 公司管理工作台·LIVE-V2]
    SA --> SAD[ADM01 门店管理工作台·LIVE-V2]
    TA --> TAD[T01 教练工作台·LIVE-V2]
    ST --> STD[S01 学员首页·LIVE-V2]
    ST --> CURRENT_ASSESS[S09 本人体测·LIVE-V2 只读]
    ST --> CURRENT_RIGHTS[S13 本人权益与审计·LIVE-V2]

    PA --> COMMON[G05 资料 / G06 安全 / G07 提醒·LIVE-V2]
    CA --> COMMON
    SA --> COMMON
    TA --> COMMON
    ST --> COMMON
```

## 2. 管理工作区

```mermaid
flowchart TB
    DASH[ADM01 管理工作台·LIVE-V2]

    DASH --> ORG[Phase 2–5 已开放]
    ORG --> COMPANY[ADM02–04 公司·LIVE-V2]
    ORG --> STORE[ADM05–07 门店·LIVE-V2]
    ORG --> ROOM[ADM08–10 教室·LIVE-V2]

    DASH --> IDENTITY[账号与人员]
    IDENTITY --> ACCOUNT[ADM11 账号列表/创建·LIVE-V2]
    IDENTITY --> REVIEW[ADM14–15 注册审核·LIVE-V2]
    IDENTITY --> PEOPLE[ADM18–19 学员·LIVE-V2]
    PEOPLE --> ASSESS[ADM20–21 体测·LIVE-V2]
    PEOPLE --> ENTITLEMENT[ADM22 权益与审计·LIVE-V2]

    COMPANY --> COMPANY_ADMIN{已有正常公司管理员?}
    COMPANY_ADMIN -- 否 --> ACCOUNT
    ACCOUNT --> COMPANY
    COMPANY_ADMIN -- 是且合同当日有效 --> ACTIVATE[启用公司]

    DASH --> SUPPLY[课程供给]
    SUPPLY --> TEMPLATE[ADM23–25 课程模板·LIVE-V2]
    SUPPLY --> CALENDAR[ADM26 排课日历·LIVE-V2]
    CALENDAR --> SINGLE[ADM28 单次新建与编辑·LIVE-V2]
    CALENDAR --> RECUR[ADM29 周期排课·LIVE-V2]
    SINGLE --> SCHEDULE[ADM27 场次详情·LIVE-V2]
    RECUR --> SCHEDULE

    SCHEDULE --> ACTION{场次动作}
    ACTION -- 发布 --> PUBLISHED[学员可浏览]
    ACTION -- 修改 --> SINGLE
    ACTION -- 整场取消并填写原因 --> CANCEL_ALL[场次取消 + 有效预约取消 + 释放预占]
    ACTION -- 结束后收口 --> COMPLETE[未签到自动缺席 + 释放预占 + 场次完成]

    SCHEDULE --> BOOKING[ADM30 预约管理·LIVE-V2]
    SCHEDULE -. 管理端聚合页待验收 .-> ATTENDANCE[ADM31 签到管理·TARGET-V2]

    DASH --> DELIVERY[教学结果]
    DELIVERY --> PLAN[ADM32 规划只读·LIVE-V2]
    DELIVERY --> RECORD[ADM33–34 档案只读·LIVE-V2]
    DELIVERY --> SHARED[ADM35–36 公司共享模板·LIVE-V2]
    DELIVERY --> FEEDBACK[ADM37–38 反馈·LIVE-V2]
    DELIVERY --> REPORT[ADM39–40 报告只读·LIVE-V2]
```

## 3. 教练课程履约与一人一课一档

```mermaid
flowchart LR
    HOME[T01 工作台·LIVE-V2] --> SCHEDULE[T02 我的课表·LIVE-V2]
    SCHEDULE --> DETAIL[T03 授课场次详情·LIVE-V2]
    DETAIL --> ATTEND[T04 点名签到·LIVE-V2]
    ATTEND --> SAVE{整批保存成功?}
    SAVE -- 否 --> ATTEND
    SAVE -- 是 --> PRESENT{有出勤或迟到学员?}
    PRESENT -- 否 --> DETAIL
    PRESENT -- 是 --> CREATE[按学员创建独立档案]
    CREATE --> EDIT[T12 逐人编辑档案·LIVE-V2]
    EDIT --> MEDIA[文字 + 图片/视频]
    MEDIA --> COMPLETE{完成记录?}
    COMPLETE -- 校验失败 --> EDIT
    COMPLETE -- 成功 --> RECORD[T13 档案详情·LIVE-V2]
    RECORD --> NEXT{还有待填写学员?}
    NEXT -- 是 --> EDIT
    NEXT -- 否 --> DETAIL

    ATTEND -. 填写原因 .-> CORRECT[签到更正]
    CORRECT --> RECORD_GUARD{已有课时档案且改为缺席/请假?}
    RECORD_GUARD -- 是 --> ATTEND
    RECORD_GUARD -- 否 --> SAVE
    RECORD --> REVISE[原授课训练师修订已完成档案]
    REVISE --> RECORD
```

## 4. 教练学员成长闭环

```mermaid
flowchart TB
    STUDENTS[T05 负责学员·LIVE-V2] --> CREATE_STUDENT[按主门店规则创建学员·LIVE-V2]
    STUDENTS --> STUDENT[T06 学员详情·LIVE-V2]
    STUDENT --> ASSESS[T07 评估历史]
    ASSESS --> ASSESS_EDIT[T08 评估编辑]
    STUDENT --> PROXY_BOOK[代负责学员预约·LIVE-V2；不可代取消]
    STUDENT --> PLAN[T09 训练规划详情·LIVE-V2]
    PLAN --> PLAN_EDIT[T10 训练规划编辑·LIVE-V2]
    PLAN_EDIT --> PLAN_DELETE{进行中/暂停且无关联档案?}
    PLAN_DELETE -- 是 --> PLAN_REMOVED[条件删除]
    PLAN_DELETE -- 否 --> PLAN
    STUDENT --> RECORDS[T11 课时档案列表·LIVE-V2]
    RECORDS --> RECORD_DETAIL[T13 档案与反馈·LIVE-V2]
    STUDENT --> REPORTS[T17 阶段报告列表·LIVE-V2]
    REPORTS --> REPORT_EDIT[T18 生成与预览·LIVE-V2]
    REPORT_EDIT --> PUBLISH[T19 详情与发布·LIVE-V2]
    PUBLISH --> NEW_REPORT[需修正时新建报告；原报告保留]
    STUDENT --> FEEDBACK[T16 反馈收件箱·LIVE-V2]
```

## 5. 学员预约、签到与训练成果

```mermaid
flowchart TB
    HOME[S01 学员首页·LIVE-V2] --> BROWSE[S02 可预约场次·LIVE-V2]
    BROWSE --> DETAIL[S03 场次详情·LIVE-V2]
    DETAIL --> BOOK{预约结果}
    BOOK -- 成功 --> BOOKINGS[S04 我的预约·LIVE-V2]
    BOOK -- 满员/权益/冲突/截止 --> DETAIL

    BOOKINGS --> CANCEL{取消自己的 Booking?}
    CANCEL -- 是 --> RELEASE[Booking cancelled + 释放预占]
    RELEASE --> BOOKINGS

    BOOKINGS --> CHECKIN[S05 自助签到·LIVE-V2]
    CHECKIN --> ATTENDANCE{签到结果}
    ATTENDANCE -- 出勤/迟到 --> BOOKINGS
    ATTENDANCE -- 太早/太晚/已取消 --> CHECKIN

    HOME --> RECORDS[S06 课时档案列表·LIVE-V2]
    RECORDS --> RECORD[S07 档案详情与单份可修改反馈·LIVE-V2]
    HOME --> PLAN[S08 训练规划·LIVE-V2]
    HOME --> ASSESS[S09 身体评估历史·LIVE-V2 只读]
    HOME --> REPORTS[S10 已发布报告·LIVE-V2]
    REPORTS --> REPORT[S11 报告快照·LIVE-V2]
    HOME --> DATA[S12 个人训练数据·LIVE-V2]
    HOME --> RIGHTS[S13 基础权益与审计·LIVE-V2]
    RIGHTS --> HOLD[单笔权益预占·LIVE-V2]
```

## 6. 写操作与异常恢复

```mermaid
flowchart LR
    ACTION[点击写操作] --> VALIDATE{本地校验}
    VALIDATE -- 失败 --> FIELD[定位错误并保留输入]
    VALIDATE -- 通过 --> LOCK[锁定提交]
    LOCK --> RESULT{后端结果}
    RESULT -- 成功 --> UPDATE[更新列表、详情和状态]
    RESULT -- 401 --> LOGIN[重新登录并恢复来源]
    RESULT -- 403 --> READONLY[隐藏操作或转只读]
    RESULT -- 404 --> BACK[返回列表并刷新]
    RESULT -- 409 --> CONFLICT[展示冲突并刷新现状]
    RESULT -- 413 --> REPLACE[更换失败媒体]
    RESULT -- 503 --> RETRY[媒体处理中或单项重试]
    CONFLICT --> ACTION
    RETRY --> RESULT

    FILE[选择私有图片] --> FILE_CHECK{JPEG/PNG/WebP 且大小大于0、不超过10 MiB?}
    FILE_CHECK -- 否 --> FILE_ERROR[本地错误]
    FILE_CHECK -- 是 --> UPLOAD[每文件 1 个 POST /api/media/images/]
    UPLOAD --> UPLOAD_RESULT{逐张结果}
    UPLOAD_RESULT -- 400/413/503 --> FILE_RETRY[失败或重试]
    UPLOAD_RESULT -- 成功 --> REFERENCE[稳定 media 引用]
    REFERENCE --> BIND{业务对象保存成功?}
    BIND -- 否 --> ABANDON[DELETE 放弃未绑定引用]
    BIND -- 是 --> ACCESS[GET access 获取原图或 512px 缩略图]
```
