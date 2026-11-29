import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import AuthLayout from '../components/AuthLayout'
import { Field, FormAlert } from '../components/Field'
import { useAuth } from '../auth/useAuth'

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [form, setForm] = useState({ email: '', password: '' })
  const [errors, setErrors] = useState({})
  const [alert, setAlert] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const update = (key) => (e) => {
    setForm((f) => ({ ...f, [key]: e.target.value }))
    if (errors[key]) setErrors((prev) => ({ ...prev, [key]: undefined }))
  }

  async function onSubmit(e) {
    e.preventDefault()
    const found = {}
    if (!form.email.trim()) found.email = 'Enter your email address.'
    if (!form.password) found.password = 'Enter your password.'
    setErrors(found)
    setAlert('')
    if (Object.keys(found).length) return

    setSubmitting(true)
    try {
      await login(form.email.trim(), form.password)
      navigate(location.state?.from || '/', { replace: true })
    } catch (err) {
      setErrors(err.fields || {})
      setAlert(err.message)
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      tagline="Your sections, themes and drafts are saved to your account. Pick up where you left off."
      preview={{ name: '', role: 'Your portfolio, as you left it' }}
    >
      <h1>Log in</h1>
      <p className="lede">Use the email you registered with.</p>

      <form onSubmit={onSubmit} noValidate>
        <FormAlert>{alert}</FormAlert>

        <Field
          label="Email"
          name="email"
          type="email"
          autoComplete="email"
          value={form.email}
          onChange={update('email')}
          error={errors.email}
          autoFocus
        />
        <Field
          label="Password"
          name="password"
          type="password"
          autoComplete="current-password"
          value={form.password}
          onChange={update('password')}
          error={errors.password}
        />

        <button className="submit" type="submit" disabled={submitting}>
          {submitting ? 'Logging in…' : 'Log in'}
        </button>
      </form>

      <p className="switch">
        New here? <Link to="/register">Create an account</Link>
      </p>
    </AuthLayout>
  )
}
