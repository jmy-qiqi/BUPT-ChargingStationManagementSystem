import { defineStore } from 'pinia'
import { ref } from 'vue'
import { post } from '../api/request'
import { setSystemConfig } from '../utils/helpers'

export const useSysConfigStore = defineStore('sysConfig', () => {
  const waitingAreaSize = ref(6)
  const chargingQueueLen = ref(2)
  const waitingTotal = ref(0)
  const waitingHasVacancy = ref(true)
  const fastPileNum = ref(2)
  const slowPileNum = ref(3)
  const pileLabels = ref({})

  function apply(data) {
    if (data.waiting_area_size != null) waitingAreaSize.value = data.waiting_area_size
    if (data.charging_queue_len != null) chargingQueueLen.value = data.charging_queue_len
    if (data.fast_pile_num != null) fastPileNum.value = data.fast_pile_num
    if (data.slow_pile_num != null) slowPileNum.value = data.slow_pile_num
    if (data.pile_labels) pileLabels.value = data.pile_labels
    if (data.waiting_total != null) waitingTotal.value = data.waiting_total
    if (data.waiting_has_vacancy != null) waitingHasVacancy.value = data.waiting_has_vacancy
    setSystemConfig(data)
  }

  async function load() {
    const data = await post('/system/queryConfig')
    if (data.code === 1) apply(data.data)
    return data
  }

  const LEGACY_REMAP = { 30: 20, 40: 31, 41: 21, 51: 11 }

  function normalizePileId(pileId) {
    if (!pileId) return null
    const id = Number(pileId)
    return LEGACY_REMAP[id] || id
  }

  function pileIdToLabel(pileId) {
    if (!pileId) return '-'
    const id = normalizePileId(pileId)
    return pileLabels.value[String(id)] || pileLabels.value[String(pileId)] || `桩#${pileId}`
  }

  return {
    waitingAreaSize, chargingQueueLen, fastPileNum, slowPileNum, pileLabels,
    waitingTotal, waitingHasVacancy,
    apply, load, pileIdToLabel,
  }
})
