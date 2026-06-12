<template>
  <div class="page-container">
    <div v-if="!adminStore.isLoggedIn()" class="card">
      <el-empty description="请先登录">
        <el-button class="btn-primary" @click="$router.push('/login')">去登录</el-button>
      </el-empty>
    </div>

    <div v-else class="card slide-up">
      <h2 class="card-title">系统管理</h2>
      <p class="card-subtitle">虚拟时间加速、充电站参数配置与系统时钟</p>
      <div class="divider" />

      <div class="time-panel">
        <div class="clock-display">
          <svg viewBox="0 0 100 100" width="80" height="80">
            <circle cx="50" cy="50" r="45" fill="#eef2ff" stroke="#3b82f6" stroke-width="3" />
            <line x1="50" y1="50" x2="50" y2="25" stroke="#1e40af" stroke-width="3" stroke-linecap="round" />
            <line x1="50" y1="50" x2="65" y2="50" stroke="#3b82f6" stroke-width="2" stroke-linecap="round" />
            <circle cx="50" cy="50" r="3" fill="#1e40af" />
          </svg>
          <div>
            <p class="clock-label">系统虚拟时间</p>
            <p class="clock-value">{{ sysTime || '点击获取' }}</p>
          </div>
        </div>
        <el-button @click="getTime">刷新时间</el-button>
      </div>

      <div class="config-panel">
        <h3 class="section-title">充电站参数（运行时可调，立即生效）</h3>
        <div class="config-grid readonly">
          <div><span class="cfg-label">快充桩数</span><strong>{{ sysConfigStore.fastPileNum }}</strong></div>
          <div><span class="cfg-label">慢充桩数</span><strong>{{ sysConfigStore.slowPileNum }}</strong></div>
        </div>
        <p class="cfg-hint">快充/慢充桩数量需修改后端 config.py 并重启服务</p>

        <el-form label-position="top" class="edit-form">
          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item :label="`等候区容量 N（当前 ${sysConfigStore.waitingAreaSize}）`">
                <el-input-number v-model="waitingN" :min="1" :max="30" :step="1" style="width:100%" />
              </el-form-item>
              <el-button class="btn-primary" @click="saveWaitingArea">保存等候区容量</el-button>
            </el-col>
            <el-col :span="12">
              <el-form-item :label="`充电队列长度 M（当前 ${sysConfigStore.chargingQueueLen}）`">
                <el-input-number v-model="queueM" :min="1" :max="10" :step="1" style="width:100%" />
              </el-form-item>
              <el-button class="btn-primary" @click="saveQueueLen">保存队列长度</el-button>
            </el-col>
          </el-row>
        </el-form>
        <p class="cfg-hint">
          修改后「充电站总览」等候区车位格与用户端排队可视化将同步更新。
          若当前已有车辆排队，新容量不能小于现有车辆数。
        </p>
      </div>

      <el-form label-position="top" style="margin-top:32px">
        <el-form-item :label="`时间倍率 (${rate}x) — 加速后可快速测试充电流程`">
          <el-slider v-model="rate" :min="1" :max="500" :step="1" show-input @change="accelerate" />
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { post } from '../api/request'
import { useAdminStore } from '../stores/admin'
import { useSysConfigStore } from '../stores/sysConfig'

const adminStore = useAdminStore()
const sysConfigStore = useSysConfigStore()
const rate = ref(1)
const sysTime = ref('')
const waitingN = ref(6)
const queueM = ref(2)

async function accelerate() {
  const data = await post('/system/accelerate', { rate: rate.value })
  if (data.code === 1) ElMessage.success(`时间倍率已设为 ${rate.value}x`)
}

async function getTime() {
  const data = await post('/getTime')
  sysTime.value = data.code === 1 ? data.data.time : data.message
}

async function loadConfig() {
  await sysConfigStore.load()
  waitingN.value = sysConfigStore.waitingAreaSize
  queueM.value = sysConfigStore.chargingQueueLen
}

async function saveWaitingArea() {
  const data = await post('/admin/setWaitingArea', { waiting_area_size: waitingN.value }, adminStore.token)
  if (data.code === 1) {
    ElMessage.success(data.message)
    await loadConfig()
  } else {
    ElMessage.error(data.message)
  }
}

async function saveQueueLen() {
  const data = await post('/admin/setChargingQueueLen', { charging_queue_len: queueM.value }, adminStore.token)
  if (data.code === 1) {
    ElMessage.success(data.message)
    await loadConfig()
  } else {
    ElMessage.error(data.message)
  }
}

onMounted(() => { getTime(); loadConfig() })
</script>

<style scoped>
.time-panel {
  display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 16px;
  padding: 24px; background: linear-gradient(135deg, #eef2ff, #f0f9ff); border-radius: 16px;
}
.clock-display { display: flex; align-items: center; gap: 20px; }
.clock-label { font-size: 0.85rem; color: var(--text-muted); }
.clock-value { font-size: 1.3rem; font-weight: 700; font-family: monospace; color: var(--primary-dark); }
.config-panel { margin-top: 24px; padding: 20px; background: #f8fafc; border-radius: 12px; }
.section-title { font-size: 0.95rem; margin-bottom: 12px; color: var(--text-muted); }
.config-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 12px; }
.config-grid.readonly { margin-bottom: 8px; }
.cfg-label { display: block; font-size: 0.75rem; color: var(--text-muted); margin-bottom: 4px; }
.cfg-hint { margin-top: 12px; font-size: 0.85rem; color: var(--text-muted); }
.edit-form { margin-top: 16px; }
</style>
