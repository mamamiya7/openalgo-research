import { ArrowUpRight } from 'lucide-react'
import { useResearchArchive } from '@/hooks/useResearchArchive'

export function ArchiveLookup({ owner, name }: { owner: string; name: string }) {
  const q = name.trim()
  const matches = useResearchArchive(owner, { q, limit: 3, workspace: 'chartink' }, Boolean(q))
  if (!q) return null
  const href = `/scanner-research?workspace=chartink&view=archive&q=${encodeURIComponent(q)}`
  return (
    <aside aria-label="Prior research" aria-live="polite" className="space-y-1 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-1 text-muted-foreground">
        <span>
          {matches.isPending && 'Checking prior research…'}
          {matches.isError && 'Archive search unavailable'}
          {matches.isSuccess &&
            (matches.data.total
              ? `Prior research · ${matches.data.total.toLocaleString('en-IN')} ${matches.data.total === 1 ? 'match' : 'matches'}`
              : 'No archive matches for this name')}
        </span>
        <a
          href={href}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center text-primary hover:underline"
        >
          Search archive <ArrowUpRight aria-hidden="true" className="size-3.5" />
        </a>
      </div>
      {matches.data?.warnings.map((warning) => (
        <p className="text-muted-foreground" key={warning}>
          {warning}
        </p>
      ))}
      {matches.data?.items.map((item) => (
        <a
          key={item.id}
          href={`${href}&id=${encodeURIComponent(item.id)}`}
          target="_blank"
          rel="noopener noreferrer"
          className="block break-words py-0.5 hover:underline"
        >
          {item.title} <span className="text-muted-foreground">· {item.status}</span>
        </a>
      ))}
    </aside>
  )
}
