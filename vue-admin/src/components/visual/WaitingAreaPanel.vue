<template>
  <div class="waiting-panel">
    <div class="waiting-header">
      <div class="waiting-icon">
        <svg viewBox="0 0 48 48" width="40" height="40">
          <rect x="4" y="8" width="40" height="32" rx="4" fill="#dbeafe" stroke="#3b82f6" stroke-width="2" stroke-dasharray="4 2" />
          <text x="24" y="28" text-anchor="middle" fill="#1e40af" font-size="10" font-weight="bold">等候区</text>
        </svg>
      </div>
      <div>
        <h3>{{ title }}</h3>
        <p class="capacity-hint">{{ cars.length }} / {{ capacity }} 车位</p>
      </div>
      <el-progress
        :percentage="Math.min(100, Math.round((cars.length / capacity) * 100))"
        :color="progressColor"
        style="flex:1; max-width:200px; margin-left:auto"
      />
    </div>

    <div class="waiting-grid">
      <div
        v-for="slot in capacity"
        :key="slot"
        class="waiting-slot"
        :class="{ filled: cars[slot - 1] }"
      >
        <CarIcon
          v-if="cars[slot - 1]"
          :label="cars[slot - 1].queue_num"
          is-waiting
          size="sm"
        />
        <span v-else class="empty-label">—</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import CarIcon from './CarIcon.vue'

const props = defineProps({
  title: { type: String, default: '等候区' },
  cars: { type: Array, default: () => [] },
  capacity: { type: Number, default: 6 },
})

const progressColor = computed(() => {
  const ratio = props.cars.length / props.capacity
  if (ratio >= 0.9) return '#ef4444'
  if (ratio >= 0.6) return '#f59e0b'
  return '#22c55e'
})
</script>

<style scoped>
.waiting-panel {
  background: linear-gradient(135deg, #eff6ff 0%, #f0fdf4 100%);
  border: 2px solid #bfdbfe;
  border-radius: 16px;
  padding: 20px;
}
.waiting-header {
  display: flex; align-items: center; gap: 16px; margin-bottom: 16px;
}
.waiting-header h3 { font-size: 1rem; color: var(--primary-dark); }
.capacity-hint { font-size: 0.85rem; color: var(--text-muted); }

.waiting-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(90px, 1fr));
  gap: 12px;
}
.waiting-slot {
  min-height: 80px;
  border: 2px dashed #93c5fd;
  border-radius: 12px;
  display: flex; align-items: center; justify-content: center;
  background: rgba(255,255,255,0.6);
  transition: all 0.3s ease;
}
.waiting-slot.filled {
  border-style: solid; border-color: #4ade80;
  background: #fff;
  animation: fadeIn 0.4s ease;
}
.empty-label { color: #cbd5e1; font-size: 1.2rem; }

@keyframes fadeIn {
  from { opacity: 0; transform: scale(0.9); }
  to { opacity: 1; transform: scale(1); }
}
</style>
