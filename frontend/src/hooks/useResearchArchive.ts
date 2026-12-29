import { useQuery } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { type ArchiveFilter, researchArchive } from '@/api/researchArchive'

export function useResearchArchive(owner: string, filter: ArchiveFilter, enabled = true) {
  const [settled, setSettled] = useState('')
  useEffect(() => {
    const timer = setTimeout(() => setSettled(filter.q), 250)
    return () => clearTimeout(timer)
  }, [filter.q])
  const typing = filter.q !== '' && filter.q !== settled
  return useQuery({
    queryKey: ['research-archive', owner, 'list', filter],
    queryFn: ({ signal }) => researchArchive.list(filter, signal),
    enabled: enabled && !typing,
    gcTime: 60_000,
    retry: false,
    staleTime: 0,
    refetchOnMount: 'always',
  })
}
