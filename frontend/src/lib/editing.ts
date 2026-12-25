// Whether a screen is in edit mode with a draft. While it is, the tab bar steps aside, so the
// draft can only be left through Save or Cancel.
import { useEffect, useState, useSyncExternalStore } from 'react'

let editing = false
const listeners = new Set<() => void>()

export function useIsEditing(): boolean {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l)
      return () => listeners.delete(l)
    },
    () => editing,
  )
}

const drafts = new Map<string, unknown>()
export const forgetDrafts = () => drafts.clear()

/** A screen's unsaved edit, kept while the app is open: leaving by the back button and coming back
 * finds it. Save and Cancel end it by setting null. */
export function useDraft<T>(screen: string) {
  const [draft, setDraft] = useState<T | null>(() => (drafts.get(screen) as T | undefined) ?? null)
  const change = (next: T | null) => {
    if (!next) drafts.delete(screen)
    // The first draft is Edit itself, with nothing to lose yet.
    else if (draft) drafts.set(screen, next)
    setDraft(next)
  }
  return [draft, change] as const
}

/** Marks the app as editing while `on` is true and the calling screen is shown. */
export function useEditingFlag(on: boolean): void {
  useEffect(() => {
    editing = on
    listeners.forEach((l) => l())
    return () => {
      editing = false
      listeners.forEach((l) => l())
    }
  }, [on])
}
