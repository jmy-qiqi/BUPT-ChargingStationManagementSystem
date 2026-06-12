<template>
  <div>
    <h3 class="card-title">正在启动充电</h3>
    <p class="card-subtitle">已轮到您，系统正在自动开始充电…</p>
    <div class="divider" />
    <UserStatusVisual :front-num="0" :in-waiting-area="false" />
    <el-alert type="info" :closable="false" title="充电区不可修改充电模式或电量，如需调整请取消后重新进入等候区" style="margin-top:12px" />
    <el-button type="danger" style="margin-top:16px" @click="goCancel">取消充电</el-button>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useUserStore } from '../../stores/user'
import { STAGES } from '../../utils/helpers'
import { useChargingApi } from '../../composables/useChargingApi'
import UserStatusVisual from '../visual/UserStatusVisual.vue'

const store = useUserStore()
const { queryCarState } = useChargingApi()

function goCancel() {
  store.backward = STAGES.ALLOW_CHARGE
  store.loop = true
  store.stage = STAGES.CANCEL_ALLOW_CHARGE
}

onMounted(async () => {
  await queryCarState()
})
</script>
