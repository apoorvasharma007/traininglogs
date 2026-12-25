import { clear, get, set } from 'idb-keyval'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { SessionRequest } from '@/lib/session'

const sent = vi.fn()
let ApiError: typeof import('@/lib/api').ApiError
let enqueue: typeof import('@/lib/store').enqueue
let flush: typeof import('@/lib/store').flush

const session = (id: string) => ({ client_id: id }) as SessionRequest

describe('outbox', () => {
  // The test setup already loaded the real store, so load a fresh one that sees the mocks.
  beforeEach(async () => {
    await clear()
    sent.mockReset()
    vi.resetModules()
    vi.doMock('@/lib/api', async (original) => ({
      ...(await original<typeof import('@/lib/api')>()),
      api: (path: string, opts: { body: SessionRequest }) => sent(path, opts.body),
    }))
    vi.doMock('@/lib/auth', () => ({ signedInEmail: () => 'a@b.c' }))
    ;({ ApiError } = await import('@/lib/api'))
    ;({ enqueue, flush } = await import('@/lib/store'))
  })

  it('keeps a refused session in the queue and still sends the ones behind it', async () => {
    sent.mockImplementation(async (_path: string, body: SessionRequest) => {
      if (body.client_id === 'bad') throw new ApiError(422, 'No')
    })
    await enqueue(session('bad'))
    await enqueue(session('good'))
    await flush()
    expect(sent.mock.calls.map(([, body]) => body.client_id)).toEqual(['bad', 'good'])
    expect(await get('sessions-to-send:a@b.c')).toEqual([session('bad')])
  })

  it('sends a session an earlier version set apart as refused', async () => {
    await set('sessions-refused:a@b.c', [session('old')])
    await flush()
    expect(sent.mock.calls.map(([, body]) => body.client_id)).toEqual(['old'])
    expect(await get('sessions-refused:a@b.c')).toBeUndefined()
  })

  it('a server error on one session does not hold back the others', async () => {
    sent.mockImplementation(async (_path: string, body: SessionRequest) => {
      if (body.client_id === 'bad') throw new ApiError(500, 'Broken')
    })
    await enqueue(session('bad'))
    await enqueue(session('good'))
    await flush()
    expect(await get('sessions-to-send:a@b.c')).toEqual([session('bad')])
  })

  it('keeps both of two sessions queued at the same moment', async () => {
    await Promise.all([enqueue(session('one')), enqueue(session('two'))])
    expect(await get('sessions-to-send:a@b.c')).toHaveLength(2)
  })

  it('sends a session finished while another is being sent', async () => {
    sent.mockImplementation(async (_path: string, body: SessionRequest) => {
      if (body.client_id === 'first') await enqueue(session('second'))
    })
    await enqueue(session('first'))
    await flush()
    expect(sent.mock.calls.map(([, body]) => body.client_id)).toEqual(['first', 'second'])
    expect(await get('sessions-to-send:a@b.c')).toEqual([])
  })

  it('keeps everything waiting when the server is down', async () => {
    sent.mockRejectedValue(new ApiError(503, 'Down'))
    await enqueue(session('one'))
    await enqueue(session('two'))
    await flush()
    expect(sent).toHaveBeenCalledTimes(1)
    expect(await get('sessions-to-send:a@b.c')).toEqual([session('one'), session('two')])
  })

  it('keeps trying on its own while a session is waiting', async () => {
    const { startOutbox } = await import('@/lib/store')
    sent.mockRejectedValueOnce(new ApiError(503, 'Down')).mockResolvedValue(undefined)
    await enqueue(session('one'))
    vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] })
    const stop = startOutbox()
    await vi.waitFor(() => expect(sent).toHaveBeenCalledTimes(1))
    await vi.waitFor(async () => {
      vi.advanceTimersByTime(60_000)
      expect(await get('sessions-to-send:a@b.c')).toEqual([])
    })
    stop()
    vi.useRealTimers()
  })

  it('drops a session the server says it already has', async () => {
    sent.mockRejectedValue(new ApiError(409, 'Already saved'))
    await enqueue(session('one'))
    await flush()
    expect(await get('sessions-to-send:a@b.c')).toEqual([])
  })

  it('tries again when the app comes back into view', async () => {
    const { startOutbox } = await import('@/lib/store')
    const stop = startOutbox()
    await vi.waitFor(() => expect(sent).toHaveBeenCalledTimes(0))
    await enqueue(session('one'))
    await vi.waitFor(async () => {
      document.dispatchEvent(new Event('visibilitychange'))
      expect(await get('sessions-to-send:a@b.c')).toEqual([])
    })
    stop()
  })
})
