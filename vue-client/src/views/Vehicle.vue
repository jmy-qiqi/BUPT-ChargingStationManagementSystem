<template>
  <div class="page-container">
    <div v-if="!store.isLoggedIn()" class="card">
      <el-empty description="请先登录">
        <el-button class="btn-primary" @click="$router.push('/auth')">去登录</el-button>
      </el-empty>
    </div>

    <div v-else class="card slide-up">
      <h2 class="card-title">车辆信息</h2>
      <p class="card-subtitle">修改车辆电池容量与剩余电量（仅空闲状态可修改）</p>
      <div class="divider" />

      <VehicleCard :car-id="store.car" :capacity="capacity" :remaining="remaining" />

      <el-form label-position="top" style="margin-top:32px">
        <el-form-item :label="`剩余电量 (${remaining} 度)`">
          <el-slider v-model="remaining" :min="0" :max="capacity" :step="0.5" show-input />
        </el-form-item>
        <el-form-item :label="`电池总容量 (${capacity} 度)`">
          <el-slider v-model="capacity" :min="15" :max="150" :step="0.5" show-input />
        </el-form-item>
        <el-alert
          v-if="remaining > capacity"
          type="error"
          :closable="false"
          title="剩余电量不能大于电池总容量"
          style="margin-bottom:16px"
        />
        <el-alert type="info" :closable="false" title="充电过程中无法修改，请结束充电后再修改" style="margin-bottom:16px" />
        <el-button class="btn-primary" size="large" :disabled="remaining > capacity" @click="save">保存修改</el-button>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { post } from '../api/request'
import { useUserStore } from '../stores/user'
import VehicleCard from '../components/visual/VehicleCard.vue'

const store = useUserStore()
const capacity = ref(store.capacity ?? 45)
const remaining = ref(store.remaining ?? 0)

watch(capacity, (val) => {
  if (remaining.value > val) remaining.value = val
})

onMounted(async () => {
  const profile = await store.refreshProfile()
  if (profile) {
    capacity.value = profile.car_capacity
    remaining.value = profile.remaining ?? 0
  }
})

async function save() {
  if (remaining.value > capacity.value) {
    ElMessage.error('剩余电量不能大于电池总容量')
    return
  }
  const capRes = await post('/user/changeCapacity', { car_id: store.car, car_capacity: capacity.value }, store.token)
  if (capRes.code === 0) { ElMessage.error(capRes.message); return }
  const remRes = await post('/user/changeRemaining', { car_id: store.car, remaining: remaining.value }, store.token)
  if (remRes.code === 0) { ElMessage.error(remRes.message); return }
  store.capacity = capacity.value
  store.remaining = remaining.value
  store.persist()
  ElMessage.success('修改成功')
}
</script>
