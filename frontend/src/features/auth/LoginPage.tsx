import { useState, type FormEvent } from 'react'
import { ArrowRight, Eye, EyeOff, Leaf, LockKeyhole, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Brand } from '../../components/Brand'

interface LoginErrors {
  email?: string
  password?: string
}

function validateCredentials(email: string, password: string): LoginErrors {
  const errors: LoginErrors = {}
  const normalizedEmail = email.trim()

  if (!normalizedEmail) {
    errors.email = 'Enter your work email.'
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalizedEmail)) {
    errors.email = 'Enter a valid email address.'
  }

  if (!password) {
    errors.password = 'Enter your password.'
  } else if (password.length < 8) {
    errors.password = 'Password must be at least 8 characters.'
  }

  return errors
}

export function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [errors, setErrors] = useState<LoginErrors>({})
  const [notice, setNotice] = useState('')

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const validationErrors = validateCredentials(email, password)
    setErrors(validationErrors)
    setNotice('')

    if (Object.keys(validationErrors).length > 0) {
      return
    }

    setPassword('')
    setNotice(
      'Sign-in is not connected yet. No credentials were sent. Authentication will use the approved identity provider.',
    )
  }

  return (
    <main className="min-h-screen bg-[#f4f7f2] p-4 sm:p-8">
      <div className="mx-auto grid min-h-[calc(100vh-2rem)] max-w-[1180px] overflow-hidden rounded-[26px] border border-[#e4eae2] bg-white shadow-[0_24px_80px_rgba(27,51,35,0.09)] sm:min-h-[calc(100vh-4rem)] lg:grid-cols-[1.02fr_0.98fr]">
        <section className="relative hidden min-h-[680px] flex-col justify-between overflow-hidden bg-[#0f6246] px-10 py-10 text-white lg:flex xl:px-14 xl:py-12">
          <div aria-hidden="true" className="login-orbit login-orbit-one" />
          <div aria-hidden="true" className="login-orbit login-orbit-two" />
          <div className="relative z-10">
            <Brand inverse />
          </div>
          <div className="relative z-10 max-w-[480px] pb-5">
            <span className="mb-5 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3 py-1.5 text-xs font-medium text-white/85">
              <Leaf aria-hidden="true" size={14} />
              Thoughtful tools for everyday retail
            </span>
            <h1 className="max-w-[450px] text-[2.9rem] leading-[1.1] font-semibold tracking-[-0.045em] xl:text-[3.4rem]">
              A clearer view of your store.
            </h1>
            <p className="mt-5 max-w-[390px] text-sm leading-7 text-white/75">
              Bring products, stock and daily operations together in one calm, practical workspace.
            </p>
            <div className="mt-8 flex flex-wrap gap-2">
              {['Products', 'Inventory', 'Point of sale', 'Reports'].map((feature) => (
                <span
                  className="rounded-lg border border-white/15 bg-white/10 px-3 py-2 text-xs font-medium text-white/90"
                  key={feature}
                >
                  {feature}
                </span>
              ))}
            </div>
          </div>
          <p className="relative z-10 text-xs text-white/55">
            Secure access for your approved shop team.
          </p>
        </section>

        <section className="flex flex-col justify-center px-5 py-8 sm:px-10 lg:px-12 xl:px-[4.5rem]">
          <div className="mb-10 lg:hidden">
            <Brand />
          </div>
          <div className="mx-auto w-full max-w-[390px]">
            <div className="mb-8">
              <span className="mb-5 grid size-12 place-items-center rounded-2xl bg-leaf-soft text-leaf lg:hidden">
                <LockKeyhole aria-hidden="true" size={21} />
              </span>
              <p className="eyebrow">Welcome to LankaBiz AI</p>
              <h2 className="mt-2 text-[1.75rem] font-semibold tracking-tight text-ink">
                Sign in to your store
              </h2>
              <p className="mt-2 text-sm leading-6 text-muted">
                Use your approved team account to access the retail workspace.
              </p>
            </div>

            <form className="space-y-5" noValidate onSubmit={handleSubmit}>
              <div>
                <label className="mb-2 block text-sm font-medium text-[#34443a]" htmlFor="email">
                  Work email
                </label>
                <input
                  aria-describedby={errors.email ? 'email-error' : undefined}
                  aria-invalid={Boolean(errors.email)}
                  autoComplete="email"
                  className="field-control px-3.5 py-3 text-sm"
                  id="email"
                  name="email"
                  onChange={(event) => {
                    setEmail(event.target.value)
                    if (errors.email) setErrors((current) => ({ ...current, email: undefined }))
                    setNotice('')
                  }}
                  placeholder="you@yourstore.com"
                  type="email"
                  value={email}
                />
                {errors.email && (
                  <p aria-live="polite" className="mt-1.5 text-xs font-medium text-alert" id="email-error" role="alert">
                    {errors.email}
                  </p>
                )}
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium text-[#34443a]" htmlFor="password">
                  Password
                </label>
                <div className="relative">
                  <input
                    aria-describedby={errors.password ? 'password-error' : undefined}
                    aria-invalid={Boolean(errors.password)}
                    autoComplete="current-password"
                    className="field-control py-3 pr-12 pl-3.5 text-sm"
                    id="password"
                    name="password"
                    onChange={(event) => {
                      setPassword(event.target.value)
                      if (errors.password) setErrors((current) => ({ ...current, password: undefined }))
                      setNotice('')
                    }}
                    placeholder="Enter your password"
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                  />
                  <button
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute inset-y-0 right-0 grid w-11 place-items-center rounded-r-xl text-muted hover:text-ink focus-visible:relative"
                    onClick={() => setShowPassword((visible) => !visible)}
                    type="button"
                  >
                    {showPassword ? (
                      <EyeOff aria-hidden="true" size={18} />
                    ) : (
                      <Eye aria-hidden="true" size={18} />
                    )}
                  </button>
                </div>
                {errors.password && (
                  <p aria-live="polite" className="mt-1.5 text-xs font-medium text-alert" id="password-error" role="alert">
                    {errors.password}
                  </p>
                )}
              </div>

              <button
                className="flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-leaf px-4 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-leaf-dark focus-visible:outline-offset-4"
                type="submit"
              >
                Continue
                <ArrowRight aria-hidden="true" size={17} />
              </button>

              {notice && (
                <p
                  aria-live="polite"
                  className="rounded-xl border border-[#dceade] bg-[#f1f8f2] px-3.5 py-3 text-sm leading-6 text-[#44634f]"
                  role="status"
                >
                  {notice}
                </p>
              )}
            </form>

            <div className="my-7 flex items-center gap-3 text-[0.68rem] font-medium tracking-[0.06em] text-muted/80 uppercase">
              <span className="h-px flex-1 bg-line" />
              Prototype
              <span className="h-px flex-1 bg-line" />
            </div>

            <Link
              className="flex min-h-12 w-full items-center justify-center gap-2 rounded-xl border border-line bg-white px-4 py-3 text-sm font-semibold text-ink transition hover:border-[#cbded0] hover:bg-[#fbfdfb] focus-visible:outline-offset-4"
              to="/dashboard?preview=1&role=manager"
            >
              Preview the dashboard
              <ArrowRight aria-hidden="true" size={16} />
            </Link>

            <div className="mt-6 flex items-start gap-2.5 rounded-xl bg-[#f7f8f6] p-3.5">
              <ShieldCheck aria-hidden="true" className="mt-0.5 shrink-0 text-[#6b8a73]" size={17} />
              <p className="text-xs leading-5 text-muted">
                Authentication is not connected yet. Preview access does not sign you in or grant business permissions.
              </p>
            </div>
          </div>
          <p className="mx-auto mt-10 w-full max-w-[390px] text-center text-[0.7rem] text-muted">
            LankaBiz AI · Retail operations workspace
          </p>
        </section>
      </div>
    </main>
  )
}
