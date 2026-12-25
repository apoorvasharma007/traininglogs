import { useQuery } from '@tanstack/react-query'
import { useEffect } from 'react'
import { api } from '@/lib/api'
import { exerciseQuery, refKey } from '@/lib/exercises'
import { addLasts, lastsToAsk, type LastExercise, type LiveSession } from '@/lib/session'

/** Last time for the exercises the session hasn't asked about, filled in when the answer arrives.
 * A request that fails is tried again when the signal or the app comes back. */
export function useLastTimes(session: LiveSession | null | undefined, update: (s: LiveSession) => void) {
  const ask = session ? lastsToAsk(session) : []
  const { data } = useQuery({
    queryKey: ['last', ...ask.map(refKey)],
    queryFn: () => api<LastExercise[]>(`/exercises/last?${exerciseQuery(ask)}`),
    enabled: ask.length > 0,
    // Never an answer from an earlier session: it may be a workout behind.
    gcTime: 0,
  })
  useEffect(() => {
    if (data && session) update(addLasts(session, ask.map(refKey), data))
    // Only a new answer applies; the session changes on every keystroke.
  }, [data]) // eslint-disable-line react-hooks/exhaustive-deps
}
