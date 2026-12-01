import { lots, pendingQty, products } from '../mocks/adminData'
import { keyOf } from '../utils/format'

const TODAY = '2026-10-30' // 기준 날짜 (가짜)

// shortcut: 가짜 데이터로 서버 계산을 흉내 낸다. 로그인 연결 단계에서 axios 호출로 바꾼다 (모양은 API 명세 그대로)

const daysLeft = (date) => Math.round((new Date(date) - new Date(TODAY)) / 86400000)
// 소비기한 안이고 남은 양이 있는 로트
const liveLots = (p) =>
  lots.filter(
    (l) => keyOf(l) === keyOf(p) && l.current_qty > 0 && l.expire_date >= TODAY,
  )
const sum = (list) => list.reduce((s, l) => s + l.current_qty, 0)

// API 29번
export async function getInventory() {
  return products.map((p) => {
    const mine = liveLots(p)
    const stock = sum(mine)
    const pending = pendingQty[keyOf(p)] ?? 0
    return {
      ...p,
      stock_qty: stock,
      pending_qty: pending,
      available_qty: Math.max(stock - pending, 0),
      expiring_qty: sum(mine.filter((l) => daysLeft(l.expire_date) <= 2)),
      lot_count: mine.length,
      nearest_expire: mine.map((l) => l.expire_date).sort()[0] ?? null,
    }
  })
}

// API 30번 (소비기한 이른 순)
export async function getInventoryLots(itemCode, kindCode) {
  return liveLots({ item_code: itemCode, kind_code: kindCode })
    .map((l) => ({
      lot_id: l.lot_id,
      auction_date: l.auction_date,
      in_qty: l.in_qty,
      expire_date: l.expire_date,
      days_left: daysLeft(l.expire_date),
      current_qty: l.current_qty,
      in_price: l.in_price,
    }))
    .sort((a, b) => a.expire_date.localeCompare(b.expire_date))
}