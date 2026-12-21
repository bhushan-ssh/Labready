import { useEffect, useState } from 'react'
import { post } from './api.js'

/** Send a change, show the result, then refresh the page's data. */
export function useSend(reload) {
  const [message, setMessage] = useState(null)
  const [busy, setBusy] = useState(false)

  // Good news goes away by itself. Errors stay until the next action.
  useEffect(() => {
    if (message?.type !== 'good') return
    const timer = setTimeout(() => setMessage(null), 6000)
    return () => clearTimeout(timer)
  }, [message])

  async function run(action, success) {
    setBusy(true)
    setMessage(null)
    try {
      await action()
      setMessage({ type: 'good', text: success })
      return true
    } catch (err) {
      setMessage({ type: 'bad', text: err.message })
      return false
    } finally {
      setBusy(false)
      reload() // Someone else may have made a change too.
    }
  }

  const send = (path, body, success) => run(() => post(path, body), success)

  return { run, send, busy, message }
}
