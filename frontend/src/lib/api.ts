// The one place that talks to the API. Every request carries the signed-in person's pass.
import { accessToken, signedOutByServer } from '@/lib/auth'
import { ShownError } from '@/lib/errors'

/** The server said no. `message` is always fit to show: the server's own words, or a fallback. */
export class ApiError extends ShownError {
  status: number
  /** The whole answer, for the few that carry more than a message. */
  body: unknown

  constructor(status: number, message: string, body: unknown = null) {
    super(message)
    this.status = status
    this.body = body
  }
}

// The server writes its reasons for people, as a string in `detail`. A list in `detail` is
// FastAPI refusing a malformed request, and no body at all is a crash: neither is for people.
function detailOf(body: unknown): string {
  const detail = (body as { detail?: unknown } | null)?.detail
  if (typeof detail === 'string') return detail
  // POST /inputs reports a failed extraction in `error`, with the note already saved.
  const error = (body as { error?: unknown } | null)?.error
  if (typeof error === 'string') return error
  return 'Something went wrong on our side. Try again in a minute.'
}

// A request that never answers would otherwise wait forever: browsers set no limit of their own.
const TIMEOUT_MS = 30_000
// The server waits on the AI model, and retries when it's busy.
export const AI_TIMEOUT_MS = 120_000

export async function api<T>(
  path: string,
  init?: { method?: string; body?: unknown; timeoutMs?: number },
): Promise<T> {
  const token = await accessToken()
  const signal = AbortSignal.timeout(init?.timeoutMs ?? TIMEOUT_MS)
  const tooSlow = () => new ShownError('The server took too long to answer. Try again.')
  let res: Response
  try {
    res = await fetch(path, {
      method: init?.method ?? 'GET',
      signal,
      headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      body: init?.body === undefined ? undefined : JSON.stringify(init.body),
    })
  } catch (e) {
    // fetch rejects with a TypeError when the request never reaches the server; each browser
    // words it differently ("Load failed", "Failed to fetch").
    if (e instanceof TypeError) throw new ShownError('No connection. Check your internet and try again.')
    if (e instanceof DOMException && e.name === 'TimeoutError') throw tooSlow()
    throw e
  }
  const body: unknown = await res.json().catch(() => null)
  // The limit also covers reading the answer, which can stall after it has started.
  if (signal.aborted) throw tooSlow()
  // The pass was refused: the sign-in screen takes over.
  if (res.status === 401) signedOutByServer()
  if (!res.ok) throw new ApiError(res.status, detailOf(body), body)
  return body as T
}

/** Fetches a file from the API (signed in, like every request) and hands it to the phone to save,
 * under the name the server gives it. */
export async function download(path: string): Promise<void> {
  const token = await accessToken()
  let res: Response
  try {
    res = await fetch(path, { headers: token ? { Authorization: `Bearer ${token}` } : {} })
  } catch {
    throw new ShownError('No connection. Check your internet and try again.')
  }
  if (res.status === 401) signedOutByServer()
  if (!res.ok) throw new ShownError("Couldn't export your data. Try again in a minute.")
  const name = /filename="([^"]+)"/.exec(res.headers.get('Content-Disposition') ?? '')?.[1] ?? 'traininglogs'
  const url = URL.createObjectURL(await res.blob())
  const link = document.createElement('a')
  link.href = url
  link.download = name
  link.click()
  // Safari reads the file after the click returns, so the link is freed a minute later.
  setTimeout(() => URL.revokeObjectURL(url), 60_000)
}
