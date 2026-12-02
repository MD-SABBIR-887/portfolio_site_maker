import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import AuthLayout from '../components/AuthLayout'
import { Field, FormAlert } from '../components/Field'
import { useAuth } from '../auth/useAuth'

const GENDERS = [
  { value: 'female', label: 'Female' },
  { value: 'male', label: 'Male' },
  { value: 'other', label: 'Other' },
  { value: 'prefer_not_to_say', label: 'Prefer not to say' },
]

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function validate(form) {
  const errors = {}
  if (!form.username.trim()) errors.username = 'Enter a username.'
  else if (!/^[\w.@+-]+$/.test(form.username.trim()))
    errors.username = 'Use only letters, numbers and . @ + - _'
  if (!form.email.trim()) errors.email = 'Enter your email address.'
  else if (!EMAIL_RE.test(form.email.trim())) errors.email = 'Enter an email like name@example.com.'
  if (!form.gender) errors.gender = 'Choose one option.'
  if (!form.password) errors.password = 'Enter a password.'
  else if (form.password.length < 8) errors.password = 'Use at least 8 characters.'
  if (!form.password_confirm) errors.password_confirm = 'Enter your password again.'
  else if (form.password_confirm !== form.password) errors.password_confirm = 'Passwords do not match.'
  return errors
}

export default function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    username: '',
    email: '',
    gender: '',
    password: '',
    password_confirm: '',
  })
  const [errors, setErrors] = useState({})
  const [alert, setAlert] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const update = (key) => (e) => {
    setForm((f) => ({ ...f, [key]: e.target.value }))
    if (errors[key]) setErrors((prev) => ({ ...prev, [key]: undefined }))
  }

  async function onSubmit(e) {
    e.preventDefault()
    const found = validate(form)
    setErrors(found)
    setAlert('')
    if (Object.keys(found).length) return

    setSubmitting(true)
    try {
      await register({ ...form, username: form.username.trim(), email: form.email.trim() })
      navigate('/', { replace: true })
    } catch (err) {
      setErrors(err.fields || {})
      setAlert(err.message)
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      tagline="Answer a few questions and AI drafts every section. You edit, pick a theme, and download the site."
      preview={{ name: form.username, gender: form.gender }}
    >
      <h1>Create your account</h1>
      <p className="lede">It takes less than a minute. Your portfolio starts right after.</p>

      <form onSubmit={onSubmit} noValidate>
        <FormAlert>{alert}</FormAlert>

        <Field
          label="Username"
          name="username"
          autoComplete="username"
          value={form.username}
          onChange={update('username')}
          error={errors.username}
          maxLength={150}
          autoFocus
        />
        <Field
          label="Email"
          name="email"
          type="email"
          autoComplete="email"
          value={form.email}
          onChange={update('email')}
          error={errors.email}
        />

        <fieldset className={`field gender${errors.gender ? ' has-error' : ''}`}>
          <legend>Gender</legend>
          <div className="pills" role="radiogroup">
            {GENDERS.map((g) => (
              <label key={g.value} className="pill">
                <input
                  type="radio"
                  name="gender"
                  value={g.value}
                  checked={form.gender === g.value}
                  onChange={update('gender')}
                />
                <span>{g.label}</span>
              </label>
            ))}
          </div>
          {errors.gender && <p className="field-error">{errors.gender}</p>}
        </fieldset>

        <Field
          label="Password"
          name="password"
          type="password"
          autoComplete="new-password"
          value={form.password}
          onChange={update('password')}
          error={errors.password}
          hint="At least 8 characters. Avoid common words or numbers only."
        />
        <Field
          label="Confirm password"
          name="password_confirm"
          type="password"
          autoComplete="new-password"
          value={form.password_confirm}
          onChange={update('password_confirm')}
          error={errors.password_confirm}
        />

        <button className="submit" type="submit" disabled={submitting}>
          {submitting ? 'Creating account…' : 'Create account'}
        </button>
      </form>

      <p className="switch">
        Already have an account? <Link to="/login">Log in</Link>
      </p>
    </AuthLayout>
  )
}
