const BOOT_KEY = 'backend_boot_id'

let onRestart = null

export function setOnBackendRestart(handler) {
  onRestart = handler
}

export function forceRelogin() {
  if (onRestart) onRestart()
}

export function checkBootId(bootId) {
  if (!bootId) return false
  const saved = localStorage.getItem(BOOT_KEY)
  const restarted = !!saved && saved !== bootId
  localStorage.setItem(BOOT_KEY, bootId)
  if (restarted) {
    forceRelogin()
    return true
  }
  return false
}

export function extractBootId(res) {
  return res.headers?.['x-server-boot-id']
    || res.data?.data?.boot_id
    || res.data?.boot_id
}

export function isReloginMessage(message) {
  if (!message) return false
  return message.includes('重启') || message.includes('重新登录') || message.includes('token')
}
