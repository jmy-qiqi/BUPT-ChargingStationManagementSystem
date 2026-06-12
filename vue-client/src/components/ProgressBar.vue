<template>
  <div v-if="show" class="progress-section slide-up">
    <h3 class="progress-title">充电服务进度</h3>
    <div class="progress-steps">
      <div
        v-for="(step, i) in steps"
        :key="step"
        class="step"
        :class="{ done: i < current, active: i === current, pending: i > current }"
      >
        <div class="step-icon">
          <span v-if="i < current">✓</span>
          <span v-else-if="i === current" class="pulse">●</span>
          <span v-else>○</span>
        </div>
        <span class="step-label">{{ step }}</span>
        <div v-if="i < steps.length - 1" class="step-line" :class="{ filled: i < current }" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { STAGES } from '../utils/helpers'

const props = defineProps({ stage: String })

const steps = ['用户认证', '提交充电需求', '等待服务', '充电过程', '结算支付']

const stageIndex = {
  [STAGES.SUBMIT]: 1,
  [STAGES.WAIT]: 2,
  [STAGES.CHANGE_MODE]: 2,
  [STAGES.CHANGE_AMOUNT]: 2,
  [STAGES.CANCEL_WAIT]: 2,
  [STAGES.WAIT_FOR_CHARGE]: 3,
  [STAGES.CANCEL_WAIT_FOR_CHARGE]: 3,
  [STAGES.ALLOW_CHARGE]: 3,
  [STAGES.CANCEL_ALLOW_CHARGE]: 3,
  [STAGES.CHARGE]: 3,
  [STAGES.CANCEL_CHARGE]: 3,
  [STAGES.PAY]: 4,
}

const show = computed(() =>
  props.stage !== STAGES.LOGIN && props.stage !== STAGES.REGISTER
)

const current = computed(() => {
  if (props.stage === STAGES.SUBMIT) return 1
  return stageIndex[props.stage] ?? 0
})
</script>

<style scoped>
.progress-section {
  background: var(--card-bg);
  border-radius: var(--radius);
  padding: 24px;
  margin-bottom: 24px;
  box-shadow: var(--shadow);
}

.progress-title {
  color: var(--primary-dark);
  margin-bottom: 20px;
  font-size: 1.1rem;
}

.progress-steps {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  position: relative;
}

.step {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  position: relative;
}

.step-icon {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  margin-bottom: 8px;
  transition: var(--transition);
}

.step.done .step-icon {
  background: #51cf66;
  color: #fff;
}

.step.active .step-icon {
  background: var(--primary);
  color: #fff;
  box-shadow: 0 0 0 4px rgba(59, 91, 219, 0.3);
}

.step.pending .step-icon {
  background: #e9ecef;
  color: #adb5bd;
}

.pulse { animation: pulse 1.5s infinite; }

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.step-label {
  font-size: 0.8rem;
  color: var(--text-muted);
  text-align: center;
}

.step.active .step-label {
  color: var(--primary);
  font-weight: 600;
}

.step-line {
  position: absolute;
  top: 18px;
  left: calc(50% + 20px);
  width: calc(100% - 40px);
  height: 3px;
  background: #e9ecef;
  z-index: -1;
}

.step-line.filled { background: #51cf66; }
</style>
