import assert from 'node:assert/strict'
import test from 'node:test'

import { courseSubmissionFeedback } from './courseSubmissionErrors.ts'

test('shows serializer field messages next to the matching course controls', () => {
  const result = courseSubmissionFeedback({
    code: 'invalid_request', message: '提交的数据无效。',
    details: { fields: {
      starts_at: [{ code: 'invalid', message: '日期时间必须包含时区偏移。' }],
      member_ids: [{ code: 'invalid', message: '课程会员无效。' }],
    } }, request_id: 'request-1',
  })
  assert.equal(result.summary, '请检查标红的课程信息。')
  assert.deepEqual(result.fields, {
    starts_at: '开始时间：日期时间必须包含时区偏移。',
    member_ids: '课程会员：课程会员无效。',
  })
})

test('turns application course errors without fields into actionable feedback', () => {
  const result = courseSubmissionFeedback({
    code: 'invalid_course_time', message: '课程时间无效。', details: {}, request_id: 'request-2',
  })
  assert.equal(result.summary, '课程时间无效。开始时间不能早于当前时间，结束时间必须晚于开始时间。')
  assert.deepEqual(result.fields, {
    starts_at: '开始时间不能早于当前时间。',
    ends_at: '结束时间必须晚于开始时间。',
  })
})

test('keeps resource and overlap conflicts specific instead of falling back to invalid data', () => {
  assert.equal(courseSubmissionFeedback({
    code: 'course_time_conflict', message: '所选时间段不可用。', details: {}, request_id: 'request-3',
  }).summary, '所选时段与已有课程冲突，请调整教练、会员、场馆或时间。')
  assert.equal(courseSubmissionFeedback({
    code: 'course_resource_inactive', message: '课程关联对象当前不可用。', details: {}, request_id: 'request-4',
  }).summary, '所选教练、会员或场馆已停用，请重新选择。')
})
