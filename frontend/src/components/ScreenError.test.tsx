import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import ScreenError from './ScreenError'

function Broken(): never {
  throw new Error('chunk failed to load')
}

describe('ScreenError', () => {
  it('says so instead of leaving a blank page', () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined)
    render(<ScreenError><Broken /></ScreenError>)
    expect(screen.getByRole('alert')).toHaveTextContent("Couldn't load this screen.")
    vi.restoreAllMocks()
  })
})
