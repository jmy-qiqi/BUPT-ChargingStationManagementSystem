import { post } from '../api/request'
import { useUserStore } from '../stores/user'
import { STAGES, ftToMode } from '../utils/helpers'

export function useChargingApi() {
  const store = useUserStore()

  async function getTime() {
    const data = await post('/getTime')
    if (data.code === 1) store.currentTime = data.data.time
    return data
  }

  async function queryCarState() {
    const data = await post('/user/queryCarState', { car_id: store.car }, store.token)
    if (data.code === 0) return data

    const d = data.data
    store.hao = d.queue_num
    store.mode = ftToMode(d.request_mode)
    store.degree = d.request_amount
    if (d.pile_id != null) store.pile = d.pile_id
    if (d.pile_label) store.pileLabel = d.pile_label
    if (d.pile_queue) store.pileQueue = d.pile_queue
    if (d.waiting_slots) store.waitingSlots = d.waiting_slots
    if (d.waiting_total != null) store.waitingTotal = d.waiting_total
    if (d.waiting_capacity != null) store.waitingCapacity = d.waiting_capacity
    if (d.fault_waiting_slots) store.faultWaitingSlots = d.fault_waiting_slots
    if (d.fault_waiting_total != null) store.faultWaitingTotal = d.fault_waiting_total
    store.carState = d.car_state

    const stateMap = {
      '处于充电区': STAGES.WAIT_FOR_CHARGE,
      '允许充电': STAGES.CHARGE,
      '处于等候区': STAGES.WAIT,
      '故障等候重调度': STAGES.WAIT_FOR_CHARGE,
      '充电结束': STAGES.PAY,
      '空闲': STAGES.SUBMIT,
      '正在充电': STAGES.CHARGE,
    }
    if (stateMap[d.car_state]) store.stage = stateMap[d.car_state]
    store.persist()

    return { ...data, frontNum: d.car_position != null ? d.car_position - 1 : null }
  }

  async function getChargingState() {
    return post('/user/getChargingState', { car_id: store.car }, store.token)
  }

  return { getTime, queryCarState, getChargingState }
}
