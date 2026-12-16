import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import FormField from '../components/FormField'
import { Alert, Button } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import AuthLayout from '../layouts/AuthLayout'

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function validate(f) {
  const errors = {}
  if (f.fullName.trim().length < 2) errors.fullName = 'Enter your full name (at least 2 characters)'
  if (!f.email.trim()) errors.email = 'Enter your email address'
  else if (!EMAIL_RE.test(f.email.trim())) errors.email = 'Enter a valid email address'
  if (f.password.length < 8) errors.password = 'Use at least 8 characters'
  else if (!/[A-Za-z]/.test(f.password) || !/\d/.test(f.password)) errors.password = 'Include at least one letter and one number'
  else if (new TextEncoder().encode(f.password).length > 72) errors.password = 'Password is too long (72 bytes max)'
  if (f.confirm !== f.password) errors.confirm = 'Passwords do not match'
  if (f.studentId.length > 32) errors.studentId = 'Student ID is too long'
  return errors
}

export default function RegisterPage() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ fullName: '', email: '', studentId: '', password: '', confirm: '' })
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const update = (name) => (e) => {
    setForm((f) => ({ ...f, [name]: e.target.value }))
    setErrors((er) => ({ ...er, [name]: undefined }))
  }

  const onSubmit = async (e) => {
    e.preventDefault()
    setServerError('')
    const found = validate(form)
    setErrors(found)
    if (Object.keys(found).length) return
    setSubmitting(true)
    try {
      await register({
        full_name: form.fullName.trim(),
        email: form.email.trim(),
        password: form.password,
        student_id: form.studentId.trim() || null,
      })
      navigate('/dashboard', { replace: true })
    } catch (err) {
      setServerError(err.message)
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      title="Create your account"
      subtitle="Start tracking your spending in under a minute."
      footer={
        <>
          Already have an account? <Link to="/login">Log in</Link>
        </>
      }
    >
      <form onSubmit={onSubmit} noValidate className="auth-form">
        <Alert>{serverError}</Alert>
        <FormField label="Full name" name="fullName" autoComplete="name" placeholder="Aarav Sharma" value={form.fullName} onChange={update('fullName')} error={errors.fullName} autoFocus />
        <FormField label="Email" type="email" name="email" autoComplete="email" placeholder="you@woxsen.edu.in" value={form.email} onChange={update('email')} error={errors.email} />
        <FormField label="Student ID (optional)" name="studentId" autoComplete="off" placeholder="e.g. 22WU0101234" value={form.studentId} onChange={update('studentId')} error={errors.studentId} />
        <div className="field-row">
          <FormField label="Password" type="password" name="password" autoComplete="new-password" placeholder="Min. 8 characters" hint="At least 8 characters with a letter and a number" value={form.password} onChange={update('password')} error={errors.password} />
          <FormField label="Confirm password" type="password" name="confirm" autoComplete="new-password" placeholder="Repeat password" value={form.confirm} onChange={update('confirm')} error={errors.confirm} />
        </div>
        <Button type="submit" loading={submitting}>
          {submitting ? 'Creating account…' : 'Create account'}
        </Button>
      </form>
    </AuthLayout>
  )
}
