<template>
  <div class="bill-grid">
    <template v-if="showFull || showPile">
      <div class="bill-row head"><span>详单编号</span><b>{{ bill.bill_id }}</b></div>
      <div class="bill-row"><span>详单生成时间</span><b>{{ bill.bill_date }}</b></div>
      <div class="bill-row"><span>车牌号</span><b>{{ bill.car_id }}</b></div>
      <div v-if="showPile || showFull" class="bill-row"><span>充电桩编号</span><b>{{ pileLabel }}</b></div>
      <div class="bill-row"><span>启动时间</span><b>{{ bill.start_time }}</b></div>
      <div class="bill-row"><span>停止时间</span><b>{{ bill.end_time }}</b></div>
    </template>
    <div class="bill-row"><span>充电电量</span><b>{{ round(bill.charge_amount) }} 度</b></div>
    <div class="bill-row"><span>充电时长</span><b>{{ durationText }}</b></div>
    <div class="bill-row"><span>充电费用</span><b>{{ round(bill.total_charge_fee) }} 元</b></div>
    <div class="bill-row"><span>服务费用</span><b>{{ round(bill.total_service_fee) }} 元</b></div>
    <div class="bill-row total"><span>总费用</span><b>{{ round(bill.total_fee) }} 元</b></div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { getHourMinSec } from '../../utils/helpers'
import { useSysConfigStore } from '../../stores/sysConfig'

const props = defineProps({
  bill: Object,
  showFull: { type: Boolean, default: false },
  showPile: { type: Boolean, default: false },
})

const sysConfig = useSysConfigStore()
const round = (v) => (v != null ? Math.round(v * 100) / 100 : '-')
const pileLabel = computed(() => sysConfig.pileIdToLabel(props.bill?.pile_id))

const durationText = computed(() => {
  const { hour, min, sec } = getHourMinSec((props.bill?.charge_duration || 0) * 3600)
  return `${hour}时${min}分${sec}秒`
})
</script>

<style scoped>
.bill-grid { display: grid; gap: 10px; }
.bill-row {
  display: flex; justify-content: space-between; padding: 10px 16px;
  background: #f8f9fa; border-radius: 8px; transition: var(--transition);
}
.bill-row.head { background: linear-gradient(135deg, #eef2ff, #dbeafe); }
.bill-row:hover { background: #eef2ff; }
.bill-row.total { background: linear-gradient(135deg, #eef2ff, #dbe4ff); font-size: 1.1rem; font-weight: 700; }
</style>
