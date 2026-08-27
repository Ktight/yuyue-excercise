import assert from 'node:assert/strict'
import test from 'node:test'

import { courseParticipants, selectedCourseAfterSync } from './courseDetailState.ts'

test('projects every backend course participant instead of assuming one member', () => {
  assert.deepEqual(courseParticipants({
    member_ids: ['2', '3'], member_names: ['红豆', 'iu'], schedule_status: 'scheduled',
  }, (id) => Number(id) + 100), {
    ids: [102, 103], names: ['红豆', 'iu'], booked: 2, capacity: 2,
  })
})

test('keeps the open course selected during background synchronization', () => {
  assert.equal(selectedCourseAfterSync(22, [11, 22, 33]), 22)
  assert.equal(selectedCourseAfterSync(99, [11, 22, 33]), 11)
  assert.equal(selectedCourseAfterSync(99, []), 99)
})
