import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, apiGet } from './client'

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('API client', () => {
  it('uses the versioned API path and in-memory bearer token', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ items: [] }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    )
    vi.stubGlobal('fetch', fetchMock)

    const result = await apiGet<{ items: unknown[] }>('/products', 'short-lived-token')

    expect(result.items).toEqual([])
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/v1/products',
      expect.objectContaining({ credentials: 'omit' }),
    )
    const requestHeaders = fetchMock.mock.calls[0]?.[1]?.headers as Headers
    expect(requestHeaders.get('Authorization')).toBe('Bearer short-lived-token')
  })

  it('throws typed errors with safe server details', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            title: 'Forbidden',
            detail: 'You do not have permission.',
            code: 'permission_denied',
            request_id: 'req-123',
          }),
          { status: 403, headers: { 'Content-Type': 'application/json' } },
        ),
      ),
    )

    await expect(apiGet('/products')).rejects.toMatchObject<ApiError>({
      name: 'ApiError',
      message: 'You do not have permission.',
      status: 403,
      code: 'permission_denied',
      requestId: 'req-123',
    })
  })
})
