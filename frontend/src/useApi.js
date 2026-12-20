import { useCallback, useEffect, useState } from 'react'
import { get } from './api.js'

/**
 * Load data from the API. reload() refreshes it while keeping the old data visible.
 * Pass null as the path to load nothing.
 */
export function useApi(path) {
  const [state, setState] = useState({ path, data: null, error: null })
  const [version, setVersion] = useState(0)

  useEffect(() => {
    if (path === null) return
    const controller = new AbortController()
    get(path, controller.signal)
      .then((data) => setState({ path, data, error: null }))
      .catch((error) => {
        if (error.name !== 'AbortError') setState({ path, data: null, error })
      })
    return () => controller.abort()
  }, [path, version])

  const reload = useCallback(() => setVersion((v) => v + 1), [])
  // Never show the previous page's data while a new path loads.
  const current = state.path === path ? state : { data: null, error: null }
  return { data: current.data, error: current.error, reload }
}
