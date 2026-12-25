import { clear } from 'idb-keyval'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { startSession } from './startSession'
import { loadSession } from './store'
import { named } from '@/test-utils'

const workout = {
  id: 'w1', position: 1, name: 'Bench', last_done: null, warmup: [], cooldown: [],
  exercises: [{ ...named('Squat'), warmup_sets: 0, working_sets: 2, target_reps: 2, amrap: false, alternatives: [] }],
}

describe('startSession', () => {
  beforeEach(() => clear())

  it('never replaces a session in progress', async () => {
    const adhoc = await startSession('blank')
    expect((await startSession({ program: { id: 'p1' } as never, workout })).clientId).toBe(adhoc.clientId)
    expect((await loadSession())?.clientId).toBe(adhoc.clientId)
  })

  it('opens without waiting on the server', async () => {
    const server = vi.fn(() => new Promise<Response>(() => {}))
    vi.stubGlobal('fetch', server)
    const s = await startSession({ program: { id: 'p1' } as never, workout })
    expect(s.exercises[0].sets.map((x) => x.reps)).toEqual(['2', '2'])
    expect(server).not.toHaveBeenCalled()
    vi.unstubAllGlobals()
  })
})
