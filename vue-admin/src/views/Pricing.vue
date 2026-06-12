<template>
  <div class="page-container">
    <div v-if="!adminStore.isLoggedIn()" class="card">
      <el-empty description="请先登录">
        <el-button class="btn-primary" @click="$router.push('/login')">去登录</el-button>
      </el-empty>
    </div>

    <div v-else class="card slide-up">
      <h2 class="card-title">电价设置</h2>
      <p class="card-subtitle">峰时 / 平时 / 谷时电价与服务费配置</p>
      <div class="divider" />

      <div class="price-cards">
        <div class="price-card peak">
          <div class="price-icon">峰</div>
          <h4>峰时电价</h4>
          <p class="time-hint">10:00~15:00, 18:00~21:00</p>
          <el-input-number v-model="prices.high" :step="0.1" :min="0" style="width:100%" />
          <span class="unit">元/度</span>
        </div>
        <div class="price-card normal">
          <div class="price-icon">平</div>
          <h4>平时电价</h4>
          <p class="time-hint">7:00~10:00, 15:00~18:00, 21:00~23:00</p>
          <el-input-number v-model="prices.mid" :step="0.1" :min="0" style="width:100%" />
          <span class="unit">元/度</span>
        </div>
        <div class="price-card offpeak">
          <div class="price-icon">谷</div>
          <h4>谷时电价</h4>
          <p class="time-hint">23:00~次日7:00</p>
          <el-input-number v-model="prices.low" :step="0.1" :min="0" style="width:100%" />
          <span class="unit">元/度</span>
        </div>
        <div class="price-card service">
          <div class="price-icon">服</div>
          <h4>服务费单价</h4>
          <p class="time-hint">固定费率</p>
          <el-input-number v-model="prices.service" :step="0.1" :min="0" disabled style="width:100%" />
          <span class="unit">元/度</span>
        </div>
      </div>

      <el-button class="btn-primary" size="large" style="margin-top:24px" @click="setPrice">
        保存电价设置
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { post } from '../api/request'
import { useAdminStore } from '../stores/admin'

const adminStore = useAdminStore()
const prices = ref({ low: 0.4, mid: 0.7, high: 1.0, service: 0.8 })

async function loadConfig() {
  const data = await post('/admin/queryConfig', {}, adminStore.token)
  if (data.code === 1) {
    prices.value = {
      low: data.data.off_peak_rate,
      mid: data.data.normal_rate,
      high: data.data.peak_rate,
      service: data.data.service_fee_rate,
    }
  }
}

async function setPrice() {
  const data = await post(
    '/admin/setPrice',
    { low_price: prices.value.low, mid_price: prices.value.mid, high_price: prices.value.high },
    adminStore.token,
  )
  if (data.code === 1) ElMessage.success('电价设置已保存')
  else ElMessage.error(data.message)
}

onMounted(loadConfig)
</script>

<style scoped>
.price-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 20px;
}
.price-card {
  padding: 24px;
  border-radius: 16px;
  text-align: center;
  border: 2px solid transparent;
  transition: var(--transition);
}
.price-card:hover { transform: translateY(-4px); }
.price-card.peak { background: linear-gradient(135deg, #fef3c7, #fff); border-color: #fcd34d; }
.price-card.normal { background: linear-gradient(135deg, #dbeafe, #fff); border-color: #93c5fd; }
.price-card.offpeak { background: linear-gradient(135deg, #d1fae5, #fff); border-color: #6ee7b7; }
.price-card.service { background: linear-gradient(135deg, #ede9fe, #fff); border-color: #c4b5fd; }
.price-icon {
  width: 48px; height: 48px; margin: 0 auto 12px;
  border-radius: 50%; display: flex; align-items: center; justify-content: center;
  font-weight: 800; font-size: 1.2rem; color: #fff;
  background: var(--gradient);
}
.price-card h4 { margin-bottom: 4px; color: var(--primary-dark); }
.time-hint { font-size: 0.75rem; color: var(--text-muted); margin-bottom: 16px; min-height: 32px; }
.unit { display: block; margin-top: 8px; font-size: 0.8rem; color: var(--text-muted); }
</style>
