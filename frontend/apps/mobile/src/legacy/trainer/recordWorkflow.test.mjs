import assert from 'node:assert/strict';
import test from 'node:test';

import {
  buildTrainingRecordPayload,
  missingRecordMemberCount,
  selectableRecordCourses,
} from './recordWorkflow.ts';

test('selectableRecordCourses returns every eligible course without an existing record', () => {
  const courses = [
    { id: 11, recordEligible: true, studentIds: [1, 2], date: '2026-08-17', time: '09:00' },
    { id: 12, recordEligible: true, studentIds: [3], date: '2026-08-17', time: '11:00' },
    { id: 13, recordEligible: false, studentIds: [4], date: '2026-08-18', time: '09:00' },
    { id: 14, recordEligible: true, studentIds: [5], date: '2026-08-16', time: '09:00' },
  ];
  const records = [
    { courseId: 11, studentId: 1 },
    { courseId: 14, studentId: 5 },
  ];

  assert.deepEqual(
    selectableRecordCourses(courses, records).map((course) => course.id),
    [11, 12],
  );
  assert.equal(missingRecordMemberCount(courses[0], records), 1);
});

test('buildTrainingRecordPayload exposes exactly the five persisted fields', () => {
  assert.deepEqual(
    buildTrainingRecordPayload({
      actionTeaching: '  山式与呼吸  ',
      exerciseRationale: '  建立足底支撑  ',
      dietGuidance: '',
      completionNotes: '  两位会员均完成  ',
      followUpAdvice: '  下节复查膝盖轨迹  ',
    }),
    {
      action_teaching: '山式与呼吸',
      exercise_rationale: '建立足底支撑',
      diet_guidance: '',
      completion_notes: '两位会员均完成',
      follow_up_advice: '下节复查膝盖轨迹',
    },
  );
});

test('buildTrainingRecordPayload rejects a record without teaching content', () => {
  assert.throws(
    () =>
      buildTrainingRecordPayload({
        actionTeaching: ' ',
        exerciseRationale: '',
        dietGuidance: '',
        completionNotes: '仅写完成情况',
        followUpAdvice: '继续练习',
      }),
    /至少填写一项教学内容/,
  );
});
