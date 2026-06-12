import { defineStore } from 'pinia'
import { ref } from 'vue'
import { post } from '../api/request'
import { setSystemConfig } from '../utils/helpers'

export const useSysConfigStore = defineStore('sysConfig', () => {
  const waitingAreaSize = ref(6)
  const chargingQueueLen = ref(2)
  const fastPileNum = ref(2)
  const slowPileNum = ref(3)
  const pileLabels = ref({})

  function apply(data) {
    if (data.waiting_area_size != null) waitingAreaSize.value = data.waiting_area_size
    if (data.charging_queue_len != null) chargingQueueLen.value = data.charging_queue_len
    if (data.fast_pile_num != null) fastPileNum.value = data.fast_pile_num
    if (data.slow_pile_num != null) slowPileNum.value = data.slow_pile_num
    if (data.pile_labels) pileLabels.value = data.pile_labels
    setSystemConfig(data)
  }

  async function load() {
    const data = await post('/system/queryConfig')
    if (data.code === 1) apply(data.data)
    return data
  }

  function pileIdToLabel(pileId) {
    if (!pileId) return '-'
    return pileLabels.value[String(pileId)] || `桩#${pileId}`
  }

  return {
    waitingAreaSize, chargingQueueLen, fastPileNum, slowPileNum, pileLabels,
    apply, load, pileIdToLabel,
  }
})
