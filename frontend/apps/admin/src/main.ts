import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import LoginView from './views/LoginView.vue'
import AdminLayout from './layouts/AdminLayout.vue'
import WorkbenchPage from './views/WorkbenchPage.vue'
import CoursesPage from './views/CoursesPage.vue'
import MembersPage from './views/MembersPage.vue'
import CoachesPage from './views/CoachesPage.vue'
import VenuesPage from './views/VenuesPage.vue'
import MemberDetailPage from './views/MemberDetailPage.vue'
import CoachDetailPage from './views/CoachDetailPage.vue'
import VenueDetailPage from './views/VenueDetailPage.vue'
import CourseDetailPage from './views/CourseDetailPage.vue'
import CourseEditorPage from './views/CourseEditorPage.vue'
import TrainingRecordDetailPage from './views/TrainingRecordDetailPage.vue'
import SettingsPage from './views/SettingsPage.vue'
import RegistrationApplicationsPage from './views/RegistrationApplicationsPage.vue'
import './styles.css'

const router = createRouter({
  history: createWebHistory(),
  scrollBehavior() {
    return { top: 0, left: 0 }
  },
  routes: [
    { path: '/login', component: LoginView },
    {
      path: '/', component: AdminLayout,
      children: [
        { path: '', redirect: '/workbench' },
        { path: 'workbench', component: WorkbenchPage, meta: { section: 'workbench' } },
        { path: 'courses', component: CoursesPage, meta: { section: 'courses', createKind: 'courses' } },
        { path: 'courses/:courseId', component: CourseDetailPage, meta: { section: 'courses' } },
        { path: 'courses/:courseId/edit', component: CourseEditorPage, meta: { section: 'courses' } },
        { path: 'training-records/:recordId', component: TrainingRecordDetailPage, meta: { section: 'courses' } },
        { path: 'members', component: MembersPage, meta: { section: 'members' } },
        { path: 'members/:memberId', component: MemberDetailPage, meta: { section: 'members' } },
        { path: 'coaches', component: CoachesPage, meta: { section: 'coaches', createKind: 'coaches' } },
        { path: 'coaches/:coachId', component: CoachDetailPage, meta: { section: 'coaches' } },
        { path: 'venues', component: VenuesPage, meta: { section: 'venues', createKind: 'venues' } },
        { path: 'venues/:venueId', component: VenueDetailPage, meta: { section: 'venues' } },
        { path: 'settings', component: SettingsPage, meta: { section: 'settings' } },
        { path: 'registration-applications', component: RegistrationApplicationsPage, meta: { section: 'registrations' } },
      ],
    },
    { path: '/:pathMatch(.*)*', redirect: '/workbench' },
  ],
})

createApp(App).use(createPinia()).use(router).mount('#app')
