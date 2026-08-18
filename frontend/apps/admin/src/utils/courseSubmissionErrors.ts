import type { ApiErrorBody } from '@newyoga/api-client'

export interface CourseSubmissionFeedback {
  summary: string
  fields: Record<string, string>
}

const FIELD_LABELS: Record<string, string> = {
  title: '课程名称', description: '课程介绍', practice_reminder: '练习提醒',
  coach_id: '教练', member_id: '课程会员', member_ids: '课程会员', venue_id: '场馆',
  starts_at: '开始时间', ends_at: '结束时间',
}

function serializerFieldMessages(details: Record<string, unknown>): Record<string, string> {
  const rawFields = details.fields
  if (!rawFields || typeof rawFields !== 'object' || Array.isArray(rawFields)) return {}

  const result: Record<string, string> = {}
  for (const [rawField, rawIssues] of Object.entries(rawFields)) {
    if (!Array.isArray(rawIssues)) continue
    const messages = rawIssues.flatMap((issue) => (
      issue && typeof issue === 'object' && 'message' in issue && typeof issue.message === 'string'
        ? [issue.message]
        : []
    ))
    if (!messages.length) continue
    const field = rawField === 'member_id' ? 'member_ids' : rawField
    result[field] = `${FIELD_LABELS[rawField] ?? rawField}：${messages.join('；')}`
  }
  return result
}

export function courseSubmissionFeedback(error: ApiErrorBody): CourseSubmissionFeedback {
  const serializerFields = serializerFieldMessages(error.details)
  if (Object.keys(serializerFields).length) {
    return { summary: '请检查标红的课程信息。', fields: serializerFields }
  }
  if (error.code === 'invalid_course_time') {
    return {
      summary: '课程时间无效。开始时间不能早于当前时间，结束时间必须晚于开始时间。',
      fields: {
        starts_at: '开始时间不能早于当前时间。',
        ends_at: '结束时间必须晚于开始时间。',
      },
    }
  }
  if (error.code === 'invalid_course_members') {
    return { summary: error.message, fields: { member_ids: error.message } }
  }
  if (error.code === 'course_resource_inactive') {
    return { summary: '所选教练、会员或场馆已停用，请重新选择。', fields: {} }
  }
  if (error.code === 'course_not_schedulable') {
    return { summary: '当前教练、会员、场馆或课程时间不满足排课条件，请重新选择。', fields: {} }
  }
  if (error.code === 'course_time_conflict') {
    return { summary: '所选时段与已有课程冲突，请调整教练、会员、场馆或时间。', fields: {} }
  }
  if (error.code === 'resource_not_found') {
    return { summary: '所选教练、会员或场馆已不存在，请刷新页面后重新选择。', fields: {} }
  }
  return { summary: error.message || '课程保存失败，请检查填写内容后重试。', fields: {} }
}
