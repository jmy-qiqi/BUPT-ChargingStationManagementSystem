<template>
  <div class="page-container wide">
    <div v-if="!adminStore.isLoggedIn()" class="card">
      <el-empty description="请先登录">
        <el-button class="btn-primary" @click="$router.push('/login')">去登录</el-button>
      </el-empty>
    </div>

    <template v-else>
      <div class="card slide-up station-page">
        <div class="page-head">
          <div>
            <h2 class="card-title">充电站总览</h2>
            <p class="card-subtitle">实时可视化展示充电区与等候区状态（等候区容量 N 可在「系统管理」中修改）</p>
          </div>
          <div class="sys-time-badge">
            <el-icon><Clock /></el-icon>
            {{ overview.system_time || '—' }}
          </div>
        </div>
        <div class="divider" />

        <!-- 充电区 -->
        <section class="zone charging-zone">
          <div class="zone-label">
            <el-icon><Lightning /></el-icon>
            <span>充电区</span>
            <el-tag size="small" type="warning">快充 {{ overview.fast_pile_count }} 桩</el-tag>
            <el-tag size="small" type="success">慢充 {{ overview.slow_pile_count }} 桩</el-tag>
          </div>
          <div class="arrow-hint">↑ 叫号进入</div>
          <div class="piles-row">
            <ChargingPileUnit
              v-for="(pile, i) in overview.fast_piles"
              :key="pile.pile_id"
              :pile="pile"
              :label="fastLabels[i]"
              :max-slots="overview.queue_slot_len"
            />
          </div>
          <div class="piles-row slow-row">
            <ChargingPileUnit
              v-for="(pile, i) in overview.slow_piles"
              :key="pile.pile_id"
              :pile="pile"
              :label="slowLabels[i]"
              :max-slots="overview.queue_slot_len"
            />
          </div>
        </section>

        <!-- 等候区 -->
        <section class="zone waiting-zone">
          <div class="zone-label">
            <el-icon><Place /></el-icon>
            <span>等候区</span>
            <el-tag size="small">总容量 N = {{ overview.waiting_capacity }} 车位</el-tag>
            <el-tag size="small" type="info">{{ waitingTotal }} 辆等候中</el-tag>
          </div>
          <div class="waiting-panels">
            <WaitingAreaPanel
              title="等候区（快充 + 慢充合计）"
              :cars="waitingAllCars"
              :capacity="overview.waiting_capacity"
            />
          </div>
        </section>

        <!-- 故障等待区 -->
        <section class="zone fault-zone" :class="{ active: faultTotal > 0 }">
          <div class="zone-label">
            <el-icon><Warning /></el-icon>
            <span>故障等待区</span>
            <el-tag v-if="faultTotal" size="small" type="danger" effect="dark">{{ faultTotal }} 辆待重调度</el-tag>
            <el-tag v-if="overview.fault_dispatch_mode" size="small" type="info">模式：{{ overview.fault_dispatch_mode }}</el-tag>
          </div>
          <p v-if="faultTotal" class="fault-hint">普通等候区叫号已暂停，故障车辆优先安置到正常充电桩</p>
          <div class="waiting-panels">
            <FaultWaitingPanel title="快充故障等待" :cars="overview.fault_waiting_fast || []" />
            <FaultWaitingPanel title="慢充故障等待" :cars="overview.fault_waiting_slow || []" />
          </div>
        </section>

        <!-- 详细数据表 -->
        <section class="detail-section">
          <h3>车辆详细列表</h3>
          <div class="divider" />
          <el-table :data="overview.state_list" stripe style="width:100%">
            <el-table-column prop="queue_num" label="排队号" width="90" />
            <el-table-column prop="user_id" label="用户ID" width="80" />
            <el-table-column prop="car_id" label="车牌号" width="120" />
            <el-table-column prop="car_capacity" label="电池容量(度)" width="120" />
            <el-table-column prop="request_amount" label="请求充电量(度)" width="130" />
            <el-table-column label="充电模式" width="90">
              <template #default="{ row }">{{ row.request_mode === 'F' ? '快充' : '慢充' }}</template>
            </el-table-column>
            <el-table-column prop="car_state" label="状态" width="140">
              <template #default="{ row }">
                <el-tag
                  :type="row.car_state === '故障等候重调度' ? 'danger' : row.car_state === '正在充电' ? 'success' : 'info'"
                  size="small"
                  :class="{ 'fault-state-tag': row.car_state === '故障等候重调度' }"
                >
                  {{ row.car_state }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="pile_id" label="充电桩" width="120">
              <template #default="{ row }">{{ row.pile_id ? pileIdToLabel(row.pile_id) : '—' }}</template>
            </el-table-column>
            <el-table-column prop="wait_time" label="排队时长(h)" width="110" />
          </el-table>
          <el-empty v-if="!overview.state_list?.length" description="当前无排队或充电车辆" />
        </section>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { Clock, Lightning, Place, Warning } from '@element-plus/icons-vue'
import { post } from '../api/request'
import { useAdminStore } from '../stores/admin'
import ChargingPileUnit from '../components/visual/ChargingPileUnit.vue'
import WaitingAreaPanel from '../components/visual/WaitingAreaPanel.vue'
import FaultWaitingPanel from '../components/visual/FaultWaitingPanel.vue'
import { pileIdToLabel } from '../utils/helpers'

const adminStore = useAdminStore()
const overview = ref({
  system_time: '',
  fast_piles: [],
  slow_piles: [],
  waiting_fast: [],
  waiting_slow: [],
  fault_waiting_fast: [],
  fault_waiting_slow: [],
  fault_dispatch_mode: 'priority',
  state_list: [],
  fast_pile_count: 2,
  slow_pile_count: 3,
  waiting_capacity: 6,
  queue_slot_len: 2,
})
let timer = null

const fastLabels = computed(() => {
  const n = overview.value.fast_piles?.length || 0
  return Array.from({ length: n }, (_, i) => `快充桩 ${String.fromCharCode(65 + i)}`)
})
const slowLabels = computed(() => {
  const n = overview.value.slow_piles?.length || 0
  const fastCount = overview.value.fast_pile_count || 0
  return Array.from({ length: n }, (_, i) => `慢充桩 ${String.fromCharCode(65 + fastCount + i)}`)
})

const waitingTotal = computed(() => (
  (overview.value.waiting_fast?.length || 0) + (overview.value.waiting_slow?.length || 0)
))

const faultTotal = computed(() => (
  (overview.value.fault_waiting_fast?.length || 0) + (overview.value.fault_waiting_slow?.length || 0)
))

const waitingAllCars = computed(() => {
  const all = [
    ...(overview.value.waiting_fast || []),
    ...(overview.value.waiting_slow || []),
  ]
  return all.sort((a, b) => (a.position || 0) - (b.position || 0))
})

async function load() {
  const data = await post('/admin/queryStationOverview', {}, adminStore.token)
  if (data.code === 1) overview.value = data.data
}

onMounted(() => { load(); timer = setInterval(load, 3000) })
onUnmounted(() => clearInterval(timer))
</script>

<style scoped>
.station-page { max-width: 1280px; }
.page-head { display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 12px; }
.sys-time-badge {
  display: flex; align-items: center; gap: 6px;
  padding: 8px 16px; background: #eef2ff; border-radius: 10px;
  font-family: monospace; font-size: 0.9rem; color: var(--primary-dark);
}
.zone { margin-bottom: 32px; }
.zone-label {
  display: flex; align-items: center; gap: 10px;
  font-size: 1.1rem; font-weight: 700; color: var(--primary-dark);
  margin-bottom: 12px;
}
.charging-zone {
  background: linear-gradient(180deg, #f0f9ff 0%, #fff 100%);
  border: 2px solid #bae6fd;
  border-radius: 20px;
  padding: 24px;
}
.waiting-zone {
  background: linear-gradient(180deg, #f0fdf4 0%, #fff 100%);
  border: 2px solid #bbf7d0;
  border-radius: 20px;
  padding: 24px;
}
.arrow-hint { text-align: center; color: #3b82f6; font-size: 0.85rem; margin-bottom: 12px; }
.piles-row {
  display: flex; flex-wrap: wrap; gap: 16px; justify-content: center;
  margin-bottom: 16px;
}
.slow-row { margin-bottom: 0; }
.waiting-panels { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 20px; }
.detail-section { margin-top: 32px; }
.detail-section h3 { font-size: 1.1rem; color: var(--primary-dark); margin-bottom: 4px; }
.fault-zone {
  background: linear-gradient(180deg, #fef2f2 0%, #fff 100%);
  border: 2px dashed #fca5a5;
  border-radius: 20px;
  padding: 24px;
  margin-bottom: 32px;
}
.fault-zone.active {
  border-style: solid;
  border-color: #ef4444;
  animation: fault-zone-pulse 3s ease-in-out infinite;
}
@keyframes fault-zone-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(239,68,68,0.08); }
  50% { box-shadow: 0 4px 24px rgba(239,68,68,0.15); }
}
.fault-hint { color: #b91c1c; font-size: 0.85rem; margin: -4px 0 12px 0; }
:deep(.fault-state-tag) { animation: tag-blink 1.5s ease-in-out infinite; }
@keyframes tag-blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.6; } }
</style>
