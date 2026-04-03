import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, act } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import SendEmailButton from '../components/SendEmailButton'

// Mock the entire api module
vi.mock('../api', () => ({
  sendEmail: vi.fn(),
}))

// Import the mocked function after mocking
import { sendEmail } from '../api'

describe('SendEmailButton', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('button is disabled when status is not "done"', () => {
    render(<SendEmailButton runId="run-123" status="running" />)

    const btn = screen.getByRole('button', { name: /send now/i })
    expect(btn).toBeDisabled()
  })

  it('button is disabled when status is "error"', () => {
    render(<SendEmailButton runId="run-123" status="error" />)

    const btn = screen.getByRole('button', { name: /send now/i })
    expect(btn).toBeDisabled()
  })

  it('button is enabled when status is "done"', () => {
    render(<SendEmailButton runId="run-123" status="done" />)

    const btn = screen.getByRole('button', { name: /send now/i })
    expect(btn).not.toBeDisabled()
  })

  it('calls POST /api/send-email (via api.sendEmail) on click', async () => {
    const user = userEvent.setup()
    sendEmail.mockResolvedValue({ status: 'sent', draft_path: 'output/emails/pulse.eml' })

    render(<SendEmailButton runId="run-abc" status="done" />)

    // act(async) ensures all async state updates (setSending, setToast) are flushed
    await act(async () => {
      await user.click(screen.getByRole('button', { name: /send now/i }))
    })

    expect(sendEmail).toHaveBeenCalledOnce()
    expect(sendEmail).toHaveBeenCalledWith('run-abc', null)
  })

  it('shows success toast when response is "sent"', async () => {
    const user = userEvent.setup()
    sendEmail.mockResolvedValue({ status: 'sent', draft_path: 'output/emails/pulse.eml' })

    render(<SendEmailButton runId="run-sent" status="done" />)

    await act(async () => {
      await user.click(screen.getByRole('button', { name: /send now/i }))
    })

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent(/email sent successfully/i)
    })
  })

  it('shows success toast (draft_saved) when response is "draft_saved"', async () => {
    const user = userEvent.setup()
    sendEmail.mockResolvedValue({ status: 'draft_saved', draft_path: 'output/emails/pulse.eml' })

    render(<SendEmailButton runId="run-draft" status="done" />)

    await act(async () => {
      await user.click(screen.getByRole('button', { name: /send now/i }))
    })

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent(/draft saved/i)
    })
  })

  it('shows error toast on API failure', async () => {
    const user = userEvent.setup()
    sendEmail.mockRejectedValue(new Error('Network error'))

    render(<SendEmailButton runId="run-err" status="done" />)

    await act(async () => {
      await user.click(screen.getByRole('button', { name: /send now/i }))
    })

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent(/failed to send email/i)
    })
  })
})
