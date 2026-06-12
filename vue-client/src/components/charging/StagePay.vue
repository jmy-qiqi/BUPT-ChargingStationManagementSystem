<template>
  <div>
    <h3 class="card-title">结束充电 · 缴费</h3>
    <p class="card-subtitle">费用已按实际充电量结算，请确认详单并完成支付</p>
    <div class="divider" />
    <BillDetail v-if="bill" :bill="bill" show-full show-pile />
    <el-button class="btn-primary" size="large" style="width:100%;margin-top:20px" @click="pay">
      确认支付
    </el-button>
  </div>
</template>

<script setup>
import { onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { post } from '../../api/request'
import { useUserStore } from '../../stores/user'
import { STAGES } from '../../utils/helpers'
import { useLiveBill } from '../../composables/useLiveBill'
import BillDetail from './BillDetail.vue'

const store = useUserStore()
const { liveBill: bill, startPolling, stopPolling, clearCache } = useLiveBill()

async function pay() {
  const data = await post('/user/getPayBill', { bill_id: store.billId }, store.token)
  if (data.code === 0) ElMessage.error(data.message)
  else {
    if (data.data?.remaining != null) store.remaining = data.data.remaining
    clearCache()
    ElMessage.success('支付成功，欢迎下次使用！')
    store.hao = null
    store.pile = null
    store.stage = STAGES.SUBMIT
    store.persist()
  }
}

onMounted(() => startPolling(2000))
onUnmounted(() => stopPolling())
</script>
