import { createApp } from 'vue';
import { createPinia } from 'pinia';
import { createRouter, createWebHistory } from 'vue-router';
import App from './App.vue';
import LoginView from './views/LoginView.vue';
import RegisterView from './views/RegisterView.vue';
import MemberHomeView from './legacy/student/App.vue';
import CoachHomeView from './legacy/trainer/App.vue';
import CoursesView from './views/CoursesView.vue';
import MembersView from './views/MembersView.vue';
import RecordsView from './views/RecordsView.vue';
import ProfileView from './views/ProfileView.vue';
import { useSessionStore } from './session';
import './legacy/mobile-ui/tokens.css';
import './legacy/mobile-ui/prototype.css';
import './legacy/mobile-ui/profile.css';
import './legacy/mobile-ui/motion.css';
import './legacy/student/styles.css';
import './legacy/trainer/styles.css';
import './styles.css';

const pinia = createPinia();
const router = createRouter({ history: createWebHistory(), routes: [
  { path: '/login', component: LoginView, meta: { authTransition: true } },
  { path: '/register', component: RegisterView, meta: { authTransition: true } },
  { path: '/member', component: MemberHomeView },
  { path: '/coach', component: CoachHomeView },
  { path: '/courses', component: CoursesView },
  { path: '/members', component: MembersView },
  { path: '/records', component: RecordsView },
  { path: '/profile', component: ProfileView },
  { path: '/:pathMatch(.*)*', redirect: '/login' },
] });

const publicPaths = new Set(['/login', '/register']);
const coachOnlyPaths = new Set(['/coach', '/members']);
const memberOnlyPaths = new Set(['/member']);

function roleHome(session: ReturnType<typeof useSessionStore>): string {
  if (session.hasRole('coach')) return '/coach';
  if (session.hasRole('member')) return '/member';
  return '/profile';
}

router.beforeEach(async (to) => {
  if (publicPaths.has(to.path)) return true;
  const session = useSessionStore(pinia);
  await session.restore();
  if (!session.identity) return '/login';
  if (coachOnlyPaths.has(to.path) && !session.hasRole('coach')) return roleHome(session);
  if (memberOnlyPaths.has(to.path) && !session.hasRole('member')) return roleHome(session);
  return true;
});

createApp(App).use(pinia).use(router).mount('#app');
