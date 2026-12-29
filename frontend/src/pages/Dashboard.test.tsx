/**
 * What this pins about the funds strip.
 *
 * A figure the server did not send is not a zero. Read as 0.00, an absent
 * collateral or margin figure looks like an empty account, so the strip shows
 * the missing dash for it, and a zero the server did send still reads 0.00.
 */

import { screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { renderWithQuery } from '@/test/queryRender'

vi.mock('@/hooks/useOrderEventRefresh', () => ({ useOrderEventRefresh: () => {} }))
vi.mock('@/api/researchLibrary', () => ({
  loadResearchActivity: async () => ({ items: [], total: 0, worker_online: true }),
}))

import Dashboard from './Dashboard'

// collateral arrives blank and utiliseddebits not at all.
const FUNDS = {
  availablecash: '125000.50',
  collateral: '',
  m2munrealized: '0',
  m2mrealized: '-250.75',
}

const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
  const url = String(input)
  const body = url.includes('/auth/dashboard-data')
    ? { status: 'success', data: FUNDS }
    : { status: 'success', total_symbols: 10 }
  return { ok: true, status: 200, json: async () => body } as Response
})

/** The figure drawn under a funds label. */
function figure(label: string): string | null | undefined {
  return screen.getByText(label, { selector: 'span' }).nextElementSibling?.textContent
}

beforeEach(() => {
  fetchMock.mockClear()
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('Dashboard funds', () => {
  it('reads -- for a figure the server did not send, never 0.00', async () => {
    renderWithQuery(<Dashboard />)

    await waitFor(() => expect(figure('Available Balance')).toBe('1.25L'))
    expect(figure('Collateral')).toBe('--')
    expect(figure('Utilised Margin')).toBe('--')
    expect(figure('Unrealized P&L')).toBe('0.00')
    expect(figure('Realized P&L')).toBe('-250.75')
  })
})
