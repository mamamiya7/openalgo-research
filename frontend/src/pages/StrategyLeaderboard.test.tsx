import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, useLocation } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { RankingMethod, Variant } from '@/api/strategyLeaderboard'
import { stage } from '@/lib/researchReview'
import { formatMetric, leader, matchingRows, orderRows, rankRows } from '@/lib/strategyLeaderboard'
import StrategyLeaderboard from './StrategyLeaderboard'

const win: RankingMethod = {
  id: 'win',
  metric: 'win',
  label: 'Highest win rate',
  description: 'Share of wins',
  direction: 'desc',
  version: 1,
}
const joint: RankingMethod = {
  ...win,
  id: 'joint',
  metric: 'joint',
  direction: 'asc',
  label: 'Sharpe and Monte Carlo',
}
const profit: RankingMethod = {
  ...win,
  id: 'profit_dd',
  metric: 'profit_dd',
  label: 'Profit per DD point',
}
const base: Variant = {
  id: 'a',
  name: 'Example A',
  source: 'local_alpha',
  file: 'results.csv',
  line: 4,
  win: 53,
  trades: 30,
  dd: 9,
  net: 130000,
  sharpe: 2,
  mc: -0.5,
  profit_dd: 14444.4,
  joint: 4,
  sum_rank: 6,
}
const rows: Variant[] = [
  base,
  {
    ...base,
    name: 'Example B',
    id: 'b',
    win: 48,
    mc: 1,
    net: 240000,
    dd: 10,
    profit_dd: 24000,
    sharpe: 2.2,
    joint: 4,
    sum_rank: 5,
  },
  {
    ...base,
    id: 'c',
    name: 'Example C',
    win: null,
    mc: null,
    sharpe: null,
    joint: null,
    net: null,
    profit_dd: null,
  },
]
const common = {
  id: 'common',
  label: 'Shared period',
  description: 'Matched sessions.',
  file: '1',
  count: 3,
  metrics: ['win', 'trades', 'dd', 'net', 'profit_dd', 'mc', 'sharpe', 'joint'],
  sources: ['local_alpha'],
  generated: 10,
}
const manifest = {
  version: 1,
  generated: 11,
  total: 2,
  covered: 1,
  variants: 4,
  default_cohort: 'common',
  methods: [
    win,
    joint,
    profit,
    { ...win, id: 'limited', label: 'Risk limits', filters: { max_dd: 9, min_mc: -0.5 } },
  ],
  cohorts: [
    common,
    { ...common, id: 'stress', label: 'Higher costs', count: 1, file: '2', generated: 11 },
  ],
  coverage: [
    { id: 'local_alpha', title: 'Test discovery', count: 3, source: 'local', reason: 'Available' },
    {
      id: 'local_missing',
      title: 'Other study',
      count: 0,
      source: 'local',
      reason: 'Missing ledger',
    },
  ],
}
function Location() {
  const { search } = useLocation()
  return <output data-testid="location">{search}</output>
}
function show(search = '', generation = 10, data = rows) {
  const fetcher = vi.fn(async (href: string) => {
    const file = href.split('/').pop()
    const body =
      file === '0' || file === 'leaderboard?workspace=python'
        ? { ...manifest, cohorts: [{ ...common, count: data.length }, manifest.cohorts[1]] }
        : file === '1'
          ? { version: 1, generated: generation, groups: { common: data } }
          : { version: 1, generated: 11, groups: { stress: [{ ...base, name: 'Higher costs A' }] } }
    return new Response(JSON.stringify(body), {
      status: 200,
      headers: { 'content-type': 'application/octet-stream' },
    })
  })
  vi.stubGlobal('fetch', fetcher)
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[`/scanner-research?view=leaderboard${search}`]}>
        <StrategyLeaderboard />
        <Location />
      </MemoryRouter>
    </QueryClientProvider>
  )
  return fetcher
}
afterEach(() => vi.unstubAllGlobals())

describe('strategy leaderboard', () => {
  it('keeps the workspace when changing method or opening evidence', async () => {
    const fetcher = show('&workspace=python')
    const table = within(await screen.findByRole('table', { name: 'Strategy rankings' }))
    expect(fetcher.mock.calls[0][0]).toBe(
      '/scanner-research/api/library/leaderboard?workspace=python'
    )
    expect(table.getAllByRole('link')[0]).toHaveAttribute(
      'href',
      expect.stringContaining(
        '/scanner-research?view=archive&id=local_alpha&workspace=python&variant=a&file=results.csv&line=4&group=common&back='
      )
    )
    await userEvent.selectOptions(screen.getByLabelText('Ranking method'), 'limited')
    expect(screen.getByTestId('location')).toHaveTextContent('workspace=python')
  })
  it('skips absent metrics, uses deterministic joint tie-breaks and preserves stored ranks', () => {
    expect(leader(rows, win)?.id).toBe('a')
    expect(leader(rows, joint)?.id).toBe('b')
    expect(leader(rows, profit)?.id).toBe('b')
    const jointRows = rankRows(rows, joint)
    expect(jointRows.map((x) => x.row.id)).toEqual(['b', 'a'])
    expect(rankRows([base, { ...base, id: 'd' }], win)[0].row.id).toBe('a')
    expect(orderRows(jointRows, { metric: 'win', direction: 'desc' })[0].rank).toBe(2)
    expect(
      matchingRows(rows, 'example', {
        min_win: '48',
        max_dd: '9',
        min_trades: '30',
        min_sharpe: '2',
        min_mc: '-0.5',
      })
    ).toEqual([base])
    expect(rankRows([base], joint)[0].row.joint).toBe(4)
    expect(formatMetric(base, 'net')).toBe('₹1,30,000')
    expect(formatMetric(rows[2], 'mc')).toBe('—')
  })
  it('requests only the selected cohort and opens the exact archive evidence', async () => {
    const user = userEvent.setup()
    const fetcher = show('&method=joint&cohort=common')
    const table = within(await screen.findByRole('table', { name: 'Strategy rankings' }))
    expect(fetcher).toHaveBeenCalledTimes(2)
    expect(fetcher).toHaveBeenLastCalledWith(
      '/scanner-research/api/library/archive/local_strategy_leaderboard_v1/files/1',
      expect.objectContaining({
        credentials: 'same-origin',
        cache: 'no-store',
        redirect: 'error',
        signal: expect.any(AbortSignal),
      })
    )
    expect(table.getAllByRole('link')[0]).toHaveTextContent('Example B')
    expect(table.getAllByRole('link')[0]).toHaveAttribute(
      'href',
      expect.stringContaining(
        '/scanner-research?view=archive&id=local_alpha&variant=b&file=results.csv&line=4&group=common&back='
      )
    )
    await user.click(table.getByRole('button', { name: 'Win rate' }))
    expect(table.getAllByRole('link')[0]).toHaveTextContent('Example A')
    await user.selectOptions(screen.getByLabelText('Ranking method'), 'limited')
    expect(screen.getByLabelText('Max. DD (%)')).toHaveValue(9)
    expect(screen.getByTestId('location')).toHaveTextContent('method=limited')
    await user.type(screen.getByRole('searchbox', { name: 'Find a variant' }), 'no match')
    expect(screen.getByText(/No eligible variants/)).toBeVisible()
    await user.click(screen.getByRole('button', { name: 'Reset filters' }))
    expect(screen.getByRole('table')).toBeVisible()
    await user.click(screen.getByText(/Research coverage/))
    await user.type(screen.getByLabelText('Search coverage'), 'ledger')
    expect(screen.getByRole('link', { name: 'Other study' })).toHaveAttribute(
      'href',
      '/scanner-research?view=archive&id=local_missing'
    )
    await user.click(screen.getByRole('button', { name: /Comparison group/ }))
    await user.click(await screen.findByText('Higher costs'))
    expect(await screen.findByRole('link', { name: 'Higher costs A' })).toBeVisible()
    expect(fetcher).toHaveBeenCalledTimes(3)
  })
  it('reports a generation mismatch instead of mixing snapshots', async () => {
    show('', 9)
    expect(await screen.findByRole('alert')).toHaveTextContent('Refresh')
    expect(screen.queryByRole('table')).toBeNull()
  })
  it('pages a large group and starts a narrower search on its first page', async () => {
    const user = userEvent.setup()
    const variants = Array.from({ length: 26 }, (_, i) => ({
      ...base,
      id: `v-${i}`,
      name: `Strategy ${i}`,
      win: 100 - i,
    }))
    show('', 10, variants)
    const next = await screen.findByRole('button', { name: 'Next rankings' })
    await user.click(next)
    expect(screen.getByRole('link', { name: 'Strategy 25' })).toBeVisible()
    expect(next).toBeDisabled()
    await user.type(screen.getByRole('searchbox', { name: 'Find a variant' }), 'v-0')
    expect(screen.getByRole('link', { name: 'Strategy 0' })).toBeVisible()
    expect(screen.getByRole('button', { name: 'Previous rankings' })).toBeDisabled()
  })
})
describe('reviewing a shortlist', () => {
  it('keeps strict risk bounds distinct from inclusive limits', () => {
    expect(matchingRows(rows, '', { max_dd: '9', strict_dd: '1' })).toHaveLength(0)
    expect(matchingRows(rows, '', { min_mc: '1', strict_mc: '1' })).toHaveLength(0)
    expect(matchingRows(rows, '', { max_dd: '9', min_mc: '-0.5' })).toEqual([base])
  })
  it('requires a passed, locked test before independent validation', () => {
    const validation = {
      train_end: '2020-01-01',
      test_start: '2021-01-01',
      test_end: '2022-01-01',
      validation_kind: 'holdout',
      decision: 'passed',
      evidence: 'Prespecified',
      locked_on: '2020-12-31',
    } as const
    expect(stage({ ...base, validation })).toBe('Independently validated')
    expect(stage({ ...base, validation: { ...validation, locked_on: '' } })).toBe('Inconclusive')
    expect(
      stage({ ...base, validation: { ...validation, validation_kind: 'retrospective' } })
    ).toBe('Retrospective')
    expect(stage({ ...base, validation: { ...validation, decision: 'failed' } })).toBe('Rejected')
  })
  it('compares only explicitly selected variants and shows missing observations', async () => {
    const curve = {
      initial: 100,
      sessions: 2,
      points: [
        ['2024-06-01', 99, -1, 0],
        ['2024-06-02', 120, 0, 0],
      ],
    } as const
    const user = userEvent.setup()
    show('&workspace=python&max_dd=15', 10, [
      {
        ...base,
        review: { curve: JSON.parse(JSON.stringify(curve)), scenarios: { later: { dd: 21 } } },
      },
      rows[1],
    ])
    await user.click(await screen.findByLabelText('Compare a'))
    await user.click(screen.getByLabelText('Compare b'))
    await user.click(screen.getByRole('button', { name: 'Compare (2/4)' }))
    const modal = within(screen.getByRole('dialog'))
    expect(modal.getByRole('table', { name: 'Variant comparison' })).toBeVisible()
    expect(modal.getByRole('img', { name: /Closing equity/ })).toBeVisible()
    expect(modal.getByText(/b · No curve/)).toBeVisible()
    expect(modal.getByText(/limit breached/i)).toBeVisible()
    expect(modal.getByRole('link', { name: /Open evidence for a/ }).getAttribute('href')).toContain(
      'pick%3Da'
    )
    await user.keyboard('{Escape}')
    await user.click(screen.getByRole('button', { name: /Comparison group/ }))
    await user.click(await screen.findByText('Higher costs'))
    expect(await screen.findByRole('link', { name: 'Higher costs A' })).toBeVisible()
    expect(screen.getByRole('button', { name: 'Compare (0/4)' })).toBeDisabled()
  })
  it('limits selection to four and preserves the shortlist across searches', async () => {
    const user = userEvent.setup()
    show(
      '',
      10,
      Array.from({ length: 5 }, (_, i) => ({ ...base, id: 'item' + i }))
    )
    await screen.findByRole('table')
    for (const id of [0, 1, 2, 3]) await user.click(screen.getByLabelText('Compare item' + id))
    expect(screen.getByLabelText('Compare item4')).toBeDisabled()
    await user.type(screen.getByLabelText('Find a variant'), 'item4')
    expect(screen.getByRole('button', { name: 'Compare (4/4)' })).toBeEnabled()
    await user.click(screen.getByLabelText('Remove item1'))
    expect(screen.getByLabelText('Compare item4')).toBeEnabled()
  })
})
