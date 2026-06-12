<template>
  <div class="page-container">
    <div v-if="!adminStore.isLoggedIn()" class="card">
      <el-empty description="请先登录">
        <el-button class="btn-primary" @click="$router.push('/login')">去登录</el-button>
      </el-empty>
    </div>

    <div v-else class="card slide-up">
      <div class="page-head">
        <div>
          <h2 class="card-title">用户 / 车辆信息维护</h2>
          <p class="card-subtitle">
            数据存储于后端 user 表；密码以 MD5 哈希存入 hash_password 字段
            <span v-if="onlineCount > 0" class="online-summary">· 当前 <b>{{ onlineCount }}</b> 位用户在线</span>
          </p>
        </div>
        <el-button class="btn-primary" @click="load"><el-icon><Refresh /></el-icon> 刷新</el-button>
      </div>
      <div class="divider" />

      <el-table :data="users" stripe border style="width:100%" :row-class-name="rowClass">
        <el-table-column prop="user_id" label="用户ID" width="80" sortable />
        <el-table-column prop="user_name" label="用户名(手机号)" min-width="130" />
        <el-table-column prop="car_id" label="车牌号" min-width="120" />
        <el-table-column prop="car_capacity" label="电池容量(度)" width="120" sortable />
        <el-table-column label="在线状态" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="row.is_online ? 'success' : 'info'" size="small" effect="dark">
              <span class="status-dot" :class="{ on: row.is_online }" />
              {{ row.is_online ? '在线' : '离线' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="openEdit(row)">编辑</el-button>
            <el-button type="warning" link @click="openReset(row)">重置密码</el-button>
            <el-popconfirm title="确定删除该用户？" @confirm="remove(row.user_id)">
              <template #reference>
                <el-button type="danger" link>删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!users.length" description="暂无注册用户" />
    </div>

    <el-dialog v-model="dialogVisible" title="编辑用户信息" width="420px" destroy-on-close>
      <el-form label-width="100px">
        <el-form-item label="用户名">
          <el-input v-model="form.user_name" maxlength="11" />
        </el-form-item>
        <el-form-item label="车牌号">
          <el-input v-model="form.car_id" />
        </el-form-item>
        <el-form-item label="电池容量">
          <el-input-number v-model="form.car_capacity" :min="1" :max="200" :step="0.5" style="width:100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button class="btn-primary" @click="save">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="resetVisible" title="强制重置密码" width="400px" destroy-on-close>
      <p class="reset-hint">用户：<b>{{ resetForm.user_name }}</b>（ID {{ resetForm.user_id }}）</p>
      <el-form label-width="90px">
        <el-form-item label="新密码">
          <el-input v-model="resetForm.new_password" type="password" show-password placeholder="输入新密码" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="resetVisible = false">取消</el-button>
        <el-button type="warning" @click="resetPassword">确认重置</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { post } from '../api/request'
import { useAdminStore } from '../stores/admin'

const adminStore = useAdminStore()
const users = ref([])
const onlineCount = ref(0)
const dialogVisible = ref(false)
const resetVisible = ref(false)
const form = ref({ user_id: null, user_name: '', car_id: '', car_capacity: 0 })
const resetForm = ref({ user_id: null, user_name: '', new_password: '1234' })

let pollTimer = null

function rowClass({ row }) {
  return row.is_online ? 'row-online' : ''
}

async function load() {
  const data = await post('/admin/queryAllUsers', {}, adminStore.token)
  if (data.code === 1) {
    const list = data.data.users || []
    list.sort((a, b) => Number(b.is_online) - Number(a.is_online) || a.user_id - b.user_id)
    users.value = list
    onlineCount.value = data.data.online_count ?? list.filter((u) => u.is_online).length
  } else {
    users.value = []
    onlineCount.value = 0
  }
}

function openEdit(row) {
  form.value = { ...row }
  dialogVisible.value = true
}

function openReset(row) {
  resetForm.value = { user_id: row.user_id, user_name: row.user_name, new_password: '1234' }
  resetVisible.value = true
}

async function save() {
  const data = await post('/admin/updateUser', form.value, adminStore.token)
  if (data.code === 1) {
    ElMessage.success('更新成功')
    dialogVisible.value = false
    load()
  } else {
    ElMessage.error(data.message)
  }
}

async function resetPassword() {
  if (!resetForm.value.new_password) {
    ElMessage.error('请输入新密码')
    return
  }
  const data = await post('/admin/resetUserPassword', {
    user_id: resetForm.value.user_id,
    new_password: resetForm.value.new_password,
  }, adminStore.token)
  if (data.code === 1) {
    ElMessage.success(data.message)
    resetVisible.value = false
  } else {
    ElMessage.error(data.message)
  }
}

async function remove(userId) {
  const data = await post('/admin/deleteUser', { user_id: userId }, adminStore.token)
  if (data.code === 1) { ElMessage.success('删除成功'); load() }
  else ElMessage.error(data.message)
}

onMounted(() => {
  load()
  pollTimer = setInterval(load, 5000)
})

onUnmounted(() => clearInterval(pollTimer))
</script>

<style scoped>
.page-head { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 4px; }
.reset-hint { margin-bottom: 16px; color: var(--text-muted); }
.online-summary { color: #16a34a; margin-left: 4px; }
.status-dot {
  display: inline-block; width: 6px; height: 6px; border-radius: 50%;
  background: #94a3b8; margin-right: 4px; vertical-align: middle;
}
.status-dot.on { background: #4ade80; box-shadow: 0 0 6px #4ade80; }
:deep(.row-online) { background-color: #f0fdf4 !important; }
</style>
