import { useEffect, useRef } from 'react';
import { GOOGLE_CLIENT_ID } from '../api.js';

// Loads the Google Identity Services script once and reuses it.
let gsiPromise = null;
function loadGsi() {
  if (gsiPromise) return gsiPromise;
  gsiPromise = new Promise((resolve, reject) => {
    if (window.google?.accounts?.id) return resolve();
    const s = document.createElement('script');
    s.src = 'https://accounts.google.com/gsi/client';
    s.async = true; s.defer = true;
    s.onload = () => resolve();
    s.onerror = () => reject(new Error('Could not load Google Sign-In.'));
    document.head.appendChild(s);
  });
  return gsiPromise;
}

/** Renders the official "Sign in with Google" button. Calls onCredential(idToken) on success.
 *  Shows nothing if VITE_GOOGLE_CLIENT_ID is not set. */
export default function GoogleButton({ onCredential, onError }) {
  const box = useRef(null);
  useEffect(() => {
    if (!GOOGLE_CLIENT_ID) return;
    let cancelled = false;
    loadGsi().then(() => {
      if (cancelled || !box.current) return;
      window.google.accounts.id.initialize({
        client_id: GOOGLE_CLIENT_ID,
        callback: (resp) => { if (resp?.credential) onCredential(resp.credential); },
      });
      window.google.accounts.id.renderButton(box.current, { theme: 'outline', size: 'large', width: 320, text: 'continue_with' });
    }).catch((e) => onError?.(e.message));
    return () => { cancelled = true; };
  }, [onCredential, onError]);

  if (!GOOGLE_CLIENT_ID) return null;
  return (
    <div className="my-3">
      <div className="d-flex align-items-center text-muted small mb-2"><hr className="flex-grow-1 me-2" />or<hr className="flex-grow-1 ms-2" /></div>
      <div ref={box} className="d-flex justify-content-center" />
    </div>
  );
}
