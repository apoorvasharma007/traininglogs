import { type FocusEvent, useRef, useState } from 'react'
import { cn } from '@/lib/utils'

/**
 * A weight or reps box: tap it and the number keypad opens. A grey placeholder is last time's value
 * (or a suggestion); typing replaces it. When `fillable`, the first tap fills the grey number in
 * without the keypad, and the next tap opens the keypad with the number selected.
 */
export default function NumberBox({
  label,
  value,
  placeholder,
  inputMode = 'decimal',
  done,
  flagged,
  fillable,
  className,
  onChange,
  onBlur,
}: {
  label: string
  value: string
  placeholder: string
  inputMode?: 'decimal' | 'numeric' | 'text'
  done?: boolean
  /** The AI wasn't sure of this value: an amber outline until it's looked at. */
  flagged?: boolean
  /** The placeholder is a value worth taking as it is. */
  fillable?: boolean
  className?: string
  /** `filled` is true when a tap took the grey number as it is. */
  onChange: (value: string, filled?: boolean) => void
  /** Typing is over: the box lost focus (not counting a tap-to-fill). */
  onBlur?: (e: FocusEvent<HTMLInputElement>) => void
}) {
  // A grey number can arrive while the box is in use; it must not turn read-only under the keypad.
  const [typing, setTyping] = useState(false)
  const fill = Boolean(!typing && fillable && value === '' && placeholder)
  const filling = useRef(false)
  return (
    <input
      aria-label={label}
      inputMode={inputMode}
      enterKeyHint="done"
      autoComplete="off"
      value={value}
      placeholder={placeholder}
      onChange={(e) => onChange(e.target.value.replace(',', '.'))}
      onBlur={(e) => { setTyping(false); if (!filling.current) onBlur?.(e) }}
      // Read-only until filled, so the first tap doesn't bring up the keypad.
      readOnly={fill}
      onClick={fill ? (e) => {
        filling.current = true
        onChange(placeholder, true)
        e.currentTarget.blur()
        filling.current = false
      } : undefined}
      onFocus={(e) => { setTyping(!fill); e.target.select() }}
      // Safari drops that selection when the tap ends, and what's typed lands inside the old number.
      onMouseUp={(e) => e.preventDefault()}
      onKeyDown={(e) => e.key === 'Enter' && e.currentTarget.blur()}
      data-check={flagged ? '' : undefined}
      className={cn(
        'h-10 w-full min-w-0 rounded-lg border border-transparent text-center font-mono text-[15px] tabular-nums transition-colors',
        'placeholder:text-faint-foreground focus:border-ring focus:bg-card focus:outline-none',
        done ? 'bg-transparent' : 'bg-muted',
        // Last, so it wins over the plain transparent border.
        flagged && 'border-warning',
        className,
      )}
    />
  )
}
