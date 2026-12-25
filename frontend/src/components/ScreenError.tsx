import { Component, type ReactNode } from 'react'
import { BTN } from '@/lib/ui'

/** Instead of a blank page when a screen can't be downloaded or fails to draw. */
export default class ScreenError extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <div role="alert" className="flex flex-col gap-4 pt-16">
        <p className="text-[15px]">Couldn't load this screen. Check your connection, then reload.</p>
        <button type="button" onClick={() => window.location.reload()} className={BTN.primary}>Reload</button>
      </div>
    )
  }
}
