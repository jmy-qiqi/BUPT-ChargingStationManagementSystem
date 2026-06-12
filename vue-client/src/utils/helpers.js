export const STAGES = {
  LOGIN: '用户登录',
  REGISTER: '用户注册',
  SUBMIT: '提交充电请求',
  WAIT: '等待叫号',
  CHANGE_MODE: '更改充电模式',
  CHANGE_AMOUNT: '更改充电量',
  CANCEL_WAIT: '取消等待叫号',
  WAIT_FOR_CHARGE: '等待充电',
  CANCEL_WAIT_FOR_CHARGE: '取消等待充电',
  ALLOW_CHARGE: '允许充电',
  CANCEL_ALLOW_CHARGE: '取消允许充电',
  CHARGE: '开始充电',
  CANCEL_CHARGE: '充电结束',
  PAY: '缴费',
}

// 旧版无效桩号映射（与后端 LEGACY_PILE_REMAP 一致）
const LEGACY_PILE_REMAP = { 30: 20, 40: 31, 41: 21, 51: 11 }

// 默认与后端 config.py 一致：2 快充 + 3 慢充
let pileLabelMap = {
  10: '快充充电桩A',
  20: '快充充电桩B',
  11: '慢充充电桩C',
  21: '慢充充电桩D',
  31: '慢充充电桩E',
}
let waitingAreaSize = 6
let chargingQueueLen = 2

export function setSystemConfig(config) {
  if (config?.pile_labels) {
    pileLabelMap = Object.fromEntries(
      Object.entries(config.pile_labels).map(([k, v]) => [Number(k), v]),
    )
  }
  if (config?.waiting_area_size) waitingAreaSize = config.waiting_area_size
  if (config?.charging_queue_len) chargingQueueLen = config.charging_queue_len
}

export function getWaitingAreaSize() {
  return waitingAreaSize
}

export function getChargingQueueLen() {
  return chargingQueueLen
}

export function ftToMode(mode) {
  if (mode === 'F') return '快充'
  if (mode === 'T') return '慢充'
  return mode
}

export function modeToFt(mode) {
  if (mode === '快充') return 'F'
  if (mode === '慢充') return 'T'
  return mode
}

export function normalizePileId(pileId) {
  if (!pileId) return null
  const id = Number(pileId)
  return LEGACY_PILE_REMAP[id] || id
}

export function pileIdToLabel(pileId) {
  if (!pileId) return '-'
  const id = normalizePileId(pileId)
  return pileLabelMap[id] || `桩#${pileId}`
}

export function getHourMinSec(during) {
  const hour = Math.floor(during / 3600)
  const min = Math.floor((during - hour * 3600) / 60)
  const sec = Math.floor(during - hour * 3600 - min * 60)
  return { hour, min, sec }
}

export function getPileLabels(amount, fastCount) {
  const labels = []
  for (let i = 1; i <= amount; i++) {
    const prefix = i <= fastCount ? '快充充电桩' : '慢充充电桩'
    labels.push(prefix + String.fromCharCode(64 + i))
  }
  return labels
}
