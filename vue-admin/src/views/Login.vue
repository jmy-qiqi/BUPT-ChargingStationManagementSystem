<template>
  <div class="page-container">
    <div class="card slide-up" style="max-width:420px;margin:40px auto">
      <template v-if="!adminStore.isLoggedIn()">
        <h2 class="card-title">管理员登录</h2>
        <div class="divider" />
        <el-form label-position="top">
          <el-form-item label="密码">
            <el-input v-model="password" type="password" show-password placeholder="请输入管理员密码" />
          </el-form-item>
          <el-button class="btn-primary" style="width:100%" @click="login">登录</el-button>
        </el-form>
      </template>
      <template v-else>
        <h2 class="card-title">管理员退出</h2>
        <div class="divider" />
        <p style="margin-bottom:20px;color:var(--text-muted)">您已登录管理员账户</p>
        <el-button type="danger" style="width:100%" @click="logout">退出登录</el-button>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { post } from '../api/request'
import { useAdminStore } from '../stores/admin'

const router = useRouter()
const adminStore = useAdminStore()
const password = ref('')

async function login() {
  if (!password.value) { ElMessage.error('密码不能为空'); return }
  const data = await post('/admin/login', { password: password.value })
  if (data.code !== 1) { ElMessage.error(data.message); return }
  adminStore.setLoginData(data.data)
  const pileData = await post('/admin/queryPileAmount', {}, adminStore.token)
  if (pileData.code === 1) adminStore.setPileInfo(pileData.data)
  ElMessage.success('登录成功')
  router.push('/')
}

async function logout() {
  await post('/admin/logout', {}, adminStore.token)
  adminStore.logout()
  ElMessage.success('已退出')
}
</script>
