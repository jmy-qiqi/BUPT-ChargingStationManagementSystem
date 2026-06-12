<template>
  <div class="page-container">
    <div v-if="!adminStore.isLoggedIn()" class="card">
      <el-empty description="请先登录">
        <el-button class="btn-primary" @click="$router.push('/login')">去登录</el-button>
      </el-empty>
    </div>

    <div v-else class="card slide-up">
      <h2 class="card-title">等候车辆详情</h2>
      <p class="card-subtitle">
        各充电桩排队队列与等候区车辆明细（等候区总容量 N = {{ sysConfig.waitingAreaSize }}，可在「系统管理」修改）
      </p>
      <div class="divider" />

      <el-tabs v-model="activeTab" type="border-card">
        <el-tab-pane v-for="(label, i) in labels" :key="i" :label="label" :name="String(i)">
          <div class="queue-section">
            <h4><el-icon><Cpu /></el-icon> 充电桩队列</h4>
            <el-table :data="getPileQueue(i)" stripe border size="small">
              <el-table-column prop="queue_num" label="排队号" width="80" />
              <el-table-column prop="user_id" label="用户ID" width="80" />
              <el-table-column prop="car_id" label="车牌号" />
              <el-table-column prop="car_capacity" label="电池容量(度)" width="120" />
              <el-table-column prop="request_amount" label="请求充电量(度)" width="130" />
              <el-table-column label="模式" width="80">
                <template #default="{ row }">{{ row.request_mode === 'F' ? '快充' : '慢充' }}</template>
              </el-table-column>
              <el-table-column prop="wait_time" label="排队时长(h)" width="110" />
            </el-table>
            <el-empty v-if="!getPileQueue(i).length" description="该桩暂无排队车辆" :image-size="60" />
          </div>

          <div class="queue-section">
            <h4><el-icon><Place /></el-icon> 等候区（全部）</h4>
            <el-table :data="waitingArea" stripe border size="small">
              <el-table-column prop="queue_num" label="排队号" width="80" />
              <el-table-column prop="user_id" label="用户ID" width="80" />
              <el-table-column prop="car_id" label="车牌号" />
              <el-table-column prop="car_capacity" label="电池容量(度)" width="120" />
              <el-table-column prop="request_amount" label="请求充电量(度)" width="130" />
              <el-table-column label="模式" width="80">
                <template #default="{ row }">{{ row.request_mode === 'F' ? '快充' : '慢充' }}</template>
              </el-table-column>
              <el-table-column prop="wait_time" label="排队时长(h)" width="110" />
            </el-table>
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { Cpu, Place } from '@element-plus/icons-vue'
import { post } from '../api/request'
import { useAdminStore } from '../stores/admin'
import { useSysConfigStore } from '../stores/sysConfig'

const adminStore = useAdminStore()
const sysConfig = useSysConfigStore()
const stateList = ref([])
const labels = ref([])
const activeTab = ref('0')
const pileIds = ref([])
let timer = null

const waitingArea = computed(() =>
  stateList.value.filter((r) => r.car_state === '处于等候区')
)

function getPileQueue(index) {
  const pid = pileIds.value[index]
  return stateList.value.filter((r) => r.pile_id === pid && r.car_state !== '处于等候区')
}

async function load() {
  labels.value = adminStore.pileLabels()
  pileIds.value = adminStore.pileList()
  const data = await post('/admin/queryQueueState', {}, adminStore.token)
  stateList.value = data.code === 1 ? data.data.state_list : []
}

onMounted(() => {
  sysConfig.load()
  load()
  timer = setInterval(async () => { await sysConfig.load(); await load() }, 3000)
})
onUnmounted(() => clearInterval(timer))
</script>

<style scoped>
.queue-section { margin-bottom: 28px; }
.queue-section h4 {
  display: flex; align-items: center; gap: 6px;
  font-size: 0.95rem; color: var(--primary-dark); margin-bottom: 12px;
}
</style>
