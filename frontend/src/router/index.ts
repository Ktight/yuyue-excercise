import type { Pinia } from 'pinia'
import { createMemoryHistory, createRouter, createWebHistory, type RouteComponent, type RouteLocationRaw, type RouteRecordRaw, type Router, type RouterHistory } from 'vue-router'

import type { UserRole } from '@/api/modules/auth'
import AdminLayout from '@/layouts/AdminLayout.vue'
import StudentLayout from '@/layouts/StudentLayout.vue'
import TrainerLayout from '@/layouts/TrainerLayout.vue'
import { routeTransitionName } from '@/router/motion'
import { adminPages, commonPages, studentPages, trainerPages, type PageDefinition } from '@/router/pageRegistry'
import { useAuthStore } from '@/stores/auth'

const adminRoles: UserRole[] = ['super_admin', 'company_admin', 'store_manager']

export function roleHome(role: UserRole) {
  if (adminRoles.includes(role)) return '/admin/home'
  if (role === 'trainer') return '/trainer/home'
  return '/student/home'
}

function areaForRole(role: UserRole) {
  return roleHome(role).split('/')[1]
}

export function loginLocation(source: string): RouteLocationRaw {
  return source && source !== '/login'
    ? { path: '/login', query: { redirect: source } }
    : '/login'
}

export function postLoginDestination(router: Router, requested: unknown, role: UserRole) {
  const home = roleHome(role)
  if (typeof requested !== 'string' || !requested.startsWith('/') || requested.startsWith('//')) return home
  const resolved = router.resolve(requested)
  const roles = resolved.meta.roles as UserRole[] | undefined
  const requestedArea = resolved.path.split('/')[1]
  if (resolved.meta.public || resolved.meta.boot || !roles?.includes(role)) return home
  if (['admin', 'trainer', 'student'].includes(requestedArea) && requestedArea !== areaForRole(role)) return home
  return resolved.fullPath
}

export async function redirectCurrentRouteToLogin(router: Router) {
  if (router.currentRoute.value.path === '/login') return
  await router.replace(loginLocation(router.currentRoute.value.fullPath))
}

export const pageComponents: Record<string, RouteComponent> = {
  G01: () => import('@/views/common/SplashView.vue'),
  G02: () => import('@/views/auth/Login.vue'),
  G03: () => import('@/views/auth/RegistrationView.vue'),
  G04: () => import('@/views/auth/RegistrationResultView.vue'),
  G05: () => import('@/views/common/ProfileView.vue'),
  G06: () => import('@/views/common/SecurityView.vue'),
  G07: () => import('@/views/common/AlertsView.vue'),
  ADM01: () => import('@/views/admin/pages/ADM01.vue'),
  ADM02: () => import('@/views/admin/pages/ADM02.vue'),
  ADM03: () => import('@/views/admin/pages/ADM03.vue'),
  ADM04: () => import('@/views/admin/pages/ADM04.vue'),
  ADM05: () => import('@/views/admin/pages/ADM05.vue'),
  ADM06: () => import('@/views/admin/pages/ADM06.vue'),
  ADM07: () => import('@/views/admin/pages/ADM07.vue'),
  ADM08: () => import('@/views/admin/pages/ADM08.vue'),
  ADM09: () => import('@/views/admin/pages/ADM09.vue'),
  ADM10: () => import('@/views/admin/pages/ADM10.vue'),
  ADM11: () => import('@/views/admin/pages/ADM11.vue'),
  ADM12: () => import('@/views/admin/pages/ADM12.vue'),
  ADM13: () => import('@/views/admin/pages/ADM13.vue'),
  ADM14: () => import('@/views/admin/pages/ADM14.vue'),
  ADM15: () => import('@/views/admin/pages/ADM15.vue'),
  ADM16: () => import('@/views/admin/pages/ADM16.vue'),
  ADM17: () => import('@/views/admin/pages/ADM17.vue'),
  ADM18: () => import('@/views/admin/pages/ADM18.vue'),
  ADM19: () => import('@/views/admin/pages/ADM19.vue'),
  ADM20: () => import('@/views/admin/pages/ADM20.vue'),
  ADM21: () => import('@/views/admin/pages/ADM21.vue'),
  ADM22: () => import('@/views/admin/pages/ADM22.vue'),
  ADM23: () => import('@/views/admin/pages/ADM23.vue'),
  ADM24: () => import('@/views/admin/pages/ADM24.vue'),
  ADM25: () => import('@/views/admin/pages/ADM25.vue'),
  T01: () => import('@/views/trainer/TrainerHome.vue'),
  T02: () => import('@/views/trainer/Schedule.vue'),
  T03: () => import('@/views/trainer/Booking.vue'),
  T04: () => import('@/views/trainer/CheckIn.vue'),
  T05: () => import('@/views/trainer/Students.vue'),
  T06: () => import('@/views/trainer/StudentDetail.vue'),
  T07: () => import('@/views/trainer/AssessmentHistory.vue'),
  T08: () => import('@/views/trainer/AssessmentForm.vue'),
  T09: () => import('@/views/trainer/TrainingPlanDetail.vue'),
  T10: () => import('@/views/trainer/TrainingPlanForm.vue'),
  T11: () => import('@/views/trainer/RecordList.vue'),
  T12: () => import('@/views/trainer/RecordForm.vue'),
  T13: () => import('@/views/trainer/RecordDetail.vue'),
  T14: () => import('@/views/trainer/ClassTemplateList.vue'),
  T15: () => import('@/views/trainer/ClassTemplateForm.vue'),
  T16: () => import('@/views/trainer/FeedbackInbox.vue'),
  T17: () => import('@/views/trainer/ReportList.vue'),
  T18: () => import('@/views/trainer/ReportForm.vue'),
  T19: () => import('@/views/trainer/ReportDetail.vue'),
  T20: () => import('@/views/trainer/TrainerInsights.vue'),
  S01: () => import('@/views/student/StudentHome.vue'),
  S02: () => import('@/views/student/CourseList.vue'),
  S03: () => import('@/views/student/CourseDetail.vue'),
  S04: () => import('@/views/student/BookingList.vue'),
  S05: () => import('@/views/student/CheckIn.vue'),
  S06: () => import('@/views/student/RecordList.vue'),
  S07: () => import('@/views/student/RecordDetail.vue'),
  S08: () => import('@/views/student/TrainingPlan.vue'),
  S09: () => import('@/views/student/AssessmentHistory.vue'),
  S10: () => import('@/views/student/ReportList.vue'),
  S11: () => import('@/views/student/ReportDetail.vue'),
  S12: () => import('@/views/student/TrainingInsights.vue'),
  S13: () => import('@/views/student/Membership.vue'),
  ADM26: () => import('@/views/trainer/Schedule.vue'),
  ADM27: () => import('@/views/trainer/Booking.vue'),
  ADM28: () => import('@/views/trainer/ScheduleForm.vue'),
  ADM29: () => import('@/views/trainer/ScheduleForm.vue'),
  ADM30: () => import('@/views/trainer/Booking.vue'),
  ADM31: () => import('@/views/admin/pages/ADM31.vue'),
  ADM32: () => import('@/views/admin/pages/ADM32.vue'),
  ADM33: () => import('@/views/admin/pages/ADM33.vue'),
  ADM34: () => import('@/views/admin/pages/ADM34.vue'),
  ADM35: () => import('@/views/admin/pages/ADM35.vue'),
  ADM36: () => import('@/views/admin/pages/ADM36.vue'),
  ADM37: () => import('@/views/admin/pages/ADM37.vue'),
  ADM38: () => import('@/views/admin/pages/ADM38.vue'),
  ADM39: () => import('@/views/admin/pages/ADM39.vue'),
  ADM40: () => import('@/views/admin/pages/ADM40.vue'),
}

function componentFor(page: PageDefinition): RouteComponent {
  if (pageComponents[page.id]) return pageComponents[page.id]
  return () => import('@/views/common/PlaceholderView.vue')
}

function routeFor(page: PageDefinition): RouteRecordRaw {
  return {
    path: page.path,
    ...(page.alias ? { alias: page.alias } : {}),
    name: page.id,
    component: componentFor(page),
    meta: {
      pageId: page.id,
      title: page.title,
      maturity: page.maturity,
      roles: page.roles,
      depth: page.depth ?? 1,
      public: ['G01', 'G02', 'G03', 'G04'].includes(page.id),
      boot: page.id === 'G01',
    },
  }
}

const adminCreateRoutes: RouteRecordRaw[] = [
  ['/admin/organizations/edit', 'ADM04'],
  ['/admin/stores/edit', 'ADM07'],
  ['/admin/rooms/edit', 'ADM10'],
  ['/admin/users/edit', 'ADM13'],
  ['/admin/course-templates/edit', 'ADM25'],
  ['/admin/schedules/edit', 'ADM28'],
].map(([path, pageId]) => {
  const page = adminPages.find(item => item.id === pageId)
  if (!page) throw new Error(`Missing page definition ${pageId}`)
  return {
    ...routeFor(page),
    path,
    name: `admin-${pageId.toLowerCase()}-create`,
  }
})

export function createAppRouter(pinia: Pinia, history?: RouterHistory) {
  const workspaceCommonRoutes = (area: 'admin'|'trainer'|'student', roles: UserRole[]): RouteRecordRaw[] => [
    { path: `/${area}/profile`, name: `${area}-profile`, component: pageComponents.G05, meta: { pageId:'G05', title:'我的资料', maturity:'live', roles, depth:1 } },
    { path: `/${area}/security`, name: `${area}-security`, component: pageComponents.G06, meta: { pageId:'G06', title:'账号安全', maturity:'live', roles, depth:1 } },
    { path: `/${area}/alerts`, name: `${area}-alerts`, component: pageComponents.G07, meta: { pageId:'G07', title:'提醒中心', maturity:'live', roles, depth:1 } },
  ]
  const router = createRouter({
    history: history ?? (typeof window === 'undefined' ? createMemoryHistory() : createWebHistory()),
    routes: [
      { path: '/', redirect: '/splash' },
      { path: '/register', redirect: '/login' },
      { path: '/register/status', redirect: to => typeof to.query.id === 'string' ? `/register/result/${to.query.id}` : '/login' },
      ...commonPages.map(routeFor),
      { path: '/admin', component: AdminLayout, children: [...workspaceCommonRoutes('admin', adminRoles), ...adminCreateRoutes, ...adminPages.map(routeFor), {
        path:'/admin/students/:id/assessments/:assessmentId', name:'admin-assessment-detail', component:pageComponents.ADM21,
        meta:{ pageId:'ADM21',title:'体测详情',maturity:'live',roles:['super_admin','company_admin','store_manager'],depth:4 },
      }, {
        path:'/admin/class-templates/new', name:'admin-class-template-create', component:pageComponents.ADM36,
        meta:{ pageId:'ADM36',title:'新建公司共享课时模板',maturity:'live',roles:['super_admin','company_admin'],depth:2 },
      }] },
      { path: '/trainer', component: TrainerLayout, children: [...workspaceCommonRoutes('trainer', ['trainer']), ...trainerPages.map(routeFor), {
        path:'/trainer/students/:id/assessments/:assessmentId', name:'trainer-assessment-detail', component:pageComponents.T08,
        meta:{ pageId:'T08',title:'体测编辑',maturity:'live',roles:['trainer'],depth:4 },
      }, {
        path:'/trainer/records/create', name:'trainer-record-create', component:pageComponents.T12,
        meta:{ pageId:'T12',title:'新建课时档案',maturity:'live',roles:['trainer'],depth:2 },
      }, {
        path:'/trainer/batch-record/:scheduleId', name:'trainer-batch-record', component:()=>import('@/views/trainer/BatchRecord.vue'),
        meta:{ pageId:'T12',title:'团课批量建档',maturity:'live',roles:['trainer'],depth:3 },
      }, {
        path:'/trainer/class-templates/new', name:'trainer-class-template-create', component:pageComponents.T15,
        meta:{ pageId:'T15',title:'新建个人课时模板',maturity:'live',roles:['trainer'],depth:2 },
      }] },
      { path: '/student', component: StudentLayout, children: [...workspaceCommonRoutes('student', ['student']), ...studentPages.map(routeFor)] },
      { path: '/:pathMatch(.*)*', redirect: '/splash' },
    ],
  })

  router.beforeEach(async (to, from) => {
    const auth = useAuthStore(pinia)
    const toDepth = Number(to.meta.depth ?? 1)
    const fromDepth = Number(from.meta.depth ?? 1)
    to.meta.transitionName = routeTransitionName(toDepth, fromDepth)
    if (to.meta.boot) return true
    if (to.meta.public) {
      const registrationPreview=to.name==='G03'&&to.query.preview==='1'
      if(registrationPreview){
        if(!auth.user){
          if(!auth.token&&!auth.refreshToken)return loginLocation(to.fullPath)
          try{await auth.restoreSession()}
          catch{auth.logout();return loginLocation(to.fullPath)}
        }
        if(!auth.user)return loginLocation(to.fullPath)
        return adminRoles.includes(auth.user.role)?true:roleHome(auth.user.role)
      }
      return auth.user ? roleHome(auth.user.role) : true
    }
    if (!auth.token && !auth.refreshToken) return loginLocation(to.fullPath)
    if (!auth.user) {
      try { await auth.restoreSession() }
      catch { auth.logout(); return loginLocation(to.fullPath) }
    }
    if (!auth.user) return '/login'
    const home = roleHome(auth.user.role)
    const requestedArea = to.path.split('/')[1]
    if (['admin', 'trainer', 'student'].includes(requestedArea) && requestedArea !== areaForRole(auth.user.role)) return home
    const roles = to.meta.roles as UserRole[] | undefined
    if (roles && !roles.includes(auth.user.role)) return home
    return true
  })
  return router
}
