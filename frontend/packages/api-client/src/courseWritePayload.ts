export interface CourseWriteBody {
  title?: string
  description?: string
  practice_reminder?: string
  coach_id?: string | number
  member_id?: string | number
  member_ids?: Array<string | number>
  venue_id?: string | number
  starts_at?: string
  ends_at?: string
}

export interface CourseWriteRequest extends Omit<CourseWriteBody, 'coach_id' | 'member_id' | 'member_ids' | 'venue_id'> {
  coach_id?: number
  member_id?: number
  member_ids?: number[]
  venue_id?: number
}

export function courseWritePayload(body: CourseWriteBody): CourseWriteRequest {
  const { coach_id, member_id, member_ids, venue_id, ...copy } = body
  return {
    ...copy,
    ...(coach_id === undefined ? {} : { coach_id: Number(coach_id) }),
    ...(member_id === undefined ? {} : { member_id: Number(member_id) }),
    ...(member_ids === undefined ? {} : { member_ids: member_ids.map(Number) }),
    ...(venue_id === undefined ? {} : { venue_id: Number(venue_id) }),
  }
}
