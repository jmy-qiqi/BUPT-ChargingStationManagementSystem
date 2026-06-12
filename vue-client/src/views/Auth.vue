<template>
  <div class="page-container">
    <div class="auth-wrap">
      <div class="auth-visual card">
        <el-icon :size="64" color="#3b82f6"><Lightning /></el-icon>
        <h2>智能充电服务</h2>
        <p>注册登录后即可提交充电请求、查看排队与详单</p>
        <ul>
          <li>快充 / 慢充模式自选</li>
          <li>实时排队号与等待进度</li>
          <li>峰平谷精准计费</li>
        </ul>
      </div>

      <div class="auth-card card slide-up">
        <el-tabs v-model="tab">
          <el-tab-pane label="登录" name="login">
            <el-form label-position="top" @submit.prevent="handleLogin">
              <el-form-item label="手机号">
                <el-input v-model="phone" placeholder="11位手机号" maxlength="11" />
              </el-form-item>
              <el-form-item label="密码">
                <el-input v-model="password" type="password" placeholder="请输入密码" show-password />
              </el-form-item>
              <el-button class="btn-primary" style="width:100%" native-type="submit" :loading="loading">登录</el-button>
            </el-form>

            <div class="quick-login">
              <p class="quick-title">验收快速登录 <span>（密码均为 {{ DEFAULT_TEST_PASSWORD }}）</span></p>
              <div class="quick-grid">
                <button
                  v-for="acc in TEST_ACCOUNTS"
                  :key="acc.phone"
                  type="button"
                  class="quick-btn"
                  :disabled="loading"
                  @click="quickLogin(acc)"
                >
                  <b>{{ acc.label }}</b>
                  <small>{{ acc.car }}</small>
                </button>
              </div>
            </div>
          </el-tab-pane>
          <el-tab-pane label="注册" name="register">
            <el-form label-position="top" @submit.prevent="handleRegister">
              <el-form-item label="手机号">
                <el-input v-model="phone" placeholder="11位手机号" maxlength="11" />
              </el-form-item>
              <el-form-item label="密码">
                <el-input v-model="password" type="password" placeholder="设置密码" show-password />
              </el-form-item>
              <el-form-item label="车牌号">
                <el-input v-model="carId" placeholder="如：京A12345" />
              </el-form-item>
              <el-form-item :label="`电池容量 (${capacity} 度)`">
                <el-slider v-model="capacity" :min="15" :max="150" :step="0.5" show-input />
              </el-form-item>
              <el-button class="btn-primary" style="width:100%" native-type="submit" :loading="loading">注册</el-button>
            </el-form>
          </el-tab-pane>
        </el-tabs>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lightning } from '@element-plus/icons-vue'
import { post } from '../api/request'
import { useUserStore } from '../stores/user'
import { TEST_ACCOUNTS, DEFAULT_TEST_PASSWORD } from '../config/testAccounts'

const router = useRouter()
const userStore = useUserStore()
const tab = ref('login')
const phone = ref('')
const password = ref('')
const carId = ref('')
const capacity = ref(45)
const loading = ref(false)

async function doLogin(userName, pwd) {
  loading.value = true
  try {
    const data = await post('/user/login', { user_name: userName, password: pwd })
    if (data.code === 1) {
      userStore.setLoginData(data.data, userName)
      await userStore.pingOnline()
      ElMessage.success(`登录成功：${data.data.car_id}`)
      router.push('/charging')
    } else {
      ElMessage.error(data.message)
    }
  } finally {
    loading.value = false
  }
}

function handleLogin() {
  if (!phone.value || phone.value.length !== 11) { ElMessage.error('手机号格式不正确'); return }
  if (!password.value) { ElMessage.error('密码不能为空'); return }
  doLogin(phone.value, password.value)
}

function quickLogin(acc) {
  phone.value = acc.phone
  password.value = DEFAULT_TEST_PASSWORD
  doLogin(acc.phone, DEFAULT_TEST_PASSWORD)
}

async function handleRegister() {
  if (!phone.value || phone.value.length !== 11) { ElMessage.error('手机号格式不正确'); return }
  if (!password.value) { ElMessage.error('密码不能为空'); return }
  if (!carId.value) { ElMessage.error('车牌号不能为空'); return }
  loading.value = true
  try {
    const data = await post('/user/register', {
      user_name: phone.value, password: password.value,
      car_id: carId.value, car_capacity: capacity.value,
    })
    if (data.code === 1) {
      userStore.setLoginData(data.data, phone.value)
      await userStore.pingOnline()
      ElMessage.success('注册成功')
      router.push('/charging')
    } else ElMessage.error(data.message)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-wrap {
  display: grid; grid-template-columns: 1fr 1fr; gap: 24px; max-width: 960px; margin: 40px auto;
}
@media (max-width: 768px) { .auth-wrap { grid-template-columns: 1fr; } }
.auth-visual {
  padding: 40px 32px; background: var(--gradient); color: #fff;
  display: flex; flex-direction: column; align-items: flex-start; gap: 12px;
}
.auth-visual h2 { font-size: 1.6rem; }
.auth-visual p { opacity: 0.9; line-height: 1.6; }
.auth-visual ul { margin-top: 16px; padding-left: 20px; line-height: 2; opacity: 0.95; }
.auth-card { padding: 32px; }
.quick-login { margin-top: 24px; padding-top: 20px; border-top: 1px dashed #e2e8f0; }
.quick-title { font-size: 0.9rem; color: var(--text-muted); margin-bottom: 12px; }
.quick-title span { font-size: 0.8rem; }
.quick-grid {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(88px, 1fr)); gap: 8px;
}
.quick-btn {
  padding: 8px 6px; border: 1px solid #c7d2fe; border-radius: 10px;
  background: #f8fafc; cursor: pointer; transition: var(--transition);
  display: flex; flex-direction: column; align-items: center; gap: 2px;
}
.quick-btn b { color: var(--primary-dark); font-size: 0.9rem; }
.quick-btn small { color: var(--text-muted); font-size: 0.7rem; }
.quick-btn:hover:not(:disabled) { background: #eef2ff; border-color: var(--primary); transform: translateY(-1px); }
.quick-btn:disabled { opacity: 0.6; cursor: not-allowed; }
</style>
