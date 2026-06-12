<template>
  <div>
    <h3 class="card-title">等待叫号</h3>
    <p class="card-subtitle">您在等候区排队，请耐心等待系统叫号</p>
    <div class="divider" />

    <UserStatusVisual :front-num="frontNum" in-waiting-area />

    <el-row :gutter="12" style="margin-bottom:20px">
      <el-col :span="8"><el-button style="width:100%" @click="go(STAGES.CHANGE_MODE)">修改充电模式</el-button></el-col>
      <el-col :span="8"><el-button style="width:100%" @click="go(STAGES.CHANGE_AMOUNT)">修改充电量</el-button></el-col>
      <el-col :span="8"><el-button type="danger" style="width:100%" @click="go(STAGES.CANCEL_WAIT)">取消充电</el-button></el-col>
    </el-row>

    <div class="progress-section">
      <h4>排队进度</h4>
      <el-progress :percentage="progress" :stroke-width="16" striped striped-flow />
      <p class="progress-hint">
        当前模式前车等待数量：<b>{{ frontNum }}</b> 辆
        · 等候区占用 <b>{{ store.waitingTotal ?? '—' }}</b> / {{ sysConfig.waitingAreaSize }} 车位
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useUserStore } from '../../stores/user'
import { STAGES } from '../../utils/helpers'
import { useChargingApi } from '../../composables/useChargingApi'
import UserStatusVisual from '../visual/UserStatusVisual.vue'
import { useSysConfigStore } from '../../stores/sysConfig'

const store = useUserStore()
const sysConfig = useSysConfigStore()
const { queryCarState } = useChargingApi()
const frontNum = ref(0)
const progress = ref(0)
let timer = null

function go(stage) {
  store.backward = STAGES.WAIT
  store.loop = true
  store.stage = stage
}

async function refresh() {
  const res = await queryCarState()
  if (res?.frontNum != null) {
    if (store.initialQueueLen == null || store.initialQueueLen === 0) {
      store.initialQueueLen = res.frontNum
    }
    frontNum.value = res.frontNum
    if (frontNum.value === 0) progress.value = 99
    else if (store.initialQueueLen > 0) {
      progress.value = Math.round(((store.initialQueueLen - frontNum.value) / store.initialQueueLen) * 100)
    }
  }
}

onMounted(() => {
  store.initialQueueLen = null
  sysConfig.load()
  refresh()
  timer = setInterval(async () => {
    await sysConfig.load()
    await refresh()
  }, 2000)
})
onUnmounted(() => clearInterval(timer))
</script>

<style scoped>
.progress-section { padding: 16px; background: #f8fafc; border-radius: 12px; }
.progress-section h4 { margin-bottom: 12px; color: var(--primary-dark); }
.progress-hint { margin-top: 12px; text-align: center; color: var(--text-muted); }
.progress-hint b { color: var(--primary); font-size: 1.2rem; }
</style>
