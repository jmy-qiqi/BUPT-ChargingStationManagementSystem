<template>
  <header class="navbar">
    <div class="navbar-inner">
      <div class="brand" @click="$router.push('/')">
        <span class="brand-badge">北京邮电大学</span>
      </div>
      <nav class="nav-links">
        <router-link
          v-for="item in navItems"
          :key="item.path"
          :to="item.path"
          class="nav-item"
          :class="{ active: isActive(item.path) }"
        >
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </router-link>
      </nav>
      <div class="nav-right">
        <router-link to="/login" class="admin-btn">
          <el-icon><UserFilled /></el-icon>
          <span>{{ adminStore.isLoggedIn() ? '账户' : '登录' }}</span>
        </router-link>
      </div>
    </div>
    <div class="navbar-accent" />
  </header>
</template>

<script setup>
import { useRoute } from 'vue-router'
import {
  HomeFilled, MapLocation, Cpu, List, User, DataAnalysis, Money, Setting, UserFilled,
} from '@element-plus/icons-vue'
import { useAdminStore } from '../stores/admin'

const route = useRoute()
const adminStore = useAdminStore()

const navItems = [
  { path: '/', label: '首页', icon: HomeFilled },
  { path: '/station', label: '充电站总览', icon: MapLocation },
  { path: '/piles', label: '充电桩管理', icon: Cpu },
  { path: '/queue', label: '等候车辆', icon: List },
  { path: '/users', label: '用户车辆', icon: User },
  { path: '/reports', label: '报表展示', icon: DataAnalysis },
  { path: '/pricing', label: '电价设置', icon: Money },
  { path: '/system', label: '系统管理', icon: Setting },
]

function isActive(path) {
  if (path === '/') return route.path === '/'
  return route.path.startsWith(path)
}
</script>

<style scoped>
.navbar {
  position: sticky;
  top: 0;
  z-index: 100;
  background: var(--gradient);
  box-shadow: 0 4px 20px rgba(30, 58, 138, 0.3);
}

.navbar-inner {
  max-width: 1400px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  padding: 0 24px;
  height: 64px;
  gap: 16px;
}

.brand { cursor: pointer; flex-shrink: 0; }

.brand-badge {
  background: rgba(255, 255, 255, 0.95);
  color: var(--primary-dark);
  padding: 8px 18px;
  border-radius: 10px;
  font-weight: 700;
  font-size: 0.95rem;
  transition: var(--transition);
}

.brand:hover .brand-badge { transform: scale(1.05); }

.nav-links {
  display: flex;
  gap: 4px;
  flex: 1;
  justify-content: center;
  flex-wrap: wrap;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 7px 12px;
  border-radius: 10px;
  color: rgba(255, 255, 255, 0.85);
  text-decoration: none;
  font-weight: 500;
  font-size: 0.82rem;
  transition: var(--transition);
}

.nav-item:hover {
  background: rgba(255, 255, 255, 0.15);
  color: #fff;
  transform: translateY(-1px);
}

.nav-item.active {
  background: rgba(255, 255, 255, 0.25);
  color: #fff;
}

.admin-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 18px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.15);
  color: #fff;
  text-decoration: none;
  font-weight: 500;
  border: 1px solid rgba(255, 255, 255, 0.3);
  transition: var(--transition);
}

.admin-btn:hover {
  background: rgba(255, 255, 255, 0.3);
  transform: translateY(-1px);
}

.navbar-accent {
  height: 3px;
  background: linear-gradient(90deg, #4dabf7, #74c0fc, #4dabf7);
}
</style>
