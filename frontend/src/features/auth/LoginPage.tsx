import { useState } from 'react'
import { ArrowRight, Leaf, LockKeyhole, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useAuth } from '../../auth/useAuth'
import { isCognitoConfigured } from '../../auth/cognito'
import { Brand } from '../../components/Brand'

export function LoginPage() {
  const { signIn, status, error: authError } = useAuth()
  const [signInError, setSignInError] = useState('')
  const configured = isCognitoConfigured()

  async function handleSignIn() {
    setSignInError('')
    try {
      await signIn('/dashboard')
    } catch (error) {
      setSignInError(
        error instanceof Error ? error.message : 'Could not start secure sign-in.',
      )
    }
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
                Continue through your shop’s secure identity provider.
              </p>
            </div>

            <button
              className="flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-leaf px-4 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-leaf-dark focus-visible:outline-offset-4 disabled:cursor-not-allowed disabled:opacity-55"
              disabled={!configured || status === 'loading'}
              onClick={() => void handleSignIn()}
              type="button"
            >
              {status === 'loading' ? 'Verifying account…' : 'Continue with secure sign-in'}
              <ArrowRight aria-hidden="true" size={17} />
            </button>

            {!configured && (
              <p className="mt-3 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-3 text-sm leading-6 text-amber-900" role="status">
                Sign-in is not configured in this environment. Set the Cognito authority and app client in the frontend environment file.
              </p>
            )}
            {signInError && (
              <p aria-live="polite" className="mt-3 rounded-xl bg-rose-50 px-3.5 py-3 text-sm leading-6 text-alert" role="alert">
                {signInError}
              </p>
            )}
            {authError && !signInError && (
              <p aria-live="polite" className="mt-3 rounded-xl bg-rose-50 px-3.5 py-3 text-sm leading-6 text-alert" role="alert">
                {authError}
              </p>
            )}

            <div className="my-7 flex items-center gap-3 text-[0.68rem] font-medium tracking-[0.06em] text-muted/80 uppercase">
              <span className="h-px flex-1 bg-line" />
              Safe preview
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
                Preview mode contains no live business actions. Product and supplier pages require an authenticated account and server permissions.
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
