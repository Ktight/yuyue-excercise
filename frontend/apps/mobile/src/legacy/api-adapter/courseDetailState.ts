export interface CourseParticipantSource {
  member_ids: string[]
  member_names: string[]
  schedule_status: string
}

export function courseParticipants(
  course: CourseParticipantSource,
  resolveId: (id: string) => number,
) {
  const ids = course.member_ids.map(resolveId)
  return {
    ids,
    names: course.member_names.slice(0, ids.length),
    booked: ids.length,
    capacity: ids.length,
  }
}

export function selectedCourseAfterSync(currentId: number, availableIds: number[]): number {
  if (!availableIds.length || availableIds.includes(currentId)) return currentId
  return availableIds[0]
}
