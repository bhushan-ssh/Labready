/** Draw a QR code from rows of 1s and 0s. Phones need the blank border to scan it. */
export default function QrCode({ modules, label }) {
  const border = 4
  const size = modules.length + border * 2
  const path = modules
    .flatMap((row, y) =>
      [...row].map((cell, x) => (cell === '1' ? `M${x + border} ${y + border}h1v1h-1z` : '')),
    )
    .join('')
  return (
    <svg
      className="qr"
      viewBox={`0 0 ${size} ${size}`}
      role="img"
      aria-label={label}
      shapeRendering="crispEdges"
    >
      <rect width={size} height={size} fill="#fff" />
      <path d={path} fill="#000" />
    </svg>
  )
}
