import { ReactNode, createContext, useContext, useEffect, useState } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { api } from './api'
import type { Me } from './types'

interface AuthValue { me: Me | null; refresh: () => Promise<void>; clear: () => void }
const Ctx = createContext<AuthValue>({ me: null, refresh: async () => {}, clear: () => {} })
export const useAuth = () => useContext(Ctx)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null)
  const [ready, setReady] = useState(false)

  const refresh = async () => {
    try { setMe(await api.get<Me>('/me')) } catch { setMe(null) }
    setReady(true)
  }
  useEffect(() => {
    void refresh()
    const drop = () => setMe(null)
    window.addEventListener('tt:unauth', drop)
    return () => window.removeEventListener('tt:unauth', drop)
  }, [])

  if (!ready) return <div className="centered muted" role="status">Loading…</div>
  return <Ctx.Provider value={{ me, refresh, clear: () => setMe(null) }}>{children}</Ctx.Provider>
}

export function RequireAuth({ children }: { children: ReactNode }) {
  const { me } = useAuth()
  const where = useLocation()
  if (!me) return <Navigate to="/login" replace state={{ from: where.pathname + where.search }} />
  return <>{children}</>
}
