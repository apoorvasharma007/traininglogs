// What lives on the phone, in the browser's database (IndexedDB): the session in progress, and
// finished sessions waiting to be sent. Survives reloads, closing the browser and restarts.
// Each person's are kept under their email, so someone else signing in on this phone never sees
// them or sends them as their own.
import { del, get, set, update } from 'idb-keyval'
import { useCallback, useEffect, useState, useSyncExternalStore } from 'react'
import { api, ApiError } from '@/lib/api'
import { signedInEmail } from '@/lib/auth'
import { errorText } from '@/lib/errors'
import type { LiveSession, SessionRequest } from '@/lib/session'

const CURRENT = 'session-in-progress'
const SEND_TIMEOUT_MS = 20_000
const RETRY_EVERY_MS = 60_000
const OUTBOX = 'sessions-to-send'
// Where earlier versions set refused sessions apart; they're queued again.
const REFUSED = 'sessions-refused'
// Answers that would be the same for any session, so there's no point trying the next one.
const SERVER_UNAVAILABLE = [401, 408, 429, 502, 503, 504]
const mine = (key: string) => `${key}:${signedInEmail()}`

export async function loadSession(): Promise<LiveSession | null> {
  return (await get<LiveSession>(mine(CURRENT))) ?? null
}

export async function saveSession(session: LiveSession | null): Promise<void> {
  if (session) await set(mine(CURRENT), session)
  else await del(mine(CURRENT))
}

/**
 * The session in progress, saved on every change. `session` is undefined while it loads from
 * the phone, then the session or null.
 */
export function useLiveSession() {
  const [session, setSession] = useState<LiveSession | null | undefined>(undefined)
  useEffect(() => {
    loadSession().then(setSession)
  }, [])
  const update = useCallback((next: LiveSession | null) => {
    setSession(next)
    saveSession(next)
  }, [])
  return { session, update }
}

// ---- the outbox: finished sessions until the server has them ----

// lastError is the server's own answer; null when it couldn't be reached at all.
type Outbox = { pending: SessionRequest[]; sending: boolean; lastError: string | null }
let outbox: Outbox = { pending: [], sending: false, lastError: null }
const listeners = new Set<() => void>()

function publish(next: Partial<Outbox>) {
  outbox = { ...outbox, ...next }
  listeners.forEach((l) => l())
}

async function readOutbox(): Promise<SessionRequest[]> {
  return (await get<SessionRequest[]>(mine(OUTBOX))) ?? []
}

// Changed in one transaction each time, so a session added while another is being removed is kept.
async function changeOutbox(change: (pending: SessionRequest[]) => SessionRequest[]): Promise<SessionRequest[]> {
  let pending: SessionRequest[] = []
  await update<SessionRequest[]>(mine(OUTBOX), (kept) => (pending = change(kept ?? [])))
  return pending
}

export async function enqueue(request: SessionRequest): Promise<void> {
  publish({ pending: await changeOutbox((all) => [...all.filter((r) => r.client_id !== request.client_id), request]) })
}

/**
 * Sends every waiting session, oldest first, including any queued while it runs. A session leaves
 * the phone only once the server has it: one it refuses or fails on stays, and the rest still go.
 */
export async function flush(): Promise<void> {
  // Signed out: nothing is sent until the owner signs in again.
  if (outbox.sending || !signedInEmail()) return
  publish({ sending: true })
  const tried = new Set<string>()
  let failure: string | null = null
  try {
    for (const old of (await get<SessionRequest[]>(mine(REFUSED))) ?? []) await enqueue(old)
    await del(mine(REFUSED))
    for (;;) {
      const pending = await readOutbox()
      publish({ pending })
      const request = pending.find((r) => !tried.has(r.client_id))
      if (!request) break
      tried.add(request.client_id)
      try {
        // A send that hangs counts as failed after 20 s, so later retries aren't blocked behind it.
        await api('/sessions', { method: 'POST', body: request, timeoutMs: SEND_TIMEOUT_MS })
      } catch (e) {
        // 409: the server already has this session.
        if (!(e instanceof ApiError && e.status === 409)) {
          if (!(e instanceof ApiError) || SERVER_UNAVAILABLE.includes(e.status)) throw e
          failure ??= errorText(e)
          continue
        }
      }
      publish({ pending: await changeOutbox((all) => all.filter((r) => r.client_id !== request.client_id)) })
    }
  } catch (e) {
    if (e instanceof ApiError) failure = errorText(e)
  } finally {
    publish({ sending: false, lastError: failure })
  }
}

/**
 * Sends waiting sessions when the app opens, comes back into view or comes back online, and every
 * minute while any are still waiting.
 */
export function startOutbox(): () => void {
  flush()
  const send = () => flush()
  const onView = () => {
    if (document.visibilityState === 'visible') flush()
  }
  window.addEventListener('online', send)
  document.addEventListener('visibilitychange', onView)
  const retry = setInterval(() => outbox.pending.length > 0 && flush(), RETRY_EVERY_MS)
  return () => {
    window.removeEventListener('online', send)
    document.removeEventListener('visibilitychange', onView)
    clearInterval(retry)
  }
}

/** For tests: forget the in-memory queue state between tests. */
export function resetOutboxForTests(): void {
  outbox = { pending: [], sending: false, lastError: null }
}

export function useOutbox(): Outbox {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l)
      return () => listeners.delete(l)
    },
    () => outbox,
  )
}
