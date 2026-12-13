import { useState } from 'react';
import { useAuth } from '../auth.jsx';
import { useRouter, Link } from '../router.jsx';
import { useAsync } from '../hooks.js';
import { api } from '../api.js';
import Logo from './Logo.jsx';

function NavItem({ to, children, exact }) {
  const { path } = useRouter();
  const active = exact ? path === to : path === to || path.startsWith(to + '/');
  return <li className="nav-item"><Link to={to} className={`nav-link ${active ? 'active' : ''}`} aria-current={active ? 'page' : undefined}>{children}</Link></li>;
}

export default function Layout({ children }) {
  const { user, isAdmin, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const { path } = useRouter();
  const unread = useAsync(() => (user ? api.notifications({ unread_only: true, page_size: 1 }) : Promise.resolve(null)), [user?.id, path]);
  const count = unread.data?.unread ?? 0;
  return (
    <>
      <a className="lf-skip" href="#main" onClick={(e) => { e.preventDefault(); document.getElementById('main')?.focus(); }}>Skip to content</a>
      <header className="lf-navbar navbar navbar-expand-lg">
        <div className="container">
          <Link to="/" className="navbar-brand" aria-label="Lost & Found home"><Logo /></Link>
          <button className="navbar-toggler" type="button" aria-label="Toggle navigation" aria-expanded={open} aria-controls="lf-nav" onClick={() => setOpen(!open)}><span className="navbar-toggler-icon" /></button>
          <nav className={`collapse navbar-collapse ${open ? 'show' : ''}`} id="lf-nav" aria-label="Main" onClick={() => setOpen(false)}>
            <ul className="navbar-nav me-auto">
              {user && <>
                <NavItem to="/" exact>Browse</NavItem>
                <NavItem to="/reports/new">Report item</NavItem>
                <NavItem to="/dashboard">My dashboard</NavItem>
                <NavItem to="/claims">My claims</NavItem>
                <NavItem to="/feedback">Feedback</NavItem>
                {isAdmin && <NavItem to="/admin">Admin</NavItem>}
              </>}
            </ul>
            <ul className="navbar-nav align-items-lg-center">
              {user && <NavItem to="/notifications">Notifications{count > 0 && <span className="lf-count" aria-label={`${count} unread`}>{count}</span>}</NavItem>}
              <NavItem to="/appearance">Appearance</NavItem>
              {user
                ? <li className="nav-item"><button className="btn btn-sm btn-secondary ms-lg-2 my-1" onClick={logout}>Sign out ({user.full_name.split(' ')[0]})</button></li>
                : <><NavItem to="/login">Sign in</NavItem><NavItem to="/register">Register</NavItem></>}
            </ul>
          </nav>
        </div>
      </header>
      <main id="main" tabIndex={-1} className="container lf-main">{children}</main>
      <footer className="lf-footer">
        <div className="container">
          <div className="lf-footer-grid">
            <div className="lf-footer-col">
              <div className="lf-footer-brand"><Logo size={24} /></div>
              <p className="lf-footer-about">The campus portal to report and recover lost belongings at Islamia University of Bahawalpur.</p>
            </div>
            <div className="lf-footer-col">
              <h4 className="lf-footer-head">Browse</h4>
              <ul className="lf-footer-links">
                <li><Link to="/">All items</Link></li>
                <li><Link to="/reports/new">Report an item</Link></li>
                <li><Link to="/dashboard">My dashboard</Link></li>
              </ul>
            </div>
            <div className="lf-footer-col">
              <h4 className="lf-footer-head">Account</h4>
              <ul className="lf-footer-links">
                <li><Link to="/claims">My claims</Link></li>
                <li><Link to="/notifications">Notifications</Link></li>
                <li><Link to="/appearance">Appearance</Link></li>
              </ul>
            </div>
            <div className="lf-footer-col">
              <h4 className="lf-footer-head">About</h4>
              <ul className="lf-footer-links">
                <li><Link to="/feedback">Give feedback</Link></li>
                <li><span className="lf-footer-muted">Software Construction &amp; Development</span></li>
              </ul>
            </div>
          </div>
          <div className="lf-footer-bottom">Islamia University of Bahawalpur · Lost &amp; Found Portal · © 2026</div>
        </div>
      </footer>
    </>
  );
}
