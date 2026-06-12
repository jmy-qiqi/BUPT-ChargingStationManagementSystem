<template>
  <div>
    <h3 class="card-title">等待叫号 - 修改充电模式</h3>
    <div class="divider" />
    <QueueInfo />
    <el-alert type="warning" :closable="false" title="修改充电模式将重新排队" style="margin-bottom:16px" />
    <el-radio-group v-model="modeForm">
      <el-radio value="快充">快充 (30度/小时)</el-radio>
      <el-radio value="慢充">慢充 (10度/小时)</el-radio>
    </el-radio-group>
    <div class="btn-row">
      <el-button class="btn-primary" @click="confirm">确认修改</el-button>
      <el-button @click="back">返回</el-button>
    </div>
    <p v-if="timeout > 0" class="timeout">⏳ {{ timeout }}秒后超时返回</p>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { post } from '../../api/request'
import { useUserStore } from '../../stores/user'
import { STAGES, modeToFt } from '../../utils/helpers'
import { useChargingApi } from '../../composables/useChargingApi'
import QueueInfo from './QueueInfo.vue'

const store = useUserStore()
const { queryCarState } = useChargingApi()
const modeForm = ref(store.mode)
const timeout = ref(20)
let timer = null

async function confirm() {
  if (store.mode === modeForm.value) { ElMessage.warning('没有修改充电模式'); return }
  const data = await post('/user/changeChargingMode', { car_id: store.car, request_mode: modeToFt(modeForm.value) }, store.token)
  if (data.code === 0) ElMessage.error(data.message)
  else {
    store.updateFromState(data.data)
    store.mode = modeForm.value
    store.loop = false
    store.initialQueueLen = null
    store.persist()
    await queryCarState()
    ElMessage.success(data.message || '修改充电模式成功，已重新排队')
  }
}

function back() { store.loop = false; store.stage = store.backward }

onMounted(() => {
  if (store.loop) timer = setInterval(() => { timeout.value--; if (timeout.value <= 0) { store.stage = STAGES.WAIT; store.loop = false } }, 1000)
})
onUnmounted(() => clearInterval(timer))
</script>

<style scoped>
.btn-row { display:flex; gap:12px; margin-top:20px; }
.timeout { color: var(--text-muted); margin-top:12px; }
</style>
