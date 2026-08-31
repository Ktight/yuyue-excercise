import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { alertsApi } from '@/api/modules/alerts'
import { useAlertsStore } from '@/stores/alerts'
import { useAuthStore } from '@/stores/auth'

vi.mock('@/api/modules/alerts', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/alerts')>()
  return { ...actual, alertsApi: { ...actual.alertsApi, list: vi.fn() } }
})

describe('current-session operational alert state', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    sessionStorage.clear()
    vi.clearAllMocks()
  })

  it('uses the server unread count and shares one in-flight refresh', async () => {
    let release!: (value: Awaited<ReturnType<typeof alertsApi.list>>) => void
    vi.mocked(alertsApi.list).mockReturnValue(new Promise(resolve => { release = resolve }))
    const alerts = useAlertsStore()

    const first = alerts.refresh()
    const second = alerts.refresh()
    expect(alertsApi.list).toHaveBeenCalledOnce()

    release({
      results: [{
        key:'membership:1', type:'membership_expiring', severity:'warning',
        subject:{ type:'student', id:'1' }, trigger_window:'2026-08-31',
        message:'会员权益即将到期', link:'/student/membership', disposition:'unread',
      }],
      unread_count: 7,
    })
    await Promise.all([first, second])

    expect(alerts.unreadCount).toBe(7)
    expect(alerts.bannerAlerts).toHaveLength(1)
    expect(localStorage.length).toBe(0)
    expect(sessionStorage.length).toBe(0)
  })

  it('resets alert cache on logout but preserves registration tracking credentials', () => {
    localStorage.setItem('access_token', 'a')
    localStorage.setItem('refresh_token', 'r')
    sessionStorage.setItem('registration_tracking:8', 'private-tracking-token')
    const alerts = useAlertsStore()
    alerts.unreadCount = 4
    alerts.bannerAlerts = [{
      key:'record:2', type:'class_record_draft', severity:'info',
      subject:{ type:'class_record', id:'2' }, trigger_window:'2026-08-26',
      message:'有课时档案待完成', link:'/trainer/records/2', disposition:'unread',
    }]

    useAuthStore().logout()

    expect(alerts.unreadCount).toBe(0)
    expect(alerts.bannerAlerts).toEqual([])
    expect(sessionStorage.getItem('registration_tracking:8')).toBe('private-tracking-token')
  })

  it('does not let an old in-flight refresh repopulate cache after logout', async () => {
    let release!: (value: Awaited<ReturnType<typeof alertsApi.list>>) => void
    vi.mocked(alertsApi.list).mockReturnValue(new Promise(resolve=>{release=resolve}))
    const alerts=useAlertsStore()
    const request=alerts.refresh()

    useAuthStore().logout()
    release({results:[{
      key:'late:1',type:'student_inactive',severity:'danger',subject:{type:'student',id:'1'},
      trigger_window:'2026-08-26',message:'旧会话提醒',link:'/student/profile',disposition:'unread',
    }],unread_count:11})
    await request

    expect(alerts.unreadCount).toBe(0)
    expect(alerts.bannerAlerts).toEqual([])
  })
})
