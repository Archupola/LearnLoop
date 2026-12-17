import { useCallback, useEffect, useState } from 'react'
import { api } from './api'

/** Load a GET endpoint with loading/error state. */
export function useApi(path) {
  const [state, set] = useState({ loading: true })
  const [n, setN] = useState(0)
  useEffect(() => {
    let live = true
    set({ loading: true })
    api(path).then(
      (data) => live && set({ data }),
      (e) => live && set({ error: e.message }),
    )
    return () => { live = false }
  }, [path, n])
  const reload = useCallback(() => setN((x) => x + 1), [])
  return { ...state, reload }
}
