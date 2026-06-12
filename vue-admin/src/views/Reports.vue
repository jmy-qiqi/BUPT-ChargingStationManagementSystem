<template>
  <div class="page-container wide">
    <div v-if="!adminStore.isLoggedIn()" class="card">
      <el-empty description="请先登录">
        <el-button class="btn-primary" @click="$router.push('/login')">去登录</el-button>
      </el-empty>
    </div>

    <div v-else class="card slide-up">
      <h2 class="card-title">报表展示</h2>
      <p class="card-subtitle">按日 / 周 / 月统计各充电桩运营数据，支持导出详单 CSV</p>
      <div class="divider" />

      <el-row :gutter="16" style="margin-bottom:20px" align="middle">
        <el-col :span="5">
          <el-select v-model="period" style="width:100%">
            <el-option label="日" value="日" />
            <el-option label="周" value="周" />
            <el-option label="月" value="月" />
          </el-select>
        </el-col>
        <el-col :span="7">
          <el-date-picker v-model="startDate" type="date" placeholder="起始日期" style="width:100%" />
        </el-col>
        <el-col :span="12">
          <div class="export-bar">
            <el-date-picker v-model="exportDate" type="date" placeholder="详单导出日期" style="width:200px" />
            <el-button type="primary" :loading="exporting" @click="downloadBillCsv">
              <el-icon style="margin-right:4px"><Download /></el-icon>
              下载详单 CSV
            </el-button>
            <span class="export-hint">默认导出所选日期当日全部 bill 明细，可用 Excel 打开</span>
          </div>
        </el-col>
      </el-row>

      <p class="period-hint">统计区间：{{ dateRange }}</p>

      <div class="metric-grid">
        <div class="metric-item"><div class="metric-label">累计充电次数</div><div class="metric-value">{{ sumNum }}</div></div>
        <div class="metric-item"><div class="metric-label">累计充电时长(h)</div><div class="metric-value">{{ sumTime.toFixed(2) }}</div></div>
        <div class="metric-item"><div class="metric-label">累计充电量(度)</div><div class="metric-value">{{ sumCap.toFixed(2) }}</div></div>
        <div class="metric-item"><div class="metric-label">累计充电费用</div><div class="metric-value">{{ sumCharge.toFixed(2) }}</div></div>
        <div class="metric-item"><div class="metric-label">累计服务费用</div><div class="metric-value">{{ sumService.toFixed(2) }}</div></div>
        <div class="metric-item"><div class="metric-label">累计总费用</div><div class="metric-value">{{ sumFee.toFixed(2) }}</div></div>
      </div>

      <el-tabs v-model="tab" style="margin-top:24px">
        <el-tab-pane label="费用报表" name="fee">
          <el-table :data="fullTable" stripe border style="width:100%">
            <el-table-column prop="pile_label" label="充电桩编号" width="120" />
            <el-table-column prop="total_charge_num" label="累计充电次数" width="120" />
            <el-table-column prop="total_charge_time" label="累计充电时长(h)" width="130" />
            <el-table-column prop="total_capacity" label="累计充电量(度)" width="130" />
            <el-table-column prop="total_charge_fee" label="累计充电费用" width="120" />
            <el-table-column prop="total_service_fee" label="累计服务费用" width="120" />
            <el-table-column prop="total_fee" label="累计总费用" width="110" />
          </el-table>
          <div v-if="hasData" class="charts">
            <div ref="chartCharge" class="chart-box" />
            <div ref="chartService" class="chart-box" />
            <div ref="chartTotal" class="chart-box" />
          </div>
          <el-empty v-else description="当前区间无报表数据" />
        </el-tab-pane>
        <el-tab-pane label="充电量图表" name="charge">
          <div v-if="hasChargeData" ref="barChart" class="chart-box bar-full" />
          <el-empty v-else description="当前区间无充电数据" />
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { Download } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { post } from '../api/request'
import { useAdminStore } from '../stores/admin'

const adminStore = useAdminStore()
const period = ref('日')
const startDate = ref(new Date())
const exportDate = ref(new Date())
const exporting = ref(false)
const tab = ref('fee')
const reports = ref([])
const labels = ref([])
let timer = null

const chartCharge = ref(null)
const chartService = ref(null)
const chartTotal = ref(null)
const barChart = ref(null)
let charts = []

const dateRange = computed(() => {
  const s = formatDate(startDate.value)
  const days = period.value === '日' ? 0 : period.value === '周' ? 6 : 29
  const end = new Date(startDate.value)
  end.setDate(end.getDate() + days)
  return `${s} ~ ${formatDate(end)}`
})

const sumNum = computed(() => reports.value.reduce((a, r) => a + (r.total_charge_num || 0), 0))
const sumTime = computed(() => reports.value.reduce((a, r) => a + (r.total_charge_time || 0), 0))
const sumCap = computed(() => reports.value.reduce((a, r) => a + (r.total_capacity || 0), 0))
const sumCharge = computed(() => reports.value.reduce((a, r) => a + (r.total_charge_fee || 0), 0))
const sumService = computed(() => reports.value.reduce((a, r) => a + (r.total_service_fee || 0), 0))
const sumFee = computed(() => reports.value.reduce((a, r) => a + (r.total_fee || 0), 0))

const hasData = computed(() => reports.value.some((r) => (r.total_charge_num || 0) > 0 || (r.total_capacity || 0) > 0))
const hasChargeData = computed(() => reports.value.some((r) => r.total_charge_num > 0))

const fullTable = computed(() => reports.value.map((r, i) => ({
  pile_label: labels.value[i],
  total_charge_num: r.total_charge_num,
  total_charge_time: (r.total_charge_time || 0).toFixed(2),
  total_capacity: (r.total_capacity || 0).toFixed(2),
  total_charge_fee: (r.total_charge_fee || 0).toFixed(2),
  total_service_fee: (r.total_service_fee || 0).toFixed(2),
  total_fee: (r.total_fee || 0).toFixed(2),
})))

function formatDate(d) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

async function downloadBillCsv() {
  exporting.value = true
  try {
    const data = await post('/admin/exportBillCsv', { bill_date: formatDate(exportDate.value) }, adminStore.token)
    if (data.code === 0) {
      ElMessage.error(data.message)
      return
    }
    const { csv, filename, count, bill_date } = data.data
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename || `bill_detail_${bill_date}.csv`
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success(`已导出 ${bill_date} 共 ${count} 条详单`)
  } finally {
    exporting.value = false
  }
}

async function load() {
  labels.value = adminStore.pileLabels()
  const days = period.value === '日' ? 0 : period.value === '周' ? 6 : 29
  const end = new Date(startDate.value)
  end.setDate(end.getDate() + days)
  const s = formatDate(startDate.value)
  const e = formatDate(end)
  const results = []
  for (const id of adminStore.pileList()) {
    const data = await post('/admin/queryReport', { pile_id: id, start_date: s, end_date: e }, adminStore.token)
    if (data.code === 1) { data.data.pile_id = id; results.push(data.data) }
  }
  reports.value = results
  await nextTick()
  renderCharts()
}

function renderCharts() {
  charts.forEach((c) => c.dispose())
  charts = []

  if (tab.value === 'charge' && hasChargeData.value && barChart.value) {
    const c = echarts.init(barChart.value)
    charts.push(c)
    c.setOption({
      tooltip: { trigger: 'axis' },
      legend: { data: ['充电次数', '充电时长(h)', '充电量(度)'] },
      xAxis: { type: 'category', data: labels.value },
      yAxis: { type: 'value' },
      series: [
        { name: '充电次数', type: 'bar', data: reports.value.map((r) => r.total_charge_num), itemStyle: { color: '#3b82f6' } },
        { name: '充电时长(h)', type: 'bar', data: reports.value.map((r) => r.total_charge_time), itemStyle: { color: '#22c55e' } },
        { name: '充电量(度)', type: 'bar', data: reports.value.map((r) => r.total_capacity), itemStyle: { color: '#f59e0b' } },
      ],
    })
    return
  }

  if (!hasData.value || tab.value !== 'fee') return
  const colors = ['#3b82f6', '#22c55e', '#f59e0b', '#8b5cf6', '#ef4444']
  const makePie = (el, field, title) => {
    if (!el) return
    const c = echarts.init(el)
    charts.push(c)
    const data = labels.value.map((l, i) => ({ name: l, value: reports.value[i][field] })).filter((d) => d.value > 0)
    c.setOption({
      title: { text: title, left: 'center', textStyle: { fontSize: 14 } },
      tooltip: { trigger: 'item', formatter: '{b}: {c}元 ({d}%)' },
      color: colors,
      series: [{ type: 'pie', radius: ['35%', '60%'], data, emphasis: { itemStyle: { shadowBlur: 10 } } }],
    })
  }
  makePie(chartCharge.value, 'total_charge_fee', '充电费用分布')
  makePie(chartService.value, 'total_service_fee', '服务费用分布')
  makePie(chartTotal.value, 'total_fee', '总费用分布')
}

watch([period, startDate, tab], load)
watch(startDate, (d) => { if (period.value === '日') exportDate.value = d })
onMounted(() => { exportDate.value = startDate.value; load(); timer = setInterval(load, 8000) })
onUnmounted(() => { clearInterval(timer); charts.forEach((c) => c.dispose()) })
</script>

<style scoped>
.period-hint { color: var(--text-muted); margin-bottom: 16px; }
.export-bar { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.export-hint { font-size: 0.8rem; color: var(--text-muted); }
.charts { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 20px; margin-top: 20px; }
.chart-box { height: 320px; background: #fafbfc; border-radius: 12px; padding: 8px; }
.bar-full { height: 400px; margin-top: 16px; }
</style>
