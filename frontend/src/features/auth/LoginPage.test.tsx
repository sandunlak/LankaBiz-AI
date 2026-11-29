import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { AuthProvider } from '../../auth/AuthProvider'
import { LoginPage } from './LoginPage'

describe('LoginPage', () => {
  it('uses the approved identity provider and does not collect passwords', () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginPage />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(screen.queryByLabelText('Password')).not.toBeInTheDocument()
    expect(screen.queryByLabelText('Work email')).not.toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: /Continue with secure sign-in/ }),
    ).toBeDisabled()
    expect(screen.getByText(/Cognito authority and app client/)).toBeInTheDocument()
  })

  it('keeps preview access separate from authenticated access', () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginPage />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(screen.getByRole('link', { name: /Preview the dashboard/ })).toHaveAttribute(
      'href',
      '/dashboard?preview=1&role=manager',
    )
    expect(screen.getByText(/Preview mode contains no live business actions/)).toBeInTheDocument()
  })
})
