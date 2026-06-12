<template>
  <div class="page-container">
    <div v-if="!store.isLoggedIn()" class="hero-card card slide-up">
      <div class="hero-icon"><el-icon :size="80" color="#3b5bdb"><Lightning /></el-icon></div>
      <h1 class="hero-title">智能充电桩用户服务</h1>
      <p class="hero-subtitle">提交充电请求 · 实时排队 · 在线缴费</p>
      <el-button class="btn-primary" size="large" @click="$router.push('/auth')">登录 / 注册</el-button>
    </div>

    <template v-else>
      <div class="card welcome slide-up">
        <div class="welcome-head">
          <VehicleCard :car-id="store.car" :capacity="store.capacity" :remaining="store.remaining" />
          <div class="welcome-meta">
            <h2>欢迎，{{ store.user }}</h2>
            <p>系统时间：{{ store.currentTime || '—' }}</p>
            <p class="meta-hint">等候区总容量 {{ sysConfig.waitingAreaSize }} 车位 · 每桩队列 {{ sysConfig.chargingQueueLen }} 位</p>
            <el-tag v-if="stageLabel" :type="stageTagType" size="large">{{ stageLabel }}</el-tag>
            <QueueBadge v-if="store.hao" :queue-num="store.hao" :mode="store.mode" style="margin-top:12px" />
          </div>
        </div>
        <div class="quick-btns">
          <el-button class="btn-primary" @click="$router.push('/charging')">充电服务</el-button>
          <el-button @click="$router.push('/bills')">查看详单</el-button>
          <el-button @click="$router.push('/vehicle')">车辆信息</el-button>
        </div>
      </div>

      <div class="features">
        <div v-for="f in features" :key="f.title" class="feature-card card" @click="$router.push(f.path)">
          <el-icon :size="32" color="#3b5bdb"><component :is="f.icon" /></el-icon>
          <h3>{{ f.title }}</h3>
          <p>{{ f.desc }}</p>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { Lightning, Document, Timer, Van } from '@element-plus/icons-vue'
import { useUserStore } from '../stores/user'
import { STAGES } from '../utils/helpers'
import { useChargingApi } from '../composables/useChargingApi'
import { useSysConfigStore } from '../stores/sysConfig'
import VehicleCard from '../components/visual/VehicleCard.vue'
import QueueBadge from '../components/visual/QueueBadge.vue'

const store = useUserStore()
const sysConfig = useSysConfigStore()
const { getTime, queryCarState } = useChargingApi()

const features = [
  { icon: Lightning, title: '充电服务', desc: '提交请求、排队叫号、开始充电', path: '/charging' },
  { icon: Document, title: '充电详单', desc: '查看历史账单与在线支付', path: '/bills' },
  { icon: Van, title: '车辆信息', desc: '修改电池容量等信息', path: '/vehicle' },
  { icon: Timer, title: '实时追踪', desc: '排队进度与费用实时更新', path: '/charging' },
]

const stageLabel = computed(() => {
  const map = {
    [STAGES.SUBMIT]: '可提交充电请求',
    [STAGES.WAIT]: '等候区排队中',
    [STAGES.WAIT_FOR_CHARGE]: '充电区等候',
    [STAGES.ALLOW_CHARGE]: '允许充电',
    [STAGES.CHARGE]: '正在充电',
    [STAGES.PAY]: '待缴费',
  }
  return map[store.stage] || null
})

const stageTagType = computed(() => {
  if (store.stage === STAGES.CHARGE) return 'success'
  if (store.stage === STAGES.WAIT || store.stage === STAGES.WAIT_FOR_CHARGE) return 'warning'
  return 'info'
})

onMounted(async () => {
  await sysConfig.load()
  if (store.isLoggedIn()) {
    await store.refreshProfile()
    await getTime()
    await queryCarState()
  }
})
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

.welcome-head { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-bottom: 24px; }
@media (max-width: 768px) { .welcome-head { grid-template-columns: 1fr; } }
.welcome-meta h2 { color: var(--primary-dark); margin-bottom: 8px; }
.welcome-meta p { color: var(--text-muted); margin-bottom: 12px; }
.meta-hint { font-size: 0.85rem; }
.quick-btns { display: flex; gap: 12px; flex-wrap: wrap; }

.features {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 16px; margin-top: 24px;
}
.feature-card {
  padding: 24px; text-align: center; cursor: pointer; transition: var(--transition);
}
.feature-card:hover { transform: translateY(-4px); }
.feature-card h3 { margin: 12px 0 6px; color: var(--primary-dark); }
.feature-card p { font-size: 0.85rem; color: var(--text-muted); }
</style>
