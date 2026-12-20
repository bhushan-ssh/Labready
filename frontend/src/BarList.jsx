/** Ranked horizontal bars. Every row shows its name and number as text too. */
export default function BarList({ rows }) {
  const largest = Math.max(...rows.map((row) => row.count))
  return (
    <ul className="bars">
      {rows.map(({ key, name, count }) => (
        <li key={key}>
          <span>{name}</span>
          <span className="bar-track">
            <span
              className="bar-fill"
              style={{ width: `${(count / largest) * 100}%` }}
              aria-hidden="true"
            />
            <strong>{count}</strong>
          </span>
        </li>
      ))}
    </ul>
  )
}
