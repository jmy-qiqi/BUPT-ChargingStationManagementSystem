<template>
  <div class="status-visual">
    <QueueBadge :queue-num="store.hao" :mode="store.mode" :subtitle="statusText" />

    <div class="status-grid">
      <div class="status-item">
        <span class="si-label">请求充电量</span>
        <span class="si-val">{{ store.degree }} 度</span>
      </div>
      <div v-if="store.pile" class="status-item">
        <span class="si-label">分配充电桩</span>
        <span class="si-val">{{ pileLabel }}</span>
      </div>
      <div v-if="frontNum != null" class="status-item highlight">
        <span class="si-label">前方等待数</span>
        <span class="si-val">{{ frontNum }} 辆</span>
      </div>
    </div>

    <el-alert
      v-if="inFaultWaiting"
      type="error"
      :closable="false"
      title="充电桩故障 · 您已进入故障等待区"
      description="系统正优先将您重新调度到其它正常充电桩，普通等候区叫号已暂停"
      show-icon
      class="fault-banner"
    />

    <div v-if="showWaitingVisual" class="queue-panel" :class="panelClass">
      <p class="qp-title">
        {{ panelTitle }}
        <span v-if="inWaitingArea && waitingOccupancy != null" class="qp-capacity" :class="{ full: isWaitingFull }">
          {{ waitingOccupancy }} / {{ slotCount }}
        </span>
      </p>

      <div v-if="!inWaitingArea" class="queue-legend">
        <span class="legend-item charging"><i />充电中</span>
        <span class="legend-item waiting"><i />排队等待</span>
        <span class="legend-item mine"><i />您的车辆</span>
        <span class="legend-item empty"><i />空位</span>
      </div>

      <div class="mw-slots">
        <template v-if="inFaultWaiting && faultDisplaySlots.length">
          <div
            v-for="(slot, i) in faultDisplaySlots"
            :key="'f'+i"
            class="mw-slot"
            :class="{ 'slot-fault': slot.queue_num, 'slot-fault-mine': slot.is_self, 'slot-empty': !slot.queue_num }"
          >
            <span v-if="slot.is_self" class="slot-badge badge-fault">故障等待</span>
            <CarIcon
              v-if="slot.queue_num"
              :label="slot.queue_num"
              :highlight="slot.is_self"
              is-fault
              size="sm"
            />
            <span v-else class="empty">空位</span>
          </div>
        </template>
        <template v-else-if="!inWaitingArea && pileSlots.length">
          <div
            v-for="(slot, i) in pileSlots"
            :key="i"
            class="mw-slot"
            :class="slotClass(slot)"
          >
            <span v-if="slot.queue_num" class="slot-badge" :class="slot.is_charging ? 'badge-charging' : 'badge-waiting'">
              {{ slot.is_charging ? '充电中' : '等待' }}
            </span>
            <CarIcon
              v-if="slot.queue_num"
              :label="slot.queue_num"
              :highlight="slot.is_self"
              :is-waiting="!slot.is_charging"
              :is-charging="slot.is_charging"
              size="sm"
            />
            <span v-else class="empty">空位</span>
          </div>
        </template>
        <template v-else>
          <div
            v-for="(slot, i) in waitingDisplaySlots"
            :key="i"
            class="mw-slot"
            :class="{ mine: slot.is_self, 'slot-waiting-area': slot.queue_num, 'slot-empty': !slot.queue_num }"
          >
            <CarIcon
              v-if="slot.queue_num"
              :label="slot.queue_num"
              :highlight="slot.is_self"
              :is-waiting="true"
              size="sm"
            />
            <span v-else class="empty">空位</span>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useUserStore } from '../../stores/user'
import { useSysConfigStore } from '../../stores/sysConfig'
import QueueBadge from './QueueBadge.vue'
import CarIcon from './CarIcon.vue'

const props = defineProps({
  frontNum: { type: Number, default: null },
  showWaitingVisual: { type: Boolean, default: true },
  inWaitingArea: { type: Boolean, default: true },
})

const store = useUserStore()
const sysConfig = useSysConfigStore()
const pileLabel = computed(() => store.pileLabel || sysConfig.pileIdToLabel(store.pile))

const inFaultWaiting = computed(() => store.carState === '故障等候重调度')

const statusText = computed(() => {
  if (inFaultWaiting.value) return '故障等候重调度，优先安置中'
  if (props.inWaitingArea) return '等候区排队中'
  if (props.frontNum === 0) return '即将开始充电'
  return `充电区排队中，前方 ${props.frontNum} 辆`
})

const myPosition = computed(() => {
  if (props.frontNum == null) return 1
  return props.frontNum + 1
})

const slotCount = computed(() => (
  props.inWaitingArea ? sysConfig.waitingAreaSize : sysConfig.chargingQueueLen
))

const waitingOccupancy = computed(() => {
  if (store.waitingTotal != null) return store.waitingTotal
  return store.waitingSlots?.length || 0
})

const isWaitingFull = computed(() => waitingOccupancy.value >= slotCount.value)

const waitingDisplaySlots = computed(() => {
  const max = slotCount.value
  const slots = (store.waitingSlots || []).map(item => ({
    queue_num: item.queue_num,
    is_self: item.is_self,
  }))
  while (slots.length < max) {
    slots.push({ queue_num: null, is_self: false })
  }
  return slots.slice(0, max)
})

const panelClass = computed(() => {
  if (inFaultWaiting.value) return 'is-fault'
  if (!props.inWaitingArea) return 'is-pile'
  return ''
})

const panelTitle = computed(() => {
  if (inFaultWaiting.value) return '故障等待区（不占普通等候区容量）'
  if (props.inWaitingArea) return '您在等候区'
  return '您在充电区队列'
})

const faultDisplaySlots = computed(() => {
  const slots = (store.faultWaitingSlots || []).map(item => ({
    queue_num: item.queue_num,
    is_self: item.is_self,
  }))
  const max = Math.max(slots.length, 4)
  while (slots.length < max) slots.push({ queue_num: null, is_self: false })
  return slots.slice(0, max)
})

const pileSlots = computed(() => {
  const max = sysConfig.chargingQueueLen
  const queue = store.pileQueue || []
  const slots = queue.map(item => ({
    queue_num: item.queue_num,
    is_self: item.is_self,
    is_charging: item.is_charging,
  }))
  while (slots.length < max) {
    slots.push({ queue_num: null, is_self: false, is_charging: false })
  }
  return slots.slice(0, max)
})

function slotClass(slot) {
  if (!slot.queue_num) return 'slot-empty'
  if (slot.is_self && slot.is_charging) return 'slot-mine slot-charging'
  if (slot.is_self) return 'slot-mine slot-waiting'
  if (slot.is_charging) return 'slot-charging'
  return 'slot-waiting'
}
</script>

<style scoped>
.status-visual { margin-bottom: 24px; }
.status-grid {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
  gap: 12px; margin-top: 16px;
}
.status-item {
  padding: 12px; border-radius: 10px; background: #f8fafc; text-align: center;
}
.status-item.highlight { background: linear-gradient(135deg, #eef2ff, #dbeafe); border: 1px solid #93c5fd; }
.si-label { display: block; font-size: 0.75rem; color: var(--text-muted); margin-bottom: 4px; }
.si-val { font-size: 1.1rem; font-weight: 700; color: var(--primary); }

.queue-panel {
  margin-top: 20px; padding: 18px 16px 16px; border-radius: 14px;
  background: linear-gradient(160deg, #f8fafc, #f1f5f9);
  border: 2px solid #e2e8f0;
}
.queue-panel.is-pile {
  background: linear-gradient(160deg, #f0fdf4 0%, #fffbeb 50%, #eff6ff 100%);
  border-color: #cbd5e1;
}
.queue-panel.is-fault {
  background: linear-gradient(160deg, #fef2f2 0%, #fff7ed 50%, #fef2f2 100%);
  border: 2px solid #f87171;
  animation: fault-panel-pulse 2.5s ease-in-out infinite;
}
@keyframes fault-panel-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.15); }
  50% { box-shadow: 0 0 20px 4px rgba(239, 68, 68, 0.25); }
}
.fault-banner { margin-bottom: 16px; }
.slot-fault {
  border: 2px dashed #ef4444; background: linear-gradient(180deg, #fef2f2, #fee2e2);
  animation: fault-slot-shake 3s ease-in-out infinite;
}
.slot-fault-mine {
  outline: 3px solid #dc2626; outline-offset: 2px;
  animation: fault-slot-shake 1.5s ease-in-out infinite;
}
@keyframes fault-slot-shake {
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-2px); }
  75% { transform: translateX(2px); }
}
.badge-fault { color: #991b1b; background: #fecaca; border: 1px solid #ef4444; }
.qp-title { font-size: 0.9rem; font-weight: 600; color: #334155; margin-bottom: 14px; text-align: center; }
.qp-capacity {
  display: inline-block; margin-left: 8px; font-size: 0.75rem; font-weight: 700;
  padding: 2px 8px; border-radius: 8px; background: #e0f2fe; color: #0369a1;
}
.qp-capacity.full { background: #fee2e2; color: #b91c1c; }

.queue-legend {
  display: flex; flex-wrap: wrap; gap: 10px 16px; justify-content: center;
  margin-bottom: 16px; padding-bottom: 12px; border-bottom: 1px dashed #e2e8f0;
}
.legend-item {
  display: inline-flex; align-items: center; gap: 6px;
  font-size: 0.72rem; color: #64748b;
}
.legend-item i {
  display: inline-block; width: 14px; height: 14px; border-radius: 4px;
}
.legend-item.charging i { background: #dcfce7; border: 2px solid #22c55e; }
.legend-item.waiting i { background: #fef3c7; border: 2px dashed #f59e0b; }
.legend-item.mine i { background: #dbeafe; border: 2px solid #3b82f6; box-shadow: 0 0 0 2px rgba(59,130,246,0.2); }
.legend-item.empty i { background: #f8fafc; border: 2px dashed #cbd5e1; }

.mw-slots { display: flex; flex-wrap: wrap; gap: 12px; justify-content: center; }
.mw-slot {
  position: relative;
  width: 80px; min-height: 88px; padding: 8px 4px 6px; border-radius: 12px;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  transition: all 0.3s ease;
}

/* 空位 */
.slot-empty {
  border: 2px dashed #cbd5e1; background: rgba(255,255,255,0.5);
}
.slot-empty .empty { color: #94a3b8; font-size: 0.75rem; }

/* 充电中：绿色实线 + 光晕 */
.slot-charging {
  border: 2px solid #22c55e; background: linear-gradient(180deg, #ecfdf5, #dcfce7);
  box-shadow: 0 0 16px rgba(34, 197, 94, 0.25);
  animation: charge-glow 2s ease-in-out infinite;
}
@keyframes charge-glow {
  0%, 100% { box-shadow: 0 0 12px rgba(34, 197, 94, 0.2); }
  50% { box-shadow: 0 0 20px rgba(34, 197, 94, 0.4); }
}

/* 排队等待：琥珀色虚线 */
.slot-waiting {
  border: 2px dashed #f59e0b; background: linear-gradient(180deg, #fffbeb, #fef3c7);
}

/* 您的车辆：蓝色高亮环 */
.slot-mine {
  outline: 3px solid #3b82f6; outline-offset: 2px;
}
.slot-mine.slot-charging { outline-color: #2563eb; }
.slot-mine.slot-waiting { outline-color: #3b82f6; }

.slot-waiting-area {
  border: 2px dashed #93c5fd; background: #eff6ff;
}
.mw-slot.mine { border-color: #3b82f6; border-style: solid; background: #fff; box-shadow: 0 0 12px rgba(59,130,246,0.25); }

.slot-badge {
  position: absolute; top: -8px; left: 50%; transform: translateX(-50%);
  font-size: 0.6rem; font-weight: 700; padding: 1px 6px; border-radius: 8px;
  white-space: nowrap; z-index: 1;
}
.badge-charging { color: #166534; background: #bbf7d0; border: 1px solid #22c55e; }
.badge-waiting { color: #92400e; background: #fde68a; border: 1px solid #f59e0b; }
</style>
