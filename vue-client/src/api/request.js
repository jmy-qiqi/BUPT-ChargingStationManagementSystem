import axios from 'axios'
import { checkBootId, extractBootId, forceRelogin, isReloginMessage } from '../utils/backendBoot'

const BASE_URL = import.meta.env.VITE_API_BASE || 'http://localhost:8002'

const request = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
})

request.interceptors.response.use((res) => {
  const bootId = extractBootId(res)
  if (bootId) checkBootId(bootId)
  const body = res.data
  if (body?.code === 0 && isReloginMessage(body.message)) {
    forceRelogin()
  }
  return res
})

export async function post(path, data = {}, token = null) {
  const config = {}
  if (token) {
    config.headers = { Authorization: token }
  }
  const res = await request.post(path, data, config)
  return res.data
}

export default request
