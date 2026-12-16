import Spinner from './Spinner'

export function Button({ loading = false, variant = 'primary', children, disabled, ...rest }) {
  return (
    <button className={`btn btn-${variant}`} disabled={disabled || loading} aria-busy={loading} {...rest}>
      {loading && <Spinner />}
      <span>{children}</span>
    </button>
  )
}

export function Alert({ children, tone = 'error' }) {
  if (!children) return null
  return (
    <div className={`alert alert-${tone}`} role={tone === 'error' ? 'alert' : 'status'}>
      {children}
    </div>
  )
}
