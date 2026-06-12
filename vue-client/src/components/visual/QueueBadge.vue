<template>
  <div class="queue-badge" :class="modeClass">
    <div class="badge-ring">
      <span class="badge-num">{{ queueNum || '—' }}</span>
    </div>
    <div class="badge-meta">
      <span class="badge-mode">{{ modeLabel }}</span>
      <span v-if="subtitle" class="badge-sub">{{ subtitle }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  queueNum: { type: String, default: '' },
  mode: { type: String, default: '快充' },
  subtitle: { type: String, default: '' },
})

const modeClass = computed(() => (props.mode === '快充' || props.queueNum?.startsWith('F') ? 'fast' : 'slow'))
const modeLabel = computed(() => props.mode || (props.queueNum?.startsWith('F') ? '快充' : '慢充'))
</script>

<style scoped>
.queue-badge {
  display: flex; align-items: center; gap: 20px;
  padding: 20px 24px; border-radius: 16px;
  background: linear-gradient(135deg, #eef2ff, #fff);
  border: 2px solid #c7d2fe;
}
.queue-badge.fast { border-color: #fcd34d; background: linear-gradient(135deg, #fef9c3, #fff); }
.queue-badge.slow { border-color: #86efac; background: linear-gradient(135deg, #dcfce7, #fff); }

.badge-ring {
  width: 80px; height: 80px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  background: var(--gradient);
  box-shadow: 0 4px 16px rgba(59,91,219,0.3);
  animation: pop 0.5s ease;
}
.queue-badge.fast .badge-ring { background: linear-gradient(135deg, #f59e0b, #fbbf24); }
.queue-badge.slow .badge-ring { background: linear-gradient(135deg, #22c55e, #4ade80); }

@keyframes pop {
  from { transform: scale(0.8); opacity: 0; }
  to { transform: scale(1); opacity: 1; }
}

.badge-num { font-size: 1.5rem; font-weight: 800; color: #fff; }
.badge-mode { display: block; font-size: 1.1rem; font-weight: 700; color: var(--primary-dark); }
.badge-sub { font-size: 0.85rem; color: var(--text-muted); }
</style>
