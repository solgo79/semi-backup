export const CATEGORIES = ['전체', '채소', '나물', '과일', '버섯', '서류']
export const keyOf = (it) => `${it.item_code}-${it.kind_code}`
export const nameOf = (it) => (it.item_name === it.kind_name ? it.item_name : `${it.item_name} (${it.kind_name})`)
export const fmt = (n) => n.toLocaleString('ko-KR') // 숫자에 쉼표 (원·kg 공통)