import { Link } from 'react-router-dom'

function LoginPage() {
  return (
    <div>
      <h1>로그인 (SCR-01)</h1>
      {/* 임시: 로그인 붙이기 전 화면 이동 확인용 */}
      <Link to="/user">거래처 화면</Link> | <Link to="/admin">관리자 화면</Link>
    </div>
  )
}

export default LoginPage