<template>
  <UserStatusVisual :front-num="null" :in-waiting-area="false" />
  <div class="detail-rows">
    <div v-for="row in rows" :key="row.label" class="detail-row">
      <span>{{ row.label }}</span><b>{{ row.value }}</b>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useUserStore } from '../../stores/user'
import { useSysConfigStore } from '../../stores/sysConfig'
import UserStatusVisual from '../visual/UserStatusVisual.vue'

const store = useUserStore()
const sysConfig = useSysConfigStore()

const rows = computed(() => [
  { label: '车牌号', value: store.car },
  { label: '剩余电量', value: `${store.remaining ?? 0} 度` },
  { label: '电池总容量', value: `${store.capacity} 度` },
  { label: '充电模式', value: store.mode },
  { label: '请求充电量', value: `${store.degree} 度` },
  { label: '充电桩', value: store.pile ? (store.pileLabel || sysConfig.pileIdToLabel(store.pile)) : '待分配' },
])
</script>

<style scoped>
.detail-rows { display: grid; gap: 8px; }
.detail-row {
  display: flex; justify-content: space-between; padding: 10px 16px;
  background: #f8fafc; border-radius: 8px;
}
</style>
