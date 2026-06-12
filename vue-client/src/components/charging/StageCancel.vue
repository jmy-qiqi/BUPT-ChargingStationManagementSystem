<template>
  <div>
    <h3 class="card-title">{{ title }}</h3>
    <div class="divider" />
    <UserStatusVisual v-if="showQueue" :in-waiting-area="store.stage === STAGES.CANCEL_WAIT" />
    <el-alert type="warning" :closable="false" :title="warningText" style="margin-bottom:16px" />
    <div class="btn-row">
      <template v-if="canRequeue">
        <el-button type="danger" @click="confirm(false)">离开充电站</el-button>
        <el-button class="btn-primary" @click="confirm(true)">重新进入等候区</el-button>
      </template>
      <el-button v-else type="danger" @click="confirm(false)">{{ confirmText }}</el-button>
      <el-button @click="back">返回</el-button>
    </div>
    <p v-if="store.loop && timeout > 0" class="timeout">⏳ {{ timeout }}秒后超时返回</p>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { post } from '../../api/request'
import { useUserStore } from '../../stores/user'
import { STAGES } from '../../utils/helpers'
import { useChargingApi } from '../../composables/useChargingApi'
import UserStatusVisual from '../visual/UserStatusVisual.vue'

const store = useUserStore()
const { queryCarState } = useChargingApi()
const timeout = ref(20)
let timer = null

const config = computed(() => {
  const map = {
    [STAGES.CANCEL_WAIT]: { title: '取消排队', warning: '确认取消？排队号将作废', confirm: '确定取消', target: STAGES.SUBMIT, show: true, requeue: false },
    [STAGES.CANCEL_WAIT_FOR_CHARGE]: { title: '取消充电', warning: '充电区不可修改模式或电量。可离开充电站，或取消后重新进入等候区排队', confirm: '确定取消', target: STAGES.SUBMIT, show: false, requeue: true },
    [STAGES.CANCEL_ALLOW_CHARGE]: { title: '取消充电', warning: '充电区不可修改模式或电量。可离开充电站，或取消后重新进入等候区排队', confirm: '确定取消', target: STAGES.SUBMIT, show: false, requeue: true },
    [STAGES.CANCEL_CHARGE]: { title: '中途结束充电', warning: '确认结束？总费用将按截止此刻的实际充电量结算（非请求全额）', confirm: '确定结束', target: STAGES.PAY, show: false, requeue: false },
  }
  return map[store.stage] || map[STAGES.CANCEL_WAIT]
})

const title = computed(() => config.value.title)
const warningText = computed(() => config.value.warning)
const confirmText = computed(() => config.value.confirm)
const showQueue = computed(() => config.value.show)
const canRequeue = computed(() => config.value.requeue)

const stateToStage = {
  '处于等候区': STAGES.WAIT,
  '处于充电区': STAGES.WAIT_FOR_CHARGE,
  '允许充电': STAGES.ALLOW_CHARGE,
  '空闲': STAGES.SUBMIT,
  '充电结束': STAGES.PAY,
}

async function confirm(requeue) {
  const data = await post('/user/endCharging', { car_id: store.car, requeue }, store.token)
  if (data.code === 0) {
    ElMessage.error(data.message)
    return
  }
  store.loop = false
  if (requeue && data.data) {
    store.updateFromState(data.data)
    store.stage = stateToStage[data.data.car_state] || STAGES.WAIT
    store.initialQueueLen = null
    store.persist()
    await queryCarState()
    ElMessage.success(data.message || '已重新进入等候区')
  } else {
    const goPay = data.data?.car_state === '充电结束'
    if (goPay) {
      if (data.data.bill_id) store.billId = data.data.bill_id
      store.stage = STAGES.PAY
      ElMessage.success(data.message || '充电已结束，请按实际用量缴费')
    } else {
      store.stage = config.value.target
      ElMessage.success('已取消')
    }
    store.initialQueueLen = null
    store.persist()
  }
}

function back() { store.loop = false; store.stage = store.backward }

onMounted(() => {
  if (store.loop) timer = setInterval(() => { timeout.value--; if (timeout.value <= 0) { store.stage = store.backward; store.loop = false } }, 1000)
})
onUnmounted(() => clearInterval(timer))
</script>

<style scoped>
.btn-row { display:flex; flex-wrap:wrap; gap:12px; margin-top:20px; }
.timeout { color: var(--text-muted); margin-top:12px; }
</style>
