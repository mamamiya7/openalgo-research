import { type ArchiveFile, researchArchive, validArchiveId } from '@/api/researchArchive'

const maxBytes = 4 * 1024 * 1024
// A targeted lookup retains the header and one record, even in a large grid.
const maxLookupBytes = 64 * 1024 * 1024
const maxRows = 2000
const maxColumns = 256

export function canPreviewCsv(file: ArchiveFile) {
  return validCsv(file, maxBytes)
}

function validCsv(file: ArchiveFile, limit: number) {
  return (
    file.state === 'available' &&
    validArchiveId(file.id) &&
    /\.csv(?:\.gz)?$/i.test(file.name) &&
    file.size > 0 &&
    file.size <= limit
  )
}

// Preserve text, decimals, leading zeroes and quoted values. Never evaluate formulas.
function csvReader(target?: number) {
  const records: string[][] = []
  let row: string[] = []
  let value = ''
  let quoted = false
  let closed = false
  let line = 0
  let truncated = false
  let skipLF = false
  function delimiter(char: string) {
    if (!row.length && !closed && !value && char !== ',') return
    row.push(value)
    value = ''
    closed = false
    if (row.length > maxColumns) throw new Error('Too many columns')
    if (char !== ',') {
      if (records.length && row.length !== records[0].length) throw new Error('Unequal CSV rows')
      // Python's DictReader enumerates logical records from 2 and skips blank lines.
      line++
      if (line === 1 || !target || line === target) records.push(row)
      row = []
    }
  }
  function feed(text: string) {
    for (let i = 0; i < text.length; i++) {
      const char = text[i]
      if (skipLF) {
        skipLF = false
        if (char === '\n') continue
      }
      if (line === target || (!target && line > maxRows)) {
        truncated = true
        return true
      }
      if (quoted) {
        if (char === '"') {
          quoted = false
          closed = true
        } else value += char
      } else if (char === ',' || char === '\r' || char === '\n') {
        delimiter(char)
        skipLF = char === '\r'
      } else if (char === '"' && closed) {
        // A doubled quote may straddle consecutive decompression chunks.
        value += '"'
        quoted = true
        closed = false
      } else if (closed) throw new Error('Unexpected character following quoted field')
      else if (char === '"' && value === '') quoted = true
      else value += char
      if (value.length > 16384) throw new Error('CSV field too large')
    }
    return line === target
  }
  function finish(partial = false) {
    if (!partial) {
      if (quoted) throw new Error('Incomplete CSV field')
      delimiter('')
    }
    const [headers, ...data] = records
    if (!headers) throw new Error('No CSV header')
    if (target && !data.length) throw new Error('Source row unavailable')
    return { headers, data, truncated: truncated || partial }
  }
  return { feed, finish }
}

export function parseArchiveCsv(text: string, partial = false) {
  const reader = csvReader()
  reader.feed(text)
  return reader.finish(partial)
}

export async function readArchiveCsv(
  recordId: string,
  file: ArchiveFile,
  signal: AbortSignal,
  target?: number
) {
  if (target !== undefined && (!Number.isSafeInteger(target) || target < 2 || target > 250001))
    throw new Error('Invalid CSV line')
  const limit = target ? maxLookupBytes : maxBytes
  if (!validArchiveId(recordId) || !validCsv(file, limit)) throw new Error('Invalid file')
  const response = await fetch(researchArchive.file(recordId, file.id), {
    signal,
    cache: 'no-store',
    credentials: 'same-origin',
    mode: 'same-origin',
    redirect: 'error',
  })
  if (
    !response.ok ||
    !response.body ||
    response.headers.get('content-type')?.split(';')[0] !== 'application/octet-stream'
  ) {
    await response.body?.cancel()
    throw new Error('Evidence unavailable')
  }
  const compressed = /\.gz$/i.test(file.name)
  if (compressed && typeof DecompressionStream === 'undefined') {
    await response.body.cancel()
    throw new Error('Gzip preview unavailable')
  }
  const stream = compressed
    ? response.body.pipeThrough(new DecompressionStream('gzip'))
    : response.body
  const reader = stream.getReader()
  const decoder = new TextDecoder('utf-8', { fatal: true })
  let bytes = 0
  const csv = csvReader(target)
  try {
    for (;;) {
      const part = await reader.read()
      if (part.done) {
        csv.feed(decoder.decode())
        return csv.finish()
      }
      const remaining = limit - bytes
      const complete = csv.feed(decoder.decode(part.value.subarray(0, remaining), { stream: true }))
      bytes += part.value.byteLength
      if (complete || bytes > limit) return csv.finish(true)
    }
  } finally {
    await reader.cancel().catch(() => undefined)
    reader.releaseLock()
  }
}
