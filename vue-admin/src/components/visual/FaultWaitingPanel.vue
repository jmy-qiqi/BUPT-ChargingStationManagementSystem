<template>
  <div class="fault-panel" :class="{ active: cars.length > 0 }">
    <div class="fault-header">
      <div class="fault-icon">
        <svg viewBox="0 0 48 48" width="40" height="40">
          <rect x="4" y="8" width="40" height="32" rx="4" fill="#fee2e2" stroke="#ef4444" stroke-width="2" stroke-dasharray="4 2" />
          <text x="24" y="28" text-anchor="middle" fill="#b91c1c" font-size="8" font-weight="bold">故障区</text>
        </svg>
      </div>
      <div>
        <h3>{{ title }}</h3>
        <p class="capacity-hint">{{ cars.length }} 辆待重调度 · 优先于普通等候区</p>
      </div>
      <el-tag v-if="cars.length" type="danger" effect="dark" class="pulse-tag">重调度中</el-tag>
    </div>

    <div v-if="!cars.length" class="empty-hint">暂无故障等待车辆</div>
    <div v-else class="fault-grid">
      <div
        v-for="(car, i) in cars"
        :key="car.queue_num || i"
        class="fault-slot"
      >
        <span class="pos-badge">#{{ car.position || i + 1 }}</span>
        <CarIcon :label="car.queue_num" is-fault size="sm" />
        <span class="car-plate">{{ car.car_id }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import CarIcon from './CarIcon.vue'

defineProps({
  title: { type: String, default: '故障等待区' },
  cars: { type: Array, default: () => [] },
})
</script>

<style scoped>
.fault-panel {
  background: linear-gradient(135deg, #fef2f2 0%, #fff7ed 100%);
  border: 2px dashed #fca5a5;
  border-radius: 16px;
  padding: 20px;
  transition: all 0.35s ease;
}
.fault-panel.active {
  border-style: solid;
  border-color: #ef4444;
  animation: fault-glow 2.5s ease-in-out infinite;
}
@keyframes fault-glow {
  0%, 100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.1); }
  50% { box-shadow: 0 0 24px 6px rgba(239, 68, 68, 0.2); }
}
.fault-header {
  display: flex; align-items: center; gap: 16px; margin-bottom: 16px; flex-wrap: wrap;
}
.fault-header h3 { font-size: 1rem; color: #b91c1c; }
.capacity-hint { font-size: 0.85rem; color: #9a3412; }
.pulse-tag { animation: tag-pulse 1.5s ease-in-out infinite; }
@keyframes tag-pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.65; } }
.empty-hint { text-align: center; color: #94a3b8; font-size: 0.9rem; padding: 12px; }
.fault-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(100px, 1fr));
  gap: 12px;
}
.fault-slot {
  position: relative;
  min-height: 96px;
  border: 2px dashed #f87171;
  border-radius: 12px;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 4px;
  background: rgba(255,255,255,0.7);
  animation: slot-enter 0.5s ease;
}
@keyframes slot-enter {
  from { opacity: 0; transform: scale(0.9) translateY(6px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}
.pos-badge {
  position: absolute; top: 4px; left: 6px;
  font-size: 0.65rem; color: #991b1b; font-weight: 700;
}
.car-plate { font-size: 0.65rem; color: #64748b; }
</style>
