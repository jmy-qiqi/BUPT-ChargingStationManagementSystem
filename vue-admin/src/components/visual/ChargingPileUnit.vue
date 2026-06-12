<template>
  <div class="pile-unit" :class="stateClass">
    <div class="pile-header">
      <div class="pile-icon-wrap">
        <svg class="pile-svg" viewBox="0 0 80 120" xmlns="http://www.w3.org/2000/svg">
          <rect x="20" y="10" width="40" height="70" rx="6" :fill="iconFill" stroke="#1e293b" stroke-width="2" />
          <rect x="28" y="22" width="24" height="14" rx="3" fill="#fff" opacity="0.9" />
          <rect x="28" y="42" width="24" height="8" rx="2" fill="#fff" opacity="0.7" />
          <path v-if="isFast" d="M36 28 L44 28 L40 34 Z" fill="#fbbf24" />
          <circle cx="40" cy="88" r="8" fill="#475569" />
          <rect x="36" y="96" width="8" height="16" rx="2" fill="#64748b" />
          <line x1="40" y1="80" x2="40" y2="60" stroke="#334155" stroke-width="3" />
        </svg>
        <span class="status-dot" :class="stateClass" />
      </div>
      <div class="pile-meta">
        <h4>{{ label }}</h4>
        <el-tag :type="tagType" size="small" effect="dark">{{ pile.state }}</el-tag>
        <span class="pile-id">#{{ pile.pile_id }}</span>
      </div>
    </div>

    <div class="slots">
      <div
        v-for="slot in maxSlots"
        :key="slot"
        class="slot"
        :class="slotClass(slot - 1)"
      >
        <CarIcon
          v-if="getCar(slot - 1)"
          :label="getCar(slot - 1).queue_num"
          :is-charging="getCar(slot - 1).is_charging"
          :is-waiting="!getCar(slot - 1).is_charging"
          size="sm"
        />
        <span v-else class="slot-label">空位 {{ slot }}</span>
      </div>
    </div>

    <div v-if="showStats" class="pile-stats">
      <span>累计 {{ pile.total_charge_num ?? 0 }} 次</span>
      <span>{{ (pile.total_capacity ?? 0).toFixed(1) }} 度</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import CarIcon from './CarIcon.vue'

const props = defineProps({
  pile: { type: Object, required: true },
  label: { type: String, default: '' },
  maxSlots: { type: Number, default: 2 },
  showStats: { type: Boolean, default: true },
})

const isFast = computed(() => props.pile.mode === 'F')

const stateClass = computed(() => {
  const map = { '空闲': 'free', '使用中': 'using', '损坏': 'damage', '关闭': 'off' }
  return map[props.pile.state] || 'free'
})

const tagType = computed(() => {
  const map = { '空闲': 'success', '使用中': 'primary', '损坏': 'danger', '关闭': 'info' }
  return map[props.pile.state] || 'info'
})

const iconFill = computed(() => {
  const map = { free: '#22c55e', using: '#3b82f6', damage: '#ef4444', off: '#94a3b8' }
  return map[stateClass.value] || '#94a3b8'
})

function getCar(index) {
  return props.pile.cars?.[index] || null
}

function slotClass(index) {
  const car = getCar(index)
  if (!car) return 'slot-empty'
  if (car.is_charging) return 'slot-charging'
  return 'slot-waiting'
}
</script>

<style scoped>
.pile-unit {
  background: linear-gradient(180deg, #f8fafc 0%, #fff 100%);
  border: 2px solid #e2e8f0;
  border-radius: 16px;
  padding: 16px;
  transition: all 0.35s ease;
  min-width: 160px;
}
.pile-unit.using { border-color: #93c5fd; box-shadow: 0 0 20px rgba(59, 130, 246, 0.15); }
.pile-unit.damage {
  border-color: #ef4444;
  background: linear-gradient(180deg, #fef2f2 0%, #fff 100%);
  animation: shake 2.5s ease-in-out infinite;
  box-shadow: 0 0 16px rgba(239, 68, 68, 0.2);
}
.pile-unit.off { opacity: 0.65; filter: grayscale(0.4); }
.pile-unit.free { border-color: #86efac; }

@keyframes shake {
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-3px); }
  75% { transform: translateX(3px); }
}

.pile-header { display: flex; gap: 10px; align-items: flex-start; margin-bottom: 12px; }
.pile-icon-wrap { position: relative; flex-shrink: 0; }
.pile-svg { width: 48px; height: auto; }
.status-dot {
  position: absolute; top: 4px; right: 0;
  width: 10px; height: 10px; border-radius: 50%;
  border: 2px solid #fff;
}
.status-dot.free { background: #22c55e; }
.status-dot.using { background: #3b82f6; animation: blink 1.5s infinite; }
.status-dot.damage { background: #ef4444; }
.status-dot.off { background: #94a3b8; }

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.pile-meta h4 { font-size: 0.85rem; margin-bottom: 4px; color: var(--primary-dark); }
.pile-id { font-size: 0.7rem; color: var(--text-muted); display: block; margin-top: 4px; }

.slots { display: flex; flex-direction: column; gap: 8px; }
.slot {
  min-height: 68px; padding: 6px;
  border-radius: 10px;
  display: flex; align-items: center; justify-content: center;
  transition: all 0.3s ease;
}
.slot-empty { border: 2px dashed #cbd5e1; background: #f8fafc; }
.slot-waiting { border: 2px dashed #f59e0b; background: linear-gradient(180deg, #fffbeb, #fef3c7); }
.slot-charging {
  border: 2px solid #22c55e; background: linear-gradient(180deg, #ecfdf5, #dcfce7);
  box-shadow: 0 0 12px rgba(34, 197, 94, 0.2);
  animation: glow 2s ease-in-out infinite;
}
@keyframes glow {
  0%, 100% { box-shadow: 0 0 8px rgba(34, 197, 94, 0.15); }
  50% { box-shadow: 0 0 16px rgba(34, 197, 94, 0.35); }
}
.slot-label { font-size: 0.75rem; color: #94a3b8; }

.pile-stats {
  margin-top: 10px;
  display: flex; justify-content: space-between;
  font-size: 0.72rem; color: var(--text-muted);
  padding-top: 8px; border-top: 1px solid #e2e8f0;
}
</style>
