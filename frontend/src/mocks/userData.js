// 가짜 데이터. 모양은 API 명세 3·5번 응답과 같다
export const contract = {
  contract_id: 'CT-20261019-CL001',
  start_date: '2026-10-19',
  end_date: '2026-11-01',
  items: [
    { item_code: '211', kind_code: '06', item_name: '배추', kind_name: '월동', category: '채소', unit_price: 1180 },
    { item_code: '231', kind_code: '06', item_name: '무', kind_name: '월동', category: '채소', unit_price: 1050 },
    { item_code: '213', kind_code: '00', item_name: '시금치', kind_name: '시금치', category: '채소', unit_price: 4870 },
    { item_code: '252', kind_code: '00', item_name: '미나리', kind_name: '미나리', category: '나물', unit_price: 5320 },
    { item_code: 'J1018', kind_code: '00', item_name: '냉이', kind_name: '냉이', category: '나물', unit_price: 7450 },
    { item_code: '411', kind_code: '05', item_name: '사과', kind_name: '후지', category: '과일', unit_price: 4980 },
    { item_code: '412', kind_code: '01', item_name: '배', kind_name: '신고', category: '과일', unit_price: 4260 },
    { item_code: '315', kind_code: '00', item_name: '느타리버섯', kind_name: '느타리버섯', category: '버섯', unit_price: 3640 },
    { item_code: '151', kind_code: '00', item_name: '고구마', kind_name: '밤', category: '서류', unit_price: 4120 },
    { item_code: '152', kind_code: '01', item_name: '감자', kind_name: '수미(노지)', category: '서류', unit_price: 2350 },
  ],
}

export const orders = [
  { order_id: 'ORD-20261029-0002', order_date: '2026-10-29', status: '접수', shipped_date: null, total_amount: 525000, line_count: 2 },
  { order_id: 'ORD-20261028-0001', order_date: '2026-10-28', status: '출고', shipped_date: '2026-10-28', total_amount: 682400, line_count: 2 },
  { order_id: 'ORD-20261027-0003', order_date: '2026-10-27', status: '취소', shipped_date: null, total_amount: 236000, line_count: 1 },
]