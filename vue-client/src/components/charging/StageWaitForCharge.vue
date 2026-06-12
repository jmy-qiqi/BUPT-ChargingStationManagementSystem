<template>
  <div>
    <h3 class="card-title">充电区等候</h3>
    <p class="card-subtitle">已进入充电区，等待前车充电完成</p>
    <div class="divider" />

    <UserStatusVisual :front-num="frontNum" :in-waiting-area="false" />

    <el-alert type="info" :closable="false" title="充电区不可修改充电模式或电量，如需调整请取消后重新进入等候区" style="margin-bottom:12px" />
    <el-button type="danger" style="margin-bottom:20px" @click="goCancel">取消充电</el-button>

    <div class="progress-section">
      <h4>队列进度</h4>
      <el-progress :percentage="progress" :stroke-width="16" status="warning" />
      <p class="progress-hint">前面还有 <b>{{ frontNum }}</b> 辆车</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useUserStore } from '../../stores/user'
import { STAGES } from '../../utils/helpers'
import { useChargingApi } from '../../composables/useChargingApi'
import UserStatusVisual from '../visual/UserStatusVisual.vue'

const store = useUserStore()
const { queryCarState } = useChargingApi()
const frontNum = ref(0)
const progress = ref(0)
let timer = null

function goCancel() {
  store.backward = STAGES.WAIT_FOR_CHARGE
  store.loop = true
  store.stage = STAGES.CANCEL_WAIT_FOR_CHARGE
}

async function refresh() {
  const res = await queryCarState()
  if (res?.frontNum != null) {
    if (!store.initialQueueLen) store.initialQueueLen = res.frontNum
    frontNum.value = res.frontNum
    progress.value = frontNum.value === 0 ? 99 : Math.round(((store.initialQueueLen - frontNum.value) / store.initialQueueLen) * 100)
  }
}

onMounted(() => { refresh(); timer = setInterval(refresh, 2000) })
onUnmounted(() => clearInterval(timer))
</script>

<style scoped>
.progress-section { padding: 16px; background: #fffbeb; border-radius: 12px; border: 1px solid #fcd34d; }
.progress-section h4 { margin-bottom: 12px; }
.progress-hint { margin-top: 12px; text-align: center; color: var(--text-muted); }
.progress-hint b { color: #d97706; font-size: 1.2rem; }
</style>
