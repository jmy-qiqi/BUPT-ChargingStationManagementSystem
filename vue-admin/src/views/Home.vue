<template>
  <div class="page-container">
    <div v-if="!adminStore.isLoggedIn()" class="hero-card card slide-up">
      <div class="hero-icon"><el-icon :size="80" color="#3b5bdb"><Cpu /></el-icon></div>
      <h1 class="hero-title">智能充电桩调度计费系统</h1>
      <p class="hero-subtitle">管理员控制台 · 北京邮电大学</p>
      <el-button class="btn-primary" size="large" @click="$router.push('/login')">管理员登录</el-button>
    </div>

    <template v-else>
      <div class="dashboard">
        <div class="card welcome-card slide-up">
          <h2 class="card-title">管理控制台</h2>
          <p class="card-subtitle">系统时间：{{ sysTime }}</p>
          <div class="stat-grid">
            <div class="stat-card" @click="$router.push('/station')">
              <el-icon :size="32" color="#3b82f6"><Odometer /></el-icon>
              <span class="stat-val">{{ stats.charging + stats.waiting }}</span>
              <span class="stat-lbl">当前车辆</span>
            </div>
            <div class="stat-card" @click="$router.push('/piles')">
              <el-icon :size="32" color="#22c55e"><Cpu /></el-icon>
              <span class="stat-val">{{ stats.pilesUsing }}/{{ stats.pileTotal }}</span>
              <span class="stat-lbl">使用中充电桩</span>
            </div>
            <div class="stat-card" @click="$router.push('/users')">
              <el-icon :size="32" color="#8b5cf6"><User /></el-icon>
              <span class="stat-val">{{ stats.userCount }}</span>
              <span class="stat-lbl">注册用户</span>
            </div>
            <div class="stat-card" @click="$router.push('/reports')">
              <el-icon :size="32" color="#f59e0b"><DataAnalysis /></el-icon>
              <span class="stat-val">{{ stats.totalFee.toFixed(0) }}</span>
              <span class="stat-lbl">今日总费用(元)</span>
            </div>
          </div>
        </div>

        <div class="quick-links card slide-up">
          <h3>快捷入口</h3>
          <div class="divider" />
          <div class="link-grid">
            <router-link v-for="link in quickLinks" :key="link.path" :to="link.path" class="quick-link">
              <el-icon :size="28"><component :is="link.icon" /></el-icon>
              <span>{{ link.label }}</span>
              <p>{{ link.desc }}</p>
            </router-link>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import {
  Cpu, Odometer, User, DataAnalysis, MapLocation, List, Setting, Money,
} from '@element-plus/icons-vue'
import { post } from '../api/request'
import { useAdminStore } from '../stores/admin'

const adminStore = useAdminStore()
const sysTime = ref('—')
const stats = ref({ charging: 0, waiting: 0, pilesUsing: 0, pileTotal: 5, userCount: 0, totalFee: 0 })
let timer = null

const quickLinks = [
  { path: '/station', label: '充电站总览', desc: '可视化充电区与等候区', icon: MapLocation },
  { path: '/piles', label: '充电桩管理', desc: '启停与故障控制', icon: Cpu },
  { path: '/queue', label: '等候车辆', desc: '队列详细数据', icon: List },
  { path: '/users', label: '用户车辆', desc: '信息维护', icon: User },
  { path: '/reports', label: '报表展示', desc: '统计分析', icon: DataAnalysis },
  { path: '/pricing', label: '电价设置', desc: '峰平谷电价', icon: Money },
  { path: '/system', label: '系统管理', desc: '时间倍率', icon: Setting },
]

async function load() {
  const timeData = await post('/getTime')
  if (timeData.code === 1) sysTime.value = timeData.data.time

  if (!adminStore.isLoggedIn()) return

  const [overview, users] = await Promise.all([
    post('/admin/queryStationOverview', {}, adminStore.token),
    post('/admin/queryAllUsers', {}, adminStore.token),
  ])

  if (overview.code === 1) {
    const list = overview.data.state_list || []
    stats.value.charging = list.filter((r) => ['正在充电', '处于充电区', '允许充电'].includes(r.car_state)).length
    stats.value.waiting = list.filter((r) => r.car_state === '处于等候区').length
    const allPiles = [...overview.data.fast_piles, ...overview.data.slow_piles]
    stats.value.pileTotal = allPiles.length
    stats.value.pilesUsing = allPiles.filter((p) => p.state === '使用中').length
  }
  if (users.code === 1) stats.value.userCount = users.data.users.length

  const today = sysTime.value.split(' ')[0]
  let totalFee = 0
  for (const id of adminStore.pileList()) {
    const r = await post('/admin/queryReport', { pile_id: id, start_date: today, end_date: today }, adminStore.token)
    if (r.code === 1) totalFee += r.data.total_fee || 0
  }
  stats.value.totalFee = totalFee
}

onMounted(() => { load(); timer = setInterval(load, 5000) })
onUnmounted(() => clearInterval(timer))
</script>

<style scoped>
.hero-card { text-align: center; padding: 64px 32px; }
.hero-icon {
  width: 120px; height: 120px; margin: 0 auto 24px;
  background: linear-gradient(135deg, #eef2ff, #dbe4ff); border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
}
.hero-title { font-size: 2rem; color: var(--primary-dark); margin-bottom: 12px; }
.hero-subtitle { color: var(--text-muted); margin-bottom: 32px; }

.dashboard { display: flex; flex-direction: column; gap: 24px; }
.stat-grid {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 16px; margin-top: 20px;
}
.stat-card {
  padding: 20px; border-radius: 14px; text-align: center;
  background: linear-gradient(135deg, #f8fafc, #eef2ff);
  cursor: pointer; transition: var(--transition);
}
.stat-card:hover { transform: translateY(-3px); box-shadow: var(--shadow); }
.stat-val { display: block; font-size: 1.6rem; font-weight: 800; color: var(--primary); margin: 8px 0 4px; }
.stat-lbl { font-size: 0.8rem; color: var(--text-muted); }

.quick-links h3 { font-size: 1.1rem; color: var(--primary-dark); }
.link-grid {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 16px;
}
.quick-link {
  padding: 20px; border-radius: 14px; text-decoration: none; color: inherit;
  background: #f8fafc; border: 2px solid #e2e8f0; transition: var(--transition);
  display: flex; flex-direction: column; align-items: center; text-align: center; gap: 8px;
}
.quick-link:hover { border-color: var(--primary-light); background: #eef2ff; transform: translateY(-2px); }
.quick-link span { font-weight: 600; color: var(--primary-dark); }
.quick-link p { font-size: 0.75rem; color: var(--text-muted); margin: 0; }
</style>
