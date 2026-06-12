<template>
  <div>
    <h3 class="card-title">等待叫号 - 修改充电量</h3>
    <div class="divider" />
    <QueueInfo />
    <el-alert type="info" :closable="false" title="修改充电量不会重新排队，排队号保持不变" style="margin-bottom:16px" />
    <p class="hint">当前剩余 {{ store.remaining }} 度，最多可充 {{ maxCharge }} 度</p>
    <el-slider
      v-model="degreeForm"
      :min="0.5"
      :max="maxCharge || 0.5"
      :step="0.1"
      show-input
      :disabled="maxCharge <= 0"
    />
    <el-alert
      v-if="exceeds"
      type="error"
      :closable="false"
      title="充电后电量将超过电池总容量"
      :description="`请确保剩余 ${store.remaining} 度 + 充电量 ≤ ${store.capacity} 度`"
      show-icon
      style="margin: 12px 0"
    />
    <div class="btn-row">
      <el-button class="btn-primary" :disabled="exceeds || maxCharge <= 0" @click="confirm">确认修改</el-button>
      <el-button @click="back">返回</el-button>
    </div>
    <p v-if="timeout > 0" class="timeout">⏳ {{ timeout }}秒后超时返回</p>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { post } from '../../api/request'
import { useUserStore } from '../../stores/user'
import { STAGES } from '../../utils/helpers'
import { maxChargeable, wouldExceed } from '../../utils/charging'
import QueueInfo from './QueueInfo.vue'

const store = useUserStore()
const degreeForm = ref(store.degree)
const timeout = ref(20)
let timer = null

const maxCharge = computed(() => maxChargeable(store.capacity, store.remaining))
const exceeds = computed(() => wouldExceed(store.capacity, store.remaining, degreeForm.value))

async function confirm() {
  if (exceeds.value) {
    ElMessage.error(`充电后电量不能超过总容量 ${store.capacity} 度`)
    return
  }
  if (store.degree === degreeForm.value) { ElMessage.warning('没有修改充电电量'); return }
  const data = await post('/user/changeChargingAmount', { car_id: store.car, request_amount: degreeForm.value }, store.token)
  if (data.code === 0) ElMessage.error(data.message)
  else {
    store.updateFromState(data.data)
    store.degree = degreeForm.value
    store.loop = false
    store.stage = STAGES.WAIT
    store.persist()
    ElMessage.success(data.message || '修改充电电量成功')
  }
}

function back() { store.loop = false; store.stage = store.backward }

onMounted(() => {
  if (degreeForm.value > maxCharge.value) degreeForm.value = maxCharge.value
  if (store.loop) timer = setInterval(() => { timeout.value--; if (timeout.value <= 0) { store.stage = STAGES.WAIT; store.loop = false } }, 1000)
})
onUnmounted(() => clearInterval(timer))
</script>

<style scoped>
.hint { color: var(--text-muted); font-size: 0.9rem; margin-bottom: 8px; }
.btn-row { display:flex; gap:12px; margin-top:20px; }
.timeout { color: var(--text-muted); margin-top:12px; }
</style>
