<template>
  <div>
    <h3 class="card-title">正在充电</h3>
    <p class="card-subtitle">预计时长：{{ store.during }}</p>
    <div class="divider" />

    <ChargingAnimation :queue-num="store.hao" :progress="chargeProgress" />

    <UserStatusVisual :front-num="0" :in-waiting-area="false" />

    <el-alert type="warning" :closable="false" title="中途结束充电时，总费用按截止此刻的实际充电量结算" style="margin-bottom:12px" />
    <el-button type="warning" size="large" style="width:100%;margin-bottom:20px" @click="goEnd">
      中途结束充电
    </el-button>

    <div v-if="bill" class="bill-live">
      <h4>实时费用</h4>
      <BillDetail :bill="bill" show-pile />
    </div>
    <el-skeleton v-else :rows="4" animated />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useUserStore } from '../../stores/user'
import { STAGES } from '../../utils/helpers'
import { useLiveBill } from '../../composables/useLiveBill'
import ChargingAnimation from '../visual/ChargingAnimation.vue'
import UserStatusVisual from '../visual/UserStatusVisual.vue'
import BillDetail from './BillDetail.vue'

const store = useUserStore()
const { liveBill: bill, startPolling, stopPolling } = useLiveBill()

const chargeProgress = computed(() => {
  if (!bill.value?.charge_amount || !store.degree) return 0
  return Math.min(99, Math.round((bill.value.charge_amount / store.degree) * 100))
})

function goEnd() {
  store.backward = STAGES.CHARGE
  store.loop = true
  store.stage = STAGES.CANCEL_CHARGE
}

onMounted(() => startPolling(2000))
onUnmounted(() => stopPolling())
</script>

<style scoped>
.bill-live { padding: 16px; background: #f8fafc; border-radius: 12px; }
.bill-live h4 { margin-bottom: 12px; color: var(--primary-dark); }
</style>
