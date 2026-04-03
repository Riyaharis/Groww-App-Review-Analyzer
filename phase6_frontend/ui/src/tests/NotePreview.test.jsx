import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, waitFor, act } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import NotePreview from '../components/NotePreview'

const SAMPLE_NOTE = `## Weekly Pulse — Jan 15, 2025

**5 themes** identified from **42 reviews** this week.

### Theme 1: App Stability

Users report frequent crashes on login.

> "App crashes every time I open it" — ★★☆☆☆

**Action:** Investigate crash reports in Sentry.`

describe('NotePreview', () => {
  it('renders Markdown as HTML', () => {
    render(<NotePreview noteText={SAMPLE_NOTE} />)

    // Heading rendered
    expect(screen.getByRole('heading', { name: /weekly pulse/i })).toBeInTheDocument()

    // Theme heading rendered
    expect(screen.getByRole('heading', { name: /app stability/i })).toBeInTheDocument()
  })

  it('shows correct word count in badge', () => {
    render(<NotePreview noteText={SAMPLE_NOTE} />)

    const wordCount = SAMPLE_NOTE.trim().split(/\s+/).length
    expect(screen.getByLabelText(`${wordCount} words`)).toBeInTheDocument()
  })

  it('shows 0 words for empty note', () => {
    render(<NotePreview noteText="" />)
    expect(screen.getByLabelText('0 words')).toBeInTheDocument()
  })

  it('"Copy" button copies note text to clipboard', async () => {
    const user = userEvent.setup()

    // Mock clipboard API
    const writeTextMock = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', {
      value: { writeText: writeTextMock },
      writable: true,
      configurable: true,
    })

    render(<NotePreview noteText={SAMPLE_NOTE} />)

    const copyBtn = screen.getByRole('button', { name: /copy note to clipboard/i })
    await act(async () => {
      await user.click(copyBtn)
    })

    expect(writeTextMock).toHaveBeenCalledWith(SAMPLE_NOTE)
  })

  it('shows "Copied!" after clicking Copy', async () => {
    const user = userEvent.setup()

    Object.defineProperty(navigator, 'clipboard', {
      value: { writeText: vi.fn().mockResolvedValue(undefined) },
      writable: true,
      configurable: true,
    })

    render(<NotePreview noteText={SAMPLE_NOTE} />)

    const copyBtn = screen.getByRole('button', { name: /copy note to clipboard/i })
    await act(async () => {
      await user.click(copyBtn)
    })

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /copy note to clipboard/i })).toHaveTextContent('Copied!')
    })
  })
})
