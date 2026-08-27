import type { Course } from '@newyoga/api-client'

export function formatDateTime(value: string) {
  return new Intl.DateTimeFormat('zh-CN', {
    month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false,
  }).format(new Date(value)).replace('/', '月').replace(',', '日')
}

export function formatWeekday(value: string) {
  return new Intl.DateTimeFormat('zh-CN', { weekday: 'long' }).format(new Date(value))
}

export function toLocalInput(value?: string) {
  if (!value) return ''
  const date = new Date(value)
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000)
  return local.toISOString().slice(0, 16)
}

export function toUtcInput(value: string) {
  return new Date(value).toISOString()
}

export function courseStatus(status: Course['display_status']): [string, string] {
  return {
    scheduled: ['待开始', 'blue'], in_progress: ['进行中', 'green'],
    finished: ['已完成', 'gray'], cancelled: ['已取消', 'red'],
  }[status] as [string, string]
}
