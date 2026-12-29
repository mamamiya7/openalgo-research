import type { Workspace } from '@/lib/researchWorkspaces'
import { webClient } from './client'

export interface ArchiveSummary {
  id: string
  title: string
  kind: string
  family: string
  status: string
  summary: string
  scope: string
  source: string
  updated_at: number
}

export interface ArchiveFile {
  id: string
  label: string
  name: string
  state: 'available' | 'missing' | 'changed' | 'unavailable'
  size: number
}

export interface ArchiveRecord extends ArchiveSummary {
  basis: string
  revisit: string
  table: string[][]
  related: ArchiveSummary[]
  files: ArchiveFile[]
  open_url: string | null
}

export interface ArchiveFilter {
  workspace?: Workspace
  q: string
  kind?: string
  source?: string
  offset?: number
  limit: number
}

export interface ArchivePage {
  items: ArchiveSummary[]
  total: number
  offset: number
  limit: number
  counts: Record<string, number>
  warnings: string[]
}

const base = '/scanner-research/api/library/archive'
const recordPath = (id: string) => `${base}/${encodeURIComponent(id)}`
export const validArchiveId = (id: string) => /^[\w-]+$/.test(id)

export const researchArchive = {
  async list(params: ArchiveFilter, signal: AbortSignal): Promise<ArchivePage> {
    return (await webClient.get<ArchivePage>(base, { params, signal, timeout: 30000 })).data
  },
  async get(id: string, signal: AbortSignal, workspace?: Workspace): Promise<ArchiveRecord> {
    if (!validArchiveId(id)) throw new Error('Invalid archive record.')
    return (
      await webClient.get<ArchiveRecord>(recordPath(id), {
        signal,
        timeout: 30000,
        params: workspace ? { workspace } : undefined,
      })
    ).data
  },
  file(id: string, file: string): string {
    return `${recordPath(id)}/files/${encodeURIComponent(file)}`
  },
}
