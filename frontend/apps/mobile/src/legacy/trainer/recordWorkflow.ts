export interface RecordCourseCandidate {
  id: number;
  recordEligible: boolean;
  studentIds: number[];
}

export interface ExistingCourseRecord {
  courseId: number;
  studentId?: number;
}

export interface TrainingRecordDraft {
  actionTeaching: string;
  exerciseRationale: string;
  dietGuidance: string;
  completionNotes: string;
  followUpAdvice: string;
}

export function selectableRecordCourses<T extends RecordCourseCandidate>(
  courses: readonly T[],
  records: readonly ExistingCourseRecord[],
): T[] {
  return courses.filter((course) => {
    if (!course.recordEligible) return false;
    const recordedMemberIds = new Set(
      records
        .filter((record) => record.courseId === course.id)
        .map((record) => record.studentId),
    );
    return course.studentIds.some((memberId) => !recordedMemberIds.has(memberId));
  });
}

export function missingRecordMemberCount(
  course: RecordCourseCandidate,
  records: readonly ExistingCourseRecord[],
): number {
  const recordedMemberIds = new Set(
    records
      .filter((record) => record.courseId === course.id)
      .map((record) => record.studentId),
  );
  return course.studentIds.filter((memberId) => !recordedMemberIds.has(memberId)).length;
}

export function buildTrainingRecordPayload(draft: TrainingRecordDraft) {
  const payload = {
    action_teaching: draft.actionTeaching.trim(),
    exercise_rationale: draft.exerciseRationale.trim(),
    diet_guidance: draft.dietGuidance.trim(),
    completion_notes: draft.completionNotes.trim(),
    follow_up_advice: draft.followUpAdvice.trim(),
  };

  if (
    !payload.action_teaching &&
    !payload.exercise_rationale &&
    !payload.diet_guidance
  ) {
    throw new Error('动作教学、练习原理、饮食指导至少填写一项教学内容');
  }

  return payload;
}
