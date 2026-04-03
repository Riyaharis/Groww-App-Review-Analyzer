import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import UploadReviews from '../components/UploadReviews'

describe('UploadReviews', () => {
  it('renders file input and week selector', () => {
    render(<UploadReviews onSubmit={vi.fn()} />)

    // File input
    expect(screen.getByLabelText(/select reviews file/i)).toBeInTheDocument()

    // Week selector
    expect(screen.getByLabelText(/week window selector/i)).toBeInTheDocument()

    // Submit button
    expect(screen.getByRole('button', { name: /run analysis/i })).toBeInTheDocument()
  })

  it('rejects non-CSV/JSON files and shows error', async () => {
    render(<UploadReviews onSubmit={vi.fn()} />)

    const fileInput = screen.getByLabelText(/select reviews file/i)
    const txtFile = new File(['some text'], 'data.txt', { type: 'text/plain' })

    Object.defineProperty(fileInput, 'files', {
      value: [txtFile],
      writable: false,
      configurable: true,
    })
    fireEvent.change(fileInput)

    expect(await screen.findByRole('alert')).toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent(/invalid file type/i)
  })

  it('calls onSubmit with file and weeks when form is submitted with a valid CSV', async () => {
    const mockOnSubmit = vi.fn()
    render(<UploadReviews onSubmit={mockOnSubmit} />)

    const fileInput = screen.getByLabelText(/select reviews file/i)
    const csvFile = new File(['col1,col2\nval1,val2'], 'reviews.csv', { type: 'text/csv' })

    // Use fireEvent for file input to stay within synchronous act() boundary
    Object.defineProperty(fileInput, 'files', {
      value: [csvFile],
      writable: false,
      configurable: true,
    })
    fireEvent.change(fileInput)

    // Change weeks to 11
    fireEvent.change(screen.getByLabelText(/week window selector/i), { target: { value: '11' } })

    fireEvent.click(screen.getByRole('button', { name: /run analysis/i }))

    await waitFor(() => expect(mockOnSubmit).toHaveBeenCalledOnce())

    const [calledFile, calledWeeks] = mockOnSubmit.mock.calls[0]
    expect(calledFile.name).toBe('reviews.csv')
    expect(calledWeeks).toBe(11)
  })

  it('calls onSubmit with file and weeks when form is submitted with a valid JSON', async () => {
    const mockOnSubmit = vi.fn()
    render(<UploadReviews onSubmit={mockOnSubmit} />)

    const fileInput = screen.getByLabelText(/select reviews file/i)
    const jsonFile = new File(['[]'], 'reviews.json', { type: 'application/json' })

    Object.defineProperty(fileInput, 'files', {
      value: [jsonFile],
      writable: false,
      configurable: true,
    })
    fireEvent.change(fileInput)

    fireEvent.click(screen.getByRole('button', { name: /run analysis/i }))

    await waitFor(() => expect(mockOnSubmit).toHaveBeenCalledOnce())

    const [calledFile] = mockOnSubmit.mock.calls[0]
    expect(calledFile.name).toBe('reviews.json')
  })

  it('does not call onSubmit when no file is selected', () => {
    const mockOnSubmit = vi.fn()
    render(<UploadReviews onSubmit={mockOnSubmit} />)

    const submitButton = screen.getByRole('button', { name: /run analysis/i })

    // Button should be disabled when no file is selected
    expect(submitButton).toBeDisabled()
    expect(mockOnSubmit).not.toHaveBeenCalled()
  })
})
