import { describe, it, expect } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import ThemeCard from '../components/ThemeCard'

const SAMPLE_THEME = {
  id: 'T1',
  label: 'App Stability',
  description: 'Users frequently report crashes and freezes',
  review_count: 35,
  supporting_reviews: [
    { rating: 1, text: 'App crashes every time I open it' },
    { rating: 2, text: 'Keeps freezing on the portfolio page' },
    { rating: 2, text: 'Login fails randomly' },
  ],
}

describe('ThemeCard', () => {
  it('renders label, description, and review count', () => {
    render(<ThemeCard theme={SAMPLE_THEME} />)

    expect(screen.getByText('App Stability')).toBeInTheDocument()
    expect(screen.getByText('Users frequently report crashes and freezes')).toBeInTheDocument()
    expect(screen.getByText(/35 reviews/i)).toBeInTheDocument()
  })

  it('has supporting_reviews collapsed by default', () => {
    render(<ThemeCard theme={SAMPLE_THEME} />)

    // Quotes should not be visible before expanding
    expect(screen.queryByText('App crashes every time I open it')).not.toBeInTheDocument()
    expect(screen.queryByText('Keeps freezing on the portfolio page')).not.toBeInTheDocument()

    // Toggle button should be present and say "Show"
    const toggleBtn = screen.getByRole('button', { name: /show supporting quotes/i })
    expect(toggleBtn).toBeInTheDocument()
    expect(toggleBtn).toHaveAttribute('aria-expanded', 'false')
  })

  it('expands supporting quotes on button click', async () => {
    render(<ThemeCard theme={SAMPLE_THEME} />)

    // fireEvent.click is synchronous and properly wrapped in act() by RTL
    fireEvent.click(screen.getByRole('button', { name: /show supporting quotes/i }))

    await waitFor(() => {
      expect(screen.getByText(/App crashes every time I open it/i)).toBeInTheDocument()
      expect(screen.getByText(/Keeps freezing on the portfolio page/i)).toBeInTheDocument()
      expect(screen.getByText(/Login fails randomly/i)).toBeInTheDocument()
    })

    // Button should now say "Hide"
    expect(screen.getByRole('button', { name: /hide supporting quotes/i })).toBeInTheDocument()
  })

  it('renders the correct number of blockquotes when expanded', async () => {
    const { container } = render(<ThemeCard theme={SAMPLE_THEME} />)

    fireEvent.click(screen.getByRole('button', { name: /show supporting quotes/i }))

    await waitFor(() => {
      const blockquotes = container.querySelectorAll('blockquote')
      expect(blockquotes).toHaveLength(SAMPLE_THEME.supporting_reviews.length)
    })
  })

  it('collapses again after second click', async () => {
    render(<ThemeCard theme={SAMPLE_THEME} />)

    fireEvent.click(screen.getByRole('button', { name: /show supporting quotes/i }))

    // Wait for expansion
    await waitFor(() => screen.getByRole('button', { name: /hide supporting quotes/i }))

    fireEvent.click(screen.getByRole('button', { name: /hide supporting quotes/i }))

    await waitFor(() => {
      expect(screen.queryByText(/App crashes every time I open it/i)).not.toBeInTheDocument()
    })
  })
})
