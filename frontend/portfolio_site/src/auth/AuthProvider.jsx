import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { request } from '../api'
import { AuthContext } from './useAuth'

const STORAGE_KEY = 'psm.auth'

function loadSession() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY))
  } catch {
    return null
  }
}

export function AuthProvider({ children }) {
  // session = { access, refresh, user }
  const [session, setSession] = useState(loadSession)
  const initialSession = useRef(session)

  const save = useCallback((next) => {
    if (next) localStorage.setItem(STORAGE_KEY, JSON.stringify(next))
    else localStorage.removeItem(STORAGE_KEY)
    setSession(next)
  }, [])

  // On first load, check the stored token still works; refresh it if it expired.
  useEffect(() => {
    const stored = initialSession.current
    if (!stored) return
    let cancelled = false

    async function verify() {
      try {
        const user = await request('/auth/me/', { token: stored.access })
        if (!cancelled) save({ ...stored, user })
      } catch (err) {
        if (err.status !== 401) return // server down: keep the session, try again later
        try {
          const { access } = await request('/auth/token/refresh/', {
            method: 'POST',
            body: { refresh: stored.refresh },
          })
          const user = await request('/auth/me/', { token: access })
          if (!cancelled) save({ ...stored, access, user })
        } catch {
          if (!cancelled) save(null)
        }
      }
    }
    verify()
    return () => {
      cancelled = true
    }
  }, [save])

  // SimpleJWT's TokenObtainPairView: {email, password} -> {access, refresh}
  const login = useCallback(
    async (email, password) => {
      let tokens
      try {
        tokens = await request('/auth/login/', { method: 'POST', body: { email, password } })
      } catch (err) {
        if (err.status === 401) err.message = 'Email or password is incorrect.'
        throw err
      }
      const user = await request('/auth/me/', { token: tokens.access })
      save({ ...tokens, user })
      return user
    },
    [save],
  )

  // Create the account, then get its tokens from the same token view.
  const register = useCallback(
    async (fields) => {
      await request('/auth/register/', { method: 'POST', body: fields })
      return login(fields.email, fields.password)
    },
    [login],
  )

  const logout = useCallback(() => save(null), [save])

  // Latest session for `api()` calls made from event handlers and effects.
  const sessionRef = useRef(session)
  useEffect(() => {
    sessionRef.current = session
  }, [session])
  const refreshing = useRef(null)

  /** Authenticated request. Refreshes the access token once on a 401, then retries. */
  const api = useCallback(
    async (path, options = {}) => {
      const current = sessionRef.current
      try {
        return await request(path, { ...options, token: current?.access })
      } catch (err) {
        if (err.status !== 401 || !current?.refresh) throw err
      }

      if (!refreshing.current) {
        refreshing.current = request('/auth/token/refresh/', {
          method: 'POST',
          body: { refresh: current.refresh },
        }).finally(() => {
          refreshing.current = null
        })
      }
      let access
      try {
        ;({ access } = await refreshing.current)
      } catch {
        save(null) // refresh token expired too: back to the login page
        throw new Error('Your session expired. Log in again.')
      }
      const next = { ...sessionRef.current, access }
      sessionRef.current = next
      save(next)
      return request(path, { ...options, token: access })
    },
    [save],
  )

  const value = useMemo(
    () => ({ user: session?.user ?? null, token: session?.access ?? null, login, register, logout, api }),
    [session, login, register, logout, api],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
