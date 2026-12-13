// Original brand mark for the Lost & Found portal: a magnifying glass with a location pin
// inside it ("search a place" = lost & found). Uses theme tokens, so it recolours per theme.
export function LogoMark({ size = 30, className = 'lf-logo-mark' }) {
  return (
    <svg className={className} width={size} height={size} viewBox="0 0 32 32" role="img" aria-label="Lost and Found">
      <rect x="1" y="1" width="30" height="30" rx="8" fill="var(--lf-accent)" />
      <circle cx="13.5" cy="13.5" r="7" fill="none" stroke="var(--lf-on-accent)" strokeWidth="2.4" />
      {/* location pin inside the lens */}
      <path
        d="M13.5 9.6a2.5 2.5 0 0 0-2.5 2.5c0 1.9 2.5 4.4 2.5 4.4s2.5-2.5 2.5-4.4a2.5 2.5 0 0 0-2.5-2.5z"
        fill="var(--lf-on-accent)"
      />
      <circle cx="13.5" cy="12.1" r="0.95" fill="var(--lf-accent)" />
      {/* handle */}
      <line x1="19" y1="19" x2="24.5" y2="24.5" stroke="var(--lf-on-accent)" strokeWidth="2.8" strokeLinecap="round" />
    </svg>
  );
}

export default function Logo({ size = 30 }) {
  return (
    <span className="lf-logo">
      <LogoMark size={size} />
      <span className="lf-logo-word">Lost <span className="lf-logo-amp">&amp;</span> Found</span>
    </span>
  );
}
