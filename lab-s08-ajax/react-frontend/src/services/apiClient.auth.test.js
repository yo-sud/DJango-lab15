import { beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => {
  const requestHandlers = []
  const responseHandlers = []
  const client = vi.fn()
  client.interceptors = {
    request: { use: vi.fn((success, failure) => requestHandlers.push([success, failure])) },
    response: { use: vi.fn((success, failure) => responseHandlers.push([success, failure])) },
  }
  client.get = vi.fn(); client.post = vi.fn(); client.delete = vi.fn()
  const axiosPost = vi.fn()
  const axiosDefault = { create: vi.fn(() => client), post: axiosPost }
  return { requestHandlers, responseHandlers, client, axiosPost, axiosDefault }
})

vi.mock('axios', () => ({ default: mocks.axiosDefault }))
import { clearAuthTokens, setAuthTokens } from './apiClient'

describe('apiClient JWT handling', () => {
  beforeEach(() => { localStorage.clear(); mocks.axiosPost.mockReset(); mocks.client.mockReset() })
  it('adds Bearer access centrally', () => {
    setAuthTokens({ access: 'access-test', refresh: 'refresh-test' })
    const config = mocks.requestHandlers[0][0]({ headers: {} })
    expect(config.headers.Authorization).toBe('Bearer access-test')
  })
  it('refreshes after 401 and retries the original request', async () => {
    setAuthTokens({ access: 'expired-access', refresh: 'valid-refresh' })
    mocks.axiosPost.mockResolvedValue({ data: { access: 'new-access' } })
    mocks.client.mockResolvedValue('retried')
    const request = { url: '/orders/', headers: {} }
    const retry = await mocks.responseHandlers[0][1]({ config: request, response: { status: 401 } })
    expect(mocks.axiosPost).toHaveBeenCalledWith('/api/token/refresh/', { refresh: 'valid-refresh' })
    expect(request.headers.Authorization).toBe('Bearer new-access')
    expect(retry).toBe('retried')
  })
  it('clears tokens and emits expiry if refresh fails', async () => {
    setAuthTokens({ access: 'expired-access', refresh: 'expired-refresh' })
    mocks.axiosPost.mockRejectedValue(new Error('refresh rejected'))
    const onExpired = vi.fn(); window.addEventListener('auth:expired', onExpired)
    await expect(mocks.responseHandlers[0][1]({ config: { url: '/orders/', headers: {} }, response: { status: 401 } }))
      .rejects.toThrow('refresh rejected')
    expect(localStorage.getItem('shop.access')).toBeNull()
    expect(localStorage.getItem('shop.refresh')).toBeNull()
    expect(onExpired).toHaveBeenCalledOnce()
    window.removeEventListener('auth:expired', onExpired)
    clearAuthTokens()
  })
})
