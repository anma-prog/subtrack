import {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  ReactNode,
} from 'react'
import { authAPI } from '../services/api'
import { User, Token } from '../types'

interface AuthContextType {
  user: User | null
  token: string | null
  isLoading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (email: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextType | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [token, setToken] = useState<string | null>(
    localStorage.getItem('subtrack_token')
  )
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    if (!token) {
      setIsLoading(false)
      return
    }
    authAPI.me()
      .then((res) => setUser(res.data))
      .catch(() => {
        localStorage.removeItem('subtrack_token')
        setToken(null)
      })
      .finally(() => setIsLoading(false))
  }, [token])

  const login = useCallback(
    async (email: string, password: string) => {
      const res = await authAPI.login(email, password)
      const data: Token = res.data
      localStorage.setItem('subtrack_token', data.access_token)
      setToken(data.access_token)
      const meRes = await authAPI.me()
      setUser(meRes.data)
    },
    []
  )

  const register = useCallback(
    async (email: string, password: string) => {
      await authAPI.register(email, password)
      await login(email, password)
    },
    [login]
  )

  const logout = useCallback(() => {
    localStorage.removeItem('subtrack_token')
    setToken(null)
    setUser(null)
  }, [])

  if (isLoading) {
    return (
      <div className="min-h-screen grid place-items-center bg-paper">
        <div className="spinner" />
      </div>
    )
  }

  return (
    <AuthContext.Provider
      value={{ user, token, isLoading, login, register, logout }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = (): AuthContextType => {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return ctx
}
