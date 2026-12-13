import { useRef, useState } from 'react';
import { api } from '../api.js';
import { useAsync, CATEGORIES } from '../hooks.js';
import ReportCard from '../components/ReportCard.jsx';
import { Loading, ErrorBox, Empty, Pagination } from '../components/ui.jsx';

// Icons for the category tiles. Emoji keep this asset-free and theme-independent.
const CAT_ICON = {
  All: '🗂️', Electronics: '📱', 'Cards & Wallets': '👛', Bags: '🎒',
  Keys: '🔑', Books: '📚', Clothing: '👕', Other: '📦',
};

export default function Browse() {
  const blank = { q: '', type: '', category: '', location: '', date_from: '', date_to: '' };
  const [draft, setDraft] = useState(blank);
  const [applied, setApplied] = useState(blank);
  const [page, setPage] = useState(1);
  const resultsRef = useRef(null);
  const { data, error, loading, reload } = useAsync(() => api.reports({ ...applied, page, page_size: 12 }), [applied, page]);
  const set = (k) => (e) => setDraft({ ...draft, [k]: e.target.value });
  const apply = (next) => { setPage(1); setApplied(next); };

  const pickCategory = (cat) => {
    const next = { ...draft, category: cat === 'All' ? '' : cat };
    setDraft(next);
    apply(next);
    resultsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  return (
    <>
      {/* Hero */}
      <section className="lf-hero">
        <div className="lf-hero-inner">
          <h1 className="lf-hero-title">Lost it? Found it? Start here.</h1>
          <p className="lf-hero-sub">Search reported items across campus, or report your own in a minute — Islamia University of Bahawalpur.</p>
          <form className="lf-hero-search" role="search" onSubmit={(e) => { e.preventDefault(); apply(draft); }}>
            <input
              className="lf-hero-input"
              placeholder="Search for a phone, wallet, keys, ID card…"
              aria-label="Search lost and found items"
              value={draft.q}
              onChange={set('q')}
            />
            <button className="btn btn-primary lf-hero-btn">Search</button>
          </form>
        </div>
      </section>

      {/* Category tiles */}
      <section className="lf-cat-section" aria-label="Browse by category">
        <div className="lf-cat-grid">
          {['All', ...CATEGORIES].map((cat) => {
            const active = (cat === 'All' && !applied.category) || applied.category === cat;
            return (
              <button
                key={cat}
                type="button"
                className={`lf-cat-tile ${active ? 'is-active' : ''}`}
                onClick={() => pickCategory(cat)}
                aria-pressed={active}
              >
                <span className="lf-cat-ic" aria-hidden="true">{CAT_ICON[cat] || '📦'}</span>
                <span className="lf-cat-lbl">{cat}</span>
              </button>
            );
          })}
        </div>
      </section>

      {/* Advanced filters (collapsed by default, like a marketplace) */}
      <details className="lf-filters lf-section">
        <summary className="lf-filters-summary">More filters</summary>
        <form className="card card-body lf-filters-body" role="search" onSubmit={(e) => { e.preventDefault(); apply(draft); }}>
          <div className="row g-3">
            <div className="col-6 col-md-3"><label className="form-label" htmlFor="ftype">Type</label><select id="ftype" className="form-select" value={draft.type} onChange={set('type')}><option value="">All</option><option value="lost">Lost</option><option value="found">Found</option></select></div>
            <div className="col-6 col-md-3"><label className="form-label" htmlFor="fcat">Category</label><select id="fcat" className="form-select" value={draft.category} onChange={set('category')}><option value="">All</option>{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</select></div>
            <div className="col-md-6"><label className="form-label" htmlFor="floc">Location</label><input id="floc" className="form-control" value={draft.location} onChange={set('location')} /></div>
            <div className="col-6 col-md-3"><label className="form-label" htmlFor="dfrom">From</label><input id="dfrom" type="date" className="form-control" value={draft.date_from} onChange={set('date_from')} /></div>
            <div className="col-6 col-md-3"><label className="form-label" htmlFor="dto">To</label><input id="dto" type="date" className="form-control" value={draft.date_to} onChange={set('date_to')} /></div>
            <div className="col-md-6 d-flex align-items-end gap-2"><button className="btn btn-primary">Apply filters</button><button type="button" className="btn btn-secondary" onClick={() => { setDraft(blank); apply(blank); }}>Clear all</button></div>
          </div>
        </form>
      </details>

      {/* Results */}
      <div ref={resultsRef} className="lf-results-head">
        <h2 className="lf-section-title">
          {applied.category ? applied.category : 'All items'}
          {applied.type && <span className="lf-section-note"> · {applied.type === 'lost' ? 'Lost' : 'Found'}</span>}
        </h2>
        {data && <span className="lf-results-count"><span className="lf-mono">{data.total}</span> result{data.total === 1 ? '' : 's'}</span>}
      </div>

      <ErrorBox error={error} onRetry={reload} />
      {loading && !data && <Loading />}
      {data && (data.items.length === 0
        ? <Empty>No items match. Try a different category, or <a href="#/reports/new">report the item</a> yourself.</Empty>
        : <>
            <div className="row g-3 lf-mkt-grid">{data.items.map((r) => <div className="col-6 col-md-4 col-xl-3" key={r.id}><ReportCard r={r} /></div>)}</div>
            <Pagination page={data.page} pages={data.pages} onPage={setPage} />
          </>)}
    </>
  );
}
