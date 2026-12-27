import { useState } from 'react';
import { api, uploadImage } from '../api.js';
import { useAuth } from '../auth.jsx';
import { useRouter, Link } from '../router.jsx';
import { useAsync, fmtDate, fmtDateTime } from '../hooks.js';
import { Alert, Badge, Loading, ErrorBox, AuthImage, ConfirmModal, Field } from '../components/ui.jsx';
import ReportForm from '../components/ReportForm.jsx';
import PhotoUploader from '../components/PhotoUploader.jsx';

export function NewReport() {
  const { navigate } = useRouter();
  const [busy, setBusy] = useState(false); const [err, setErr] = useState('');
  async function create(b, files) {
    setBusy(true); setErr('');
    let created;
    try {
      created = await api.createReport(b);
      try {
        for (const file of files) await uploadImage(created.id, file); // at least one, enforced by the form
      } catch (upErr) {
        // A report must have a photo, so undo it if the photo could not be saved.
        try { await api.deleteReport(created.id); } catch { /* ignore */ }
        throw upErr;
      }
      navigate(`/reports/${created.id}`);
    } catch (x) { setErr(x.message); } finally { setBusy(false); }
  }
  return (
    <>
      <h1 className="lf-page-title">Report an item</h1>
      <Alert kind="danger">{err}</Alert>
      <div className="card card-body"><ReportForm onSubmit={create} submitLabel="Publish report" busy={busy} requirePhotos /></div>
    </>
  );
}

export function EditReport({ id }) {
  const { navigate } = useRouter();
  const { data, error, loading, reload } = useAsync(() => api.report(id), [id]);
  const [busy, setBusy] = useState(false); const [err, setErr] = useState(''); const [uploading, setUploading] = useState(false);
  async function save(b) {
    const { type, ...rest } = b; // type cannot change
    setBusy(true); setErr('');
    try { await api.updateReport(id, rest); navigate(`/reports/${id}`); } catch (x) { setErr(x.message); } finally { setBusy(false); }
  }
  async function removeImage(imageId) { try { await api.deleteImage(id, imageId); reload(); } catch (x) { setErr(x.message); } }
  if (loading && !data) return <Loading />;
  if (error) return <ErrorBox error={error} onRetry={reload} />;
  if (!data.is_mine || data.status !== 'open') return <Alert kind="warning">Only your own active reports can be edited.</Alert>;
  return (
    <>
      <h1 className="lf-page-title">Edit report</h1>
      <Alert kind="danger">{err}</Alert>
      <div className="card card-body mb-3"><ReportForm initial={data} lockType onSubmit={save} submitLabel="Save changes" busy={busy || uploading} /></div>
      <h2 className="h5">Photos</h2>
      <div className="lf-photo-grid mb-3">
        {data.images.map((im) => (<div key={im.id}><AuthImage url={im.url} alt="Report photo" /><button className="btn btn-sm btn-outline-danger mt-1" onClick={() => removeImage(im.id)}>Remove</button></div>))}
      </div>
      <div className="card card-body"><PhotoUploader reportId={id} existing={data.images.length} onDone={reload} onChange={setUploading} /></div>
    </>
  );
}

export function ReportDetail({ id }) {
  const { user, isAdmin } = useAuth(); const { navigate } = useRouter();
  const { data: r, error, loading, reload } = useAsync(() => api.report(id), [id]);
  const hist = useAsync(() => (r && (r.is_mine || isAdmin) ? api.history(id) : Promise.resolve([])), [r?.id, r?.status]);
  const [modal, setModal] = useState(null); const [busy, setBusy] = useState(false); const [msg, setMsg] = useState(null);
  const [claimOpen, setClaimOpen] = useState(false);
  if (loading && !r) return <Loading />;
  if (error) return <ErrorBox error={error} onRetry={reload} />;

  async function run(fn, okText) {
    setBusy(true); setMsg(null);
    try { await fn(); setModal(null); if (okText) setMsg({ kind: 'success', text: okText }); reload(); } catch (x) { setModal(null); setMsg({ kind: 'danger', text: x.message }); } finally { setBusy(false); }
  }
  const canClaim = !r.is_mine && r.status === 'open' && !isAdmin;
  return (
    <>
      <p className="mb-2"><Link to="/">← Back to browse</Link></p>
      <div className="d-flex flex-wrap gap-2 align-items-center mb-2"><Badge value={r.type} label={r.type === 'lost' ? 'Lost' : 'Found'} /><Badge value={r.status} /></div>
      <h1>{r.title}</h1>
      {msg && <Alert kind={msg.kind}>{msg.text}</Alert>}
      <div className="row g-4 mt-1">
        <div className="col-lg-7">
          {r.images.length > 0 && <div className="lf-photo-grid mb-3">{r.images.map((im) => <AuthImage key={im.id} url={im.url} alt={`Photo of ${r.title}`} />)}</div>}
          <p style={{ whiteSpace: 'pre-wrap' }}>{r.description}</p>
          {r.is_mine && <Alert kind="info">This is your report. Contact details of other students are never shown; the university handles handover.</Alert>}
        </div>
        <div className="col-lg-5">
          <div className="card card-body">
            <dl className="lf-kv mb-0">
              <dt>Category</dt><dd>{r.category}</dd>
              <dt>Location</dt><dd>{r.location}</dd>
              <dt>Date</dt><dd className="lf-mono">{fmtDateTime(r.date_event)}</dd>
              <dt>Reported</dt><dd className="lf-mono">{fmtDate(r.created_at)}</dd>
              {isAdmin && r.owner_name && <><dt>Reported by</dt><dd>{r.owner_name}</dd></>}
            </dl>
          </div>
          <div className="d-flex flex-wrap gap-2 mt-3">
            {canClaim && <button className="btn btn-primary" onClick={() => setClaimOpen(true)}>This is mine – claim it</button>}
            {r.is_mine && r.status === 'open' && <>
              <Link to={`/reports/${r.id}/edit`} className="btn btn-secondary">Edit</Link>
              <button className="btn btn-outline-secondary" onClick={() => setModal('close')}>Mark as closed</button>
            </>}
            {r.is_mine && <button className="btn btn-outline-danger" onClick={() => setModal('delete')}>Delete</button>}
            {isAdmin && ['hidden', 'duplicate', 'removed'].filter((s) => s !== r.status).map((s) => <button key={s} className="btn btn-outline-danger btn-sm" onClick={() => setModal(s)}>Mark {s}</button>)}
            {isAdmin && ['hidden', 'duplicate', 'removed'].includes(r.status) && <button className="btn btn-outline-secondary btn-sm" onClick={() => setModal('restore')}>Restore (open)</button>}
          </div>
        </div>
      </div>
      {r.status === 'open' && <MessageBoard report={r} onRemoved={() => { setMsg({ kind: 'success', text: 'Claim confirmed and the listing was removed.' }); navigate('/'); }} />}
      {claimOpen && <ClaimForm report={r} onClose={() => setClaimOpen(false)} onDone={() => { setClaimOpen(false); navigate('/claims'); }} />}
      {(r.is_mine || isAdmin) && hist.data?.length > 0 && (
        <section className="mt-4"><h2 className="h5">Status history</h2>
          <ul className="lf-timeline">{hist.data.map((h, i) => <li key={i}><Badge value={h.new_status} /> <span className="small text-muted lf-mono">{fmtDateTime(h.created_at)}</span>{h.note && <div className="small">{h.note}</div>}</li>)}</ul>
        </section>)}
      {modal === 'close' && <ConfirmModal title="Close this report?" confirmLabel="Close report" busy={busy} onCancel={() => setModal(null)} onConfirm={() => run(() => api.setStatus(id, 'closed', 'Closed by owner'), 'Report closed.')}>It will no longer be open for claims.</ConfirmModal>}
      {modal === 'delete' && <ConfirmModal title="Delete this report?" danger confirmLabel="Delete" busy={busy} onCancel={() => setModal(null)} onConfirm={() => run(async () => { await api.deleteReport(id); navigate('/'); })}>This cannot be undone.</ConfirmModal>}
      {['hidden', 'duplicate', 'removed'].includes(modal) && <ConfirmModal title={`Mark report as ${modal}?`} danger needNote confirmLabel={`Mark ${modal}`} busy={busy} onCancel={() => setModal(null)} onConfirm={(note) => run(() => api.setStatus(id, modal, note), `Report marked ${modal}.`)}>The owner will be notified with your reason.</ConfirmModal>}
      {modal === 'restore' && <ConfirmModal title="Restore report?" confirmLabel="Restore" needNote busy={busy} onCancel={() => setModal(null)} onConfirm={(note) => run(() => api.setStatus(id, 'open', note), 'Report restored.')}>It becomes visible and open again.</ConfirmModal>}
    </>
  );
}

function ClaimForm({ report, onClose, onDone }) {
  const [f, setF] = useState({ explanation: '', identifying_details: '' }); const [err, setErr] = useState(''); const [fe, setFe] = useState(''); const [confirm, setConfirm] = useState(false); const [busy, setBusy] = useState(false);
  function review(e) { e.preventDefault(); if (f.explanation.trim().length < 10) { setFe('Explain why this is yours (at least 10 characters).'); return; } setFe(''); setConfirm(true); }
  async function send() {
    setBusy(true); setErr('');
    try { await api.createClaim(report.id, { explanation: f.explanation.trim(), identifying_details: f.identifying_details.trim() }); onDone(); }
    catch (x) { setErr(x.message); setConfirm(false); } finally { setBusy(false); }
  }
  return (
    <section className="card card-body mt-4" aria-labelledby="claim-h">
      <h2 className="h5" id="claim-h">Claim this item</h2>
      <p className="small text-muted">Only you and administrators can see what you write here. Include something only the owner would know.</p>
      <Alert kind="danger">{err}</Alert>
      <form onSubmit={review} noValidate>
        <Field label="Why is this yours?" id="explanation" error={fe}><textarea id="explanation" rows={4} className={`form-control ${fe ? 'is-invalid' : ''}`} value={f.explanation} onChange={(e) => setF({ ...f, explanation: e.target.value })} maxLength={2000} /></Field>
        <Field label="Identifying details (optional)" id="details" hint="Serial number, scratches, contents…"><textarea id="details" rows={2} className="form-control" value={f.identifying_details} onChange={(e) => setF({ ...f, identifying_details: e.target.value })} maxLength={1000} /></Field>
        <div className="d-flex gap-2"><button className="btn btn-primary">Review claim</button><button type="button" className="btn btn-secondary" onClick={onClose}>Cancel</button></div>
      </form>
      {confirm && <ConfirmModal title="Submit this claim?" confirmLabel="Submit claim" busy={busy} onCancel={() => setConfirm(false)} onConfirm={send}>An administrator will review it. You will be notified of the decision.</ConfirmModal>}
    </section>
  );
}

/** Public message board on a report: anyone can message the owner; the owner can confirm a
 *  claim, which hands the item over and removes the listing. */
function MessageBoard({ report, onRemoved }) {
  const { data: msgs, error, loading, reload } = useAsync(() => api.messages(report.id), [report.id]);
  const [text, setText] = useState(''); const [busy, setBusy] = useState(false); const [err, setErr] = useState('');
  const [confirmFor, setConfirmFor] = useState(null); // {claimant_id, name} | 'generic'
  const isOwner = report.is_mine;

  async function send(e) {
    e.preventDefault();
    if (!text.trim()) return;
    setBusy(true); setErr('');
    try { await api.postMessage(report.id, text.trim()); setText(''); reload(); }
    catch (x) { setErr(x.message); } finally { setBusy(false); }
  }
  async function confirm() {
    setBusy(true); setErr('');
    try { await api.confirmClaim(report.id, confirmFor === 'generic' ? {} : { claimant_id: confirmFor.claimant_id }); onRemoved(); }
    catch (x) { setErr(x.message); setConfirmFor(null); } finally { setBusy(false); }
  }

  return (
    <section className="mt-4" aria-labelledby="board-h">
      <h2 className="h5" id="board-h">Messages</h2>
      <p className="small text-muted">{isOwner
        ? 'People interested in this item can message you here. Confirm a claim to hand it over — the listing is then removed.'
        : 'Message the owner to say this is yours. They can confirm your claim here.'}</p>
      {err && <Alert kind="danger">{err}</Alert>}
      {loading && !msgs ? <Loading /> : error ? <ErrorBox error={error} onRetry={reload} /> : (
        <ul className="list-unstyled mb-3">
          {msgs.length === 0 && <li className="text-muted small">No messages yet.</li>}
          {msgs.map((m) => (
            <li key={m.id} className="card card-body mb-2">
              <div className="d-flex justify-content-between small text-muted"><span>{m.is_mine ? 'You' : m.sender_name}</span><span className="lf-mono">{fmtDateTime(m.created_at)}</span></div>
              <div style={{ whiteSpace: 'pre-wrap' }}>{m.body}</div>
              {isOwner && !m.is_mine && <div className="mt-2"><button className="btn btn-sm btn-success" onClick={() => setConfirmFor({ claimant_id: m.sender_id, name: m.sender_name })}>Confirm {m.sender_name}’s claim &amp; remove</button></div>}
            </li>))}
        </ul>)}
      <form onSubmit={send}>
        <textarea className="form-control mb-2" rows={2} value={text} onChange={(e) => setText(e.target.value)} maxLength={2000} placeholder={isOwner ? 'Reply…' : 'Hi, I think this is mine because…'} aria-label="Write a message" />
        <div className="d-flex gap-2 flex-wrap">
          <button className="btn btn-primary" disabled={busy || !text.trim()}>Send message</button>
          {isOwner && <button type="button" className="btn btn-outline-success" onClick={() => setConfirmFor('generic')}>Mark as returned &amp; remove</button>}
        </div>
      </form>
      {confirmFor && <ConfirmModal title="Confirm and remove this item?" danger confirmLabel="Confirm & remove" busy={busy} onCancel={() => setConfirmFor(null)} onConfirm={confirm}>
        {confirmFor === 'generic'
          ? 'This marks the item as returned and permanently removes the listing.'
          : `This confirms ${confirmFor.name}’s claim, marks the item returned, and permanently removes the listing.`}
      </ConfirmModal>}
    </section>
  );
}
