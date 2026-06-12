import { defineStore } from 'pinia'
import { ref } from 'vue'
import { STAGES } from '../utils/helpers'
import { post } from '../api/request'

/** 每个浏览器标签页独立一份，支持多用户同时登录（多标签） */
const STORAGE_KEY = 'user_client_session'

function loadSession() {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY)
    if (raw) return JSON.parse(raw)
    const legacy = localStorage.getItem(STORAGE_KEY)
    if (legacy) {
      sessionStorage.setItem(STORAGE_KEY, legacy)
      localStorage.removeItem(STORAGE_KEY)
      return JSON.parse(legacy)
    }
    return null
  } catch {
    return null
  }
}

function saveSession(data) {
  if (data) sessionStorage.setItem(STORAGE_KEY, JSON.stringify(data))
  else sessionStorage.removeItem(STORAGE_KEY)
}

const saved = loadSession()

export const useUserStore = defineStore('user', () => {
  const stage = ref(saved?.stage || STAGES.SUBMIT)
  const token = ref(saved?.token || null)
  const user = ref(saved?.user || null)
  const car = ref(saved?.car || null)
  const capacity = ref(saved?.capacity ?? null)
  const remaining = ref(saved?.remaining ?? null)
  const mode = ref(saved?.mode || '快充')
  const degree = ref(saved?.degree ?? 0)
  const hao = ref(saved?.hao || null)
  const pile = ref(saved?.pile || null)
  const pileLabel = ref(saved?.pileLabel || null)
  const billId = ref(saved?.billId || null)
  const during = ref(saved?.during || '')
  const initialQueueLen = ref(null)
  const pileQueue = ref(saved?.pileQueue || [])
  const waitingSlots = ref(saved?.waitingSlots || [])
  const waitingTotal = ref(saved?.waitingTotal ?? null)
  const waitingCapacity = ref(saved?.waitingCapacity ?? null)
  const faultWaitingSlots = ref(saved?.faultWaitingSlots || [])
  const faultWaitingTotal = ref(saved?.faultWaitingTotal ?? null)
  const carState = ref(saved?.carState || null)
  const backward = ref(STAGES.SUBMIT)
  const loop = ref(false)
  const currentTime = ref('')

  function persist() {
    saveSession({
      stage: stage.value, token: token.value, user: user.value,
      car: car.value, capacity: capacity.value, remaining: remaining.value,
      mode: mode.value, degree: degree.value, hao: hao.value,
      pile: pile.value, pileLabel: pileLabel.value,
      billId: billId.value, during: during.value, pileQueue: pileQueue.value,
      waitingSlots: waitingSlots.value, waitingTotal: waitingTotal.value,
      waitingCapacity: waitingCapacity.value,
      faultWaitingSlots: faultWaitingSlots.value, faultWaitingTotal: faultWaitingTotal.value,
      carState: carState.value,
    })
  }

  function applyProfile(data) {
    user.value = data.user_name
    car.value = data.car_id
    capacity.value = data.car_capacity
    remaining.value = data.remaining ?? 0
    persist()
  }

  function setLoginData(data, phone) {
    user.value = phone
    token.value = data.token
    car.value = data.car_id
    capacity.value = data.car_capacity
    remaining.value = data.remaining ?? 0
    stage.value = STAGES.SUBMIT
    degree.value = 0
    hao.value = null
    pile.value = null
    pileLabel.value = null
    billId.value = null
    during.value = ''
    persist()
  }

  async function refreshProfile() {
    if (!token.value) return null
    const data = await post('/user/getProfile', {}, token.value)
    if (data.code === 1) {
      applyProfile(data.data)
      return data.data
    }
    return null
  }

  async function pingOnline() {
    if (!token.value) return
    await post('/user/heartbeat', {}, token.value)
  }

  function logout() {
    stage.value = STAGES.SUBMIT
    token.value = null
    user.value = null
    car.value = null
    capacity.value = null
    remaining.value = null
    mode.value = '快充'
    degree.value = 0
    hao.value = null
    pile.value = null
    pileLabel.value = null
    billId.value = null
    during.value = ''
    initialQueueLen.value = null
    pileQueue.value = []
    waitingSlots.value = []
    waitingTotal.value = null
    waitingCapacity.value = null
    faultWaitingSlots.value = []
    faultWaitingTotal.value = null
    carState.value = null
    loop.value = false
    saveSession(null)
  }

  function isLoggedIn() {
    return !!token.value
  }

  function updateFromState(data) {
    if (data.queue_num) hao.value = data.queue_num
    if (data.request_mode) mode.value = data.request_mode === 'F' ? '快充' : '慢充'
    if (data.request_amount != null) degree.value = data.request_amount
    if (data.pile_id != null) pile.value = data.pile_id
    if (data.pile_label) pileLabel.value = data.pile_label
    if (data.pile_queue) pileQueue.value = data.pile_queue
    persist()
  }

  return {
    stage, token, user, car, capacity, remaining, mode, degree, hao, pile, pileLabel, billId, during,
    initialQueueLen, pileQueue, waitingSlots, waitingTotal, waitingCapacity,
    faultWaitingSlots, faultWaitingTotal, carState,
    backward, loop, currentTime,
    setLoginData, applyProfile, refreshProfile, pingOnline, logout, isLoggedIn, persist, updateFromState,
  }
})
