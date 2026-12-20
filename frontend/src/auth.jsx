import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { get, post } from './api.js'

const AuthContext = createContext(null)

export function useAuth() {
  return useContext(AuthContext)
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [status, setStatus] = useState('loading') // loading, ready or error

  const refresh = useCallback(async () => {
    try {
      setUser(await get('/auth/me/'))
      setStatus('ready')
    } catch (error) {
      if (error.status === 403) {
        setUser(null)
        setStatus('ready')
      } else {
        // A short outage should not replace a page that is already open.
        setStatus((current) => (current === 'ready' ? current : 'error'))
      }
    }
  }, [])

  useEffect(() => {
    refresh()
    window.addEventListener('labready:forbidden', refresh)
    return () => window.removeEventListener('labready:forbidden', refresh)
  }, [refresh])

  async function login(username, password) {
    setUser(await post('/auth/login/', { username, password }))
  }

  async function signup(details) {
    setUser(await post('/auth/signup/', details))
  }

  async function logout() {
    await post('/auth/logout/')
    setUser(null)
  }

  return (
    <AuthContext value={{ user, status, refresh, login, signup, logout }}>
      {children}
    </AuthContext>
  )
}
