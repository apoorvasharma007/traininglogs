import { screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { LiftDetail } from '@/lib/types'
import { fakeApi, named, renderApp } from '@/test-utils'

const set = (weight: number, reps: number, rpe: number | null) => ({ number: 1, weight_kg: weight, reps, rpe })

function squat(points: LiftDetail['points']): LiftDetail {
  const valued = points.filter((p) => p.value != null)
  return {
    ...named('Squat'), metric: 'estimated_max', sessions: points.length, trend: null,
    latest: valued.at(-1)?.value ?? null, best: null, last_date: points.at(-1)?.date ?? null, points,
  }
}

describe('Lift', () => {
  it('estimates only from sets with an RPE, and shows other sessions at their heaviest weight', async () => {
    fakeApi({
      'GET /progress/lift?library_exercise_id=id-squat': squat([
        { session_id: 'a', date: '2026-09-28', value: 123.3, method: 'rpe', heaviest_kg: 100, records: [], best_set: set(100, 5, 8) },
        { session_id: 'b', date: '2026-10-02', value: null, method: null, heaviest_kg: 110, records: [], best_set: set(110, 3, null) },
      ]),
    })
    renderApp('/progress/library/id-squat')
    expect((await screen.findAllByText('123.3 kg'))[0]).toBeInTheDocument()
    expect(screen.getByText(/Estimated from sets with an RPE\. ○ Heaviest weight, for sessions with no RPE\./)).toBeInTheDocument()
    // Each session's set and its RPE; the one without an RPE shows its heaviest set.
    expect(screen.getByText('100 kg × 5').nextSibling).toHaveTextContent('8')
    expect(screen.getByText('110 kg × 3').nextSibling).toHaveTextContent('')
    // Less than 4 weeks of history: the range buttons would change nothing.
    expect(screen.queryByRole('group', { name: 'Time range' })).not.toBeInTheDocument()
  })

  it('shows the range buttons once the history goes back more than 4 weeks', async () => {
    fakeApi({
      'GET /progress/lift?library_exercise_id=id-squat': squat([
        { session_id: 'a', date: '2026-08-01', value: 120, method: 'rpe', heaviest_kg: 100, records: [], best_set: set(100, 5, 8) },
        { session_id: 'b', date: '2026-10-02', value: 123.3, method: 'rpe', heaviest_kg: 100, records: [], best_set: set(100, 5, 8) },
      ]),
    })
    renderApp('/progress/library/id-squat')
    expect(await screen.findByRole('group', { name: 'Time range' })).toBeInTheDocument()
  })

  it('with no RPE at all, shows no estimate but still the sessions', async () => {
    fakeApi({
      'GET /progress/lift?library_exercise_id=id-squat': squat([
        { session_id: 'b', date: '2026-10-02', value: null, method: null, heaviest_kg: 110, records: [], best_set: set(110, 3, null) },
      ]),
    })
    renderApp('/progress/library/id-squat')
    expect(await screen.findByText('No sets with an RPE yet')).toBeInTheDocument()
    expect(screen.getByText('110 kg × 3')).toBeInTheDocument()
  })
})
