"""Fail when the five V2 domain baselines lose their frozen cross-document contract."""

from __future__ import annotations

from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
DOMAIN = ROOT / "docs" / "domain"
BASELINES = {
    "scope": DOMAIN / "系统范围.md",
    "objects": DOMAIN / "文档对象.md",
    "dictionary": DOMAIN / "数据字典.md",
    "permissions": DOMAIN / "权限矩阵.md",
    "rules": DOMAIN / "业务规则.md",
}

REQUIRED_OBJECTS = (
    "公司", "门店", "场地", "用户账号", "学员注册申请", "学员档案",
    "会员权益", "会员权益变更记录", "身体评估", "课程模板",
    "排课场次", "场次状态变更记录", "课程预约", "预约状态变更记录", "签到记录",
    "签到更正记录", "训练规划", "课时档案", "课时媒体",
    "课时模板", "学员反馈", "阶段报告", "提醒回执",
)
REQUIRED_CODES = (
    "super_admin", "company_admin", "store_manager", "trainer", "student",
    "active", "disabled", "count", "month", "quarter", "year", "stored_value",
    "private", "small_group", "group", "draft", "published", "cancelled", "completed",
    "booked", "not_required", "held", "released", "consumed",
    "present", "late", "absent", "leave", "paused", "pending_delete", "company_shared",
)
REQUIRED_RULE_SECTIONS = (
    "学员注册审核", "会员权益", "场次状态与取消", "预约", "身体评估",
    "签到与考勤", "训练规划", "课时档案与媒体", "阶段报告",
    "指标口径", "媒体限制与隐私", "状态机总表", "并发一致性",
)


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    texts: dict[str, str] = {}
    for name, path in BASELINES.items():
        require(path.is_file(), f"missing baseline: {path.relative_to(ROOT)}", failures)
        if path.is_file():
            texts[name] = path.read_text(encoding="utf-8")
    if failures:
        print("\n".join(failures))
        return 1

    combined = "\n".join(texts.values())
    unresolved = re.compile(r"TODO|TBD|待确认|待产品确认|尚未确认|基本符合", re.IGNORECASE)
    require(not unresolved.search(combined), "domain baselines contain unresolved or weak-compliance language", failures)
    require("`inactive`" not in combined, "forbidden lifecycle alias `inactive`; use `disabled`", failures)
    require("`stored`" not in combined, "forbidden membership alias `stored`; use `stored_value`", failures)

    for item in REQUIRED_OBJECTS:
        require(f"### {item}" in texts["objects"], f"object model missing heading: {item}", failures)
        require(f"## {item}" in texts["dictionary"], f"data dictionary missing section: {item}", failures)
    for code in REQUIRED_CODES:
        require(f"`{code}`" in texts["dictionary"], f"enum table missing canonical code: {code}", failures)
    for section in REQUIRED_RULE_SECTIONS:
        require(f"## {section}" in texts["rules"], f"business rules missing section: {section}", failures)

    permission_rows = [line for line in texts["permissions"].splitlines() if line.startswith("|")]
    require(len(permission_rows) >= 35, "permission matrix unexpectedly lost operation rows", failures)
    for role in ("超级管理员", "公司管理员", "门店经理", "训练师", "学员"):
        require(role in texts["permissions"], f"permission matrix missing role: {role}", failures)

    require("左闭右开" in texts["rules"], "time interval boundary is not frozen", failures)
    require("整批回滚" in texts["rules"], "batch attendance atomicity is not frozen", failures)
    require("最长 5 分钟" in texts["rules"], "private media URL TTL is not frozen", failures)
    require("分母为 0 时返回空值" in texts["rules"], "zero-denominator metric behavior is not frozen", failures)
    require("训练师主门店可为空" in texts["rules"], "cross-store trainer optional primary-store rule is not frozen", failures)
    require("训练师可空" in texts["dictionary"], "account dictionary incorrectly requires a trainer primary store", failures)
    require("完成时为已发布" in texts["dictionary"], "schedule completion source state is not constrained to published", failures)
    require("不得早于场次开始时间" in texts["rules"], "manual attendance start boundary is not frozen", failures)
    require("结束时间到达后才能完成" in texts["rules"], "schedule completion time boundary is not frozen", failures)
    require("绑定公司、上传账号、用途和唯一所属业务对象" in texts["rules"], "media ownership binding is not frozen", failures)
    require("覆盖全部未结束场次" in texts["rules"], "organization edits can invalidate unfinished schedules", failures)
    require("存在任何有效未来预约时不得改变卡类型" in texts["rules"], "membership replacement can invalidate existing reservations", failures)
    require("排课场次、学员档案、会员权益、预约、签到" in texts["rules"], "global lock order does not preserve schedule-before-booking flow", failures)
    require("逐人重新校验会员日期" in texts["rules"], "schedule edits do not revalidate existing bookings", failures)

    if failures:
        print("Domain baseline verification failed:")
        print("\n".join(f"- {failure}" for failure in failures))
        return 1
    print(f"Domain baseline verification passed: 5 files, {len(REQUIRED_OBJECTS)} objects, canonical enums and frozen edge rules.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
