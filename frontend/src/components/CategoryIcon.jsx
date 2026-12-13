// Consistent line icons for the category tiles (one visual language, currentColor).
// Keyed by the category names in hooks.js CATEGORIES, plus "All".
const PATHS = {
  All: (
    <>
      <rect x="3" y="3" width="7" height="7" rx="1.5" />
      <rect x="14" y="3" width="7" height="7" rx="1.5" />
      <rect x="3" y="14" width="7" height="7" rx="1.5" />
      <rect x="14" y="14" width="7" height="7" rx="1.5" />
    </>
  ),
  Electronics: (
    <>
      <rect x="6.5" y="2.5" width="11" height="19" rx="2.5" />
      <line x1="10" y1="18.5" x2="14" y2="18.5" />
    </>
  ),
  'Cards & Wallets': (
    <>
      <rect x="3" y="6" width="18" height="13" rx="2.5" />
      <path d="M3 10h18" />
      <circle cx="17" cy="14.5" r="1.2" />
    </>
  ),
  Bags: (
    <>
      <path d="M7 10a5 5 0 0 1 10 0v9a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2v-9z" />
      <path d="M9.5 10V8a2.5 2.5 0 0 1 5 0v2" />
      <path d="M7 14.5h10" />
    </>
  ),
  Keys: (
    <>
      <circle cx="8" cy="8" r="4.2" />
      <path d="M11 11l8.5 8.5" />
      <path d="M16.5 16.5l2-2" />
      <path d="M19 19l1.8-1.8" />
    </>
  ),
  Books: (
    <>
      <path d="M5 4.5A1.5 1.5 0 0 1 6.5 3H19a1 1 0 0 1 1 1v14.5" />
      <path d="M6.5 16H20v3.5a1 1 0 0 1-1 1H6.5A1.5 1.5 0 0 1 5 20V4.5" />
    </>
  ),
  Clothing: (
    <path d="M8.5 3 5 5l-2.5 4 3 1.5V20a1 1 0 0 0 1 1h11a1 1 0 0 0 1-1V10.5l3-1.5L19 5l-3.5-2a3.5 3.5 0 0 1-7 0z" />
  ),
  Other: (
    <>
      <path d="M3.5 11 11 3.5l8.5.8.8 8.5-7.5 7.5a2 2 0 0 1-2.8 0l-6.5-6.5a2 2 0 0 1 0-2.8z" />
      <circle cx="15" cy="9" r="1.4" />
    </>
  ),
};

export default function CategoryIcon({ name, size = 24 }) {
  const body = PATHS[name] || PATHS.Other;
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {body}
    </svg>
  );
}
