import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { StatePanel } from './StatePanel'

describe('StatePanel', () => {
  it('announces loading state to assistive technology', () => {
    render(
      <StatePanel
        message="Loading sales."
        state="loading"
        title="Loading sales"
      />,
    )

    expect(screen.getByRole('status')).toHaveAttribute('aria-busy', 'true')
  })

  it('surfaces errors and supports retry', () => {
    const onRetry = vi.fn()
    render(
      <StatePanel
        message="The report could not be loaded."
        onRetry={onRetry}
        state="error"
        title="Report unavailable"
      />,
    )

    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))

    expect(screen.getByRole('alert')).toHaveTextContent('The report could not be loaded.')
    expect(onRetry).toHaveBeenCalledOnce()
  })
})
