<template>
  <div class="charging-anim">
    <div class="pile-scene">
      <svg viewBox="0 0 120 160" width="100" height="130">
        <rect x="35" y="10" width="50" height="80" rx="8" fill="#3b82f6" stroke="#1e40af" stroke-width="2" />
        <rect x="45" y="24" width="30" height="16" rx="4" fill="#fff" opacity="0.9" />
        <path d="M55 30 L65 30 L60 38 Z" fill="#fbbf24" class="bolt" />
        <line x1="60" y1="90" x2="60" y2="70" stroke="#334155" stroke-width="3" />
        <circle cx="60" cy="100" r="10" fill="#475569" />
      </svg>
      <CarIcon :label="queueNum" is-charging size="lg" />
    </div>
    <div v-if="progress != null" class="energy-bar">
      <el-progress type="dashboard" :percentage="progress" :width="100" :color="colors" />
      <p>充电进行中...</p>
    </div>
  </div>
</template>

<script setup>
import CarIcon from './CarIcon.vue'

defineProps({
  queueNum: { type: String, default: '' },
  progress: { type: Number, default: null },
})

const colors = [
  { color: '#22c55e', percentage: 30 },
  { color: '#3b82f6', percentage: 70 },
  { color: '#8b5cf6', percentage: 100 },
]
</script>

<style scoped>
.charging-anim {
  display: flex; align-items: center; justify-content: center; gap: 32px;
  padding: 24px; background: linear-gradient(135deg, #eff6ff, #ecfdf5);
  border-radius: 16px; margin-bottom: 20px;
}
.pile-scene { display: flex; flex-direction: column; align-items: center; gap: 8px; }
.bolt { animation: flash 1s ease-in-out infinite; }
@keyframes flash { 0%,100%{opacity:1} 50%{opacity:0.3} }
.energy-bar { text-align: center; }
.energy-bar p { margin-top: 8px; color: var(--primary); font-weight: 600; font-size: 0.9rem; }
</style>
