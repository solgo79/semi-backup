import {
  Bar,
  BarChart,
  CartesianGrid,
  LabelList,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { CATEGORIES, fmt } from '../../utils/format'

const KINDS = CATEGORIES.slice(1) // '전체' 빼고 5개, 색은 이 순서대로 --chart-1~5
const won = (v) => `${fmt(v)}원`
// 축·막대 끝 숫자는 짧게: 1억 이상은 '1.8억', 그 아래는 '2,400만'
const short = (v) => (v >= 1e8 ? `${(v / 1e8).toFixed(1)}억` : `${fmt(Math.round(v / 10000))}만`)
const textStyle = { color: 'var(--color-text)' } // 글자는 분류 색 말고 글자 색으로
const tickStyle = { fill: 'var(--color-text-sub)', fontSize: 12 }

// API 는 [{ period, key, sales_amount }] 한 줄씩 → 차트는 기간 한 줄에 분류별 칸
function pivot(sales) {
  const byPeriod = new Map()
  for (const r of sales) {
    const row = byPeriod.get(r.period) ?? { period: r.period }
    row[r.key] = r.sales_amount
    byPeriod.set(r.period, row)
  }
  return [...byPeriod.values()]
}

// 세로축 눈금을 0·500만·1,000만처럼 딱 떨어지게: 간격은 1·2·5 × 10ⁿ 중 하나
function niceTicks(max, count = 5) {
  if (!max) return [0]
  const raw = max / count
  const pow = 10 ** Math.floor(Math.log10(raw))
  const step = [1, 2, 5, 10].find((m) => m * pow >= raw) * pow
  return Array.from({ length: Math.ceil(max / step) + 1 }, (_, i) => i * step)
}

export function SalesChart({ sales }) {
  const rows = pivot(sales)
  const ticks = niceTicks(Math.max(0, ...rows.map((r) => KINDS.reduce((sum, k) => sum + (r[k] ?? 0), 0))))
  return (
    <>
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={rows} margin={{ top: 8, right: 8, left: 8, bottom: 0 }}>
          <CartesianGrid vertical={false} stroke="var(--color-border)" />
          <XAxis
            dataKey="period"
            tickFormatter={(d) => d.slice(5)}
            tick={tickStyle}
            tickLine={false}
            axisLine={{ stroke: 'var(--color-border)' }}
          />
          <YAxis
            ticks={ticks}
            domain={[0, ticks.at(-1)]}
            tickFormatter={short}
            tick={tickStyle}
            tickLine={false}
            axisLine={false}
            width={56}
          />
          <Tooltip
            formatter={won}
            itemSorter={(item) => -KINDS.indexOf(item.dataKey)}
            itemStyle={textStyle}
            cursor={{ fill: 'var(--color-bg)' }}
          />
          <Legend itemSorter={null} formatter={(v) => <span style={textStyle}>{v}</span>} />
          {KINDS.map((k, i) => (
            <Bar
              key={k}
              dataKey={k}
              stackId="sales"
              fill={`var(--chart-${i + 1})`}
              stroke="var(--color-surface)"
              strokeWidth={1}
              maxBarSize={24}
              radius={i === KINDS.length - 1 ? [4, 4, 0, 0] : 0}
            />
          ))}
        </BarChart>
      </ResponsiveContainer>

      <details>
        <summary>표로 보기</summary>
        <table className="table">
          <thead>
            <tr>
              <th>기간</th>
              {KINDS.map((k) => (
                <th key={k} className="num">
                  {k}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.period}>
                <td>{r.period}</td>
                {KINDS.map((k) => (
                  <td key={k} className="num">
                    {fmt(r[k] ?? 0)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </>
  )
}

export function ClientSalesChart({ clients }) {
  return (
    <ResponsiveContainer width="100%" height={clients.length * 48 + 16}>
      <BarChart data={clients} layout="vertical" margin={{ top: 8, right: 64, left: 8, bottom: 8 }}>
        <XAxis type="number" hide />
        <YAxis
          type="category"
          dataKey="name"
          tick={{ fill: 'var(--color-text)', fontSize: 13 }}
          tickLine={false}
          axisLine={false}
          width={80}
        />
        <Tooltip formatter={won} itemStyle={textStyle} cursor={{ fill: 'var(--color-bg)' }} />
        <Bar dataKey="sales_amount" name="매출" fill="var(--chart-1)" maxBarSize={24} radius={[0, 4, 4, 0]}>
          <LabelList dataKey="sales_amount" position="right" formatter={short} fill="var(--color-text)" fontSize={12} />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}