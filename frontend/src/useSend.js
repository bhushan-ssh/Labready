import { useState } from 'react'
import { post } from './api.js'

/** Send a change, show the result, then refresh the page's data. */
export function useSend(reload) {
  const [message, setMessage] = useState(null)
  const [busy, setBusy] = useState(false)

  async function send(path, body, success) {
    setBusy(true)
    setMessage(null)
    try {
      await post(path, body)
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

  return { send, busy, message }
}
