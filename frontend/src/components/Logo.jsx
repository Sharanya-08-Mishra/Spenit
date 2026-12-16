export default function Logo({ size = 34, showName = true, light = false }) {
  return (
    <span className="logo">
      <svg width={size} height={size} viewBox="0 0 40 40" aria-hidden="true">
        <rect width="40" height="40" rx="10" fill={light ? '#ffffff' : '#0f5132'} />
        <path
          d="M25.5 14.2c-1.2-1.4-3.2-2.2-5.4-2.2-3.1 0-5.1 1.5-5.1 3.9 0 5.1 10.3 2.7 10.3 7.6 0 2.3-2.2 3.9-5.3 3.9-2.4 0-4.5-.9-5.8-2.5"
          fill="none"
          stroke={light ? '#0f5132' : '#ffffff'}
          strokeWidth="3.2"
          strokeLinecap="round"
        />
      </svg>
      {showName && (
        <span className="logo-name" style={light ? { color: '#ffffff' } : undefined}>
          Spenit
        </span>
      )}
    </span>
  )
}
