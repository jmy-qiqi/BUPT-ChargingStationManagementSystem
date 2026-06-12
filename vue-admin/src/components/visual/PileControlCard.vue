<template>
  <div class="control-card" :class="stateClass">
    <div class="card-glow" />

    <div class="card-top">
      <div class="pile-visual">
        <svg viewBox="0 0 80 120" width="64" height="96">
          <rect x="20" y="10" width="40" height="70" rx="6" :fill="iconColor" stroke="#1e293b" stroke-width="2" />
          <rect x="28" y="22" width="24" height="14" rx="3" fill="#fff" opacity="0.9" />
          <path v-if="pile.charge_mode === 'F'" d="M36 28 L44 28 L40 34 Z" fill="#fbbf24" />
          <circle cx="40" cy="88" r="8" fill="#475569" />
          <rect x="36" y="96" width="8" height="16" rx="2" fill="#64748b" />
        </svg>
        <div class="power-ring" :class="{ active: pile.workingState === '使用中' }" />
      </div>
      <div class="card-info">
        <h3>{{ label }}</h3>
        <el-tag :type="tagType" effect="dark" size="large">{{ pile.workingState }}</el-tag>
        <p class="mode-text">{{ pile.charge_mode === 'F' ? '快充 30度/h' : '慢充 10度/h' }}</p>
      </div>
    </div>

    <div class="metrics">
      <div class="metric"><span class="m-val">{{ pile.totalChargeNum }}</span><span class="m-lbl">充电次数</span></div>
      <div class="metric"><span class="m-val">{{ pile.totalChargeTime?.toFixed?.(1) ?? pile.totalChargeTime }}</span><span class="m-lbl">时长(h)</span></div>
      <div class="metric"><span class="m-val">{{ pile.totalCapacity?.toFixed?.(1) ?? pile.totalCapacity }}</span><span class="m-lbl">电量(度)</span></div>
    </div>

    <div class="actions">
      <el-button v-if="pile.workingState === '关闭'" type="success" round @click="$emit('action', 'powerOn')">
        <el-icon><VideoPlay /></el-icon> 开启
      </el-button>
      <template v-if="pile.workingState === '空闲'">
        <el-button round @click="$emit('action', 'powerOff')"><el-icon><VideoPause /></el-icon> 关闭</el-button>
        <el-button type="danger" round @click="$emit('action', 'crash')"><el-icon><Warning /></el-icon> 损坏</el-button>
      </template>
      <el-button v-if="pile.workingState === '损坏'" type="primary" round @click="$emit('action', 'powerOn')">
        <el-icon><Tools /></el-icon> 修复
      </el-button>
      <el-button v-if="pile.workingState === '使用中'" type="danger" round @click="$emit('action', 'crash')">
        <el-icon><Warning /></el-icon> 模拟故障
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { VideoPlay, VideoPause, Warning, Tools } from '@element-plus/icons-vue'

const props = defineProps({
  pile: { type: Object, required: true },
  label: { type: String, default: '' },
})

defineEmits(['action'])

const stateClass = computed(() => {
  const map = { '空闲': 'free', '使用中': 'using', '损坏': 'damage', '关闭': 'off' }
  return map[props.pile.workingState] || 'free'
})

const tagType = computed(() => {
  const map = { '空闲': 'success', '使用中': '', '损坏': 'danger', '关闭': 'info' }
  return map[props.pile.workingState] ?? 'info'
})

const iconColor = computed(() => {
  const map = { free: '#22c55e', using: '#3b82f6', damage: '#ef4444', off: '#94a3b8' }
  return map[stateClass.value]
})
</script>

<style scoped>
.control-card {
  position: relative;
  background: #fff;
  border-radius: 20px;
  padding: 24px;
  border: 2px solid #e2e8f0;
  overflow: hidden;
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
}
.control-card:hover { transform: translateY(-4px); box-shadow: 0 16px 40px rgba(30,58,138,0.12); }
.control-card.using { border-color: #93c5fd; }
.control-card.damage { border-color: #fca5a5; }
.control-card.off { opacity: 0.7; }

.card-glow {
  position: absolute; top: -40px; right: -40px;
  width: 120px; height: 120px; border-radius: 50%;
  background: radial-gradient(circle, rgba(59,130,246,0.12), transparent);
  pointer-events: none;
}
.control-card.using .card-glow {
  animation: glow 2s ease-in-out infinite;
}
@keyframes glow {
  0%, 100% { opacity: 0.5; transform: scale(1); }
  50% { opacity: 1; transform: scale(1.2); }
}

.card-top { display: flex; gap: 16px; margin-bottom: 20px; }
.pile-visual { position: relative; }
.power-ring {
  position: absolute; bottom: 8px; left: 50%; transform: translateX(-50%);
  width: 40px; height: 4px; border-radius: 2px; background: #e2e8f0;
}
.power-ring.active {
  background: linear-gradient(90deg, #3b82f6, #60a5fa, #3b82f6);
  background-size: 200% 100%;
  animation: flow 1.5s linear infinite;
}
@keyframes flow {
  0% { background-position: 100% 0; }
  100% { background-position: -100% 0; }
}

.card-info h3 { font-size: 1.1rem; margin-bottom: 8px; color: var(--primary-dark); }
.mode-text { font-size: 0.8rem; color: var(--text-muted); margin-top: 6px; }

.metrics {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px;
  margin-bottom: 20px; padding: 12px; background: #f8fafc; border-radius: 12px;
}
.metric { text-align: center; }
.m-val { display: block; font-size: 1.1rem; font-weight: 700; color: var(--primary); }
.m-lbl { font-size: 0.7rem; color: var(--text-muted); }

.actions { display: flex; flex-wrap: wrap; gap: 8px; }
</style>
