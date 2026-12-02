import { useEffect, useState } from 'react'
import { getInventory, getInventoryLots } from '../../api/admin'
import { CATEGORIES, fmt, keyOf, nameOf } from '../../utils/format'
import LotsTab from './LotsTab'
import './InventoryPage.css'

const STOCK_FILTERS = {
  전체: () => true,
  '임박 있음': (r) => r.expiring_qty > 0,
  부족: (r) => r.pending_qty > r.stock_qty,
  '재고 없음': (r) => r.stock_qty === 0,
}

function InventoryPage() {
  const [rows, setRows] = useState(null)
  const [category, setCategory] = useState('전체')
  const [q, setQ] = useState('')
  const [stockFilter, setStockFilter] = useState('전체')
  const [selected, setSelected] = useState(null) // 누른 품종 행
  const [lots, setLots] = useState([])
  const [tab, setTab] = useState('품종별 재고')

  // 입고 로트 탭에서 고친 내용이 보이게, 이 탭으로 올 때마다 다시 받는다
  useEffect(() => {
    if (tab === '품종별 재고') getInventory().then(setRows)
  }, [tab])

  useEffect(() => {
    if (!selected) return
    let ignore = false // 다른 품종을 빨리 누를 때 늦게 온 예전 응답은 버린다
    getInventoryLots(selected.item_code, selected.kind_code).then((data) => {
      if (!ignore) setLots(data)
    })
    return () => {
      ignore = true
    }
  }, [selected])

  if (!rows) return <p>불러오는 중…</p>

  const shown = rows.filter(
    (r) =>
      (category === '전체' || r.category === category) &&
      nameOf(r).includes(q.trim()) &&
      STOCK_FILTERS[stockFilter](r),
  )

  return (
    <div>
      <h1>재고·입고</h1>

      <div className="tabs">
        {['품종별 재고', '입고 로트'].map((t) => (
          <button
            key={t}
            type="button"
            className={t === tab ? 'tab is-active' : 'tab'}
            aria-pressed={t === tab}
            onClick={() => {
              setTab(t)
              setSelected(null)
            }}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === '입고 로트' ? (
        <LotsTab />
      ) : (
        <>

      <div className="inventory-filters">
        {CATEGORIES.map((c) => (
          <button
            key={c}
            type="button"
            className={c === category ? 'btn btn-primary' : 'btn'}
            aria-pressed={c === category}
            onClick={() => setCategory(c)}
          >
            {c}
          </button>
        ))}
        <select
          className="input"
          aria-label="재고 상태"
          value={stockFilter}
          onChange={(e) => setStockFilter(e.target.value)}
        >
          {Object.keys(STOCK_FILTERS).map((f) => (
            <option key={f}>{f}</option>
          ))}
        </select>
        <input
          className="input"
          type="search"
          placeholder="품종 검색"
          aria-label="품종 검색"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      </div>

      <table className="table inventory-table">
        <thead>
          <tr>
            <th>품종</th>
            <th>분류</th>
            <th className="num">재고(kg)</th>
            <th className="num">출고 전 주문</th>
            <th className="num">쓸 수 있는 재고</th>
            <th className="num">임박(2일 이내)</th>
            <th>가장 빠른 소비기한</th>
            <th className="num">로트 수</th>
          </tr>
        </thead>
        <tbody>
          {shown.map((r) => {
            const shortage = r.pending_qty - r.stock_qty
            const isSelected = selected && keyOf(selected) === keyOf(r)
            return (
              <tr key={keyOf(r)} className={isSelected ? 'is-selected' : ''}>
                <td>
                  <button type="button" className="link-btn" onClick={() => setSelected(r)}>
                    {nameOf(r)}
                  </button>
                </td>
                <td>{r.category}</td>
                <td className="num">{fmt(r.stock_qty)}</td>
                <td className="num">{fmt(r.pending_qty)}</td>
                <td className="num">
                  {fmt(r.available_qty)}
                  {shortage > 0 && <span className="warn"> ({fmt(shortage)} 부족)</span>}
                </td>
                <td className="num">
                  {r.expiring_qty > 0 ? <span className="warn">{fmt(r.expiring_qty)}</span> : 0}
                </td>
                <td>{r.nearest_expire ?? '-'}</td>
                <td className="num">{r.lot_count}</td>
              </tr>
            )
          })}
          {shown.length === 0 && (
            <tr>
              <td colSpan="8">맞는 품종이 없습니다</td>
            </tr>
          )}
        </tbody>
      </table>

      <p className="notice">소비기한이 지나면 기준 날짜를 넘길 때 자동 폐기됩니다.</p>

      {selected && (
        <section className="lot-card">
          <h2>{nameOf(selected)} 입고 로트</h2>
          {lots.length === 0 ? (
            <p>남은 로트가 없습니다</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>로트</th>
                  <th>입고일</th>
                  <th className="num">낙찰가(원/kg)</th>
                  <th className="num">입고량(kg)</th>
                  <th className="num">잔량(kg)</th>
                  <th>소비기한</th>
                  <th>상태</th>
                </tr>
              </thead>
              <tbody>
                {lots.map((l) => (
                  <tr key={l.lot_id}>
                    <td>{l.lot_id}</td>
                    <td>{l.auction_date}</td>
                    <td className="num">{fmt(l.in_price)}</td>
                    <td className="num">{fmt(l.in_qty)}</td>
                    <td className="num">{fmt(l.current_qty)}</td>
                    <td>{l.expire_date}</td>
                    <td>
                      {l.days_left <= 2 ? <span className="warn">임박 D-{l.days_left}</span> : `D-${l.days_left}`}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      )}
        </>
      )}
    </div>
  )
}

export default InventoryPage