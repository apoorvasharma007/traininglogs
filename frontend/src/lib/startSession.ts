// Starting a session: from a planned workout, a past session, or blank.
import { workoutName } from '@/lib/programs'
import { startBlank, startFromPast, startFromWorkout, type LiveSession } from '@/lib/session'
import { loadSession, saveSession } from '@/lib/store'
import type { Program, SessionDetail, Workout } from '@/lib/types'

/**
 * Starts a session unless one is already in progress, which is kept: there is one session at a
 * time, and it is never thrown away without asking. Returns the session to open. Nothing here
 * waits on the server: the session screen fills in last time's numbers when they arrive.
 */
export async function startSession(
  from: { program: Program; workout: Workout } | { past: SessionDetail } | 'blank',
): Promise<LiveSession> {
  const current = await loadSession()
  if (current) return current
  const now = new Date()
  const session =
    from === 'blank'
      ? startBlank(now)
      : 'past' in from
        ? startFromPast(from.past, now)
        : startFromWorkout(from.workout, workoutName(from.workout), from.program.id, [], now)
  await saveSession(session)
  return session
}
