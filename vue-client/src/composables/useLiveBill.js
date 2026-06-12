import { ref, onUnmounted } from 'vue'
import { post } from '../api/request'
import { useUserStore } from '../stores/user'
import { useChargingApi } from './useChargingApi'

const LIVE_BILL_KEY = 'user_live_bill_cache'

/** 充电中/待缴费时轮询实时费用，并缓存到 sessionStorage 防止后端异常终止丢数据 */
export function useLiveBill() {
  const store = useUserStore()
  const { getChargingState, queryCarState } = useChargingApi()
  const liveBill = ref(loadCache())
  const isLive = ref(false)
  let timer = null

  function loadCache() {
    try {
      const raw = sessionStorage.getItem(LIVE_BILL_KEY)
      if (!raw) return null
      const data = JSON.parse(raw)
      if (data.car_id === store.car) return data.bill
    } catch { /* ignore */ }
    return null
  }

  function saveCache(bill) {
    if (!bill || !store.car) return
    sessionStorage.setItem(LIVE_BILL_KEY, JSON.stringify({
      car_id: store.car,
      bill,
      saved_at: Date.now(),
    }))
  }

  function clearCache() {
    sessionStorage.removeItem(LIVE_BILL_KEY)
    liveBill.value = null
  }

  function getCachedBill() {
    return loadCache()
  }

  async function refresh() {
    if (!store.token || !store.car) return null
    await queryCarState()
    const state = store.carState
    if (state === '正在充电') {
      const data = await getChargingState()
      if (data.code === 1) {
        liveBill.value = data.data
        store.billId = data.data.bill_id
        isLive.value = true
        saveCache(data.data)
        store.persist()
        return data.data
      }
    }
    if (state === '充电结束' && store.billId) {
      const data = await getChargingState()
      if (data.code === 1 && data.data.total_fee > 0) {
        liveBill.value = data.data
        isLive.value = false
        saveCache(data.data)
        return data.data
      }
    }
    isLive.value = false
    // 后端重启后仍保留本地缓存，供详单页补算
    const cached = loadCache()
    if (cached && cached.total_fee > 0) {
      liveBill.value = cached
      return cached
    }
    return liveBill.value
  }

  function startPolling(intervalMs = 2000) {
    stopPolling()
    refresh()
    timer = setInterval(refresh, intervalMs)
  }

  function stopPolling() {
    if (timer) { clearInterval(timer); timer = null }
  }

  onUnmounted(stopPolling)

  return { liveBill, isLive, refresh, startPolling, stopPolling, clearCache, loadCache, getCachedBill }
}
