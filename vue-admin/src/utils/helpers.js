let waitingAreaSize = 6
let chargingQueueLen = 2

const LEGACY_PILE_REMAP = { 30: 20, 40: 31, 41: 21, 51: 11 }

let pileLabelMap = {
  10: '快充充电桩A',
  20: '快充充电桩B',
  11: '慢充充电桩C',
  21: '慢充充电桩D',
  31: '慢充充电桩E',
}

export function setSystemConfig(config) {
  if (config?.pile_labels) {
    pileLabelMap = Object.fromEntries(
      Object.entries(config.pile_labels).map(([k, v]) => [Number(k), v]),
    )
  }
  if (config?.waiting_area_size) waitingAreaSize = config.waiting_area_size
  if (config?.charging_queue_len) chargingQueueLen = config.charging_queue_len
}

export function getPileLabels(amount, fastCount) {
  const labels = []
  for (let i = 1; i <= amount; i++) {
    const prefix = i <= fastCount ? '快充充电桩' : '慢充充电桩'
    labels.push(prefix + String.fromCharCode(64 + i))
  }
  return labels
}

export function pileIdToLabel(pileId) {
  if (!pileId) return '-'
  const id = LEGACY_PILE_REMAP[Number(pileId)] || Number(pileId)
  return pileLabelMap[id] || `桩#${pileId}`
}

export function checkAllZeros(dataList, keys) {
  return dataList.every((item) => keys.every((k) => !item[k] || item[k] === 0))
}
