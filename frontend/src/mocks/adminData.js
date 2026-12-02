// 가짜 데이터. 품종 코드·이름은 data/품종_소비기한.csv, 로트는 API 27번 모양 (기준 날짜 2026-10-30)
export const products = [
  { item_code: '253', kind_code: '00', item_name: '깻잎', kind_name: '깻잎', category: '채소', shelf_days: 6 },
  { item_code: '245', kind_code: '00', item_name: '양파', kind_name: '양파', category: '채소',shelf_days: 21 },
  { item_code: '211', kind_code: '06', item_name: '배추', kind_name: '월동', category: '채소', shelf_days: 21 },
  { item_code: '252', kind_code: '00', item_name: '미나리', kind_name: '미나리', category: '나물', shelf_days:14 },
  { item_code: '226', kind_code: '00', item_name: '딸기', kind_name: '딸기', category: '과일', shelf_days: 5 },
  { item_code: '411', kind_code: '05', item_name: '사과', kind_name: '후지', category: '과일', shelf_days:21 },
  { item_code: '317', kind_code: '00', item_name: '새송이버섯', kind_name: '새송이버섯', category: '버섯', shelf_days: 4 },
  { item_code: '151', kind_code: '00', item_name: '고구마', kind_name: '밤', category: '서류', shelf_days: 21 },
  { item_code: '152', kind_code: '01', item_name: '감자', kind_name: '수미(노지)', category: '서류', shelf_days: 21 },
]

export const lots = [
  { lot_id: 'LOT-20261023-000001', item_code: '253', kind_code: '00', auction_date: '2026-10-23', expire_date: '2026-10-29', in_qty: 60, in_price: 6500, current_qty: 0, discarded_qty: 10, discarded_date: '2026-10-30'},
  { lot_id: 'LOT-20261026-000003', item_code: '253', kind_code: '00', auction_date: '2026-10-26', expire_date: '2026-11-01', in_qty: 60, in_price: 6800, current_qty: 25 },
  { lot_id: 'LOT-20261028-000002', item_code: '253', kind_code: '00', auction_date: '2026-10-28', expire_date: '2026-11-03', in_qty: 80, in_price: 7100, current_qty: 80 },
  { lot_id: 'LOT-20261030-000004', item_code: '253', kind_code: '00', auction_date: '2026-10-30', expire_date: '2026-11-05', in_qty: 50, in_price: 6900, current_qty: 50 },
  { lot_id: 'LOT-20261020-000001', item_code: '245', kind_code: '00', auction_date: '2026-10-20', expire_date: '2026-11-10', in_qty: 1500, in_price: 980, current_qty: 640 },
  { lot_id: 'LOT-20261029-000001', item_code: '252', kind_code: '00', auction_date: '2026-10-29', expire_date: '2026-11-12', in_qty: 70, in_price: 4500, current_qty: 70 },
  { lot_id: 'LOT-20261022-000002', item_code: '411', kind_code: '05', auction_date: '2026-10-22', expire_date: '2026-11-12', in_qty: 400, in_price: 4100, current_qty: 310 },
  { lot_id: 'LOT-20261027-000001', item_code: '317', kind_code: '00', auction_date: '2026-10-27', expire_date: '2026-10-31', in_qty: 120, in_price: 3300, current_qty: 45 },
  { lot_id: 'LOT-20261030-000001', item_code: '151', kind_code: '00', auction_date: '2026-10-30', expire_date: '2026-11-20', in_qty: 900, in_price: 3000, current_qty: 780 },
  { lot_id: 'LOT-20261025-000002', item_code: '152', kind_code: '01', auction_date: '2026-10-25', expire_date: '2026-11-15', in_qty: 1300, in_price: 1800, current_qty: 1100 },
  { lot_id: 'LOT-20261030-000002', item_code: '152', kind_code: '01', auction_date: '2026-10-30', expire_date: '2026-11-20', in_qty: 1300, in_price: 1800, current_qty: 1300 },
]

// 출고 전(접수) 주문 수량 합계, 키는 'item_code-kind_code'
export const pendingQty = { '253-00': 40, '226-00': 30, '151-00': 120, '152-01': 80 }

// API 40번 요약 카드 (화면설계서 SCR-04 예시 값). expiring_lots 는 api 에서 로트로 센다
export const dashboardSummary = {
  yesterday_sales: 3482000,
  yesterday_ship_count: 18,
  month_discard_loss: 412300,
  month_discard_lots: 23,
  pending_orders: 12,
  short_orders: 1,
}

// API 35번 중 로트로 계산할 수 없는 알림 (계약·거래처 가짜 데이터가 아직 없어서 고정)
export const fixedAlerts = [
  { type: 'price', contract_id: 'CT-20261019-CL001', client_name: '싱싱마트', item_code: '242', kind_code: '00', item_name: '풋고추', kind_name: '풋고추(녹광 등)', valid_from: '2026-10-19', unit_price: 6280, recent3_price: 5900, margin_now: 0.0644 },
  { type: 'contract', contract_id: 'CT-20261102-CL001', client_name: '싱싱마트', start_date: '2026-11-02' },
  { type: 'contract', contract_id: 'CT-20261102-CL002', client_name: '한빛식자재', start_date: '2026-11-02' },
  { type: 'contract', contract_id: 'CT-20261102-CL003', client_name: '그린푸드', start_date: '2026-11-02' },
  { type: 'forecast', client_id: 'CL-003', client_name: '그린푸드', record_days: 3 },
]

// API 40번 sales 모양의 주별 판매 (가짜). 08-03(월)부터 10-26(월)까지 13주, 분류마다 주 매출 기준값에서 ±20% 흔든다
// 기준값 합은 주 2,390만 원 ≈ 요약 카드 '어제 매출' 348만 원 × 주 6~7일
const CATEGORY_WEEK = { 채소: [8800000, 1800], 나물: [2200000, 5000], 과일: [7000000, 4500], 버섯: [1500000, 3500], 서류: [4400000, 2500] } // [주 매출 기준(원), 원/kg]
export const weeklySales = Array.from({ length: 13 }, (_, i) => {
  const monday = new Date(Date.UTC(2026, 7, 3 + i * 7)).toISOString().slice(0, 10)
  return Object.entries(CATEGORY_WEEK).map(([key, [base, price]], k) => {
    const amount = Math.round((base * (1 + 0.2 * Math.sin(i / 2 + k))) / 1000) * 1000
    return { period: monday, key, sold_qty: Math.round(amount / price), sales_amount: amount }
  })
}).flat()

// 거래처마다 분류별 몫 (가짜). 분류마다 두 거래처 합이 1 이라 거래처별 합 = 분류별 합 (API 40)
// 그린푸드는 10-27 에 등록해 출고가 없어서 뺀다 (출고 없는 거래처는 API 응답에 안 나옴)
export const clientShares = [
  { client_id: 'CL-001', name: '싱싱마트', share: { 채소: 0.45, 나물: 0.7, 과일: 0.6, 버섯: 0.35, 서류: 0.55 } },
  { client_id: 'CL-002', name: '한빛식자재', share: { 채소: 0.55, 나물: 0.3, 과일: 0.4, 버섯: 0.65, 서류: 0.45 } },
]