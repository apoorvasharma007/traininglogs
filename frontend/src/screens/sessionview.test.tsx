import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { fakeApi, named, renderApp } from '@/test-utils'

describe('A past session', () => {
  it("opens an exercise's history from its name, with the way back to the session", async () => {
    fakeApi({
      'GET /sessions/s1': {
        session_id: 's1', date: '2026-10-02', program: null, program_name: null, workout_position: null, workout_name: null,
        source_kind: 'manual', focus: 'Legs', duration_minutes: 30, notes: null,
        exercises: [{ ...named('Squat'), number: 1, notes: null, warmup_sets: [], sets: [] }],
      },
      'GET /progress/lift?library_exercise_id=id-squat': {
        ...named('Squat'), metric: 'estimated_max', sessions: 0, trend: null, latest: null, best: null, last_date: null, points: [],
      },
    })
    const location = renderApp('/history/s1')
    await userEvent.click(await screen.findByRole('link', { name: 'Squat' }))
    expect(location.history.at(-1)).toBe('/history/s1/progress/library/id-squat')
    expect(await screen.findByRole('link', { name: 'Back to the session' })).toHaveAttribute('href', '/history/s1')
  })
})
