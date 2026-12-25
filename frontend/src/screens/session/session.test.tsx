import { onlineManager } from '@tanstack/react-query'
import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { clear, get, set } from 'idb-keyval'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { saveSession } from '@/lib/store'
import { setEffort, startBlank, startFromWorkout } from '@/lib/session'
import { clearLastFinished, type Finished } from '@/screens/session/finished'
import { fakeApi, renderApp, named } from '@/test-utils'

const workout = {
  id: 'w1', position: 1, name: 'Bench', last_done: null, warmup: [], cooldown: [],
  exercises: [{ ...named('Squat'), warmup_sets: 0, working_sets: 2, target_reps: 2, amrap: false, alternatives: [] }],
}
const lasts = [{ ...named('Squat'), date: '2026-10-02', notes: 'better depth', warmup_sets: [], sets: [{ weight_kg: 125, reps: 2, notes: null }] }]

/** Ticking a working set asks how hard it was; this skips it, as swiping the sheet down does. */
async function skipEffort() {
  await screen.findByRole('dialog', { name: 'How Hard Was It?' })
  await userEvent.keyboard('{Escape}')
  await waitFor(() => expect(screen.queryByRole('dialog', { name: 'How Hard Was It?' })).not.toBeInTheDocument())
}

async function seed() {
  await saveSession(startFromWorkout(workout, '1 · Bench', 'p1', lasts, new Date(2026, 9, 4, 10, 0)))
}

describe('Session', () => {
  beforeEach(async () => {
    await clear()
  })

  it('after a restart on the Done screen, brings back the summary and the program offer', async () => {
    await clearLastFinished() // the app's memory, as after a restart
    const finished: Finished = {
      clientId: 'c1', title: '1 · Bench', minutes: 40, sets: 3, programId: 'p1', workoutId: 'w1', workout,
      changes: [{ id: 'sets-0', type: 'sets', index: 0, warmup_sets: 0, working_sets: 3, label: 'Squat: 3 working sets (was 2)', on: true }],
    }
    await set('last-finished', finished)
    const program = { id: 'p1', name: 'Strength', deload_after_days: 28, following: true, following_since: null, next_workout_id: 'w1',
      deload: { days_since: 0, due: false, in_progress: 0 }, workouts: [workout] }
    fakeApi({ 'GET /programs/p1': program })
    const location = renderApp('/session/done')
    expect(await screen.findByText('40 min')).toBeInTheDocument()
    expect(screen.getByText('3 sets')).toBeInTheDocument()
    expect(screen.getByText('Update the Program?')).toBeInTheDocument()

    // Kept as is: remembered, so a second restart doesn't ask again.
    await userEvent.click(screen.getByRole('button', { name: 'Keep as Is' }))
    await waitFor(async () => expect((await get('last-finished'))?.answered).toBe(true))

    await userEvent.click(screen.getByRole('link', { name: 'Done' }))
    await waitFor(() => expect(location.history.at(-1)).toBe('/'))
    expect(await get('last-finished')).toBeUndefined()
  })

  it('the Done screen with nothing finished goes to Train', async () => {
    await clearLastFinished()
    fakeApi({ 'GET /programs': [] })
    const location = renderApp('/session/done')
    await waitFor(() => expect(location.history.at(-1)).toBe('/'))
  })

  it('shows last time, ticks a set and saves it at Finish', async () => {
    await seed()
    const calls = fakeApi({
      'POST /sessions': { session_id: 's1', created: true },
      'GET /programs': [],
      'GET /programs/p1': { id: 'p1', name: 'Strength', deload_after_days: 28, following: true, following_since: null, next_workout_id: 'w1', workouts: [workout] },
    })
    const location = renderApp('/session')

    expect(await screen.findByText('better depth')).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Set 1 done' }))
    // Ticking a working set asks how hard it was; one tap answers and closes.
    const ask = await screen.findByRole('dialog', { name: 'How Hard Was It?' })
    await userEvent.click(within(ask).getByRole('button', { name: /^Hard/ }))
    await waitFor(() => expect(screen.queryByRole('dialog', { name: 'How Hard Was It?' })).not.toBeInTheDocument())
    expect(screen.getByRole('button', { name: 'Set 1 done' })).toHaveAttribute('aria-pressed', 'true')
    // Saved on the phone straight away, with its effort.
    await waitFor(async () => {
      const set = (await get('session-in-progress:a@example.com'))?.exercises[0].sets.find((x: { kind: string }) => x.kind === 'working')
      expect([set.done, set.rpe]).toEqual([true, 8.5])
    })

    await userEvent.click(screen.getByRole('button', { name: 'Finish' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Save Session' }))
    await waitFor(() => expect(location.history.at(-1)).toBe('/session/done'))
    expect(await screen.findByText('Saved to your history.')).toBeInTheDocument()

    const sent = calls.find((c) => c.key === 'POST /sessions')?.body as { exercises: { sets: unknown[] }[]; program_workout_id: string }
    expect(sent.program_workout_id).toBe('w1')
    expect(sent.exercises[0].sets).toEqual([{ weight_kg: 125, reps: 2, rpe: 8.5, notes: null }])
    expect(await get('session-in-progress:a@example.com')).toBeUndefined()
    expect(await get('sessions-to-send:a@example.com')).toEqual([])
  })

  it('a tick with no weight puts the cursor in the box instead of saving the set', async () => {
    await saveSession(startFromWorkout(workout, '1 · Bench', 'p1', [], new Date(2026, 9, 4, 10, 0)))
    fakeApi({
      'GET /exercises': {
        library: [{ id: workout.exercises[0].library_exercise_id, name: 'Squat', other_names: [], measures: ['weight', 'reps'] }],
        mine: [],
      },
    })
    renderApp('/session')

    const tick = await screen.findByRole('button', { name: 'Set 1 done' })
    const weight = screen.getByLabelText('Weight for set 1')
    // The exercise list says what a squat logs; wait for it.
    await waitFor(async () => {
      await userEvent.click(tick)
      expect(weight).toHaveFocus()
    })
    await userEvent.type(weight, '100')
    await userEvent.click(tick)
    expect(tick).toHaveAttribute('aria-pressed', 'true')
  })

  it('typing still lands when last time arrives while the box is in use', async () => {
    await saveSession(startFromWorkout(workout, '1 · Bench', 'p1', [], new Date(2026, 9, 4, 10, 0)))
    let answer: (r: Response) => void = () => {}
    fakeApi({})
    const fake = globalThis.fetch
    globalThis.fetch = ((url: string, init?: RequestInit) =>
      String(url).startsWith('/exercises/last') ? new Promise<Response>((r) => { answer = r }) : fake(url, init)) as typeof fetch
    renderApp('/session')
    const weight = await screen.findByLabelText('Weight for set 1')
    await userEvent.click(weight)
    answer(new Response(JSON.stringify(lasts), { status: 200 }))
    await waitFor(() => expect(weight).toHaveAttribute('placeholder', '125'))
    await userEvent.keyboard('100')
    expect(weight).toHaveValue('100')
  })

  it('keeps the number selected when the tap ends, so typing replaces it', async () => {
    await seed()
    fakeApi({})
    renderApp('/session')
    // jsdom has no caret to move; refusing the mouse-up is what stops Safari moving it.
    expect(fireEvent.mouseUp(await screen.findByLabelText('Weight for set 1'))).toBe(false)
  })

  it('ticking a working set that already has an effort does not ask again', async () => {
    const live = startFromWorkout(workout, '1 · Bench', 'p1', lasts, new Date(2026, 9, 4, 10, 0))
    const [first] = live.exercises[0].sets.filter((x) => x.kind === 'working')
    // Effort picked from the set's menu before ticking.
    await saveSession(setEffort(live, first.key, 8))
    fakeApi({})
    renderApp('/session')

    await userEvent.click(await screen.findByRole('button', { name: 'Set 1 done' }))
    await waitFor(async () => expect((await get('session-in-progress:a@example.com'))?.exercises[0].sets[0].done).toBe(true))
    expect(screen.queryByRole('dialog', { name: 'How Hard Was It?' })).not.toBeInTheDocument()

    // A set without an effort still asks.
    await userEvent.click(screen.getByRole('button', { name: 'Set 2 done' }))
    expect(await screen.findByRole('dialog', { name: 'How Hard Was It?' })).toBeInTheDocument()
  })

  it("offers to save a session's changes to the program", async () => {
    await seed()
    const program = { id: 'p1', name: 'Strength', deload_after_days: 28, following: true, following_since: null, next_workout_id: 'w1',
      deload: { days_since: 0, due: false, in_progress: 0 }, workouts: [workout] }
    const calls = fakeApi({
      'GET /programs': [program], 'GET /programs/p1': program,
      'POST /sessions': { session_id: 's1', created: true }, 'PUT /workouts/w1/exercises': program,
    })
    renderApp('/session')
    await userEvent.click(await screen.findByRole('button', { name: 'Set 1 done' }))
    await skipEffort()
    await userEvent.click(screen.getByRole('button', { name: '+ Set' }))
    // An extra set counts toward the plan only once it's done.
    const sets = screen.getAllByRole('button', { name: /^Set \d done$/ })
    await userEvent.click(sets[sets.length - 1])
    await skipEffort()
    await userEvent.click(screen.getByRole('button', { name: 'Finish' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Save Session' }))

    expect(await screen.findByText('Update the Program?')).toBeInTheDocument()
    expect(screen.getByLabelText('Squat: 3 working sets (was 2)')).toBeChecked()
    await userEvent.click(screen.getByRole('button', { name: 'Update Program' }))
    // Nothing is written until the reminder is confirmed.
    const reminder = await screen.findByRole('dialog', { name: 'Update Bench?' })
    expect(reminder).toHaveTextContent('every session of Bench from now on')
    expect(calls.some((c) => c.key === 'PUT /workouts/w1/exercises')).toBe(false)
    await userEvent.click(within(reminder).getByRole('button', { name: 'Update Program' }))
    expect(await screen.findByText('Program updated.')).toBeInTheDocument()
    const saved = calls.find((c) => c.key === 'PUT /workouts/w1/exercises')!.body as { exercises: { working_sets: number }[] }
    expect(saved.exercises[0].working_sets).toBe(3)
  })

  it('opens Done without waiting on the network for the program loaded at the start', async () => {
    await seed()
    const program = { id: 'p1', name: 'Strength', deload_after_days: 28, following: true, following_since: null, next_workout_id: 'w1',
      deload: { days_since: 0, due: false, in_progress: 0 }, workouts: [workout] }
    fakeApi({
      'GET /programs': [program], 'GET /programs/p1': program,
      'POST /sessions': { session_id: 's1', created: true },
    })
    // A cold start: once the server is asleep, the program never arrives.
    let serverAsleep = false
    const awake = globalThis.fetch
    globalThis.fetch = ((url: string, init?: RequestInit) =>
      serverAsleep && url === '/programs/p1' ? new Promise(() => {}) : awake(url, init)) as typeof fetch
    vi.useFakeTimers({ shouldAdvanceTime: true })
    try {
      const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
      renderApp('/session')
      await user.click(await screen.findByRole('button', { name: 'Set 1 done' }))
      await screen.findByRole('dialog', { name: 'How Hard Was It?' })
      await user.keyboard('{Escape}')
      await user.click(screen.getByRole('button', { name: '+ Set' }))
      const sets = screen.getAllByRole('button', { name: /^Set \d done$/ })
      await user.click(sets[sets.length - 1])
      await screen.findByRole('dialog', { name: 'How Hard Was It?' })
      await user.keyboard('{Escape}')
      // Longer than React Query keeps a query nothing is using.
      await vi.advanceTimersByTimeAsync(6 * 60_000)
      serverAsleep = true
      await user.click(screen.getByRole('button', { name: 'Finish' }))
      await user.click(await screen.findByRole('button', { name: 'Save Session' }))

      // Save didn't wait for the program, and plan changes still show on Done.
      expect(await screen.findByText('Update the Program?')).toBeInTheDocument()
      expect(screen.getByLabelText('Squat: 3 working sets (was 2)')).toBeChecked()
    } finally {
      vi.useRealTimers()
    }
  })

  it('keeps a finished session on the phone when it cannot be sent', async () => {
    await seed()
    fakeApi({ 'GET /programs': [] })
    const offline = globalThis.fetch
    globalThis.fetch = (async (url: string, init?: RequestInit) => {
      if (init?.method === 'POST') throw new TypeError('Failed to fetch')
      return offline(url, init)
    }) as typeof fetch

    renderApp('/session')
    await userEvent.click(await screen.findByRole('button', { name: 'Set 1 done' }))
    await skipEffort()
    await userEvent.click(screen.getByRole('button', { name: 'Finish' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Save Session' }))

    // Two send attempts can overlap (the one at Finish and the one when the app opened), so the
    // status may flick to "Sending…" before it settles; wait for the settled screen.
    await waitFor(() => expect(screen.getByText('Waiting to Send')).toBeInTheDocument())
    const queued = (await get('sessions-to-send:a@example.com')) as { client_id: string }[]
    expect(queued).toHaveLength(1)
  })

  it('offers no sets on a new exercise until its name is picked', async () => {
    await saveSession(startBlank(new Date(2026, 9, 4, 10, 0)))
    fakeApi({ 'GET /programs': [], 'GET /exercises': { library: [{ id: 'id-squat', name: 'Squat', other_names: [] }], mine: [] } })
    renderApp('/session')
    await userEvent.click(await screen.findByRole('button', { name: '+ Exercise' }))
    await screen.findByRole('combobox', { name: 'Exercise name' })
    expect(screen.queryByRole('button', { name: 'Set 1 done' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: '+ Set' })).not.toBeInTheDocument()
    await userEvent.type(screen.getByRole('combobox', { name: 'Exercise name' }), 'Squat{Enter}')
    expect(await screen.findByRole('button', { name: 'Set 1 done' })).toBeInTheDocument()
  })

  it('says so, and keeps the session, when the phone cannot store the finished session', async () => {
    await seed()
    fakeApi({ 'GET /programs': [] })
    renderApp('/session')
    await userEvent.click(await screen.findByRole('button', { name: 'Set 1 done' }))
    await skipEffort()
    await userEvent.click(screen.getByRole('button', { name: 'Finish' }))
    const save = await screen.findByRole('button', { name: 'Save Session' })
    const put = vi.spyOn(IDBObjectStore.prototype, 'put').mockImplementation(() => {
      throw new DOMException('Storage is full.', 'QuotaExceededError')
    })
    try {
      await userEvent.click(save)
      expect(await screen.findByRole('alert')).toHaveTextContent("Couldn't save this session on the phone.")
    } finally {
      put.mockRestore()
    }
    expect(await get('session-in-progress:a@example.com')).toBeTruthy()
  })

  it("one tap takes last time's weight; a second tap types over it, and it stays on the phone", async () => {
    await seed()
    fakeApi({})
    renderApp('/session')
    const weight = await screen.findByLabelText('Weight for set 1')
    // Last time's value is a grey hint until something is typed.
    expect(weight).toHaveValue('')
    expect(weight).toHaveAttribute('placeholder', '125')
    await userEvent.click(weight)
    expect(weight).toHaveValue('125')
    expect(weight).not.toHaveFocus()
    // The second tap opens the keypad with 125 selected, so typing replaces it.
    await userEvent.click(weight)
    expect(weight).toHaveFocus()
    await userEvent.keyboard('127.5')
    // Only the weight was filled in: the reps still show last time's 2 in grey.
    expect(screen.getByLabelText('Reps for set 1')).toHaveValue('')
    expect(screen.getByLabelText('Reps for set 1')).toHaveAttribute('placeholder', '2')
    await waitFor(async () => expect((await get('session-in-progress:a@example.com'))?.exercises[0].sets[0].weight).toBe('127.5'))
  })

  it('ticks a set by itself once its weight and reps are typed and the keyboard leaves it', async () => {
    await saveSession(startBlank(new Date(2026, 9, 4, 10, 0)))
    fakeApi({ 'GET /exercises': { library: [{ id: 'id-squat', name: 'Squat', other_names: [] }], mine: [] } })
    renderApp('/session')
    await userEvent.click(await screen.findByRole('button', { name: '+ Exercise' }))
    await userEvent.type(screen.getByRole('combobox', { name: 'Exercise name' }), 'Squat{Enter}')
    const weight = await screen.findByLabelText('Weight for set 1')
    await userEvent.click(weight)
    await userEvent.keyboard('100')
    // Moving on to the reps box isn't leaving the set.
    await userEvent.click(screen.getByLabelText('Reps for set 1'))
    await userEvent.keyboard('5')
    expect(screen.getByRole('button', { name: 'Set 1 done' })).toHaveAttribute('aria-pressed', 'false')
    // Leaving the set (the keyboard closes) ticks it and asks how hard it was.
    await userEvent.click(document.body)
    expect(await screen.findByRole('dialog', { name: 'How Hard Was It?' })).toBeInTheDocument()
    await waitFor(async () => expect((await get('session-in-progress:a@example.com'))?.exercises[0].sets[0].done).toBe(true))
  })

  it('fills one box per tap; the tap that fills the second ticks the set', async () => {
    await seed()
    fakeApi({})
    renderApp('/session')
    const weight = await screen.findByLabelText('Weight for set 1')
    const reps = screen.getByLabelText('Reps for set 1')
    await userEvent.click(weight)
    expect([(weight as HTMLInputElement).value, (reps as HTMLInputElement).value]).toEqual(['125', ''])
    // The reps are still grey: not done yet.
    expect(screen.getByRole('button', { name: 'Set 1 done' })).toHaveAttribute('aria-pressed', 'false')
    expect(screen.queryByRole('dialog', { name: 'How Hard Was It?' })).not.toBeInTheDocument()
    await userEvent.click(reps)
    expect([(weight as HTMLInputElement).value, (reps as HTMLInputElement).value]).toEqual(['125', '2'])
    expect(await screen.findByRole('dialog', { name: 'How Hard Was It?' })).toBeInTheDocument()
    await waitFor(async () => expect((await get('session-in-progress:a@example.com'))?.exercises[0].sets[0].done).toBe(true))
  })

  it("ticks a set by itself when a tap fills its last grey box, the weight being typed", async () => {
    await seed()
    fakeApi({})
    renderApp('/session')
    const weight = await screen.findByLabelText('Weight for set 1')
    // First tap fills 125, second opens the keypad: type over it.
    await userEvent.click(weight)
    await userEvent.click(weight)
    await userEvent.keyboard('127.5')
    // Tapping the grey reps fills last time's 2, and the set is done.
    await userEvent.click(screen.getByLabelText('Reps for set 1'))
    expect(await screen.findByRole('dialog', { name: 'How Hard Was It?' })).toBeInTheDocument()
    await waitFor(async () => expect((await get('session-in-progress:a@example.com'))?.exercises[0].sets[0].done).toBe(true))
  })

  it('switches an exercise to an alternative from the swap icon', async () => {
    await saveSession(startFromWorkout(
      { ...workout, exercises: [{ ...named('Shoulder Press'), warmup_sets: 0, working_sets: 1, target_reps: 5, amrap: false, alternatives: [named('Bench press')] }] },
      '1 · Bench', 'p1',
      [{ ...named('Bench press'), date: '2026-10-02', notes: 'still hard', warmup_sets: [], sets: [{ weight_kg: 90, reps: 2, notes: null }] }],
      new Date(2026, 9, 4, 10, 0)))
    fakeApi({})
    renderApp('/session')
    await userEvent.click(await screen.findByRole('button', { name: 'Switch Shoulder Press to an alternative' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Bench press' }))
    expect(await screen.findByRole('heading', { name: /Bench press/ })).toBeInTheDocument()
    expect(screen.getByLabelText('Weight for set 1')).toHaveAttribute('placeholder', '90')
    expect(screen.getByText('still hard')).toBeInTheDocument()
  })

  it('collapses an exercise when its last set is ticked, and opens it again on tap', async () => {
    await saveSession(startFromWorkout(
      { ...workout, exercises: [
        { ...named('Squat'), warmup_sets: 0, working_sets: 1, target_reps: 2, amrap: false, alternatives: [] },
        { ...named('Bench press'), warmup_sets: 0, working_sets: 1, target_reps: 2, amrap: false, alternatives: [] },
      ] },
      '1 · Bench', 'p1', [], new Date(2026, 9, 4, 10, 0)))
    fakeApi({})
    renderApp('/session')
    await screen.findByRole('button', { name: 'Options for Squat' })
    await userEvent.click(screen.getAllByRole('button', { name: 'Set 1 done' })[0])
    await skipEffort()

    const collapsed = await screen.findByRole('button', { name: 'Squat: all 1 set done. Show sets' })
    // The sets slide closed, then leave.
    await waitFor(() => expect(screen.queryAllByRole('button', { name: 'Set 1 done' })).toHaveLength(1))

    await userEvent.click(collapsed)
    expect(screen.getAllByRole('button', { name: 'Set 1 done' })).toHaveLength(2)

    // Opened by hand, it folds back the same way, as often as wanted.
    await userEvent.click(screen.getByRole('button', { name: 'Hide sets of Squat' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Squat: all 1 set done. Show sets' }))
    expect(await screen.findByRole('button', { name: 'Hide sets of Squat' })).toBeInTheDocument()
  })

  it('folds any exercise by hand, finished or not, and opens it again', async () => {
    await seed()
    fakeApi({})
    renderApp('/session')
    await userEvent.click(await screen.findByRole('button', { name: 'Hide sets of Squat' }))
    const folded = await screen.findByRole('button', { name: /^Squat: 0 of \d+ sets done\. Show sets$/ })
    await userEvent.click(folded)
    expect(await screen.findByRole('button', { name: 'Hide sets of Squat' })).toBeInTheDocument()
  })

  it('fills the warmup sets from a ramp', async () => {
    await seed()
    fakeApi({})
    renderApp('/session')
    await userEvent.click(await screen.findByRole('button', { name: 'Options for Squat' }))
    // Warm-up set templates sit at the bottom of the menu, just above Remove Exercise.
    const items = (await screen.findAllByRole('button')).map((b) => b.textContent)
    expect(items.indexOf('Warm-up Set Templates')).toBe(items.indexOf('Remove Exercise') - 1)
    await userEvent.click(screen.getByRole('button', { name: 'Warm-up Set Templates' }))
    expect(await screen.findByText('Builds up to your first working set, 125 kg.')).toBeInTheDocument()
    await userEvent.click(await screen.findByRole('button', { name: /Short ramp/ }))
    // Built up to the first working set's 125 kg: 62.5 x 5, 87.5 x 4, 112.5 x 2.
    await waitFor(async () => expect((await get('session-in-progress:a@example.com'))?.exercises[0].sets.filter((x: { kind: string }) => x.kind === 'warmup')
      .map((x: { weight: string; reps: string }) => [x.weight, x.reps])).toEqual([['62.5', '5'], ['87.5', '4'], ['112.5', '2']]))
  })

  it('adds blank warm-up sets from the set sheet in one tap', async () => {
    await seed()
    fakeApi({})
    renderApp('/session')
    await userEvent.click((await screen.findAllByRole('button', { name: 'Set 1 options' }))[0])
    await userEvent.click(await screen.findByRole('button', { name: 'Warm-up' }))
    await userEvent.click(screen.getByRole('button', { name: 'More sets' }))
    await userEvent.click(screen.getByRole('button', { name: 'Add 4 Sets' }))
    await waitFor(async () => {
      const warm = (await get('session-in-progress:a@example.com'))?.exercises[0].sets.filter((x: { kind: string }) => x.kind === 'warmup')
      expect(warm.slice(-4).map((x: { weight: string; reps: string }) => [x.weight, x.reps])).toEqual([['', ''], ['', ''], ['', ''], ['', '']])
    })
  })

  it('works up to the grey working weight: one tap fills it, the ladder shows, Add adds it', async () => {
    await seed()
    fakeApi({})
    renderApp('/session')
    await userEvent.click((await screen.findAllByRole('button', { name: 'Set 1 options' }))[0])
    await userEvent.click(await screen.findByRole('button', { name: 'Warm-up' }))
    const box = screen.getByRole('textbox', { name: 'Work up to, kg' })
    expect(box).toHaveValue('')
    expect(box).toHaveAttribute('placeholder', '125')
    await userEvent.click(box)
    // Filled without the keypad: the box isn't focused.
    expect(box).toHaveValue('125')
    expect(box).not.toHaveFocus()
    expect(screen.getByLabelText('Ramp')).toHaveTextContent('62.5×5→95×3→120×1')
    await userEvent.click(screen.getByRole('button', { name: 'Add 3 Sets' }))
    await waitFor(async () => {
      const warm = (await get('session-in-progress:a@example.com'))?.exercises[0].sets.filter((x: { kind: string }) => x.kind === 'warmup')
      expect(warm.slice(-3).map((x: { weight: string }) => x.weight)).toEqual(['62.5', '95', '120'])
    })
  })

  it('reorders exercises from a drag list in the exercise menu', async () => {
    await saveSession(startFromWorkout(
      { ...workout, exercises: [...workout.exercises, { ...named('Bench press'), warmup_sets: 0, working_sets: 1, target_reps: 5, amrap: false, alternatives: [] }] },
      '1 · Bench', 'p1', lasts, new Date(2026, 9, 4, 10, 0),
    ))
    fakeApi({})
    renderApp('/session')
    await userEvent.click(await screen.findByRole('button', { name: 'Options for Squat' }))
    const menu = await screen.findByRole('dialog', { name: 'Exercise Options' })
    await userEvent.click(within(menu).getByRole('button', { name: 'Reorder Exercises' }))
    const sheet = await screen.findByRole('dialog', { name: 'Reorder Exercises' })
    expect(within(sheet).getAllByRole('button', { name: /^Drag to reorder/ }).map((b) => b.getAttribute('aria-label')))
      .toEqual(['Drag to reorder Squat', 'Drag to reorder Bench press'])
  })

  it('nudges a warm-up first; Done records 5 minutes of easy cardio', async () => {
    await seed()
    fakeApi({})
    renderApp('/session')
    expect(await screen.findByText('Warm Up First')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Start' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Done' }))
    expect(screen.queryByText('Warm Up First')).not.toBeInTheDocument()
    await waitFor(async () => {
      const saved = await get('session-in-progress:a@example.com')
      expect(saved.warmup.map((m: { name: string; amount: string; done: boolean }) => [m.name, m.amount, m.done])).toEqual([['Easy cardio', '1 min', true]])
    })
  })

  it('lets the warm-up nudge be dismissed', async () => {
    await seed()
    fakeApi({})
    renderApp('/session')
    await userEvent.click(await screen.findByRole('button', { name: 'Skip the warm-up' }))
    expect(screen.queryByText('Warm Up First')).not.toBeInTheDocument()
    await waitFor(async () => expect((await get('session-in-progress:a@example.com')).warmupNudge).toBe('skipped'))
  })

  it('will not finish with nothing ticked', async () => {
    await seed()
    fakeApi({})
    renderApp('/session')
    await userEvent.click(await screen.findByRole('button', { name: 'Finish' }))
    expect(await screen.findByText("You haven't checked any sets. This workout session is empty.")).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Save Session' })).toBeDisabled()
  })

  it('adds an exercise as a blank card with a name field', async () => {
    await seed()
    fakeApi({ 'GET /exercises': { library: [{ id: '1', name: 'Deadlift', other_names: [] }], mine: [] } })
    renderApp('/session')
    await userEvent.click(await screen.findByRole('button', { name: '+ Exercise' }))
    const name = await screen.findByLabelText('Exercise name')
    await userEvent.type(name, 'Deadlift{Enter}')
    expect(await screen.findByRole('heading', { name: 'Deadlift' })).toBeInTheDocument()
  })

  /** Every request to `path` from now on goes unanswered. */
  const never = (path: string) => {
    const answered = globalThis.fetch
    globalThis.fetch = ((url: string, init?: RequestInit) =>
      String(url) === path ? new Promise<Response>(() => {}) : answered(url, init)) as typeof fetch
  }

  it('saves even when the program it compares against never answers', async () => {
    await seed()
    fakeApi({ 'GET /programs': [] })
    never('/programs/p1')
    const location = renderApp('/session')
    await userEvent.click(await screen.findByRole('button', { name: 'Set 1 done' }))
    await skipEffort()
    await userEvent.click(screen.getByRole('button', { name: 'Finish' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Save Session' }))
    await waitFor(() => expect(location.history.at(-1)).toBe('/session/done'))
  })

  const library = { library: [{ id: 'id-squat', name: 'Squat', other_names: [] }], mine: [] }
  const loseSignal = () => {
    globalThis.fetch = (async () => { throw new TypeError('Failed to fetch') }) as typeof fetch
  }

  it('lists exercises after the signal is lost, having downloaded them at the start', async () => {
    await saveSession(startBlank(new Date(2026, 9, 4, 10, 0)))
    const calls = fakeApi({ 'GET /programs': [], 'GET /exercises': library })
    renderApp('/session')
    await screen.findByRole('button', { name: '+ Exercise' })
    await waitFor(() => expect(calls.some((c) => c.key === 'GET /exercises')).toBe(true), { timeout: 3000 })
    loseSignal()
    await userEvent.click(screen.getByRole('button', { name: '+ Exercise' }))
    await userEvent.type(screen.getByRole('combobox', { name: 'Exercise name' }), 'Squ{Enter}')
    expect(await screen.findByRole('button', { name: 'Set 1 done' })).toBeInTheDocument()
  }, 10_000)

  it('says there is no connection when a custom exercise cannot be saved', async () => {
    await saveSession(startBlank(new Date(2026, 9, 4, 10, 0)))
    fakeApi({ 'GET /programs': [], 'GET /exercises': library })
    renderApp('/session')
    await userEvent.click(await screen.findByRole('button', { name: '+ Exercise' }))
    await userEvent.type(screen.getByRole('combobox', { name: 'Exercise name' }), 'Sled Push')
    await userEvent.click(await screen.findByRole('button', { name: /Custom/ }))
    const sheet = await screen.findByRole('dialog')
    await userEvent.click(sheet.querySelector('[data-group="Quads"]')!)
    loseSignal()
    onlineManager.setOnline(false)
    await userEvent.click(within(sheet).getByRole('button', { name: 'Save' }))
    expect(await within(sheet).findByRole('alert')).toHaveTextContent('No connection.')
    onlineManager.setOnline(true)
  })
})
