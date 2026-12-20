/** The result of the last action, also read out by screen readers. */
export default function Message({ message }) {
  return (
    <div role="status">
      {message && <p className={`notice ${message.type}`}>{message.text}</p>}
    </div>
  )
}
