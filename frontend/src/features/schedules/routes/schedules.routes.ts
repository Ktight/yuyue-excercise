import type { RouteRecordRaw } from 'vue-router';
import { TENANT_ADMIN_ROLES } from '@/features/auth';
export const schedulesRoutes: RouteRecordRaw[] = [
  {
    path: '/admin/schedules',
    component: () => import('@/features/schedules/pages/ScheduleListPage.vue'),
    meta: { roles: TENANT_ADMIN_ROLES },
  },
  {
    path: '/admin/schedules/new',
    component: () => import('@/features/schedules/pages/ScheduleCreatePage.vue'),
    meta: { roles: TENANT_ADMIN_ROLES },
  },
  {
    path: '/admin/schedules/:id',
    component: () => import('@/features/schedules/pages/ScheduleDetailPage.vue'),
    meta: { roles: TENANT_ADMIN_ROLES },
  },
  {
    path: '/trainer/schedules',
    component: () => import('@/features/schedules/pages/ScheduleListPage.vue'),
    meta: { roles: ['trainer'] },
  },
  {
    path: '/trainer/schedules/:id',
    component: () => import('@/features/schedules/pages/ScheduleDetailPage.vue'),
    meta: { roles: ['trainer'] },
  },
  {
    path: '/student/courses',
    name: 'student-course-discovery',
    component: () => import('@/features/schedules/pages/StudentCourseDiscoveryPage.vue'),
    meta: { roles: ['student'] },
  },
  {
    path: '/student/courses/:id',
    name: 'student-course-detail',
    component: () => import('@/features/schedules/pages/StudentCourseDetailPage.vue'),
    meta: { roles: ['student'] },
  },
];
