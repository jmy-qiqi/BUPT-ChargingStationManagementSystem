<template>
  <div class="page-container">
    <div v-if="!userStore.isLoggedIn()" class="card slide-up">
      <el-empty description="请先登录">
        <el-button class="btn-primary" @click="$router.push('/auth')">去登录</el-button>
      </el-empty>
    </div>

    <template v-else>
      <ProgressBar :stage="userStore.stage" />
      <div class="card slide-up">
        <transition name="fade" mode="out-in">
          <component :is="currentComponent" :key="userStore.stage" />
        </transition>
        <p v-if="userStore.currentTime" class="time-hint">当前时间：{{ userStore.currentTime }}</p>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, watch } from 'vue'
import { useUserStore } from '../stores/user'
import { STAGES } from '../utils/helpers'
import { useChargingApi } from '../composables/useChargingApi'
import { useSysConfigStore } from '../stores/sysConfig'
import ProgressBar from '../components/ProgressBar.vue'
import StageSubmit from '../components/charging/StageSubmit.vue'
import StageWait from '../components/charging/StageWait.vue'
import StageChangeMode from '../components/charging/StageChangeMode.vue'
import StageChangeAmount from '../components/charging/StageChangeAmount.vue'
import StageCancel from '../components/charging/StageCancel.vue'
import StageWaitForCharge from '../components/charging/StageWaitForCharge.vue'
import StageAllowCharge from '../components/charging/StageAllowCharge.vue'
import StageCharging from '../components/charging/StageCharging.vue'
import StagePay from '../components/charging/StagePay.vue'

const userStore = useUserStore()
const sysConfigStore = useSysConfigStore()
const { getTime, queryCarState } = useChargingApi()

let pollTimer = null
const pollStages = new Set([
  STAGES.SUBMIT, STAGES.WAIT, STAGES.WAIT_FOR_CHARGE,
  STAGES.ALLOW_CHARGE, STAGES.CHARGE,
])

const componentMap = {
  [STAGES.SUBMIT]: StageSubmit,
  [STAGES.WAIT]: StageWait,
  [STAGES.CHANGE_MODE]: StageChangeMode,
  [STAGES.CHANGE_AMOUNT]: StageChangeAmount,
  [STAGES.CANCEL_WAIT]: StageCancel,
  [STAGES.WAIT_FOR_CHARGE]: StageWaitForCharge,
  [STAGES.CANCEL_WAIT_FOR_CHARGE]: StageCancel,
  [STAGES.ALLOW_CHARGE]: StageAllowCharge,
  [STAGES.CANCEL_ALLOW_CHARGE]: StageCancel,
  [STAGES.CHARGE]: StageCharging,
  [STAGES.CANCEL_CHARGE]: StageCancel,
  [STAGES.PAY]: StagePay,
}

const currentComponent = computed(() => componentMap[userStore.stage] || StageSubmit)

function startPolling() {
  stopPolling()
  if (!pollStages.has(userStore.stage)) return
  pollTimer = setInterval(async () => {
    await getTime()
    await sysConfigStore.load()
    if ([STAGES.WAIT, STAGES.WAIT_FOR_CHARGE, STAGES.ALLOW_CHARGE, STAGES.CHARGE, STAGES.SUBMIT].includes(userStore.stage)) {
      await queryCarState()
    }
  }, 2000)
}

function stopPolling() {
  if (pollTimer) { clearInterval(pollTimer); pollTimer = null }
}

watch(() => userStore.stage, startPolling)
onMounted(async () => {
  await getTime()
  if (userStore.isLoggedIn()) {
    await userStore.refreshProfile()
    await queryCarState()
  }
  startPolling()
})
onUnmounted(stopPolling)
</script>

<style scoped>
.time-hint {
  text-align: right;
  color: var(--text-muted);
  font-size: 0.85rem;
  margin-top: 16px;
}
</style>
