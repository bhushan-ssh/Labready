import { CONDITIONS } from './labels.js'

/** A PC drawn as a small monitor. The screen shows its condition. */
export default function Monitor({ condition }) {
  return (
    <span className={`monitor ${condition}`} aria-hidden="true">
      <span className="screen">{CONDITIONS[condition].symbol}</span>
    </span>
  )
}
