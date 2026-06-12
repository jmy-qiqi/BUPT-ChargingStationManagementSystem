import { createRouter, createWebHistory } from 'vue-router'
import Home from '../views/Home.vue'
import Login from '../views/Login.vue'
import Station from '../views/Station.vue'
import Piles from '../views/Piles.vue'
import Queue from '../views/Queue.vue'
import Users from '../views/Users.vue'
import Reports from '../views/Reports.vue'
import Pricing from '../views/Pricing.vue'
import System from '../views/System.vue'

const routes = [
  { path: '/', name: 'Home', component: Home },
  { path: '/login', name: 'Login', component: Login },
  { path: '/station', name: 'Station', component: Station },
  { path: '/piles', name: 'Piles', component: Piles },
  { path: '/queue', name: 'Queue', component: Queue },
  { path: '/users', name: 'Users', component: Users },
  { path: '/reports', name: 'Reports', component: Reports },
  { path: '/pricing', name: 'Pricing', component: Pricing },
  { path: '/system', name: 'System', component: System },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() { return { top: 0, behavior: 'smooth' } },
})

router.beforeEach((to) => {
  const publicPages = ['/', '/login']
  if (!publicPages.includes(to.path) && !localStorage.getItem('admin_token')) {
    return '/login'
  }
})

export default router
