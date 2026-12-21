import { Link } from 'react-router'

/** The blue band at the top of every page. */
export default function PageHead({ title, back, aside, children }) {
  return (
    <div className="head">
      <div className="head-inner">
        <div className="head-text">
          {back && (
            <Link to={back.to} className="pill">
              ← {back.label}
            </Link>
          )}
          <h1>{title}</h1>
          {children}
        </div>
        {aside && <div className="head-aside">{aside}</div>}
      </div>
    </div>
  )
}
