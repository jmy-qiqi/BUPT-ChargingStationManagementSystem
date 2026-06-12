import { createRouter, createWebHistory } from 'vue-router'
import Home from '../views/Home.vue'
import Auth from '../views/Auth.vue'
import Charging from '../views/Charging.vue'
import Bills from '../views/Bills.vue'
import Vehicle from '../views/Vehicle.vue'

const routes = [
  { path: '/', name: 'Home', component: Home },
  { path: '/auth', name: 'Auth', component: Auth },
  { path: '/charging', name: 'Charging', component: Charging },
  { path: '/bills', name: 'Bills', component: Bills },
  { path: '/vehicle', name: 'Vehicle', component: Vehicle },
]

export default createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() { return { top: 0, behavior: 'smooth' } },
})
