import { clientShares, dashboardSummary, fixedAlerts, lots, pendingQty, products, weeklySales } from '../mocks/adminData'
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


const productOf = (l) => products.find((p) => keyOf(p) === keyOf(l))

// API 27번 (값을 비우면 걸러내지 않는다, 최근 입고 먼저)
export async function getLots({ from = '', to = '', remaining = false } = {}) {
  return lots
    .filter(
      (l) =>
        (!from || l.auction_date >= from) &&
        (!to || l.auction_date <= to) &&
        (!remaining || l.current_qty > 0),
    )
    .map((l) => {
      const p = productOf(l)
      return {
        ...l,
        item_name: p.item_name,
        kind_name: p.kind_name,
        discarded_qty: l.discarded_qty ?? 0,
        discarded_date: l.discarded_date ?? null,
      }
    })
    .sort((a, b) => b.auction_date.localeCompare(a.auction_date))
}

// API 28번 (소비기한만 고친다)
export async function updateLotExpire(lotId, expireDate) {
  const lot = lots.find((l) => l.lot_id === lotId)
  if (!lot) throw new Error('없는 입고 건입니다') // 실제 API는 404
  if (lot.discarded_qty) throw new Error('이미 폐기한 입고 건입니다') // 실제 API는 400
  if (expireDate < lot.auction_date) throw new Error('소비기한은 입고일보다 앞일 수 없습니다') // 400
  lot.expire_date = expireDate
  return lot
}

const isPositiveInt = (s) => /^[1-9]\d*$/.test(s ?? '')
// 2026-02-30 같은 없는 날짜는 다음 달로 넘어가서 원래 글자와 달라진다
const isDate = (s) => !Number.isNaN(Date.parse(s)) && new Date(s).toISOString().slice(0, 10) === s
const addDays = (date, n) => {
  const d = new Date(date) // 'YYYY-MM-DD' 는 UTC 자정으로 읽힌다
  d.setUTCDate(d.getUTCDate() + n)
  return d.toISOString().slice(0, 10)
}

// API 26번
// shortcut: 서버가 할 CSV 검사를 브라우저에서 흉내 낸다 (따옴표 든 칸은 못 읽음). axios 로 바꿀 때 지우되, 같은 낙찰 줄 검사는 서버에 없으니 화면(LotsTab)으로 옮긴다
export async function uploadLots(file) {
  const lines = (await file.text()).trim().split(/\r?\n/).slice(1) // 첫 줄은 제목
  if (lines.length === 0) throw new Error('입고할 줄이 없습니다')

  const errors = []
  const seen = new Set() // 파일 안에서 본 줄
  const rows = lines.map((line, i) => {
    const row = i + 2 // 파일 줄 번호 (제목 = 1)
    const [item_code, kind_code, auction_date, in_qty, in_price] = line.split(',').map((s) => s.trim())
    const p = products.find((it) => it.item_code === item_code && it.kind_code === kind_code)
    if (!p) errors.push({ row, message: `없는 품종 코드 (${item_code}/${kind_code})` })
    if (!isDate(auction_date)) errors.push({ row, message: '경매일 형식이 틀렸습니다 (YYYY-MM-DD)' })
    else if (auction_date > TODAY) errors.push({ row, message: '경매일이 기준 날짜보다 뒤입니다' })
    if (!isPositiveInt(in_qty)) errors.push({ row, message: '입고량은 1 이상 정수여야 합니다' })
    if (!isPositiveInt(in_price)) errors.push({ row, message: '낙찰가는 1 이상 정수여야 합니다' })
    // 품종·경매일·입고량·낙찰가가 모두 같으면 같은 낙찰로 본다
    const key = [item_code, kind_code, auction_date, in_qty, in_price].join(',')
    if (seen.has(key)) errors.push({ row, message: '파일 안에 같은 줄이 있습니다' })
    else if (lots.some((l) => [l.item_code, l.kind_code, l.auction_date, l.in_qty, l.in_price].join(',') === key))
      errors.push({ row, message: '이미 입고된 줄입니다' })
    seen.add(key)
    return { p, auction_date, in_qty: Number(in_qty), in_price: Number(in_price) }
  })
  // 한 줄이라도 틀리면 아무것도 저장하지 않는다
  if (errors.length) throw Object.assign(new Error('CSV에 오류가 있습니다'), { errors })

  const lotIds = rows.map(({ p, auction_date, in_qty, in_price }) => {
    const sameDay = lots.filter((l) => l.auction_date === auction_date)
    const seq = Math.max(0, ...sameDay.map((l) => Number(l.lot_id.slice(-6)))) + 1
    const lot_id = `LOT-${auction_date.replaceAll('-', '')}-${String(seq).padStart(6, '0')}`
    lots.push({
      lot_id,
      item_code: p.item_code,
      kind_code: p.kind_code,
      auction_date,
      expire_date: addDays(auction_date, p.shelf_days),
      in_qty,
      in_price,
      current_qty: in_qty,
    })
    return lot_id
  })
  return { saved: lotIds.length, lot_ids: lotIds }
}

const itemOf = ({ item_code, kind_code, item_name, kind_name }) => ({ item_code, kind_code, item_name, kind_name })
// 소비기한이 0~2일 남고 남은 양이 있는 로트
const expiringLots = () =>
  lots.filter((l) => l.current_qty > 0 && l.expire_date >= TODAY && daysLeft(l.expire_date) <= 2)

// API 35번 (type 을 비우면 다섯 종류 모두)
export async function getAlerts(type = '') {
  const expiry = expiringLots().map((l) => ({
    type: 'expiry',
    lot_id: l.lot_id,
    ...itemOf(productOf(l)),
    expire_date: l.expire_date,
    days_left: daysLeft(l.expire_date),
    current_qty: l.current_qty,
  }))
  const stock = (await getInventory())
    .filter((r) => r.pending_qty > r.stock_qty)
    .map((r) => ({ type: 'stock', ...itemOf(r), available_qty: r.stock_qty, need_qty: r.pending_qty - r.stock_qty }))
  const all = [...expiry, ...stock, ...fixedAlerts]
  return type ? all.filter((a) => a.type === type) : all
}

// shortcut: 주를 월요일이 속한 달에 통째로 넣는다 (두 달에 걸친 주도 나누지 않음). 실제 API는 날짜별로 합친다
const byMonth = (rows) => {
  const months = new Map()
  for (const r of rows) {
    const period = `${r.period.slice(0, 8)}01`
    const key = `${period}|${r.key}`
    const prev = months.get(key) ?? { period, key: r.key, sold_qty: 0, sales_amount: 0 }
    months.set(key, { ...prev, sold_qty: prev.sold_qty + r.sold_qty, sales_amount: prev.sales_amount + r.sales_amount })
  }
  return [...months.values()]
}

// API 40번 (기간은 가짜 데이터 전체, group=category 만)
export async function getDashboard({ unit = 'week' } = {}) {
  const total = weeklySales.reduce((sum, r) => sum + r.sales_amount, 0)
  return {
    summary: { ...dashboardSummary, expiring_lots: expiringLots().length },
    sales: unit === 'month' ? byMonth(weeklySales) : weeklySales,
    clients: clientShares.map(({ share, ...c }) => ({ ...c, sales_amount: Math.round(total * share) })),
  }
}