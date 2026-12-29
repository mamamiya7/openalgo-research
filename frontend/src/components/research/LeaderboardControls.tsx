import { ArrowUpRight, Check, ChevronsUpDown, Search } from 'lucide-react'
import { useMemo, useState } from 'react'
import { useSearchParams } from 'react-router'
import type {
  LeaderboardCohort,
  LeaderboardManifest,
  RankingMethod,
} from '@/api/strategyLeaderboard'
import { Button } from '@/components/ui/button'
import {
  Command,
  CommandEmpty,
  CommandInput,
  CommandItem,
  CommandList,
} from '@/components/ui/command'
import { Input } from '@/components/ui/input'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { readWorkspace } from '@/lib/researchWorkspaces'
import { archiveHref, count, type Limits, thresholdFields } from '@/lib/strategyLeaderboard'

export function CohortPicker({
  choices,
  selected,
  choose,
}: {
  choices: LeaderboardCohort[]
  selected: LeaderboardCohort
  choose: (id: string) => void
}) {
  const [open, setOpen] = useState(false)
  const [search, setSearch] = useState('')
  const [limit, setLimit] = useState(60)
  const matches = useMemo(() => {
    const terms = search
      .toLowerCase()
      .split(/[^\p{L}\p{N}]+/u)
      .filter(Boolean)
    if (!terms.length) return choices
    return choices.filter((g) => {
      const text = [g.id, g.label, g.description, ...g.sources].join(' ').toLowerCase()
      return terms.every((term) => text.includes(term))
    })
  }, [choices, search])
  return (
    <Popover
      open={open}
      onOpenChange={(next) => {
        setOpen(next)
        setSearch('')
        setLimit(60)
      }}
    >
      <PopoverTrigger asChild>
        <Button
          aria-label={`Comparison group, ${selected.label}`}
          variant="outline"
          className="w-full min-w-0 justify-between"
        >
          <span className="truncate">{selected.label}</span>
          <ChevronsUpDown className="text-muted-foreground" aria-hidden />
        </Button>
      </PopoverTrigger>
      <PopoverContent align="start" className="w-[var(--radix-popover-trigger-width)] p-0">
        <Command shouldFilter={false}>
          <CommandInput
            value={search}
            onValueChange={(text) => {
              setSearch(text)
              setLimit(60)
            }}
            aria-label="Search comparison groups"
            placeholder="Search markets, dates, costs or tests"
          />
          <CommandList>
            <CommandEmpty>No matching comparison groups</CommandEmpty>
            {matches.slice(0, limit).map((group) => (
              <CommandItem
                key={group.id}
                value={group.id}
                onSelect={() => {
                  choose(group.id)
                  setOpen(false)
                }}
              >
                {selected.id === group.id && <Check aria-hidden />}
                <span className="flex-1 [overflow-wrap:anywhere]">{group.label}</span>
                <span className="text-xs text-muted-foreground tabular-nums">
                  {count(group.count)}
                </span>
              </CommandItem>
            ))}
          </CommandList>
          {matches.length > limit && (
            <Button size="sm" variant="ghost" onClick={() => setLimit(limit + 60)}>
              Show more of {count(matches.length)} groups
            </Button>
          )}
        </Command>
      </PopoverContent>
    </Popover>
  )
}

export function MethodPicker({
  choices,
  selected,
  choose,
}: {
  choices: RankingMethod[]
  selected: RankingMethod
  choose: (id: string) => void
}) {
  return (
    <label className="min-w-0 space-y-1.5 text-xs font-medium">
      <span>Ranking method</span>
      <select
        aria-label="Ranking method"
        value={selected.id}
        onChange={(event) => choose(event.target.value)}
        className="block h-9 w-full min-w-0 rounded-md border border-input bg-background px-2 text-sm font-normal shadow-xs focus-visible:outline-2 focus-visible:outline-ring"
      >
        {choices.map((m) => (
          <option key={m.id} value={m.id}>
            {m.label}
          </option>
        ))}
      </select>
    </label>
  )
}

export function VariantFilters({
  query,
  search,
  limits,
  set,
  metrics,
  reset,
}: {
  query: string
  search: (q: string) => void
  limits: Limits
  set: (key: keyof Limits, value: string) => void
  metrics: string[]
  reset: () => void
}) {
  const available = new Set(metrics)
  return (
    <div className="grid grid-cols-2 items-end gap-2 sm:grid-cols-3 lg:flex lg:flex-wrap">
      <label className="col-span-2 min-w-0 space-y-1.5 text-xs font-medium sm:col-span-3 lg:flex-1 lg:min-w-48">
        <span>Find a variant</span>
        <span className="relative block">
          <Search
            className="pointer-events-none absolute top-2.5 left-2.5 size-4 text-muted-foreground"
            aria-hidden
          />
          <Input
            type="search"
            value={query}
            onChange={(e) => search(e.target.value)}
            maxLength={150}
            placeholder="Name, ID or file"
            className="pl-8 font-normal"
          />
        </span>
      </label>
      {thresholdFields
        .filter((field) => available.has(field.metric) || Boolean(limits[field.key]))
        .map(({ key, label }) => {
          const strict = key === 'max_dd' ? 'strict_dd' : key === 'min_mc' ? 'strict_mc' : null
          return (
            <div key={key} className="min-w-0 space-y-1.5 text-xs font-medium lg:w-28">
              <label htmlFor={'limit-' + key}>{label}</label>
              <div className="mt-1.5 flex items-center">
                {strict && (
                  <button
                    type="button"
                    aria-label={
                      key === 'max_dd' ? 'Strict drawdown limit' : 'Strict Monte Carlo minimum'
                    }
                    aria-pressed={limits[strict] === '1'}
                    title="Toggle strict or inclusive bound"
                    onClick={() => set(strict, limits[strict] === '1' ? '0' : '1')}
                    className="h-9 w-9 shrink-0 rounded-l-md border border-r-0 bg-muted text-sm hover:bg-accent aria-pressed:text-teal-700 dark:aria-pressed:text-teal-300"
                  >
                    {key === 'max_dd'
                      ? limits[strict] === '1'
                        ? '<'
                        : '≤'
                      : limits[strict] === '1'
                        ? '>'
                        : '≥'}
                  </button>
                )}
                <Input
                  id={'limit-' + key}
                  type="number"
                  value={limits[key] ?? ''}
                  placeholder="Any"
                  step="any"
                  className={
                    strict
                      ? 'min-w-0 rounded-l-none px-2 font-normal tabular-nums'
                      : 'font-normal tabular-nums'
                  }
                  onChange={(event) => set(key, event.target.value)}
                />
              </div>
            </div>
          )
        })}
      <Button variant="ghost" size="sm" onClick={reset}>
        Reset filters
      </Button>
    </div>
  )
}

export function Coverage({ manifest }: { manifest: LeaderboardManifest }) {
  const [params] = useSearchParams()
  const [query, setQuery] = useState('')
  const [limit, setLimit] = useState(20)
  const matches = manifest.coverage.filter((item) =>
    [item.title, item.reason, item.source, item.id]
      .join(' ')
      .toLowerCase()
      .includes(query.toLowerCase().trim())
  )
  return (
    <details className="rounded-lg border bg-card px-4 py-3 text-sm">
      <summary className="cursor-pointer font-medium">
        Research coverage · {count(manifest.total)} archive records · {count(manifest.covered)} with
        metrics · {count(manifest.variants)} result rows
      </summary>
      <p className="my-3 text-muted-foreground">
        Find a study, inspect its original evidence or check why it could not be ranked. A variant
        can appear in more than one group.
      </p>
      <Input
        aria-label="Search coverage"
        type="search"
        placeholder="Search research records or reasons"
        value={query}
        onChange={(event) => {
          setQuery(event.target.value)
          setLimit(20)
        }}
      />
      <ul className="mt-2 max-h-80 divide-y overflow-auto">
        {matches.slice(0, limit).map((item) => (
          <li key={item.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
            <div className="min-w-0 flex-1 [overflow-wrap:anywhere]">
              <a
                href={archiveHref(item.id, readWorkspace(params))}
                target="_blank"
                rel="noopener noreferrer"
                className="font-medium hover:underline"
              >
                {item.title} <ArrowUpRight className="inline size-3" aria-hidden />
              </a>
              <p className="text-xs text-muted-foreground">
                {[item.source, item.reason].filter(Boolean).join(' · ')}
              </p>
            </div>
            <span className="text-xs text-muted-foreground tabular-nums">
              {count(item.count)} variants
            </span>
          </li>
        ))}
      </ul>
      {matches.length === 0 && <p className="text-muted-foreground">No matching records</p>}
      {matches.length > limit && (
        <Button variant="link" size="sm" onClick={() => setLimit(limit + 20)}>
          Show more of {count(matches.length)} records
        </Button>
      )}
    </details>
  )
}
