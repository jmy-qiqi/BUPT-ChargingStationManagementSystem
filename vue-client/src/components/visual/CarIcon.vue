<template>
  <div class="car-icon" :class="[size, stateClass]">
    <svg viewBox="0 0 64 36" xmlns="http://www.w3.org/2000/svg">
      <rect x="4" y="14" width="56" height="16" rx="6" :fill="bodyColor" />
      <path d="M14 14 L20 6 H44 L50 14 Z" :fill="bodyColor" />
      <circle cx="18" cy="30" r="5" fill="#334155" />
      <circle cx="46" cy="30" r="5" fill="#334155" />
      <circle cx="18" cy="30" r="2" fill="#64748b" />
      <circle cx="46" cy="30" r="2" fill="#64748b" />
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
  highlight: { type: Boolean, default: false },
  size: { type: String, default: 'md' },
})

const stateClass = computed(() => {
  if (props.isFault && props.highlight) return 'mine-fault'
  if (props.isFault) return 'fault'
  if (props.highlight && props.isCharging) return 'mine-charging'
  if (props.highlight && props.isWaiting) return 'mine-waiting'
  if (props.isCharging) return 'charging'
  if (props.isWaiting) return 'waiting'
  return ''
})

const bodyColor = computed(() => {
  if (props.isFault) return '#dc2626'
  if (props.isCharging) return '#16a34a'
  if (props.isWaiting) return '#d97706'
  if (props.highlight) return '#2563eb'
  return '#94a3b8'
})
</script>

<style scoped>
.car-icon {
  display: flex; flex-direction: column; align-items: center; gap: 4px;
  transition: transform 0.35s ease;
}
.car-icon.charging svg { filter: drop-shadow(0 0 8px rgba(22, 163, 74, 0.55)); }
.car-icon.waiting svg { filter: drop-shadow(0 0 4px rgba(217, 119, 6, 0.35)); }
.car-icon.mine-charging { transform: scale(1.08); }
.car-icon.mine-waiting { transform: scale(1.06); }
.car-icon svg { width: 56px; display: block; }
.car-icon.sm svg { width: 40px; }
.car-icon.lg svg { width: 72px; }
.plug-group { animation: pulse 1.2s ease-in-out infinite; }
@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.45} }
.car-label {
  font-size: 0.7rem; font-weight: 700;
  padding: 2px 7px; border-radius: 6px;
}
.charging .car-label { color: #166534; background: #dcfce7; border: 1px solid #86efac; }
.waiting .car-label, .mine-waiting .car-label { color: #92400e; background: #fef3c7; border: 1px solid #fcd34d; }
.mine-charging .car-label { color: #1e40af; background: #dbeafe; border: 1px solid #93c5fd; }
.fault svg, .mine-fault svg { filter: drop-shadow(0 0 8px rgba(220, 38, 38, 0.5)); }
.fault, .mine-fault { animation: fault-blink 2s ease-in-out infinite; }
@keyframes fault-blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.75; } }
.fault .car-label, .mine-fault .car-label { color: #991b1b; background: #fecaca; border: 1px solid #ef4444; }
</style>
