<template>
  <Navbar />
  <router-view v-slot="{ Component }">
    <transition name="fade" mode="out-in">
      <component :is="Component" />
    </transition>
  </router-view>
</template>

<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import Navbar from './components/Navbar.vue'
import { useAdminStore } from './stores/admin'
import { post } from './api/request'
import { useSysConfigStore } from './stores/sysConfig'
import { setOnBackendRestart, checkBootId } from './utils/backendBoot'

const router = useRouter()
const adminStore = useAdminStore()
const sysConfigStore = useSysConfigStore()

setOnBackendRestart(() => {
  const wasLoggedIn = adminStore.isLoggedIn()
  adminStore.logout()
  if (wasLoggedIn) {
    ElMessage.info('后端服务已重启，请重新登录')
    router.replace('/login')
  }
})

onMounted(async () => {
  const cfg = await post('/system/queryConfig')
  if (cfg.code === 1) {
    checkBootId(cfg.data.boot_id)
    sysConfigStore.apply(cfg.data)
  } else {
    await sysConfigStore.load()
  }
  if (adminStore.isLoggedIn() && !adminStore.amount) {
    const data = await post('/admin/queryPileAmount', {}, adminStore.token)
    if (data.code === 1) adminStore.setPileInfo(data.data)
  }
})
</script>
