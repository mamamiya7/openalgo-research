import type { WFilter } from '@/api/visualResearch'

export interface PatternQuery {
  pattern: string
  label: string
  shape: number[]
  w_filter?: WFilter
}

type Template = PatternQuery & { keywords: RegExp }
export const templates: Template[] = [
  {
    pattern: 'inverse-head-shoulders',
    label: 'Inverse head and shoulders',
    keywords:
      /\b(?:i[ -]?h\s*(?:&|and)?\s*s|(?:inver(?:se|ted)|reverse|bullish|upside down) (?:head (?:and )?shoulders?|h s)|head (?:and )?shoulders? (?:bottom|inver(?:se|ted)))\b|(?:three|3) (?:dips|troughs|lows).*?(?:middle|second).*?(?:deep|low)|lower low.*?higher low.*?(?:break|neckline)/,
    shape: [1, 0.65, 0.28, 0.49, 0.68, 0.38, 0, 0.4, 0.7, 0.5, 0.3, 0.56, 0.86],
  },
  {
    pattern: 'head-shoulders',
    label: 'Head and shoulders',
    keywords:
      /\b(?:head (?:and )?shoulders?|h s)\b|(?:three|3) (?:peaks|highs).*?(?:middle|second).*?(?:tall|high)/,
    shape: [0, 0.35, 0.72, 0.51, 0.32, 0.62, 1, 0.6, 0.3, 0.5, 0.7, 0.44, 0.14],
  },
  {
    pattern: 'double-bottom',
    label: 'Double bottom',
    keywords:
      /\b(?:double (?:bottom|low)|w (?:shape|pattern)|(?:two|2) (?:equal |similar )?(?:bottoms|lows|dips|troughs))\b|^w$/,
    shape: [1, 0.4, 0, 0.3, 0.62, 0.35, 0.05, 0.38, 0.82],
  },
  {
    pattern: 'double-top',
    label: 'Double top',
    keywords:
      /\b(?:double (?:top|high)|m (?:shape|pattern)|(?:two|2) (?:equal |similar )?(?:tops|highs|peaks))\b|^m$/,
    shape: [0, 0.6, 1, 0.7, 0.38, 0.65, 0.95, 0.62, 0.18],
  },
  {
    pattern: 'breakout-retest',
    label: 'Breakout and retest',
    keywords: /\bbreak(?:s? (?:out|above)|out).*?(?:retest|pullback|pulls? back|test.*?again)/,
    shape: [0, 0.44, 0.2, 0.46, 0.29, 0.45, 0.9, 0.66, 0.48, 0.68, 1],
  },
  {
    pattern: 'cup-handle',
    label: 'Cup and handle',
    keywords: /\bcup (?:and |with (?:a )?)?handle\b/,
    shape: [0.8, 0.5, 0.26, 0.12, 0.03, 0, 0.05, 0.16, 0.39, 0.81, 0.69, 0.55, 0.71, 1],
  },
]

function normalize(values: number[]) {
  const bottom = Math.min(...values)
  const range = Math.max(...values) - bottom
  if (!Number.isFinite(range) || !range) return null
  return values.map((x) => (x - bottom) / range)
}

export const screenshotRules: Record<
  string,
  {
    name: string
    marks: string[]
    explanation: string
    minimum: number
  }
> = {
  'screenshot-w': {
    name: 'W · Double bottom',
    marks: ['Low 1', 'Bounce', 'Low 2'],
    minimum: 5,
    explanation: 'Two similar lows with a bounce between them. The last price clears the bounce.',
  },
  'screenshot-m': {
    name: 'M · Double top',
    marks: ['High 1', 'Dip', 'High 2'],
    minimum: 5,
    explanation: 'Two similar highs with a dip between them. The last price falls below the dip.',
  },
  'screenshot-ihs': {
    name: 'Inverse head and shoulders',
    marks: ['Left', 'Peak 1', 'Head', 'Peak 2', 'Right'],
    minimum: 7,
    explanation: 'Three lows with the deepest in the middle. The last price clears the neckline.',
  },
  'screenshot-hs': {
    name: 'Head and shoulders',
    marks: ['Left', 'Dip 1', 'Head', 'Dip 2', 'Right'],
    minimum: 7,
    explanation:
      'Three highs with the tallest in the middle. The last price falls below the neckline.',
  },
  'screenshot-cup': {
    name: 'Cup and handle',
    marks: ['Base', 'Rim', 'Handle'],
    minimum: 7,
    explanation:
      'A broad base, a recovery to the rim, then a shallow pullback and a rise above the rim.',
  },
  'screenshot-retest': {
    name: 'Breakout and retest',
    marks: ['Level', 'Breakout', 'Retest'],
    minimum: 6,
    explanation:
      'Price rises above an earlier high, revisits that level and recovers to the breakout high.',
  },
}

export function parsePattern(text: string): PatternQuery | null {
  const parts = text.trim().split(/[,\s;→]+/)
  if (
    parts.length >= 5 &&
    parts.length <= 64 &&
    parts.every((x) => /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/.test(x))
  ) {
    const shape = normalize(parts.map(Number))
    return shape ? { pattern: 'custom', label: 'Custom price sequence', shape } : null
  }
  const words = text
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, ' ')
    .trim()
  if (/\b(?:not|without|except|exclude|no)\b/.test(words)) return null
  for (const { keywords, pattern, label, shape } of templates) {
    if (keywords.test(words)) return { pattern, label, shape }
  }
  // Reject unknown legs instead of silently discarding a requested move.
  const legs = text
    .toLowerCase()
    .split(/\s*(?:[,;→]|\bthen\b|\bfollowed by\b)\s*/)
    .filter(Boolean)
  if (legs.length >= 3 && legs.length <= 32) {
    const levels = [0]
    for (const leg of legs) {
      const parsed = leg
        .trim()
        .match(
          /^(?:a |an |price )?(?:(sharp|strong|big|large|small|smaller|slight|shallow|weak|deep) )?(up|rise|rises|rally|bounce|bounces|rebound|climb|breakout|down|dip|dips|drop|drops|fall|falls|decline|pullback|flat|sideways|pause)$/,
        )
      if (!parsed) return null
      const [, strength, action] = parsed
      const magnitude = !strength ? 1 : /small|slight|shallow|weak/.test(strength) ? 0.5 : 2
      const sign = /flat|sideways|pause/.test(action)
        ? 0
        : /down|dip|drop|fall|decline|pullback/.test(action)
          ? -1
          : 1
      levels.push(levels[levels.length - 1] + sign * magnitude)
    }
    const shape = normalize(levels)
    if (shape) return { pattern: 'custom', label: 'Relative price moves', shape }
  }
  return null
}

export interface Crop {
  left: number
  right: number
  top: number
  bottom: number
}
export const fullCrop: Crop = { left: 0, right: 1, top: 0, bottom: 1 }

function median(values: number[]) {
  values.sort((a, b) => a - b)
  return values[Math.floor(values.length / 2)]
}

// Estimate a price path from the central coloured pixel in each column.
// Median pooling across neighbouring columns damps isolated wicks and labels.
export function extractPath(
  image: Pick<ImageData, 'width' | 'height' | 'data'>,
  crop: Crop,
  mode: 'auto' | 'candles' | 'line',
) {
  const { data, width, height } = image
  const x0 = Math.round(crop.left * width),
    x1 = Math.round(crop.right * width)
  const y0 = Math.round(crop.top * height),
    y1 = Math.round(crop.bottom * height)
  const span = x1 - x0
  if (span < 20 || y1 - y0 < 20) return null
  const columns: { x: number; y: number }[] = []
  let blue = 0
  for (let x = x0; x < x1; x++) {
    const ys: number[] = []
    for (let y = y0; y < y1; y++) {
      const i = (y * width + x) * 4
      const r = data[i],
        g = data[i + 1],
        b = data[i + 2]
      if (data[i + 3] < 120 || Math.max(r, g, b) - Math.min(r, g, b) < 48) continue
      if (mode === 'candles' && !((r > g + 30 && r > b + 20) || (g > r + 30 && g >= b - 10)))
        continue
      if (mode === 'line' && b < Math.max(r, g) + 15) continue
      ys.push(y)
    }
    if (!ys.length || ys.length >= (y1 - y0) * 0.7) continue
    // A dashed crosshair can share a column with the price line. Follow
    // the continuous stroke closest to the previous sample in that column.
    let y = median(ys)
    const previous = columns.at(-1)
    if (
      mode !== 'candles' &&
      previous &&
      previous.x === x - x0 - 1 &&
      ys.at(-1)! - ys[0] > ys.length + 3
    ) {
      const runs: number[][] = [[]]
      for (const row of ys) {
        const last = runs[runs.length - 1]
        if (last.length && row - last[last.length - 1] > 2) runs.push([row])
        else last.push(row)
      }
      const distance = (run: number[]) =>
        Math.max(0, run[0] - previous.y, previous.y - run[run.length - 1])
      y = median(runs.reduce((a, b) => (distance(a) <= distance(b) ? a : b)))
    }
    const i = 4 * (y * width + x)
    if (data[i + 2] > Math.max(data[i], data[i + 1]) + 15) blue++
    columns.push({ x: x - x0, y })
  }
  // Keep narrow line charts at pixel resolution. Pooling four columns into
  // one can erase a short reversal. Retain pooling for sparse candle bodies.
  const line = mode === 'line' || (mode === 'auto' && blue > columns.length * 0.65)
  const count = line ? Math.min(128, span) : Math.min(48, Math.max(12, Math.floor(span / 4)))
  const bins = Array.from({ length: count }, () => [] as number[])
  for (const { x, y } of columns) bins[Math.floor((x * count) / span)].push(y)
  const points = bins
    .map((bin, i) => ({ x: x0 + ((i + 0.5) * span) / count, y: median(bin) + 0.5 }))
    .filter((p) => Number.isFinite(p.y))
  if (points.length < Math.max(6, count * 0.4)) return null
  // Keep elapsed time between candles when the crop includes blank columns.
  const first = points[0],
    last = points[points.length - 1]
  const sampled = Array.from({ length: count }, (_, i) => {
    const x = first.x + ((last.x - first.x) * i) / (count - 1)
    const end = points.findIndex((p) => p.x >= x)
    if (end < 0) return last
    if (!end) return first
    const a = points[end - 1],
      b = points[end]
    return { x, y: a.y + ((b.y - a.y) * (x - a.x)) / (b.x - a.x) }
  })
  const prices = sampled.map((p) => -p.y)
  if (Math.max(...prices) - Math.min(...prices) < Math.max(4, (y1 - y0) * 0.06)) return null
  const shape = normalize(prices)
  return shape ? { shape, points: sampled } : null
}
