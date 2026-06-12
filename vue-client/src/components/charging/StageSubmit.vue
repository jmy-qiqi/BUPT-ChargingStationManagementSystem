<template>
  <div>
    <h3 class="card-title">提交充电请求</h3>
    <p class="card-subtitle">选择充电模式与充电量，系统将自动调度分配充电桩</p>
    <div class="divider" />

    <el-row :gutter="24">
      <el-col :xs="24" :md="10">
        <VehicleCard
          :car-id="store.car"
          :capacity="store.capacity"
          :remaining="store.remaining"
          :charge-amount="effectiveDegree"
        />
      </el-col>
      <el-col :xs="24" :md="14">
        <div class="request-form">
          <h4>充电请求</h4>
          <el-form label-position="top">
            <el-form-item label="充电方式">
              <el-radio-group v-model="chargeMode" class="mode-radio">
                <el-radio value="full" :disabled="maxCharge <= 0">
                  充满（还需 {{ maxCharge }} 度）
                </el-radio>
                <el-radio value="amount">指定充电量</el-radio>
              </el-radio-group>
            </el-form-item>

            <el-form-item v-if="chargeMode === 'amount'" label="请求充电量 (度)">
              <el-slider
                v-model="degree"
                :min="0.5"
                :max="maxCharge || 0.5"
                :step="0.5"
                show-input
                :disabled="maxCharge <= 0"
              />
            </el-form-item>

            <el-alert
              v-if="maxCharge <= 0"
              type="warning"
              :closable="false"
              title="电池已满，无需充电"
              show-icon
              style="margin-bottom: 12px"
            />
            <el-alert
              v-else-if="exceeds"
              type="error"
              :closable="false"
              :title="`充电后将达到 ${afterTotal} 度，超过总容量 ${store.capacity} 度`"
              description="请减少充电量，确保「剩余电量 + 充电量 ≤ 电池总容量」"
              show-icon
              style="margin-bottom: 12px"
            />
            <el-alert
              v-else-if="chargeMode === 'full'"
              type="success"
              :closable="false"
              :title="`将充电 ${maxCharge} 度，充后剩余约 ${store.capacity} 度（100%）`"
              show-icon
              style="margin-bottom: 12px"
            />
            <el-alert
              v-else-if="chargeMode === 'amount' && degree > 0"
              type="info"
              :closable="false"
              :title="`充后电量约 ${afterTotal} 度 / ${store.capacity} 度`"
              show-icon
              style="margin-bottom: 12px"
            />

            <el-form-item label="充电模式">
              <div class="mode-cards">
                <div class="mode-card" :class="{ active: mode === '快充' }" @click="mode = '快充'">
                  <el-icon :size="28" color="#f59e0b"><Lightning /></el-icon>
                  <strong>快充</strong>
                  <span>30 度/小时</span>
                </div>
                <div class="mode-card" :class="{ active: mode === '慢充' }" @click="mode = '慢充'">
                  <el-icon :size="28" color="#22c55e"><Timer /></el-icon>
                  <strong>慢充</strong>
                  <span>10 度/小时</span>
                </div>
              </div>
            </el-form-item>
            <el-button
              class="btn-primary"
              size="large"
              style="width:100%"
              :disabled="maxCharge <= 0 || exceeds"
              @click="submit"
            >
              提交充电请求
            </el-button>
          </el-form>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Lightning, Timer } from '@element-plus/icons-vue'
import { post } from '../../api/request'
import { useUserStore } from '../../stores/user'
import { STAGES, modeToFt } from '../../utils/helpers'
import { maxChargeable, wouldExceed } from '../../utils/charging'
import { useSysConfigStore } from '../../stores/sysConfig'
import VehicleCard from '../visual/VehicleCard.vue'

const store = useUserStore()
const sysConfig = useSysConfigStore()
const chargeMode = ref('amount')
const degree = ref(Math.min(10, maxChargeable(store.capacity, store.remaining)))
const mode = ref('快充')

const maxCharge = computed(() => maxChargeable(store.capacity, store.remaining))
const effectiveDegree = computed(() => (chargeMode.value === 'full' ? maxCharge.value : degree.value))
const afterTotal = computed(() => Math.round((store.remaining + effectiveDegree.value) * 10) / 10)
const exceeds = computed(() => wouldExceed(store.capacity, store.remaining, effectiveDegree.value))

watch(maxCharge, (val) => {
  if (chargeMode.value === 'full') return
  if (degree.value > val) degree.value = Math.max(0.5, val)
})

watch(chargeMode, (val) => {
  if (val === 'full') degree.value = maxCharge.value
})

async function submit() {
  if (maxCharge.value <= 0) { ElMessage.warning('电池已满，无需充电'); return }
  if (exceeds.value) {
    ElMessage.error(`充电后电量不能超过总容量 ${store.capacity} 度`)
    return
  }
  const amount = effectiveDegree.value
  if (amount <= 0) { ElMessage.error('不能提交 0 度的充电请求'); return }

  await sysConfig.load()
  if (!sysConfig.waitingHasVacancy) {
    ElMessage.error('等候区已满，请稍后再试')
    return
  }

  store.degree = amount
  store.mode = mode.value
  const data = await post('/user/chargingRequest', {
    car_id: store.car,
    request_amount: amount,
    request_mode: modeToFt(mode.value),
    full_charge: chargeMode.value === 'full',
  }, store.token)

  if (data.code === 1) {
    const s = data.data.car_state
    store.initialQueueLen = null
    if (s === '处于等候区') store.stage = STAGES.WAIT
    else if (s === '处于充电区') store.stage = STAGES.WAIT_FOR_CHARGE
    else if (s === '允许充电' || s === '正在充电') store.stage = STAGES.CHARGE
    store.hao = data.data.queue_num
    store.persist()
    ElMessage.success(`提交成功，您的排队号：${data.data.queue_num}`)
  } else {
    ElMessage.error(data.message)
  }
}
</script>

<style scoped>
.request-form { padding: 8px 0; }
.request-form h4 { margin-bottom: 16px; color: var(--primary-dark); }
.mode-radio { display: flex; flex-direction: column; align-items: flex-start; gap: 8px; }
.mode-cards { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.mode-card {
  padding: 20px; border-radius: 14px; border: 2px solid #e2e8f0;
  text-align: center; cursor: pointer; transition: var(--transition);
  display: flex; flex-direction: column; align-items: center; gap: 6px;
}
.mode-card span { font-size: 0.8rem; color: var(--text-muted); }
.mode-card.active { border-color: var(--primary); background: #eef2ff; transform: scale(1.02); }
</style>
