ACCOUNT_STATUS_CHOICES = (("active", "正常"), ("disabled", "停用"))
LIFECYCLE_STATUS_CHOICES = (("active", "启用"), ("disabled", "停用"))
ATTENDANCE_STATUS_CHOICES = (
    ("present", "出勤"), ("late", "迟到"), ("absent", "缺席"), ("leave", "请假"),
)
CLASS_RECORD_STATUS_CHOICES = (("draft", "草稿"), ("completed", "已完成"))
TRAINING_PLAN_STATUS_CHOICES = (
    ("active", "进行中"), ("paused", "已暂停"), ("completed", "已完成"),
)
STUDENT_FEEDBACK_FEELING_CHOICES = (
    ("easy", "轻松"), ("moderate", "适中"), ("hard", "吃力"),
)
STAGE_REPORT_STATUS_CHOICES = (("draft", "草稿"), ("published", "已发布"))
ALERT_RECEIPT_STATUS_CHOICES = (("read", "已读"), ("ignored", "已忽略"))
ALERT_TYPE_CHOICES = (
    ("membership_expiring", "会员即将到期"),
    ("student_inactive", "长期未训练"),
    ("plan_expiring", "规划即将到期"),
    ("class_record_draft", "草稿课时"),
)
ALERT_SEVERITY_CHOICES = (
    ("warning", "警告"), ("danger", "危险"), ("info", "信息"),
)
ALERT_DISPOSITION_CHOICES = (("unread", "未读"), ("read", "已读"))
LOGIN_ERROR_CODE_CHOICES = (
    ("invalid_credentials", "凭证错误"),
    ("account_disabled", "账号停用"),
)


SPECTACULAR_SETTINGS = {
    "TITLE": "New Yoga V2 API",
    "DESCRIPTION": (
        "V2 uses JWT bearer authentication. Access tokens live for 30 minutes; "
        "refresh tokens live for 7 days and rotate on use."
    ),
    "VERSION": "2.0.0",
    # V2 is the contract version.  It is not an extra URL path segment.
    # Every operation below is already rooted at its literal `/api/...` path.
    "SERVERS": [{"url": "/", "description": "Same-origin API root"}],
    "ENUM_NAME_OVERRIDES": {
        "AccountStatusEnum": "config.v2_schema.ACCOUNT_STATUS_CHOICES",
        "LifecycleStatusEnum": "config.v2_schema.LIFECYCLE_STATUS_CHOICES",
        "AttendanceStatusEnum": "config.v2_schema.ATTENDANCE_STATUS_CHOICES",
        "ClassRecordStatusEnum": "config.v2_schema.CLASS_RECORD_STATUS_CHOICES",
        "TrainingPlanStatusEnum": "config.v2_schema.TRAINING_PLAN_STATUS_CHOICES",
        "StudentFeedbackFeelingEnum": "config.v2_schema.STUDENT_FEEDBACK_FEELING_CHOICES",
        "StageReportStatusEnum": "config.v2_schema.STAGE_REPORT_STATUS_CHOICES",
        "AlertReceiptStatusEnum": "config.v2_schema.ALERT_RECEIPT_STATUS_CHOICES",
        "AlertTypeEnum": "config.v2_schema.ALERT_TYPE_CHOICES",
        "AlertSeverityEnum": "config.v2_schema.ALERT_SEVERITY_CHOICES",
        "AlertDispositionEnum": "config.v2_schema.ALERT_DISPOSITION_CHOICES",
        "LoginErrorCodeEnum": "config.v2_schema.LOGIN_ERROR_CODE_CHOICES",
    },
}
