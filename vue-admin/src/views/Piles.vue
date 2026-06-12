<template>
  <div class="page-container">
    <div v-if="!adminStore.isLoggedIn()" class="card">
      <el-empty description="请先登录">
        <el-button class="btn-primary" @click="$router.push('/login')">去登录</el-button>
      </el-empty>
    </div>

    <div v-else class="slide-up">
      <div class="card">
        <h2 class="card-title">充电桩管理</h2>
        <p class="card-subtitle">可视化控制各充电桩启停与故障状态</p>
        <div class="divider" />
        <div class="pile-grid">
          <PileControlCard
            v-for="(pile, i) in piles"
            :key="pile.pile_id"
            :pile="pile"
            :label="labels[i]"
            @action="(type) => action(type, pile.pile_id)"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { post } from '../api/request'
import { useAdminStore } from '../stores/admin'
import PileControlCard from '../components/visual/PileControlCard.vue'

const adminStore = useAdminStore()
const piles = ref([])
const labels = ref([])
let timer = null

async function load() {
  labels.value = adminStore.pileLabels()
  const ids = adminStore.pileList()
  const results = []
  for (const id of ids) {
    const data = await post('/admin/queryPileState', { pile_id: id }, adminStore.token)
    if (data.code === 1) { data.data.pile_id = id; results.push(data.data) }
  }
  piles.value = results
}

async function action(type, pileId) {
  const paths = { powerOn: '/admin/powerOn', powerOff: '/admin/powerOff', crash: '/admin/powerCrash' }
  const data = await post(paths[type], { pile_id: pileId }, adminStore.token)
  if (data.code === 0) ElMessage.error(data.message)
  else { ElMessage.success(data.message || '操作成功'); load() }
}

onMounted(() => { load(); timer = setInterval(load, 4000) })
onUnmounted(() => clearInterval(timer))
</script>

<style scoped>
.pile-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 24px;
}
</style>
