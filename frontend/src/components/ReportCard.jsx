import { useState } from 'react';
import { Link } from '../router.jsx';
import { AuthImage } from './ui.jsx';
import { fmtDate } from '../hooks.js';

// Marketplace-style listing card: image on top with a Lost/Found tag and a save (heart)
// button, then a bold title, category + location, and the date. The heart is a per-visit
// visual favourite only (not stored on the server).
export default function ReportCard({ r }) {
  const [saved, setSaved] = useState(false);
  const toggleSave = (e) => { e.preventDefault(); e.stopPropagation(); setSaved((s) => !s); };
  return (
    <Link to={`/reports/${r.id}`} className="lf-card-link lf-mkt-card">
      <div className="lf-mkt-imgwrap">
        {r.images?.[0]
          ? <AuthImage url={r.images[0].url} alt="" className="lf-mkt-img" />
          : <div className="lf-mkt-img lf-mkt-noimg">No photo</div>}
        <span className={`lf-mkt-tag lf-mkt-tag--${r.type}`}>{r.type === 'lost' ? 'Lost' : 'Found'}</span>
        <button
          type="button"
          className={`lf-mkt-fav ${saved ? 'is-saved' : ''}`}
          aria-pressed={saved}
          aria-label={saved ? 'Remove from saved' : 'Save item'}
          onClick={toggleSave}
        >
          <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
            <path d="M12 21s-7.5-4.6-10-9.3C.6 8.8 2 5.5 5.2 5.1c1.9-.2 3.5.9 4.3 2.3l.5.9.5-.9c.8-1.4 2.4-2.5 4.3-2.3C22 5.5 23.4 8.8 22 11.7 19.5 16.4 12 21 12 21z"
              fill={saved ? 'currentColor' : 'none'} stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
          </svg>
        </button>
      </div>
      <div className="lf-mkt-body">
        <h3 className="lf-mkt-title">{r.title}</h3>
        <div className="lf-mkt-meta">
          <svg className="lf-mkt-pin" viewBox="0 0 24 24" width="13" height="13" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
            <path d="M12 21s-7-5.5-7-11a7 7 0 0 1 14 0c0 5.5-7 11-7 11z" />
            <circle cx="12" cy="10" r="2.5" />
          </svg>
          <span>{r.location}</span>
        </div>
        <div className="lf-mkt-date">{fmtDate(r.date_event)}</div>
      </div>
    </Link>
  );
}
