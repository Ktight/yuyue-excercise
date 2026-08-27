import assert from 'node:assert/strict'
import test from 'node:test'

import { courseWritePayload } from './courseWritePayload.ts'

test('serializes course relationship ids as canonical JSON integers', () => {
  assert.deepEqual(courseWritePayload({
    title: '测试课程', description: '', practice_reminder: '',
    coach_id: '2', member_id: '2', member_ids: ['2', '3'], venue_id: '1',
    starts_at: '2026-08-18T02:23:00.000Z', ends_at: '2026-08-18T04:23:00.000Z',
  }), {
    title: '测试课程', description: '', practice_reminder: '',
    coach_id: 2, member_id: 2, member_ids: [2, 3], venue_id: 1,
    starts_at: '2026-08-18T02:23:00.000Z', ends_at: '2026-08-18T04:23:00.000Z',
  })
})
