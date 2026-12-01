import { useState } from 'react'
import { Navigate } from 'react-router-dom'
import { homePath, useAuth } from '../auth/AuthContext'

function LoginPage() {
  const { account, login } = useAuth()
  const [error, setError] = useState('')

  // 로그인 성공하면 account가 생겨서 여기서 자동으로 홈으로 간다
  if (account) return <Navigate to={homePath(account.role)} replace />

  function handleSubmit(e) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    if (!login(form.get('login_id').trim(), form.get('password'))) {
      setError('아이디 또는 비밀번호가 맞지 않습니다')
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <h1>FreshFlow 로그인</h1>
      <label>
        아이디 <input name="login_id" autoComplete="username" required />
      </label>
      <label>
        비밀번호 <input name="password" type="password" autoComplete="current-password" required />
      </label>
      {error && <p role="alert">{error}</p>}
      <button type="submit">로그인</button>
    </form>
  )
}

export default LoginPage