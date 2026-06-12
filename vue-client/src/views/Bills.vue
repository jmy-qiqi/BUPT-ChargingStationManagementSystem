<template>
  <div class="page-container wide">
    <div v-if="!store.isLoggedIn()" class="card">
      <el-empty description="请先登录">
        <el-button class="btn-primary" @click="$router.push('/auth')">去登录</el-button>
      </el-empty>
    </div>

    <div v-else class="card slide-up">
      <h2 class="card-title">充电详单</h2>
      <p class="card-subtitle">查看历史充电账单；充电过程中费用与「充电服务」页同步实时更新</p>
      <div class="divider" />

      <!-- 实时费用面板 -->
      <div v-if="liveBill" class="live-panel">
        <div class="live-head">
          <h3>
            <span class="live-dot" :class="{ on: isLive }" />
            {{ isLive ? '实时计费中' : '最近会话费用' }}
          </h3>
          <el-tag v-if="isLive" type="success" size="small" effect="dark">每 2 秒刷新</el-tag>
          <el-tag v-else-if="cachedHint" type="warning" size="small">本地缓存（后端重启前）</el-tag>
        </div>
        <BillDetail :bill="liveBill" show-pile />
        <p v-if="store.currentTime" class="live-time">当前时间：{{ store.currentTime }}</p>
      </div>

      <div class="filter-bar">
        <el-checkbox v-model="showAll" label="显示全部账单" />
        <el-date-picker v-if="!showAll" v-model="date" type="date" placeholder="选择日期" @change="loadBills" />
        <el-button @click="loadBills">刷新列表</el-button>
      </div>

      <el-empty v-if="!displayBills.length" description="暂无账单记录" style="margin-top:24px" />

      <el-table v-else :data="displayBills" stripe border highlight-current-row style="margin-top:20px" @row-click="onRowClick">
        <el-table-column prop="bill_id" label="详单编号" min-width="180" />
        <el-table-column prop="bill_date" label="详单日期" width="120" />
        <el-table-column label="充电桩" width="120">
          <template #default="{ row }">{{ sysConfig.pileIdToLabel(row.pile_id) }}</template>
        </el-table-column>
        <el-table-column prop="start_time" label="启动时间" min-width="160" />
        <el-table-column prop="end_time" label="停止时间" min-width="160" />
        <el-table-column prop="total_fee" label="总费用(元)" width="100">
          <template #default="{ row }">
            <span :class="{ 'zero-fee': isUnsettledRow(row) }">
              {{ round(row.total_fee) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.pay_state === 1 ? 'success' : 'warning'" size="small">
              {{ row.pay_state === 1 ? '已支付' : '未支付' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>

      <div v-if="displayDetail" class="detail-panel">
        <h3>详单详情</h3>
        <div class="divider" />
        <BillDetail :bill="displayDetail" show-full show-pile />
        <el-button v-if="displayDetail.pay_state === 0" class="btn-primary" size="large" style="width:100%;margin-top:20px" @click="payBill">
          确认支付 {{ round(displayDetail.total_fee) }} 元
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { post } from '../api/request'
import { useUserStore } from '../stores/user'
import { useSysConfigStore } from '../stores/sysConfig'
import { useLiveBill } from '../composables/useLiveBill'
import { useChargingApi } from '../composables/useChargingApi'
import BillDetail from '../components/charging/BillDetail.vue'

const store = useUserStore()
const sysConfig = useSysConfigStore()
const { liveBill, isLive, startPolling, stopPolling, clearCache, loadCache, getCachedBill } = useLiveBill()
const { getTime } = useChargingApi()
const showAll = ref(true)
const date = ref(new Date())
const bills = ref([])
const selectedId = ref(null)
const detail = ref(null)
const cachedHint = ref(false)
const round = (v) => Math.round(v * 100) / 100

function isUnsettledRow(row) {
  return row.total_fee === 0 && row.start_time === row.end_time
}

function mergeWithCache(row) {
  const cached = liveBill.value || getCachedBill()
  if (!cached || cached.bill_id !== row.bill_id) return row
  if (!isUnsettledRow(row) || cached.total_fee <= 0) return row
  return {
    ...row,
    total_fee: cached.total_fee,
    end_time: cached.end_time,
    _fromCache: true,
  }
}

const displayBills = computed(() => bills.value.map(mergeWithCache))

function mergeDetailWithCache(d) {
  if (!d) return null
  const cached = liveBill.value || getCachedBill()
  if (cached && cached.bill_id === d.bill_id && isUnsettledRow(d) && cached.total_fee > 0) {
    return cached
  }
  return d
}

const displayDetail = computed(() => mergeDetailWithCache(detail.value))

async function reconcileFromCache() {
  const cached = liveBill.value || getCachedBill()
  if (!cached?.bill_id || !cached.end_time || cached.total_fee <= 0) return false
  if (cached.start_time === cached.end_time && cached.total_fee <= 0) return false
  const data = await post('/user/reconcileBill', {
    car_id: store.car,
    bill_id: cached.bill_id,
    end_time: cached.end_time,
  }, store.token)
  return data.code === 1
}

async function reconcileRowIfNeeded(row) {
  if (!isUnsettledRow(row)) return
  const cached = liveBill.value || getCachedBill()
  if (cached?.bill_id === row.bill_id && cached.end_time && cached.total_fee > 0) {
    await post('/user/reconcileBill', {
      car_id: store.car,
      bill_id: row.bill_id,
      end_time: cached.end_time,
    }, store.token)
  }
}

async function loadBills() {
  await reconcileFromCache()
  const data = await post('/user/getTotalBill', {
    car_id: store.car,
    bill_date: showAll.value ? null : formatDate(date.value),
  }, store.token)
  if (data.code === 0) { ElMessage.error(data.message); return }
  bills.value = data.data?.bill_list || []
  // 对仍为 0 元的未结算行尝试用缓存补算
  for (const row of bills.value) {
    if (isUnsettledRow(row)) await reconcileRowIfNeeded(row)
  }
  if (bills.value.some(isUnsettledRow)) {
    const retry = await post('/user/getTotalBill', {
      car_id: store.car,
      bill_date: showAll.value ? null : formatDate(date.value),
    }, store.token)
    if (retry.code === 1) bills.value = retry.data?.bill_list || bills.value
  }
  if (bills.value.length) {
    selectedId.value = bills.value[0].bill_id
    loadDetail()
  } else {
    detail.value = null
  }
}

async function loadDetail() {
  if (!selectedId.value) return
  const row = bills.value.find(b => b.bill_id === selectedId.value)
  if (row) await reconcileRowIfNeeded(row)
  const data = await post('/user/getDetailBill', { bill_id: selectedId.value }, store.token)
  detail.value = data.code === 1 ? data.data : null
}

function onRowClick(row) {
  selectedId.value = row.bill_id
  loadDetail()
}

async function payBill() {
  const cached = liveBill.value || getCachedBill()
  const endTime = (cached?.bill_id === selectedId.value && cached?.end_time) ? cached.end_time : undefined
  if (displayDetail.value?.total_fee === 0 && endTime) {
    await reconcileFromCache()
    await loadDetail()
    if (detail.value?.total_fee === 0) {
      ElMessage.error('详单费用未结算，请刷新列表后重试')
      return
    }
  }
  const data = await post('/user/getPayBill', {
    bill_id: selectedId.value,
    end_time: endTime,
  }, store.token)
  if (data.code === 0) ElMessage.error(data.message)
  else {
    if (data.data?.remaining != null) { store.remaining = data.data.remaining; store.persist() }
    clearCache()
    ElMessage.success('支付成功')
    loadBills()
  }
}

function formatDate(d) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

let timeTimer = null

onMounted(async () => {
  await sysConfig.load()
  cachedHint.value = !!getCachedBill() && !isLive.value
  startPolling(2000)
  timeTimer = setInterval(getTime, 2000)
  loadBills()
})

onUnmounted(() => {
  stopPolling()
  if (timeTimer) clearInterval(timeTimer)
})

watch(showAll, loadBills)
watch(isLive, (v) => { if (v) cachedHint.value = false })
watch(liveBill, () => {
  if (liveBill.value && !isLive.value) cachedHint.value = true
})
</script>

<style scoped>
.filter-bar { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; }
.live-panel {
  margin-bottom: 24px; padding: 20px;
  background: linear-gradient(135deg, #f0fdf4, #ecfdf5);
  border: 2px solid #86efac; border-radius: 16px;
}
.live-panel:has(.live-dot.on) {
  animation: live-glow 2s ease-in-out infinite;
}
@keyframes live-glow {
  0%, 100% { box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.1); }
  50% { box-shadow: 0 0 16px 2px rgba(34, 197, 94, 0.2); }
}
.live-head { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
.live-head h3 { display: flex; align-items: center; gap: 8px; color: var(--primary-dark); margin: 0; }
.live-dot {
  width: 8px; height: 8px; border-radius: 50%; background: #94a3b8;
}
.live-dot.on { background: #22c55e; animation: dot-pulse 1.2s ease-in-out infinite; }
@keyframes dot-pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }
.live-time { margin-top: 12px; text-align: right; color: var(--text-muted); font-size: 0.85rem; }
.detail-panel { margin-top: 32px; padding-top: 24px; border-top: 2px solid #e2e8f0; }
.detail-panel h3 { color: var(--primary-dark); margin-bottom: 4px; }
.zero-fee { color: #d97706; font-weight: 600; }
</style>
