# 最新需求：2 个快充 + 3 个慢充；N/M 可在验收测试时调整
FastChargingPileNum = 2
TrickleChargingPileNum = 3
WaitingAreaSize = 6       # 等候区车位容量 N
ChargingQueueLen = 2      # 每桩排队队列长度 M

FastChargingPower = 30.0
SlowChargingPower = 10.0

PeakRate = 1.0
NormalRate = 0.7
OffPeakRate = 0.4
ServiceFeeRate = 0.8

# 故障重调度模式: "priority" 优先级调度 | "time_order" 时间顺序调度
FaultDispatchMode = "priority"
