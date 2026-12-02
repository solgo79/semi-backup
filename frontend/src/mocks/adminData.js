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