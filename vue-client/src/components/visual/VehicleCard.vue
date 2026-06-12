<template>
  <div class="vehicle-card">
    <CarIcon highlight size="lg" />
    <div class="vehicle-info">
      <h3>{{ carId }}</h3>
      <div class="stats">
        <div class="stat">
          <p>剩余电量</p>
          <span class="value remaining">{{ displayRemaining }} <small>度</small></span>
        </div>
        <div class="stat">
          <p>电池总容量</p>
          <span class="value">{{ capacity }} <small>度</small></span>
        </div>
      </div>
    </div>
    <div class="battery-wrap">
      <div class="battery-labels">
        <span>当前 {{ soc }}%</span>
        <span v-if="showTarget">充后约 {{ targetSoc }}%</span>
      </div>
      <div class="battery-bar">
        <div class="battery-fill current" :style="{ width: `${soc}%` }" />
        <div
          v-if="showTarget && targetSoc > soc"
          class="battery-fill target"
          :style="{ left: `${soc}%`, width: `${targetSoc - soc}%` }"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import CarIcon from './CarIcon.vue'
import { socPercent } from '../../utils/charging'

const props = defineProps({
  carId: { type: String, default: '' },
  capacity: { type: Number, default: 0 },
  remaining: { type: Number, default: null },
  chargeAmount: { type: Number, default: 0 },
})

const displayRemaining = computed(() => props.remaining ?? props.capacity ?? 0)
const soc = computed(() => socPercent(props.capacity, displayRemaining.value))
const targetSoc = computed(() => {
  const after = Math.min(props.capacity, displayRemaining.value + (props.chargeAmount || 0))
  return socPercent(props.capacity, after)
})
const showTarget = computed(() => props.chargeAmount > 0)
</script>

<style scoped>
.vehicle-card {
  text-align: center; padding: 32px 24px;
  background: linear-gradient(180deg, #eef2ff 0%, #fff 60%);
  border-radius: 20px; border: 2px solid #c7d2fe;
}
.vehicle-info h3 { font-size: 1.4rem; color: var(--primary-dark); margin: 16px 0 12px; }
.stats { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; text-align: center; }
.stat p { color: var(--text-muted); font-size: 0.8rem; margin-bottom: 4px; }
.value { font-size: 1.6rem; font-weight: 800; color: var(--primary); }
.value.remaining { color: #22c55e; }
.value small { font-size: 0.85rem; font-weight: 500; }
.battery-wrap { margin-top: 20px; }
.battery-labels {
  display: flex; justify-content: space-between;
  font-size: 0.75rem; color: var(--text-muted); margin-bottom: 6px;
}
.battery-bar {
  position: relative; height: 10px; background: #e2e8f0;
  border-radius: 5px; overflow: hidden;
}
.battery-fill {
  position: absolute; top: 0; height: 100%; border-radius: 5px;
  transition: width 0.4s ease, left 0.4s ease;
}
.battery-fill.current { left: 0; background: linear-gradient(90deg, #22c55e, #4ade80); z-index: 2; }
.battery-fill.target { background: linear-gradient(90deg, #93c5fd, #3b82f6); z-index: 1; }
</style>
