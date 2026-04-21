export default function BrandLogo({ small = false }) {
  const size = small ? 34 : 40
  return (
    <span
      className={`brand-logo ${small ? 'sm' : ''}`}
      role="img"
      aria-label="HireAtlas logo"
    >
      <svg viewBox="0 0 64 64" width={size} height={size} aria-hidden="true">
        <defs>
          <linearGradient id="ha-gradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#22d3ee" />
            <stop offset="100%" stopColor="#8b5cf6" />
          </linearGradient>
        </defs>
        <rect x="4" y="4" width="56" height="56" rx="16" fill="#0b1326" />
        <path
          d="M16 34L24 22L32 34L40 22L48 34"
          fill="none"
          stroke="url(#ha-gradient)"
          strokeWidth="4.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="24" cy="22" r="3" fill="#22d3ee" />
        <circle cx="40" cy="22" r="3" fill="#8b5cf6" />
        <rect
          x="11"
          y="11"
          width="42"
          height="42"
          rx="12"
          fill="none"
          stroke="rgba(255,255,255,0.16)"
        />
      </svg>
    </span>
  )
}
