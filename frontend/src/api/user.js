import { contract, orders } from '../mocks/userData'

const TODAY = '2026-10-30' // 기준 날짜 (가짜)

// shortcut: 가짜 데이터를 돌려준다. 로그인 연결 단계에서 axios 호출로 바꾼다 (모양은 API 명세 그대로)

// API 3번
export async function getContract() {
  return contract
}

// API 4번
export async function createOrder(lines) {
  const orderLines = lines.map((line, i) => {
    const item = contract.items.find(
      (it) => it.item_code === line.item_code && it.kind_code === line.kind_code,
    )
    return {
      line_no: i + 1,
      ...line,
      item_name: item.item_name,
      kind_name: item.kind_name,
      unit_price: item.unit_price,
      amount: line.qty * item.unit_price,
    }
  })
  const todayCount = orders.filter((o) => o.order_date === TODAY).length
  const order = {
    order_id: `ORD-${TODAY.replaceAll('-', '')}-${String(todayCount + 1).padStart(4, '0')}`,
    contract_id: contract.contract_id,
    order_date: TODAY,
    status: '접수',
    total_amount: orderLines.reduce((sum, l) => sum + l.amount, 0),
    lines: orderLines,
  }
  orders.unshift({
    order_id: order.order_id,
    order_date: order.order_date,
    status: order.status,
    shipped_date: null,
    total_amount: order.total_amount,
    line_count: orderLines.length,
  })
  return order
}

// API 5번 (값을 비우면 걸러내지 않는다)
export async function getOrders({ from = '', to = '', status = '' } = {}) {
  return orders.filter(
    (o) =>
      (!from || o.order_date >= from) &&
      (!to || o.order_date <= to) &&
      (!status || o.status === status),
  )
}

// API 8번
export async function cancelOrder(orderId) {
  const order = orders.find((o) => o.order_id === orderId)
  if (!order) throw new Error('없는 주문입니다') // 실제 API는 404
  if (order.status === '출고') throw new Error('출고된 주문은 취소할 수 없습니다') // 실제 API는 409
  order.status = '취소' // 이미 취소면 그대로 (API: 200)
  return { order_id: order.order_id, status: order.status }
}