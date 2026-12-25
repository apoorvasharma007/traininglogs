import { clear } from 'idb-keyval'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { startSession } from './startSession'
import { loadSession } from './store'
import { fakeApi, named } from '@/test-utils'

const workout = {
  id: 'w1', position: 1, name: 'Bench', last_done: null, warmup: [], cooldown: [],
  exercises: [{ ...named('Squat'), warmup_sets: 0, working_sets: 2, target_reps: 2, amrap: false, alternatives: [] }],
}

describe('startSession', () => {
  beforeEach(() => clear())

  it('a slow start never replaces a session started meanwhile', async () => {
    fakeApi({})
    let answer: (() => void) | undefined
    vi.stubGlobal('fetch', () => new Promise<Response>((done) => (answer = () => done(new Response('[]')))))
    const slow = startSession({ program: { id: 'p1' } as never, workout })
    const adhoc = await startSession('blank')
    await vi.waitFor(() => expect(answer).toBeDefined())
    answer!()
    expect((await slow).clientId).toBe(adhoc.clientId)
    expect((await loadSession())?.clientId).toBe(adhoc.clientId)
    vi.unstubAllGlobals()
  })
})
