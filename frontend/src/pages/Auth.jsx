import { useCallback, useState } from 'react';
import { useAuth } from '../auth.jsx';
import { api } from '../api.js';
import { useRouter, Link } from '../router.jsx';
import { Field, Alert } from '../components/ui.jsx';
import GoogleButton from '../components/GoogleButton.jsx';

export function Login() {
  const { login, loginWithToken } = useAuth(); const { navigate } = useRouter();
  const [f, setF] = useState({ username: '', password: '' }); const [err, setErr] = useState(''); const [busy, setBusy] = useState(false);
  async function submit(e) {
    e.preventDefault(); setErr(''); setBusy(true);
    try { await login(f.username.trim(), f.password); navigate('/'); } catch (x) { setErr(x.status === 401 ? 'Wrong email or password.' : x.message); } finally { setBusy(false); }
  }
  const onGoogle = useCallback(async (credential) => {
    setErr(''); setBusy(true);
    try { const { access_token } = await api.googleLogin(credential); await loginWithToken(access_token); navigate('/'); }
    catch (x) { setErr(x.message); } finally { setBusy(false); }
  }, [loginWithToken, navigate]);
  return (
    <div className="row justify-content-center"><div className="col-md-6 col-lg-5">
      <h1 className="lf-page-title">Sign in</h1>
      <form className="card card-body" onSubmit={submit}>
        <Alert kind="danger">{err}</Alert>
        <Field label="Email" id="username"><input id="username" className="form-control" autoComplete="username" required value={f.username} onChange={(e) => setF({ ...f, username: e.target.value })} /></Field>
        <Field label="Password" id="password"><input id="password" type="password" className="form-control" autoComplete="current-password" required value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /></Field>
        <button className="btn btn-primary" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
        <GoogleButton onCredential={onGoogle} onError={setErr} />
        <p className="mt-3 mb-0 small">No account? <Link to="/register">Register</Link></p>
      </form>
    </div></div>
  );
}

export function Register() {
  const { login, loginWithToken } = useAuth(); const { navigate } = useRouter();
  const [f, setF] = useState({ full_name: '', email: '', password: '' });
  const [errs, setErrs] = useState({}); const [top, setTop] = useState(''); const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  async function submit(e) {
    e.preventDefault(); setTop('');
    const v = {};
    if (f.full_name.trim().length < 2) v.full_name = 'Enter your full name.';
    if (!/^\S+@\S+\.\S+$/.test(f.email)) v.email = 'Enter a valid email address.';
    if (f.password.length < 8) v.password = 'Use at least 8 characters.';
    setErrs(v); if (Object.keys(v).length) return;
    setBusy(true);
    try { await api.register({ ...f, full_name: f.full_name.trim() }); await login(f.email, f.password); navigate('/'); }
    catch (x) { setTop(x.message); } finally { setBusy(false); }
  }
  const onGoogle = useCallback(async (credential) => {
    setTop(''); setBusy(true);
    try { const { access_token } = await api.googleLogin(credential); await loginWithToken(access_token); navigate('/'); }
    catch (x) { setTop(x.message); } finally { setBusy(false); }
  }, [loginWithToken, navigate]);
  const bad = (k) => (errs[k] ? 'is-invalid' : '');
  return (
    <div className="row justify-content-center"><div className="col-md-7 col-lg-6">
      <h1 className="lf-page-title">Create account</h1>
      <form className="card card-body" onSubmit={submit} noValidate>
        <Alert kind="danger">{top}</Alert>
        <Field label="Full name" id="full_name" error={errs.full_name}><input id="full_name" className={`form-control ${bad('full_name')}`} value={f.full_name} onChange={set('full_name')} autoComplete="name" /></Field>
        <Field label="Email" id="email" error={errs.email}><input id="email" type="email" className={`form-control ${bad('email')}`} value={f.email} onChange={set('email')} autoComplete="email" /></Field>
        <Field label="Password" id="password" error={errs.password} hint="At least 8 characters."><input id="password" type="password" className={`form-control ${bad('password')}`} value={f.password} onChange={set('password')} autoComplete="new-password" /></Field>
        <button className="btn btn-primary" disabled={busy}>{busy ? 'Creating…' : 'Create account'}</button>
        <GoogleButton onCredential={onGoogle} onError={setTop} />
        <p className="mt-3 mb-0 small">Already registered? <Link to="/login">Sign in</Link></p>
      </form>
    </div></div>
  );
}
