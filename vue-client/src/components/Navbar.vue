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
        <router-link v-if="!userStore.isLoggedIn()" to="/auth" class="admin-btn">
          <el-icon><User /></el-icon>
          <span>用户登录</span>
        </router-link>
        <button v-else class="admin-btn logout-btn" @click="handleLogout" :title="`车牌 ${userStore.car}`">
          <el-icon><SwitchButton /></el-icon>
          <span class="user-tag">{{ userStore.car }}</span>
          <span class="user-phone">{{ userStore.user }}</span>
        </button>
      </div>
    </div>
    <div class="navbar-accent" />
  </header>
</template>

<script setup>
import { useRoute, useRouter } from 'vue-router'
import { HomeFilled, Lightning, Document, Van, User, SwitchButton } from '@element-plus/icons-vue'
import { post } from '../api/request'
import { useUserStore } from '../stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const navItems = [
  { path: '/', label: '首页', icon: HomeFilled },
  { path: '/charging', label: '充电服务', icon: Lightning },
  { path: '/bills', label: '充电详单', icon: Document },
  { path: '/vehicle', label: '车辆信息', icon: Van },
]

function isActive(path) {
  if (path === '/') return route.path === '/'
  return route.path.startsWith(path)
}

async function handleLogout() {
  if (userStore.token) {
    await post('/user/logout', { user_id: userStore.user || '' }, userStore.token)
  }
  userStore.logout()
  router.push('/auth')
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
  max-width: 1280px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  padding: 0 24px;
  height: 64px;
  gap: 32px;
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

.brand:hover .brand-badge {
  transform: scale(1.05);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.nav-links {
  display: flex;
  gap: 8px;
  flex: 1;
  justify-content: center;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 20px;
  border-radius: 10px;
  color: rgba(255, 255, 255, 0.85);
  text-decoration: none;
  font-weight: 500;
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
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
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
  cursor: pointer;
  transition: var(--transition);
}

.admin-btn:hover {
  background: rgba(255, 255, 255, 0.3);
  transform: translateY(-1px);
}

.logout-btn { font-family: inherit; font-size: inherit; flex-direction: column; gap: 2px; padding: 6px 14px; }
.user-tag { font-weight: 700; font-size: 0.85rem; }
.user-phone { font-size: 0.7rem; opacity: 0.85; }

.navbar-accent {
  height: 3px;
  background: linear-gradient(90deg, #4dabf7, #74c0fc, #4dabf7);
}
</style>
