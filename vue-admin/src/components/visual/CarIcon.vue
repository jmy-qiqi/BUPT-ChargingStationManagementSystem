<template>
  <div class="car-icon" :class="[size, stateClass]">
    <svg viewBox="0 0 64 36" xmlns="http://www.w3.org/2000/svg">
      <rect x="4" y="14" width="56" height="16" rx="6" :fill="bodyColor" />
      <path d="M14 14 L20 6 H44 L50 14 Z" :fill="bodyColor" />
      <circle cx="18" cy="30" r="5" fill="#334155" />
      <circle cx="46" cy="30" r="5" fill="#334155" />
      <circle cx="18" cy="30" r="2.5" fill="#94a3b8" />
      <circle cx="46" cy="30" r="2.5" fill="#94a3b8" />
      <g v-if="isCharging" class="plug-group">
        <rect x="52" y="10" width="4" height="10" rx="1" fill="#fbbf24" />
        <rect x="56" y="12" width="4" height="6" rx="1" fill="#f59e0b" />
      </g>
    </svg>
    <span v-if="label" class="car-label">{{ label }}</span>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  label: { type: String, default: '' },
  isCharging: { type: Boolean, default: false },
  isWaiting: { type: Boolean, default: false },
  isFault: { type: Boolean, default: false },
  size: { type: String, default: 'md' },
})

const stateClass = computed(() => {
  if (props.isFault) return 'fault'
  if (props.isCharging) return 'charging'
  if (props.isWaiting) return 'waiting'
  return ''
})

const bodyColor = computed(() => {
  if (props.isFault) return '#dc2626'
  if (props.isCharging) return '#16a34a'
  if (props.isWaiting) return '#d97706'
  return '#94a3b8'
})
</script>

<style scoped>
.car-icon {
  display: flex; flex-direction: column; align-items: center; gap: 4px;
  transition: transform 0.35s ease;
}
.car-icon:hover { transform: translateY(-2px); }
.car-icon.charging svg { filter: drop-shadow(0 0 8px rgba(22, 163, 74, 0.55)); }
.car-icon.waiting svg { filter: drop-shadow(0 0 4px rgba(217, 119, 6, 0.35)); }
.car-icon svg { width: 56px; height: auto; display: block; }
.car-icon.sm svg { width: 44px; }
.car-icon.lg svg { width: 72px; }
.plug-group { animation: pulse 1.2s ease-in-out infinite; }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
.car-label {
  font-size: 0.75rem; font-weight: 700;
  padding: 2px 8px; border-radius: 6px;
}
.charging .car-label { color: #166534; background: #dcfce7; border: 1px solid #86efac; }
.waiting .car-label { color: #92400e; background: #fef3c7; border: 1px solid #fcd34d; }
.fault svg { filter: drop-shadow(0 0 8px rgba(220, 38, 38, 0.5)); }
.fault { animation: fault-blink 2s ease-in-out infinite; }
@keyframes fault-blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.7; } }
.fault .car-label { color: #991b1b; background: #fecaca; border: 1px solid #ef4444; }
</style>
