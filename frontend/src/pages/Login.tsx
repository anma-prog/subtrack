import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../store/auth'
import { errorText } from '../services/api'

export default function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [isRegister, setIsRegister] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { user, login, register } = useAuth()
  const navigate = useNavigate()

  if (user) {
    return <Navigate to="/" replace />
  }

  const handle = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      if (isRegister) await register(email, password)
      else await login(email, password)
      navigate('/', { replace: true })
    } catch (err) {
      setError(errorText(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen grid lg:grid-cols-2">
      <section className="hidden lg:flex flex-col justify-between bg-ink text-paper p-12">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-clay grid place-items-center font-display text-lg">S</div>
          <span className="font-display text-2xl">SubTrack</span>
        </div>
        <div>
          <p className="font-display text-5xl leading-tight max-w-md">
            Все подписки на одном столе, без сюрпризов в конце месяца.
          </p>
          <p className="mt-6 text-white/60 max-w-sm">
            Сроки, категории и короткий разговор с Алисой — чтобы добавить Кинопоиск, не открывая форму.
          </p>
        </div>
        <p className="text-sm text-white/40">Данные привязаны к аккаунту и доступны с любого устройства.</p>
      </section>

      <section className="flex items-center justify-center px-5 py-12">
        <div className="w-full max-w-md">
          <div className="lg:hidden flex items-center gap-3 mb-8">
            <div className="w-9 h-9 rounded-xl bg-ink text-paper grid place-items-center font-display">S</div>
            <span className="font-display text-2xl">SubTrack</span>
          </div>
          <h1 className="font-display text-4xl">{isRegister ? 'Новый аккаунт' : 'С возвращением'}</h1>
          <p className="text-ink-soft mt-2 mb-8">
            {isRegister ? 'Пароль от 6 символов. Почта нужна только для входа.' : 'Войдите, чтобы увидеть свои подписки.'}
          </p>
          {error && (
            <div className="bg-clay-soft text-clay text-sm px-3 py-2 rounded-xl mb-4">{error}</div>
          )}
          <form onSubmit={handle} className="space-y-4">
            <label className="block">
              <span className="block text-sm font-medium mb-1.5">Email</span>
              <input
                type="email"
                required
                className="w-full bg-card border border-line rounded-xl px-3 py-2.5 outline-none focus:ring-2 focus:ring-pine/30"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </label>
            <label className="block">
              <span className="block text-sm font-medium mb-1.5">Пароль</span>
              <input
                type="password"
                required
                minLength={isRegister ? 6 : 1}
                className="w-full bg-card border border-line rounded-xl px-3 py-2.5 outline-none focus:ring-2 focus:ring-pine/30"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </label>
            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 rounded-xl bg-pine text-white font-semibold hover:bg-pine-dark disabled:opacity-60 transition"
            >
              {loading ? 'Секунду…' : isRegister ? 'Создать аккаунт' : 'Войти'}
            </button>
          </form>
          <p className="text-sm text-ink-soft mt-6">
            {isRegister ? 'Уже есть аккаунт?' : 'Ещё нет аккаунта?'}
            <button
              onClick={() => {
                setIsRegister(!isRegister)
                setError('')
              }}
              className="text-pine font-semibold ml-1"
            >
              {isRegister ? 'Войти' : 'Зарегистрироваться'}
            </button>
          </p>
        </div>
      </section>
    </div>
  )
}
