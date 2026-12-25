import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ChevronRight, Download, X } from 'lucide-react'
import { useState } from 'react'
import ConfirmSheet from '@/components/ConfirmSheet'
import DragList from '@/components/DragList'
import FeedbackSheet from '@/components/FeedbackSheet'
import Sheet from '@/components/Sheet'
import { errorText } from '@/lib/errors'
import PageTitle from '@/components/PageTitle'
import { api, download } from '@/lib/api'
import { config, signOut, useSignedIn } from '@/lib/auth'
import { useOutbox } from '@/lib/store'
import type { AiUsage, LiftsOut, ExerciseRef, NamedExercise } from '@/lib/types'
import { BTN, SHEET_TITLE } from '@/lib/ui'
import { cn } from '@/lib/utils'
import { refKey, refOf, sameExercise } from '@/lib/exercises'
import SectionCard from '@/components/SectionCard'
import { MenuGroup, MenuItem } from '@/components/Menu'

export default function Settings() {
  const email = useSignedIn()
  const unsent = useOutbox().pending.length
  const [signingOut, setSigningOut] = useState(false)
  const lifts = useQuery({ queryKey: ['lifts'], queryFn: () => api<LiftsOut>('/progress/lifts') })
  const aiUsage = useQuery({ queryKey: ['ai-usage'], queryFn: () => api<AiUsage>('/me/ai-usage') })
  const version = useQuery({ queryKey: ['config'], queryFn: config }).data?.version
  const queryClient = useQueryClient()
  // Saving the list answers with Progress's lifts, so Progress is up to date at once.
  const saveKeyLifts = useMutation({
    mutationFn: (lifts: ExerciseRef[]) => api<LiftsOut>('/me/key-lifts', { method: 'PUT', body: { lifts: lifts.map(refOf) } }),
    onSuccess: (lifts) => queryClient.setQueryData(['lifts'], lifts),
  })
  const [adding, setAdding] = useState(false)
  const [feedback, setFeedback] = useState(false)
  const [exporting, setExporting] = useState<'csv' | 'json' | null>(null)
  const [exportError, setExportError] = useState<string | null>(null)
  async function exportAs(format: 'csv' | 'json') {
    setExporting(format)
    setExportError(null)
    try {
      await download(`/me/export?format=${format}`)
    } catch (e) {
      setExportError(errorText(e))
    }
    setExporting(null)
  }
  // The key lift whose × was tapped: removed only after the confirm.
  const [removing, setRemoving] = useState<NamedExercise | null>(null)
  const keyLifts = lifts.data?.key_lifts ?? []
  const addable = lifts.data?.other_lifts ?? []

  return (
    <div className="flex flex-col gap-5">
      <PageTitle>Settings</PageTitle>

      <SectionCard title="Account">
        <div className="flex min-h-13 items-center justify-between gap-3 py-1 pr-1 pl-4">
          <span className="min-w-0 truncate text-[15px]">{email}</span>
          <button type="button" onClick={() => setSigningOut(true)} className={cn(BTN.smallDanger, 'shrink-0')}>
            Sign Out
          </button>
        </div>
      </SectionCard>

      <SectionCard title="AI Use" aside="Reading notes and AI fixes">
        <div className="flex min-h-12 items-center justify-between gap-3 px-4">
          <span>Total So Far</span>
          <span className="tabular-nums">
            {aiUsage.data ? `$${aiUsage.data.total_usd.toFixed(2)}` : aiUsage.isError
              ? <span className="text-[15px] text-muted-foreground">Couldn't load</span>
              : <span aria-label="Loading" className="inline-block h-4 w-12 animate-pulse rounded bg-muted align-middle" />}
          </span>
        </div>
      </SectionCard>

      <div className="flex flex-col gap-2.5">
        <SectionCard title="Key Lifts" aside="Shown first in Progress">
          {keyLifts.length > 0 && (
            <DragList items={keyLifts} keyOf={refKey} label={(l) => l.name} bare
              onReorder={(keys) => saveKeyLifts.mutate(keys.flatMap((k) => keyLifts.find((l) => refKey(l) === k) ?? []))}>
              {(lift) => (
                <span className="flex min-h-13 items-center gap-1 pl-4">
                  <span className="min-w-0 flex-1 truncate">{lift.name}</span>
                  <button type="button" aria-label={`Remove ${lift.name}`} disabled={saveKeyLifts.isPending}
                    onClick={() => setRemoving(lift)}
                    className="flex size-11 items-center justify-center text-muted-foreground active:opacity-60">
                    <X size={18} aria-hidden />
                  </button>
                </span>
              )}
            </DragList>
          )}
        </SectionCard>
        {saveKeyLifts.isError && <p role="alert" className="px-1 text-[15px] text-destructive">{errorText(saveKeyLifts.error)}</p>}
        {addable.length > 0 && keyLifts.length < 12 && (
          <button type="button" onClick={() => setAdding(true)}
            className={BTN.secondary}>
            + Add Lift
          </button>
        )}
      </div>

      <ConfirmSheet open={removing != null} title={`Remove ${removing?.name ?? 'Lift'}?`}
        body="It leaves your Key Lifts. You can add it back any time."
        confirmLabel="Remove" busy={saveKeyLifts.isPending} busyLabel="Removing…"
        error={saveKeyLifts.isError ? errorText(saveKeyLifts.error) : undefined}
        onClose={() => setRemoving(null)}
        onConfirm={() => saveKeyLifts.mutate(keyLifts.filter((l) => !removing || !sameExercise(l, removing)), { onSuccess: () => setRemoving(null) })} />

      <Sheet open={adding} onClose={() => setAdding(false)} label="Add a Key Lift">
        <span className={SHEET_TITLE}>Add a Key Lift</span>
        <MenuGroup>
          {addable.map((lift) => (
            <MenuItem key={refKey(lift)} label={lift.name} onClick={() => { setAdding(false); saveKeyLifts.mutate([...keyLifts, lift]) }} />
          ))}
        </MenuGroup>
      </Sheet>

      <SectionCard title="Export Your Data" aside="Everything you've logged">
        {(['csv', 'json'] as const).map((format) => (
          <button key={format} type="button" disabled={exporting != null} onClick={() => exportAs(format)}
            className="flex min-h-13 w-full items-center justify-between gap-3 border-t border-border/60 px-4 text-left text-[15px] first:border-t-0 active:bg-muted disabled:opacity-50">
            {exporting === format ? 'Exporting…' : format === 'csv' ? 'Export as CSV' : 'Export as JSON'}
            <Download size={18} aria-hidden className="text-faint-foreground" />
          </button>
        ))}
        {exportError && <p role="alert" className="px-4 pb-3 text-[15px] text-destructive">{exportError}</p>}
      </SectionCard>

      <SectionCard title="Feedback" aside="Ideas and problems">
        <button type="button" onClick={() => setFeedback(true)}
          className="flex min-h-13 w-full items-center justify-between gap-3 px-4 text-left text-[15px] active:bg-muted">
          Send Feedback
          <ChevronRight size={18} aria-hidden className="text-faint-foreground" />
        </button>
      </SectionCard>
      <FeedbackSheet open={feedback} onClose={() => setFeedback(false)} />

      {version && <p className="text-center text-[13px] text-muted-foreground">Version {version}</p>}

      <ConfirmSheet
        open={signingOut}
        title="Sign Out?"
        body={
          unsent
            ? `${unsent} ${unsent === 1 ? "session hasn't" : "sessions haven't"} sent yet. ${unsent === 1 ? 'It stays' : 'They stay'} on this phone and ${unsent === 1 ? 'sends' : 'send'} after you sign in.`
            : 'You can sign back in any time with your email.'
        }
        confirmLabel="Sign Out"
        onClose={() => setSigningOut(false)}
        onConfirm={() => {
          setSigningOut(false)
          signOut()
        }}
      />
    </div>
  )
}
