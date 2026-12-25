// The service worker: keeps the app's files on the phone, so it opens with no signal. API answers
// are never kept.
import { matchPrecache, precacheAndRoute } from 'workbox-precaching'
import { registerRoute } from 'workbox-routing'

// The page comes from the server, so a deploy shows on the next load. The phone's copy answers only
// when the server hasn't within this long.
const WAIT_MS = 3_000

// First, so the copy kept below doesn't answer for "/" while the server can.
registerRoute(
  ({ request, url }) => request.mode === 'navigate' && url.pathname === '/',
  async ({ request }) => {
    try {
      return await fetch(request, { signal: AbortSignal.timeout(WAIT_MS) })
    } catch {
      return (await matchPrecache('index.html')) ?? Response.error()
    }
  },
)

precacheAndRoute(self.__WB_MANIFEST)
