import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { accessToken, signedInEmail } from './auth'

const kept = { access_token: 'old', refresh_token: 'r', email: 'a@b.c' }
const config = { supabase_url: 'https://x.supabase.co', supabase_publishable_key: 'k' }

/** Supabase answers the renewal with `status`; 0 means it can't be reached. */
function renewalAnswers(status: number) {
  vi.stubGlobal('fetch', async (url: string) => {
    if (url === '/config') return new Response(JSON.stringify(config))
    if (status === 0) throw new TypeError('Failed to fetch')
    return new Response('{}', { status })
  })
}

const keep = (expiresIn: number) => localStorage.setItem('tl_session', JSON.stringify({ ...kept, expires_at: Date.now() + expiresIn }))

describe('renewing the pass', () => {
  beforeEach(() => localStorage.clear())
  afterEach(() => vi.unstubAllGlobals())

  it.each([500, 503, 429, 0])('stays signed in when the renewal fails with %i', async (status) => {
    keep(30_000)
    renewalAnswers(status)
    expect(await accessToken()).toBe('old')
    expect(signedInEmail()).toBe('a@b.c')
  })

  it.each([500, 0])('sends no expired pass for the server to refuse when the renewal fails with %i', async (status) => {
    keep(-1000)
    renewalAnswers(status)
    await expect(accessToken()).rejects.toThrow("Couldn't renew your sign-in. Check your connection and try again.")
    expect(signedInEmail()).toBe('a@b.c')
  })

  it.each([400, 401, 403])('signs out when Supabase refuses with %i', async (status) => {
    keep(30_000)
    renewalAnswers(status)
    expect(await accessToken()).toBeNull()
    expect(signedInEmail()).toBeNull()
  })

  it('gives up on a renewal that never answers, so syncing is not stuck behind it', async () => {
    keep(30_000)
    const clock = new AbortController()
    vi.spyOn(AbortSignal, 'timeout').mockReturnValue(clock.signal)
    let asked = false
    vi.stubGlobal('fetch', (url: string, init?: RequestInit) => {
      if (url === '/config') return Promise.resolve(new Response(JSON.stringify(config)))
      asked = true
      return new Promise<Response>((_, fail) => init?.signal?.addEventListener('abort', () => fail(new DOMException('', 'TimeoutError'))))
    })
    const token = accessToken()
    await vi.waitFor(() => expect(asked).toBe(true))
    clock.abort()
    expect(await token).toBe('old')
    vi.restoreAllMocks()
  })
})
