<template>
  <Navbar />
  <router-view v-slot="{ Component }">
    <transition name="fade" mode="out-in">
      <component :is="Component" />
    </transition>
  </router-view>
</template>

<script setup>
import { onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import Navbar from './components/Navbar.vue'
import { useSysConfigStore } from './stores/sysConfig'
import { useUserStore } from './stores/user'
import { setOnBackendRestart, checkBootId } from './utils/backendBoot'
import { post } from './api/request'

const router = useRouter()
const sysConfigStore = useSysConfigStore()
const userStore = useUserStore()

setOnBackendRestart(() => {
  const wasLoggedIn = userStore.isLoggedIn()
  userStore.logout()
  if (wasLoggedIn) {
    ElMessage.info('后端服务已重启，请重新登录')
    router.replace('/auth')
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
  if (userStore.isLoggedIn()) {
    await userStore.refreshProfile()
    await userStore.pingOnline()
    startHeartbeat()
  }
})

onUnmounted(() => {
  if (heartbeatTimer) clearInterval(heartbeatTimer)
})

function startHeartbeat() {
  if (heartbeatTimer) clearInterval(heartbeatTimer)
  heartbeatTimer = setInterval(async () => {
    if (!userStore.isLoggedIn()) return
    await post('/user/heartbeat', {}, userStore.token)
  }, 45000)
}

let heartbeatTimer = null
</script>
