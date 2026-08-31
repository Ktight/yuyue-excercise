"""Fail when frozen Phase 2–5 frontend contract invariants regress."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


checks = {
    "real API base path": ("docs/frontend/phase-2-5-backend-contract.md", "实际 HTTP 基础路径为 `/api/`"),
    "no v2 URL prefix ambiguity": (".scratch/mobile-ui-definition/backend-ui-input.md", "基础路径固定为 `/api/`，不包含 `/v2`"),
    "structured weekly hours type": ("frontend/src/api/modules/companies.ts", "type WeeklyBusinessHours"),
    "company create contract": ("frontend/src/api/modules/companies.ts", "type CompanyCreate"),
    "membership audit endpoint": ("frontend/src/api/modules/members.ts", "membership-changes/"),
    "assessment create route": ("frontend/src/router/index.ts", "students/:id/assessments/new"),
    "assessment detail route": ("frontend/src/router/index.ts", "students/:id/assessments/:assessmentId"),
    "company store hierarchy route": ("frontend/src/router/index.ts", "companies/:id/stores"),
    "trainer membership read-only": ("frontend/src/views/trainer/StudentDetail.vue", "训练师只有查看权限，不能调整会员权益"),
    "student detail planning placeholder": ("frontend/src/views/trainer/StudentDetail.vue", "训练规划暂未开放"),
    "student detail record placeholder": ("frontend/src/views/trainer/StudentDetail.vue", "课时历史暂未开放"),
    "assessment score slider": ("frontend/src/views/trainer/AssessmentForm.vue", 'type="range"'),
    "private media API": ("frontend/src/api/modules/media.ts", "media/images/"),
    "private course cover upload": ("frontend/src/views/admin/CourseTemplates.vue", 'purpose="course_template_cover"'),
    "assessment photo upload": ("frontend/src/views/trainer/AssessmentForm.vue", 'purpose="body_assessment"'),
    "temporary media image": ("frontend/src/components/common/PrivateMediaImage.vue", "mediaApi.getAccess"),
    "partial upload result": ("frontend/src/components/common/PrivateImageUploader.vue", "张未成功"),
    "course dialog": ("frontend/src/views/admin/CourseTemplates.vue", "<van-dialog"),
    "course vant cards": ("frontend/src/views/admin/CourseTemplates.vue", "<van-card"),
    "student create dialog": ("frontend/src/views/trainer/Students.vue", "<van-dialog"),
    "student create fab": ("frontend/src/views/trainer/Students.vue", "student-fab"),
    "student vant cards": ("frontend/src/views/trainer/Students.vue", "<van-card"),
    "student profile edit": ("frontend/src/views/trainer/StudentDetail.vue", "编辑档案"),
    "expired membership emphasis": ("frontend/src/views/trainer/StudentDetail.vue", "membership-expired"),
    "assessment posture selects": ("frontend/src/views/trainer/AssessmentForm.vue", "脊柱评估<select"),
    "assessment delete forbidden": ("frontend/src/views/trainer/AssessmentForm.vue", "体测记录不可删除"),
}

failures = [name for name, (path, needle) in checks.items() if needle not in text(path)]

for path in [
    "frontend/src/views/admin/CourseTemplates.vue",
    "frontend/src/views/trainer/AssessmentForm.vue",
    "frontend/src/views/trainer/StudentDetail.vue",
]:
    source = text(path)
    if 'type="url"' in source or "评估照片 URL" in source:
        failures.append(f"permanent media URL input in {path}")

members_api = text("frontend/src/api/modules/members.ts")
if "assessmentsApi.delete" in members_api or "async delete(studentId" in members_api:
    failures.append("assessment delete API is exposed")

company_api = text("frontend/src/api/modules/companies.ts")
company_create = company_api.split("export type CompanyCreate", 1)[1].split("\n", 1)[0]
if "status" in company_create:
    failures.append("company create type accepts status")

if failures:
    raise SystemExit("Phase 2–5 frontend contract verification failed:\n- " + "\n- ".join(failures))

print(f"Phase 2-5 frontend contract verification passed: {len(checks)} frozen facts and forbidden-action checks.")
