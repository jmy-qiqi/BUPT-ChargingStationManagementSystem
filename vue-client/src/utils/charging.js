export function maxChargeable(capacity, remaining) {
  if (capacity == null || remaining == null) return 0
  return Math.max(0, Math.round((capacity - remaining) * 10) / 10)
}

export function socPercent(capacity, remaining) {
  if (!capacity) return 0
  return Math.min(100, Math.round((remaining / capacity) * 100))
}

export function wouldExceed(capacity, remaining, amount) {
  return amount + remaining > capacity + 1e-6
}
