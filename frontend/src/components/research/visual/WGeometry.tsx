import type { WFilter, WGeometry } from '@/api/visualResearch'

export const deeperW: WFilter = { angle_tolerance: 25, min_depth: 25 }
const degrees = (g: WGeometry) =>
  g.angles.map((a) => (a < 0 ? '↘' : '↗') + Math.abs(a).toFixed(1) + '°').join('  ')
const depth = (g: WGeometry) => g.depths.map((d) => d.toFixed(1) + '%').join(' / ')

export function WControls({
  value,
  change,
  reference,
  edited = false,
}: {
  value?: WFilter
  change: (settings?: WFilter) => void
  reference?: WGeometry
  edited?: boolean
}) {
  return (
    <details className="space-y-3 text-xs">
      <summary className="cursor-pointer font-medium">
        Advanced matching
        {reference && value && Math.min(...reference.depths) < value.min_depth
          ? ' · deeper Ws only'
          : ''}
      </summary>
      {reference && (
        <div className="space-y-1 tabular-nums">
          <p>
            {edited ? 'Edited' : 'Detected'} depths · {depth(reference)}
          </p>
          <p>{degrees(reference)}</p>
        </div>
      )}
      <div className="flex gap-1 flex-wrap">
        {[
          { name: 'Deeper W', settings: deeperW },
          { name: 'Closer angles', settings: { angle_tolerance: 15, min_depth: 0 } },
          { name: 'Original', settings: undefined },
        ].map(({ name, settings }) => (
          <button
            key={name}
            type="button"
            aria-pressed={
              value?.angle_tolerance === settings?.angle_tolerance &&
              value?.min_depth === settings?.min_depth
            }
            className="rounded-md border px-2 py-1.5 aria-pressed:bg-teal-700 aria-pressed:text-white"
            onClick={() => change(settings)}
          >
            {name}
          </button>
        ))}
      </div>
      {value ? (
        <>
          <label className="block font-medium">
            Minimum depth on both sides · {value.min_depth}%
            <input
              type="range"
              min="0"
              max="100"
              step="1"
              className="w-full block mt-2 accent-teal-600"
              value={value.min_depth}
              onChange={(e) => change({ ...value, min_depth: Number(e.target.value) })}
            />
          </label>
          <p>
            Raise this to require a larger bounce above both lows, measured against the full price
            range.
          </p>
          {reference && Math.min(...reference.depths) < value.min_depth && (
            <p className="font-medium text-amber-800 dark:text-amber-300">
              This asks for a deeper W than the current trace. Even an exact copy would be excluded.
            </p>
          )}
          <label className="block font-medium">
            Angle tolerance per leg · ±{value.angle_tolerance}°
            <input
              type="range"
              min="0"
              max="90"
              step="1"
              className="w-full block mt-2 accent-teal-600"
              value={value.angle_tolerance}
              onChange={(e) => change({ ...value, angle_tolerance: Number(e.target.value) })}
            />
          </label>
          <p>
            Lower this to follow all four slopes more closely. We scale time and price to a square
            so chart zoom does not change the angles.
          </p>
        </>
      ) : (
        <p>Use the original W rules without extra depth or angle limits.</p>
      )}
    </details>
  )
}

function LegChart({
  g,
  name,
  colour,
  path,
}: {
  g: WGeometry
  name: string
  colour: string
  path?: number[]
}) {
  const points = g.points.map(([x, y]) => [8 + 184 * x, 192 - 184 * y])
  const low = path ? Math.min(...path) : 0
  const range = path ? Math.max(...path) - low : 1
  return (
    <div className="min-w-0 space-y-1">
      <p className="font-semibold">{name}</p>
      <svg
        role="img"
        aria-label={name + ' · four W slopes'}
        viewBox="0 0 200 200"
        className="block w-full max-h-56"
      >
        {[8, 54, 100, 146, 192].map((pos) => (
          <path
            key={pos}
            d={'M8 ' + pos + 'H192 M' + pos + ' 8V192'}
            stroke="currentColor"
            opacity=".1"
          />
        ))}
        {path && range > 0 && (
          <polyline
            points={path
              .map((v, i) => [8 + (184 * i) / (path.length - 1), 192 - (184 * (v - low)) / range])
              .join(' ')}
            stroke="currentColor"
            strokeWidth="1.6"
            opacity=".45"
            fill="none"
          />
        )}
        <path
          d={'M8 ' + points[2][1] + 'H192'}
          stroke={colour}
          opacity=".7"
          strokeDasharray="4 3"
        />
        <polyline points={points.join(' ')} stroke={colour} strokeWidth="2" fill="none" />
        {points.map(([x, y], i) => (
          <circle key={i} cx={x} cy={y} r={3.2} fill={colour} />
        ))}
      </svg>
      <p>Depth · {depth(g)}</p>
      <p>{degrees(g)}</p>
    </div>
  )
}

export function WComparison({
  reference,
  match,
  shape,
  closes,
}: {
  reference: WGeometry
  match: WGeometry
  shape: number[]
  closes?: number[]
}) {
  const difference = Math.max(...match.angles.map((a, i) => Math.abs(a - reference.angles[i])))
  return (
    <div className="rounded-lg bg-muted/50 p-3 text-xs tabular-nums space-y-3">
      <div className="grid grid-cols-2 gap-4">
        <LegChart name="Your W" colour="#0d9488" g={reference} path={shape} />
        <LegChart
          name={closes ? 'Historical W · closes' : 'Historical W · wicks'}
          colour="#c5781a"
          g={match}
          path={closes}
        />
      </div>
      <p>
        Largest angle difference · {difference.toFixed(1)}°. Both charts use the same square scale.
        The coloured lines connect the five points used for matching.
      </p>
    </div>
  )
}
