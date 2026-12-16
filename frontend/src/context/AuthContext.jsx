import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { setUnauthorizedHandler } from '../services/api'
import { fetchCurrentUser, loginUser, registerUser } from '../services/auth'

// NOTE: the token lives in sessionStorage (cleared when the tab closes). This is a
// hackathon trade-off: any XSS could read it. See docs/security.md for production options.
const TOKEN_KEY = 'spenit.token'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => sessionStorage.getItem(TOKEN_KEY))
  const [user, setUser] = useState(null)
  // 'loading' while restoring a stored session, then 'authenticated' | 'unauthenticated'
  const [status, setStatus] = useState(() => (sessionStorage.getItem(TOKEN_KEY) ? 'loading' : 'unauthenticated'))

  const clearSession = useCallback(() => {
    sessionStorage.removeItem(TOKEN_KEY)
    setToken(null)
    setUser(null)
    setStatus('unauthenticated')
  }, [])

  // Session restoration: validate the stored token with the backend on first load.
  useEffect(() => {
    if (!token || user) return undefined
    let cancelled = false
    fetchCurrentUser(token)
      .then((profile) => {
        if (cancelled) return
        setUser(profile)
        setStatus('authenticated')
      })
      .catch(() => {
        if (!cancelled) clearSession()
      })
    return () => {
      cancelled = true
    }
  }, [token, user, clearSession])

  // Any 401 on an authenticated request ends the session (e.g. expired token).
  useEffect(() => {
    setUnauthorizedHandler(clearSession)
    return () => setUnauthorizedHandler(null)
  }, [clearSession])

  const login = useCallback(async (email, password) => {
    const { access_token: accessToken } = await loginUser({ email, password })
    const profile = await fetchCurrentUser(accessToken)
    sessionStorage.setItem(TOKEN_KEY, accessToken)
    setToken(accessToken)
    setUser(profile)
    setStatus('authenticated')
    return profile
  }, [])

  const register = useCallback(
    async (form) => {
      await registerUser(form)
      return login(form.email, form.password)
    },
    [login],
  )

  const value = useMemo(
    () => ({ user, token, status, isAuthenticated: status === 'authenticated', login, register, logout: clearSession }),
    [user, token, status, login, register, clearSession],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>')
  return ctx
}
