import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useAdminStore = defineStore('admin', () => {
  const token = ref(localStorage.getItem('admin_token') || null)
  const amount = ref(0)
  const fastPileIds = ref([])
  const slowPileIds = ref([])

  function setLoginData(data) {
    token.value = data.token
    localStorage.setItem('admin_token', data.token)
  }

  function setPileInfo(info) {
    amount.value = info.amount
    fastPileIds.value = info.fast_pile_id.map((i) => i.pile_id)
    slowPileIds.value = info.slow_pile_id.map((i) => i.pile_id)
  }

  function logout() {
    token.value = null
    localStorage.removeItem('admin_token')
    amount.value = 0
    fastPileIds.value = []
    slowPileIds.value = []
  }

  function isLoggedIn() {
    return !!token.value
  }

  function pileList() {
    return [...fastPileIds.value, ...slowPileIds.value]
  }

  function pileLabels() {
    const labels = []
    const fastCount = fastPileIds.value.length
    for (let i = 1; i <= amount.value; i++) {
      const prefix = i <= fastCount ? '快充充电桩' : '慢充充电桩'
      labels.push(prefix + String.fromCharCode(64 + i))
    }
    return labels
  }

  return {
    token, amount, fastPileIds, slowPileIds,
    setLoginData, setPileInfo, logout, isLoggedIn, pileList, pileLabels,
  }
})
