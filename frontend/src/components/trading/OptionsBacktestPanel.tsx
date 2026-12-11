import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ChevronLeft, History, Pencil, Play } from 'lucide-react'
import { type FormEvent, useState } from 'react'
import { useSearchParams } from 'react-router'
import {
  isActiveOptionsRun,
  type OptionsCoverage,
  type OptionsCoverageMode,
  type OptionsFillModel,
  type OptionsPlan,
  type OptionsPlanRequest,
  type OptionsRun,
  type OptionsSettings,
  type OptionsSource,
  optionsBacktest,
} from '@/api/optionsBacktest'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { inputsOf, settingsFromForm } from '@/lib/trading/backtestInputs'
import { compileSource } from '@/lib/trading/openscriptFiles'
import { OptionsBacktestResults, OptionsRunComparison } from './OptionsBacktestResults'
import { StrategyInputs } from './StrategyInputs'

const FIELD =
  'min-h-9 w-full min-w-0 rounded-md border border-border bg-background px-2.5 text-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-ring'
const LABEL = 'flex min-w-0 flex-col gap-1.5 text-sm'
const CARD = 'space-y-4 rounded-xl border bg-card p-4 sm:p-5'
const RUNS_KEY = ['options-backtest', 'runs'] as const
const TEMPLATE_KEY = ['options-backtest', 'template'] as const
const RUN_KEY = (id: string) => ['options-backtest', 'run', id] as const
const PLAN_KEY = (id: string) => ['options-backtest', 'plan', id] as const
const COMPILE_KEY = (script: string) => ['options-backtest', 'compile', script] as const

const STATUS_LABELS: Record<OptionsRun['status'], string> = {
  queued: 'Queued',
  running: 'Running',
  paused: 'Paused',
  cancelling: 'Cancelling',
  cancelled: 'Cancelled',
  completed: 'Saved',
  failed: 'Failed',
}

interface RunPreset {
  run: OptionsRun
  plan: OptionsPlan
}

const numericSettings = [
  { key: 'premium_min', label: 'Minimum premium (₹)', min: 0, step: 'any' },
  { key: 'premium_target', label: 'Target selection premium (₹)', min: 0, step: 'any' },
  { key: 'premium_max', label: 'Maximum premium (₹)', min: 0, step: 'any' },
  { key: 'lots', label: 'Lots per side', min: 1, step: 1 },
  { key: 'capital', label: 'Starting cash (₹)', min: 0.01, step: 'any' },
  { key: 'brokerage_flat', label: 'Flat brokerage per order (₹)', min: 0, step: 'any' },
  { key: 'brokerage_percent', label: 'Brokerage rate (%)', min: 0, step: 'any' },
  { key: 'slippage_bps', label: 'Slippage (basis points)', min: 0, step: 'any' },
] as const

const executionClocks = [
  { key: 'selection_time', label: 'Contract selection', fallback: '09:20' },
  { key: 'entry_start', label: 'First entry', fallback: '09:23' },
  { key: 'entry_cutoff', label: 'Entry cutoff', fallback: '15:00' },
  { key: 'carry_exit_time', label: 'Next-session exit', fallback: '09:23' },
] as const
type ExecutionClock = (typeof executionClocks)[number]['key']

function dateAgo(days: number) {
  return new Date(Date.now() + (330 - 1440 * days) * 60_000).toISOString().slice(0, 10)
}

function failureText(error: unknown) {
  return error instanceof Error ? error.message : 'The options backtest request failed.'
}

/** Read only the input dates here. The server validates candles, contracts and sessions. */
function importRange(dataset: unknown): [first: string, last: string] {
  if (!dataset || typeof dataset !== 'object') throw new Error('Choose a saved options dataset.')
  const doc = dataset as { sessions?: unknown; exit_only?: unknown }
  const exitOnly = new Set(Array.isArray(doc.exit_only) ? doc.exit_only : [])
  const days = Array.isArray(doc.sessions)
    ? doc.sessions
        .filter((day): day is string => typeof day === 'string' && !exitOnly.has(day))
        .sort()
    : []
  if (!days.length) throw new Error('The dataset needs at least one entry date in its sessions.')
  return [days[0], days[days.length - 1]]
}

async function readImport(file: File | null) {
  if (!file) throw new Error('Choose a saved options dataset.')
  let document: unknown
  try {
    document = JSON.parse(await file.text())
  } catch (cause) {
    throw new Error('This file is not a valid options dataset JSON document.', { cause })
  }
  const [start_date, end_date] = importRange(document)
  return { dataset: document, start_date, end_date }
}

function CoverageFacts({
  coverage,
  imported = false,
}: {
  coverage: OptionsCoverage
  imported?: boolean
}) {
  return (
    <>
      <dl className="grid grid-cols-2 gap-x-2 gap-y-1 text-xs">
        {imported ? (
          <>
            {coverage.contracts != null && (
              <>
                <dt>Contracts in the dataset</dt>
                <dd className="text-right tabular-nums">
                  {coverage.contracts.toLocaleString('en-IN')}
                </dd>
              </>
            )}
            {coverage.candles != null && (
              <>
                <dt>Saved minute bars</dt>
                <dd className="text-right tabular-nums">
                  {coverage.candles.toLocaleString('en-IN')}
                </dd>
              </>
            )}
          </>
        ) : (
          <>
            <dt>Cached requests</dt>
            <dd className="text-right tabular-nums">{coverage.requests_cached ?? '—'}</dd>
            <dt>Requests to fetch</dt>
            <dd className="text-right tabular-nums">
              {coverage.request_count_known === false
                ? 'After discovery'
                : (coverage.requests_pending ?? '—')}
            </dd>
          </>
        )}
        {coverage.request_limit != null && (
          <>
            <dt>Daily request limit</dt>
            <dd className="text-right tabular-nums">{coverage.request_limit}</dd>
          </>
        )}
        {!!coverage.sessions?.length && (
          <>
            <dt>Trading sessions</dt>
            <dd className="text-right tabular-nums">{coverage.sessions.length}</dd>
          </>
        )}
        {!!coverage.exit_only?.length && (
          <>
            <dt>Overnight exit session</dt>
            <dd className="text-right tabular-nums">{coverage.exit_only.join(', ')}</dd>
          </>
        )}
      </dl>
      {coverage.notes?.map((note) => (
        <p key={note} className="text-xs text-muted-foreground">
          {note}
        </p>
      ))}
    </>
  )
}

function PlanCard({ plan }: { plan: OptionsPlan }) {
  return (
    <section className="space-y-2 rounded-md border bg-muted/15 p-3" aria-label="Data plan">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <h3 className="font-semibold">Data plan</h3>
        <span className="rounded border bg-background px-2 py-0.5">
          {plan.coverage_mode === 'sample' ? 'Sampled strikes' : 'Full strike coverage requested'}
        </span>
      </div>
      <p className="text-xs text-muted-foreground">
        {plan.start_date} to {plan.end_date}
      </p>
      <CoverageFacts coverage={plan.coverage} imported={plan.source === 'import'} />
      {(plan.message || plan.coverage.message) && (
        <p className="text-xs text-muted-foreground">{plan.message || plan.coverage.message}</p>
      )}
    </section>
  )
}

async function compileOptionsScript(source: string) {
  const compiled = await compileSource('options-backtest.oscript', source)
  if (!compiled.ok || !compiled.program) {
    const diagnostics = compiled.diagnostics
      .filter((diagnostic) => diagnostic.severity === 'error')
      .map(({ line, column, message, code }) => `${line}:${column} ${code} ${message}`)
    throw new Error(
      diagnostics.join('\n') || compiled.problem || 'The OpenScript could not compile.'
    )
  }
  if (compiled.kind !== 'strategy') {
    throw new Error(
      'An options backtest requires an OpenScript strategy with entry and close rules.'
    )
  }
  return { program: compiled.program, declarations: inputsOf(JSON.parse(compiled.program)) }
}

function OptionsScriptEditor({
  source,
  onApply,
  onClose,
}: {
  source: string
  onApply(source: string): void
  onClose(): void
}) {
  const client = useQueryClient()
  const [draft, setDraft] = useState(source)
  const check = useMutation({
    mutationFn: async (next: string) => ({ next, compiled: await compileOptionsScript(next) }),
    onSuccess: ({ next, compiled }) => {
      client.setQueryData(COMPILE_KEY(next), compiled)
      onApply(next)
    },
  })
  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
    >
      <DialogContent className="sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>Edit OpenScript strategy</DialogTitle>
          <DialogDescription>
            The script runs once per selected contract and receives that contract’s prices and
            simulated position.
          </DialogDescription>
        </DialogHeader>
        <form
          onSubmit={(event) => {
            event.preventDefault()
            event.stopPropagation()
            check.mutate(draft)
          }}
          className="space-y-3"
        >
          <textarea
            aria-label="OpenScript source"
            className="h-[min(45vh,24rem)] w-full resize-y rounded border bg-muted/25 p-3 font-mono text-xs leading-relaxed"
            autoCapitalize="off"
            spellCheck={false}
            value={draft}
            disabled={check.isPending}
            onChange={(event) => setDraft(event.target.value)}
          />
          {check.error && <ErrorMessage error={check.error} />}
          <Button type="submit" size="sm" disabled={check.isPending || !draft.trim()}>
            {check.isPending ? 'Checking OpenScript…' : 'Use this script'}
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  )
}

function ErrorMessage({ error }: { error: unknown }) {
  return (
    <p role="alert" className="whitespace-pre-line text-xs text-destructive">
      {failureText(error)}
    </p>
  )
}

function NewOptionsRun({
  onStarted,
  preset,
  initialScript,
}: {
  onStarted(run: OptionsRun): void
  preset: RunPreset | null
  initialScript?: string
}) {
  const client = useQueryClient()
  const template = useQuery({
    queryKey: TEMPLATE_KEY,
    queryFn: ({ signal }) => optionsBacktest.template(signal),
  })
  const [source, setSource] = useState<OptionsSource>(preset?.plan.source ?? 'fyers')
  const [mode, setMode] = useState<OptionsCoverageMode>(preset?.plan.coverage_mode ?? 'complete')
  const [from, setFrom] = useState(() => preset?.plan.start_date ?? dateAgo(21))
  const [to, setTo] = useState(() => preset?.plan.end_date ?? dateAgo(15))
  const [file, setFile] = useState<File | null>(null)
  const [savedWeeks, setSavedWeeks] = useState<string[]>([])
  const [executionEdits, setExecutionEdits] = useState<Partial<Record<ExecutionClock, string>>>(
    () => Object.fromEntries(executionClocks.flatMap(({ key }) => {
      const value = preset?.run.settings?.[key]
      return value ? [[key, value]] : []
    }))
  )
  const [fillModel, setFillModel] = useState<OptionsFillModel>(
    preset?.run.settings?.fill_model ?? 'minute_open'
  )
  const [name, setName] = useState<string | null>(() =>
    preset ? `${preset.run.name.slice(0, 92)} copy` : null
  )
  const [settingsEdits, setSettingsEdits] = useState<
    Partial<Record<keyof OptionsSettings, string>>
  >(() => {
    const saved = preset?.run.settings
    return saved
      ? Object.fromEntries(
          numericSettings.map(({ key }) => [key, saved[key] == null ? '' : String(saved[key])])
        )
      : {}
  })
  const [scriptEdits, setScriptEdits] = useState<Record<string, string>>(() =>
    Object.fromEntries(
      Object.entries(preset?.run.settings?.inputs ?? {}).map(([key, value]) => [key, String(value)])
    )
  )
  const [customScript, setCustomScript] = useState<string | null>(
    preset?.run.script ?? initialScript ?? null
  )
  const [editorOpen, setEditorOpen] = useState(false)
  const [reviewed, setReviewed] = useState<OptionsPlan | null>(preset?.plan ?? null)
  const script = customScript ?? template.data?.script ?? ''
  const selectionTime = executionEdits.selection_time ?? template.data?.settings.selection_time ?? '09:20'
  const savedRuns = useQuery({
    queryKey: RUNS_KEY,
    queryFn: ({ signal }) => optionsBacktest.list(signal),
    enabled: source === 'saved' && !reviewed,
  })
  const compiled = useQuery({
    queryKey: COMPILE_KEY(script),
    queryFn: () => compileOptionsScript(script),
    enabled: !!script,
    staleTime: Infinity,
    retry: false,
  })
  const plan = useMutation({
    mutationFn: async () => {
      if (source === 'saved') return optionsBacktest.planSavedWeeks(savedWeeks)
      const range =
        source === 'import' ? await readImport(file) : { start_date: from, end_date: to }
      const request: OptionsPlanRequest = {
        source,
        coverage_mode: source === 'import' ? 'sample' : mode,
        selection_time: selectionTime,
        ...range,
      }
      return optionsBacktest.plan(request)
    },
    onSuccess: (next) => {
      client.setQueryData(PLAN_KEY(next.id), next)
      setReviewed(next)
    },
  })
  const start = useMutation({
    mutationFn: async () => {
      if (!reviewed || !compiled.data || !template.data)
        throw new Error('Review the data and script first.')
      const settings = { ...template.data.settings }
      for (const { key, fallback } of executionClocks) {
        settings[key] = executionEdits[key] ?? settings[key] ?? fallback
      }
      settings.fill_model = fillModel
      for (const { key } of numericSettings) {
        const edited = settingsEdits[key]
        if (edited === undefined) continue
        if (key === 'capital') settings.capital = edited === '' ? null : Number(edited)
        else settings[key] = Number(edited)
      }
      if (
        !(
          settings.premium_min <= settings.premium_target &&
          settings.premium_target <= settings.premium_max
        )
      ) {
        throw new Error('The target premium must be between the minimum and maximum premiums.')
      }
      const inputs = settingsFromForm(compiled.data.declarations, scriptEdits)
      const ignored = compiled.data.declarations.find(
        ({ key }) => scriptEdits[key] && !(key in inputs)
      )
      if (ignored) throw new Error(`Enter a valid value for ${ignored.label}.`)
      settings.inputs = { ...(customScript ? {} : settings.inputs), ...inputs }
      return optionsBacktest.start({
        plan_id: reviewed.id,
        name: (name ?? template.data.name).trim() || template.data.name,
        script,
        program: compiled.data.program,
        settings,
      })
    },
    onSuccess: (run) => {
      void client.invalidateQueries({ queryKey: RUNS_KEY })
      onStarted(run)
    },
  })
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (reviewed) start.mutate()
    else plan.mutate()
  }
  function invalidatePlan() {
    setReviewed(null)
    plan.reset()
    start.reset()
  }

  const pending = plan.isPending || start.isPending
  if (template.isPending)
    return <output className="text-xs text-muted-foreground">Loading the NIFTY template…</output>
  if (template.error) return <ErrorMessage error={template.error} />
  const renderNumbers = (basic: boolean) =>
    numericSettings
      .filter(({ key }) => (key === 'lots' || key === 'capital') === basic)
      .map(({ key, label, min, step }) => (
        <label className={LABEL} key={key}>
          {label}
          <input
            className={FIELD}
            type="number"
            min={min}
            step={step}
            required={key !== 'capital'}
            placeholder={key === 'capital' ? 'Estimate automatically' : undefined}
            value={settingsEdits[key] ?? template.data.settings[key] ?? ''}
            onChange={(event) => setSettingsEdits((old) => ({ ...old, [key]: event.target.value }))}
          />
        </label>
      ))
  const usingTemplate = script === template.data.script
  const canUseIntrabar = usingTemplate && reviewed?.coverage.price_basis !== 'minute_open_only'
  const waitingForExpiry =
    reviewed?.status !== 'ready' && !!reviewed?.coverage.pending_expiries?.length
  return (
    <form onSubmit={submit}>
      <fieldset
        disabled={pending}
        className="grid min-w-0 items-start gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,0.9fr)]"
      >
        <div className="space-y-4">
          <section className={CARD} aria-labelledby="options-strategy-heading">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 id="options-strategy-heading" className="font-semibold">
                Strategy settings
              </h2>
              <Button variant="outline" size="sm" type="button" onClick={() => setEditorOpen(true)}>
                <Pencil className="size-3.5" /> Edit OpenScript
              </Button>
            </div>
            <label className={LABEL}>
              Run name
              <input
                className={FIELD}
                maxLength={100}
                value={name ?? template.data.name}
                onChange={(event) => setName(event.target.value)}
              />
            </label>
            <div className="flex flex-wrap gap-x-4 gap-y-1 border-y py-2 text-xs text-muted-foreground">
              <span>{selectionTime} contract selection</span>
              <span>{executionEdits.carry_exit_time ?? '09:23'} next-session exit</span>
              {usingTemplate && <span>No profit target</span>}
            </div>
            {compiled.error && <ErrorMessage error={compiled.error} />}
            <StrategyInputs
              declarations={compiled.data?.declarations ?? []}
              edited={scriptEdits}
              onChange={(key, value) => setScriptEdits((old) => ({ ...old, [key]: value }))}
              note={
                usingTemplate
                  ? 'A stop price fraction of 0.5 is 50% of the actual entry fill.'
                  : undefined
              }
              allowAnyStep
              showDefaults
            />
            <div className="grid grid-cols-2 gap-3">{renderNumbers(true)}</div>
          </section>
          <details className="rounded-xl border bg-card p-4 sm:px-5">
            <summary className="cursor-pointer text-sm font-medium">
              Execution, contract selection and costs
            </summary>
            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">{renderNumbers(false)}</div>
            <fieldset className="mt-4 grid grid-cols-2 gap-3 border-t pt-3">
              <legend className="text-xs text-muted-foreground">Session times (IST)</legend>
              {executionClocks.map(({ key, label, fallback }) => (
                <label key={key} className={LABEL}>
                  {label}
                  <input
                    className={FIELD}
                    type="time"
                    required
                    value={executionEdits[key] ?? template.data.settings[key] ?? fallback}
                    onChange={(event) => {
                      setExecutionEdits((old) => ({ ...old, [key]: event.target.value }))
                      if (key === 'selection_time' && source === 'fyers') invalidatePlan()
                    }}
                  />
                </label>
              ))}
            </fieldset>
            <label className={`${LABEL} mt-4`}>
              Fill model
              <select
                className={FIELD}
                value={fillModel}
                onChange={(event) => setFillModel(event.target.value as OptionsFillModel)}
              >
                <option value="minute_open">Observed one-minute opens</option>
                <option value="ohlc_protective_stop" disabled={!canUseIntrabar}>
                  Protective stop inside the candle (FIA template, OHLC data)
                </option>
              </select>
            </label>
            <p className="mt-2 text-xs text-muted-foreground">
              Slippage applies to each fill. An intrabar stop uses the candle low and can release
              cash for new entries from the following minute. A gap through the stop uses the open.
            </p>
          </details>
        </div>
        <section className={CARD} aria-labelledby="options-data-heading">
          <h2 id="options-data-heading" className="font-semibold">
            Historical data
          </h2>
          <label className={LABEL}>
            Data source
            <select
              className={FIELD}
              value={source}
              onChange={(event) => {
                setSource(event.target.value as OptionsSource)
                invalidatePlan()
              }}
            >
              <option value="fyers">FYERS expired options</option>
              <option value="import">Saved options dataset (JSON)</option>
              <option value="saved">Combine saved weeks</option>
            </select>
          </label>
          {source === 'fyers' ? (
            <>
              <div className="grid grid-cols-2 gap-2">
                <label className={LABEL}>
                  First entry date
                  <input
                    className={FIELD}
                    type="date"
                    required
                    value={from}
                    max={to}
                    onChange={(event) => {
                      setFrom(event.target.value)
                      invalidatePlan()
                    }}
                  />
                </label>
                <label className={LABEL}>
                  Last entry date
                  <input
                    className={FIELD}
                    type="date"
                    required
                    value={to}
                    min={from}
                    max={dateAgo(1)}
                    onChange={(event) => {
                      setTo(event.target.value)
                      invalidatePlan()
                    }}
                  />
                </label>
              </div>
              <label className={LABEL}>
                Contract coverage
                <select
                  className={FIELD}
                  value={mode}
                  onChange={(event) => {
                    setMode(event.target.value as OptionsCoverageMode)
                    invalidatePlan()
                  }}
                >
                  <option value="complete">All eligible strikes</option>
                  <option value="sample">Sampled strikes</option>
                </select>
              </label>
              <p className="text-xs text-muted-foreground">
                Choose up to seven days. Fresh downloads use the connected FYERS account.
              </p>
            </>
          ) : reviewed ? (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-md bg-muted/55 p-3 text-sm">
              <span>{source === 'saved' ? 'Using the reviewed saved weeks.' : 'Using the reviewed saved dataset.'}</span>
              <Button
                size="sm"
                variant="outline"
                type="button"
                onClick={() => {
                  setFile(null)
                  invalidatePlan()
                }}
              >
                {source === 'saved' ? 'Change weeks' : 'Change file'}
              </Button>
            </div>
          ) : source === 'saved' ? (
            <fieldset className="space-y-2 rounded-md border p-3">
              <legend className="text-sm font-medium">Select two to six adjacent saved weeks</legend>
              {savedRuns.error && <ErrorMessage error={savedRuns.error} />}
              {savedRuns.isPending && <output className="text-sm">Loading saved weeks…</output>}
              {savedRuns.data?.filter((run) => run.status === 'completed').map((run) => (
                <label key={run.id} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={savedWeeks.includes(run.id)}
                    disabled={savedWeeks.length >= 6 && !savedWeeks.includes(run.id)}
                    onChange={(event) => {
                      const checked = event.target.checked
                      setSavedWeeks((old) => checked ? [...old, run.id] : old.filter((id) => id !== run.id))
                    }}
                  />
                  {run.name}
                </label>
              ))}
              <p className="text-xs text-muted-foreground">
                Cash and positions carry across weeks. Start each week where the previous run’s
                exit-only session begins.
              </p>
            </fieldset>
          ) : (
            <label className={LABEL}>
              Saved options JSON
              <input
                className="w-full text-sm file:mr-3 file:rounded-md file:border file:bg-card file:px-3 file:py-1.5"
                type="file"
                accept=".json,application/json"
                required
                onChange={(event) => {
                  setFile(event.target.files?.[0] ?? null)
                  invalidatePlan()
                }}
              />
            </label>
          )}
          {plan.error && <ErrorMessage error={plan.error} />}
          {reviewed && <PlanCard plan={reviewed} />}
          {reviewed && fillModel === 'ohlc_protective_stop' && !canUseIntrabar && (
            <p role="alert" className="text-sm text-destructive">
              Choose observed one-minute opens for this dataset or script.
            </p>
          )}
          {start.error && <ErrorMessage error={start.error} />}
          <Button
            type="submit"
            className="w-full sm:w-auto"
            disabled={
              pending || !compiled.data || reviewed?.status === 'blocked' || waitingForExpiry ||
              (!reviewed && source === 'saved' && savedWeeks.length < 2) ||
              (!!reviewed && fillModel === 'ohlc_protective_stop' && !canUseIntrabar)
            }
          >
            {reviewed && <Play className="size-4" />}
            {plan.isPending
              ? 'Reviewing coverage…'
              : start.isPending
                ? 'Starting backtest…'
                : waitingForExpiry
                  ? 'Choose earlier dates to run'
                  : reviewed
                    ? 'Run options backtest'
                    : 'Review data plan'}
          </Button>
        </section>
      </fieldset>
      {editorOpen && (
        <OptionsScriptEditor
          source={script}
          onClose={() => setEditorOpen(false)}
          onApply={(next) => {
            setCustomScript(next)
            setScriptEdits({})
            setFillModel('minute_open')
            setEditorOpen(false)
          }}
        />
      )}
    </form>
  )
}

function OptionsRunProgress({ run }: { run: OptionsRun }) {
  const client = useQueryClient()
  const control = useMutation({
    mutationFn: (action: 'resume' | 'cancel') => optionsBacktest.control(run.id, action),
    onSuccess: async () => {
      await Promise.all([
        client.invalidateQueries({ queryKey: RUN_KEY(run.id) }),
        client.invalidateQueries({ queryKey: RUNS_KEY }),
      ])
    },
  })
  const active = isActiveOptionsRun(run.status)
  const coverage = run.progress?.coverage ?? run.progress
  const percent = run.progress?.percent
  return (
    <div className={CARD}>
      <h2 className="text-lg font-semibold">{run.name}</h2>
      <output className="block space-y-1 text-sm">
        <strong className="block">
          {run.status === 'running' && run.stage === 'preparing'
            ? 'Preparing historical data'
            : run.status === 'running' && run.stage === 'replaying'
              ? 'Replaying OpenScript'
              : STATUS_LABELS[run.status]}
        </strong>
        {run.message && <span className="block text-muted-foreground">{run.message}</span>}
      </output>
      {active && (
        <p className="text-xs text-muted-foreground">
          You can leave this page and reopen the run later.
        </p>
      )}
      {active && (
        <progress
          className="h-2 w-full accent-primary"
          value={percent}
          max={100}
          aria-label="Options backtest progress"
        />
      )}
      {run.status === 'paused' && coverage && <CoverageFacts coverage={coverage} />}
      {(run.status === 'paused' ||
        run.status === 'cancelled' ||
        (active && run.status !== 'cancelling')) && (
        <Button
          size="sm"
          variant="outline"
          disabled={control.isPending}
          onClick={() => control.mutate(active ? 'cancel' : 'resume')}
        >
          {active ? 'Cancel backtest' : 'Resume backtest'}
        </Button>
      )}
      {control.error && <ErrorMessage error={control.error} />}
    </div>
  )
}

function OptionsRunHistory({
  selected,
  onSelect,
  onReuse,
}: {
  selected: string
  onSelect(id: string): void
  onReuse(preset: RunPreset): void
}) {
  const client = useQueryClient()
  const [comparisonId, setComparisonId] = useState('')
  const jobs = useQuery({
    queryKey: RUNS_KEY,
    queryFn: ({ signal }) => optionsBacktest.list(signal),
    refetchInterval: (query) =>
      query.state.data?.some((item) => isActiveOptionsRun(item.status)) ? 2500 : false,
  })
  const runId = selected || jobs.data?.[0]?.id || ''
  const run = useQuery({
    queryKey: RUN_KEY(runId),
    queryFn: ({ signal }) => optionsBacktest.run(runId, signal),
    enabled: !!runId,
    refetchInterval: (query) =>
      query.state.data && isActiveOptionsRun(query.state.data.status) ? 1200 : false,
  })
  const comparison = useQuery({
    queryKey: RUN_KEY(comparisonId),
    queryFn: ({ signal }) => optionsBacktest.run(comparisonId, signal),
    enabled: !!comparisonId && comparisonId !== runId,
  })
  const planId = run.data?.plan_id ?? ''
  const plan = useQuery({
    queryKey: PLAN_KEY(planId),
    queryFn: ({ signal }) => optionsBacktest.getPlan(planId, signal),
    enabled: !!planId && !!run.data?.result,
  })
  const finished = jobs.data?.filter((job) => job.status === 'completed' && job.id !== runId) ?? []
  const reuse = useMutation({
    mutationFn: async (saved: OptionsRun) => {
      const dataPlan = await client.fetchQuery({
        queryKey: PLAN_KEY(saved.plan_id),
        queryFn: ({ signal }) => optionsBacktest.getPlan(saved.plan_id, signal),
        staleTime: 30_000,
      })
      return { run: saved, plan: dataPlan }
    },
    onSuccess: (preset) => {
      client.setQueryData(PLAN_KEY(preset.plan.id), preset.plan)
      onReuse(preset)
    },
  })
  const stressBps = Math.min(1000, (run.data?.settings?.slippage_bps ?? 0) + 5)
  const stress = useMutation({
    mutationFn: (saved: OptionsRun) => optionsBacktest.compare(
      saved.id,
      `${saved.name.slice(0, 92)} · ${stressBps} bps`,
      { slippage_bps: stressBps }
    ),
    onSuccess: (next, previous) => {
      void client.invalidateQueries({ queryKey: RUNS_KEY })
      setComparisonId(previous.id)
      onSelect(next.id)
    },
  })
  return (
    <div className="space-y-4">
      {jobs.error && <ErrorMessage error={jobs.error} />}
      {jobs.isPending && !runId && (
        <output className="text-xs text-muted-foreground">Opening options backtests…</output>
      )}
      {jobs.data?.length === 0 && !runId && (
        <p className="text-xs text-muted-foreground">
          Your options backtests will appear here after you start a run.
        </p>
      )}
      {!!jobs.data?.length && (
        <div className="flex flex-wrap items-end gap-3 rounded-xl border bg-card p-4">
          <label className={`${LABEL} flex-1 basis-64`}>
            Open a run
            <select
              className={FIELD}
              value={runId}
              onChange={(event) => {
                setComparisonId('')
                onSelect(event.target.value)
              }}
            >
              {jobs.data.map((job) => (
                <option key={job.id} value={job.id}>
                  {job.name} · {STATUS_LABELS[job.status] ?? job.status}
                </option>
              ))}
            </select>
          </label>
          {run.data?.result && finished.length > 0 && (
            <label className={`${LABEL} flex-1 basis-56`}>
              Compare with another saved run
              <select
                className={FIELD}
                value={comparisonId}
                onChange={(event) => setComparisonId(event.target.value)}
              >
                <option value="">Choose a run</option>
                {finished.map((job) => (
                  <option key={job.id} value={job.id}>
                    {job.name}
                  </option>
                ))}
              </select>
            </label>
          )}
          {run.data?.result && run.data.script && run.data.settings && (
            <Button
              variant="outline"
              disabled={reuse.isPending}
              onClick={() => {
                if (run.data) reuse.mutate(run.data)
              }}
            >
              {reuse.isPending ? 'Opening saved settings…' : 'Use these settings in a new run'}
            </Button>
          )}
          {run.data?.result && run.data.settings && stressBps > run.data.settings.slippage_bps && (
            <Button
              variant="outline"
              disabled={stress.isPending || jobs.data.some((job) => isActiveOptionsRun(job.status))}
              onClick={() => {
                if (run.data) stress.mutate(run.data)
              }}
            >
              {stress.isPending ? 'Starting comparison…' : `Retest with ${stressBps} bps slippage`}
            </Button>
          )}
        </div>
      )}
      {reuse.error && <ErrorMessage error={reuse.error} />}
      {stress.error && <ErrorMessage error={stress.error} />}
      {comparison.error && <ErrorMessage error={comparison.error} />}
      {run.data?.result && comparison.data?.result && (
        <OptionsRunComparison current={run.data} previous={comparison.data} />
      )}
      {run.error && <ErrorMessage error={run.error} />}
      {run.isLoading && (
        <output className="text-xs text-muted-foreground">Opening backtest…</output>
      )}
      {run.data &&
        (run.data.result ? (
          <OptionsBacktestResults
            key={run.data.id}
            run={run.data}
            result={run.data.result}
            plan={plan.data}
          />
        ) : (
          <OptionsRunProgress run={run.data} />
        ))}
    </div>
  )
}

export function OptionsBacktestPanel({
  onOpenChart,
  initialScript,
  backLabel = 'Back to Trading',
}: {
  onOpenChart(): void
  initialScript?: string
  backLabel?: string
}) {
  const [query, setQuery] = useSearchParams()
  const view = query.get('options') === 'runs' ? 'runs' : 'setup'
  const selected = query.get('optionRun') ?? ''
  const [preset, setPreset] = useState<RunPreset | null>(null)
  function show(nextView: 'setup' | 'runs', runId?: string) {
    const next = new URLSearchParams(query)
    next.set('options', nextView)
    if (runId) next.set('optionRun', runId)
    else next.delete('optionRun')
    setQuery(next, { replace: true })
  }
  return (
    <section
      aria-labelledby="options-backtest-heading"
      className="min-h-0 flex-1 overflow-y-auto bg-muted/25"
    >
      <div className="mx-auto max-w-6xl space-y-5 px-4 py-5 sm:px-6 sm:py-7">
        <header className="space-y-3 border-b pb-4">
          <Button type="button" size="sm" variant="ghost" className="-ml-2" onClick={onOpenChart}>
            <ChevronLeft className="size-4" /> {backLabel}
          </Button>
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <h1
                id="options-backtest-heading"
                className="text-2xl font-semibold tracking-tight sm:text-3xl"
              >
                Options backtest
              </h1>
              <p className="mt-1 text-sm text-muted-foreground">
                NIFTY weekly calls and puts · OpenScript
              </p>
            </div>
            <nav
              aria-label="Options backtest views"
              className="flex gap-1 rounded-lg border bg-background p-1"
            >
              <Button
                size="sm"
                variant={view === 'setup' ? 'secondary' : 'ghost'}
                aria-pressed={view === 'setup'}
                onClick={() => {
                  if (view === 'setup') return
                  setPreset(null)
                  show('setup')
                }}
              >
                New run
              </Button>
              <Button
                size="sm"
                variant={view === 'runs' ? 'secondary' : 'ghost'}
                aria-pressed={view === 'runs'}
                onClick={() => show('runs', selected)}
              >
                <History className="size-3.5" /> Saved runs
              </Button>
            </nav>
          </div>
        </header>
        {view === 'setup' ? (
          <NewOptionsRun
            preset={preset}
            initialScript={initialScript}
            onStarted={(run) => show('runs', run.id)}
          />
        ) : (
          <OptionsRunHistory
            selected={selected}
            onSelect={(id) => show('runs', id)}
            onReuse={(next) => {
              setPreset(next)
              show('setup')
            }}
          />
        )}
      </div>
    </section>
  )
}
