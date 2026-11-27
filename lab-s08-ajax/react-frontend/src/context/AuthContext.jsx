import { createContext, useState, useCallback, useEffect } from 'react'
import { clearAuthTokens, hasAuthTokens } from '../services/apiClient'

export const AuthContext = createContext({
  user: null,
  token: null,
  login: () => {},
  logout: () => {},
  isAuthenticated: false,
})

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem('user') || 'null') } catch { return null }
  })
  // The API client module is the only owner of access/refresh token storage.
  useEffect(() => {
    if (!hasAuthTokens()) { localStorage.removeItem('user'); setUser(null) }
    const expire = () => { localStorage.removeItem('user'); setUser(null) }
    window.addEventListener('auth:expired', expire)
    return () => window.removeEventListener('auth:expired', expire)
  }, [])

  const login = useCallback((userData) => {
    localStorage.setItem('user', JSON.stringify(userData))
    setUser(userData)
  }, [])

  const logout = useCallback(() => {
    localStorage.removeItem('user')
    clearAuthTokens()
    setUser(null)
  }, [])

  const isAuthenticated = Boolean(user && hasAuthTokens())

  return (
    <AuthContext.Provider value={{ user, login, logout, isAuthenticated }}>
      {children}
    </AuthContext.Provider>
  )
}
