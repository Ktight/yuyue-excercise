"""Global business constants and enumeration choices."""


class UserRole:
    SUPER_ADMIN = 'super_admin'
    COMPANY_ADMIN = 'company_admin'
    STORE_MANAGER = 'store_manager'
    TRAINER = 'trainer'
    STUDENT = 'student'

    CHOICES = (
        (SUPER_ADMIN, '超级管理员'),
        (COMPANY_ADMIN, '公司管理员'),
        (STORE_MANAGER, '门店经理'),
        (TRAINER, '教练'),
        (STUDENT, '学员'),
    )


class AccountStatus:
    PENDING_VERIFICATION = 'pending_verification'
    PENDING_APPROVAL = 'pending_approval'
    ACTIVE = 'active'
    DISABLED = 'disabled'

    CHOICES = (
        (PENDING_VERIFICATION, '待验证'),
        (PENDING_APPROVAL, '待审核'),
        (ACTIVE, '启用'),
        (DISABLED, '停用'),
    )


class ProfileClaimStatus:
    UNCLAIMED = 'unclaimed'
    CLAIMED = 'claimed'
    CONFLICT = 'conflict'

    CHOICES = (
        (UNCLAIMED, '未认领'),
        (CLAIMED, '已认领'),
        (CONFLICT, '认领冲突'),
    )


class StoreMembershipStatus:
    NOT_APPLIED = 'not_applied'
    PENDING = 'pending'
    APPROVED = 'approved'
    REJECTED = 'rejected'
    LEFT = 'left'

    CHOICES = (
        (NOT_APPLIED, '未申请'),
        (PENDING, '待审核'),
        (APPROVED, '已通过'),
        (REJECTED, '已拒绝'),
        (LEFT, '已离店'),
    )


class TrainerAssignmentStatus:
    UNASSIGNED = 'unassigned'
    ACTIVE = 'active'
    ENDED = 'ended'

    CHOICES = (
        (UNASSIGNED, '待分配'),
        (ACTIVE, '服务中'),
        (ENDED, '已结束'),
    )


class VerificationPurpose:
    STUDENT_REGISTRATION = 'student_registration'

    CHOICES = ((STUDENT_REGISTRATION, '学员注册'),)


class ResourceStatus:
    ACTIVE = 'active'
    INACTIVE = 'inactive'

    CHOICES = (
        (ACTIVE, '启用'),
        (INACTIVE, '停用'),
    )


class Gender:
    MALE = 'male'
    FEMALE = 'female'

    CHOICES = (
        (MALE, '男'),
        (FEMALE, '女'),
    )


class MemberCardType:
    COUNT = 'count'
    MONTH = 'month'
    QUARTER = 'quarter'
    YEAR = 'year'
    STORED = 'stored'

    CHOICES = (
        (COUNT, '次卡'),
        (MONTH, '月卡'),
        (QUARTER, '季卡'),
        (YEAR, '年卡'),
        (STORED, '储值卡'),
    )


class MembershipStatus:
    ACTIVE = 'active'
    EXPIRED = 'expired'
    SUSPENDED = 'suspended'
    EXHAUSTED = 'exhausted'

    CHOICES = (
        (ACTIVE, '有效'),
        (EXPIRED, '已过期'),
        (SUSPENDED, '已暂停'),
        (EXHAUSTED, '已耗尽'),
    )


class CourseCategory:
    PRIVATE = 'private'
    SMALL_GROUP = 'small_group'
    GROUP = 'group'

    CHOICES = (
        (PRIVATE, '私教课'),
        (SMALL_GROUP, '小班课'),
        (GROUP, '团体课'),
    )


class CourseDifficulty:
    BEGINNER = 'beginner'
    INTERMEDIATE = 'intermediate'
    ADVANCED = 'advanced'

    CHOICES = (
        (BEGINNER, '初级'),
        (INTERMEDIATE, '中级'),
        (ADVANCED, '高级'),
    )


class AttendanceStatus:
    PENDING = 'pending'
    CHECKED_IN = 'checked_in'
    PRESENT = 'present'
    LATE = 'late'
    ABSENT = 'absent'
    LEAVE = 'leave'

    CHOICES = (
        (PENDING, '待签到'),
        (CHECKED_IN, '待教练确认'),
        (PRESENT, '已到'),
        (LATE, '迟到'),
        (ABSENT, '缺席'),
        (LEAVE, '请假'),
    )


class ClassRecordStatus:
    DRAFT = 'draft'
    COMPLETED = 'completed'

    CHOICES = (
        (DRAFT, '草稿'),
        (COMPLETED, '已完成'),
    )


class FeedbackFeeling:
    EASY = 'easy'
    MODERATE = 'moderate'
    HARD = 'hard'

    CHOICES = (
        (EASY, '轻松'),
        (MODERATE, '适中'),
        (HARD, '吃力'),
    )


class ReminderCategory:
    BOOKING = 'booking'
    ATTENDANCE = 'attendance'
    MEMBERSHIP = 'membership'
    TRAINING = 'training'
    SYSTEM = 'system'

    CHOICES = (
        (BOOKING, '预约'),
        (ATTENDANCE, '考勤'),
        (MEMBERSHIP, '会员'),
        (TRAINING, '训练'),
        (SYSTEM, '系统'),
    )


class ReminderPriority:
    HIGH = 'high'
    NORMAL = 'normal'
    LOW = 'low'

    CHOICES = (
        (HIGH, '高'),
        (NORMAL, '普通'),
        (LOW, '低'),
    )
