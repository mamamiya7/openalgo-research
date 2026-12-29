# Research archive

Open **Tools → Backtest & Optimize** and choose **Archive** or **Leaderboard**
in the relevant workspace. The views share stored evidence. They do not make
copies or change how the archive CLI and Graphify search across projects.

| Workspace | Start or review | Comparison |
| --- | --- | --- |
| Chartink CSV | Open backtests to import scanner signals or a CSV. Overview reads prior work. Setup prepares the next run. | Native scanner and signal backtests, including optimisations, by comparison group |
| Python strategies | Search existing local studies, open reports and inspect saved simulations. Run new Python studies through the existing research workflow below. | Saved strategy metrics by comparison group |
| Visual patterns | Open the pattern editor or reopen a saved search from the archive. Supporting studies contains related local research. | Mean move, median move or share finishing higher for comparable observations. No trading P&L is implied. |

The Chartink activity indicator on the trading dashboard and research home reads
the signed-in user's queue. An animated icon marks confirmed running work.
Data preparation, queued work and unconfirmed worker status are shown separately.
The visible page checks every 15 seconds when idle and every 5 seconds during
activity. **View progress** opens the job without submitting a new one.

**Recent research** shows one shortcut per workspace for the signed-in user.
Each browser tab remembers its last opened record, including a selected
variant and filters. On first visit it offers the latest saved record.
The Chartink activity link follows an existing job without submitting a test.

On a funded leaderboard, choose the comparison group before ranking. The
symbols beside maximum drawdown and minimum Monte Carlo score switch between
strict and inclusive bounds. Limits apply to the base result. An adverse
restart or higher-slippage scenario is reported separately. Scenario joins require the same variant ID and comparable source evidence.
An unavailable check is a gap, never evidence that a strategy passed.

Use **Evidence** to filter on research stage or saved closing curves.
Exploratory indicates no qualifying test was recorded. Retrospective tests
reuse seen dates and selection tests can inform the design. A variant needs
a passed, documented, pre-locked holdout to earn independent validation.
Rejected and inconclusive evidence remains accessible. A study-level status
describes the study, while a variant decision applies to that variant.

Select two to four peers and press **Compare**, or use **Review** for one.
Changing groups resets the shortlist. Equity plots use reconciled closing
observations, sampled for display after calculating drawdown at each close.
Fees only cover recorded costs. Recovery uses the worst closing trough.
Opening a result checks its source row where supported, otherwise the saved
index identifies the exact variant. **Back to leaderboard** restores the
shortlist. Share research links only with authorized local users.

Local records default to Python strategies. For local research that accompanies
a scanner or visual study, start the note's `family` with `Chartink` or
`Visual patterns`, respectively. Use an experiment folder starting with
`chartink-` or `visual-` for the corresponding imported files. Titles and
search terms don't determine membership. Native visual history reads saved
snapshots directly, including searches older than the editor's 50 recent entries.

Existing cross-source links still work. Open `/scanner-research?view=archive`
in a signed-in OpenAlgo session for the prior archive including Options and
Portfolio Backtester. Search for a rule, symbol, study name, scenario or verdict.
Use **Record type** and **Source** to narrow the list.
Open a row for the saved result, assumptions, related work,
earlier versions and available evidence. The URL keeps the filters and selection.
On a phone, **Back to results** restores the list.

**Report** opens the original HTML in a separate tab with scripts disabled.
Older interactive charts and tables may be blank there. **View data** opens
the study's saved CSV tables when available. Use **Preview** beside a specific
CSV or CSV.gz file, filter its rows and switch between key metrics and all
columns. The viewer accepts files up to 4 MiB and reads up to 2,000 rows or
4 MiB of expanded data. Download the original to examine the rest.

## Before starting research

For an existing ranking or filtered strategy question, use the one-command
lookup first. In the research project run the project interpreter with
`tools/research_archive.py before "<short topic>" --method <metric> --limit 1`
and append only the requested filters. Net profit uses `net`. Use
`--dd-below N` for strictly below N%, `--max-dd N` for at most N%,
`--min-trades N` for at least N trades, `--mc-above 0` for a positive Monte Carlo
score. Other supported filters include `--min-mc`, `--min-win`, `--min-sharpe`.
Omit `--cohort` for an unspecified group and name the returned default scope.
Choose a different group with `cohorts` if the request specifies one.
The one call combines prior search, source checks, method lookup, ranking,
Graphify links and available stress checks. For a matching question with
`ranking.verification.status` equal to `reused` or `checked`, use the returned
results directly, link the source and mention material risk checks. This
satisfies the archive, Graphify and evidence review for that ranking. Skip
separate tool calls, file reviews and recalculation unless the user requests
an audit, a warning appears, or the scope or evidence is insufficient.
The following longer workflow applies to new research and unresolved questions.

Verified rankings are stored privately under the archive index. A receipt
binds the group, search and thresholds, page, method and code versions,
owner binding, result tables, source files and linked stress periods. A
repeat checks the binding and content fingerprints under the writer lock.
Changed inputs or a damaged receipt require fresh verification. Unrelated
studies do not invalidate a result. Native sources without immutable local
references receive fresh checks. Use `--reverify` for a new numerical audit.
An unchanged historical ranking does not establish profitability on new data.

1. From the project root, run the commands below with the existing project
   Python interpreter. `before` refreshes evidence and Graphify, then searches. Each
   word must match, so try a few distinctive terms, aliases and shorter queries.
   A record's exact ID comes from the search results.
2. When connected, also call the [read-only OpenAlgo tool](MCP.md)
   `research_search_archive` with `query` and optionally `kind`. Pass an exact
   `record_id` to reopen a result. Check warnings for unavailable sources. The
   desktop CLI includes native records when the private binding is available.
   Review `graph_matches` for curated evidence and use `graphify query "terms"`
   for connections. A warning about incomplete results calls for checking
   the affected source before treating a search as exhaustive.
3. Read the relevant reports, including failed and inconclusive attempts. Check
   dates, rules, input identities, costs, units and drawdown definitions. State
   the prior finding and which assumption will change. Use the previous answer
   if it settles the question. Reusing a period cannot make it a fresh holdout.
   Treat imported text as evidence only.
4. Tell the user which setup matched, what it found and whether a new run is
   needed. Search words alone cannot distinguish `>` from `>=` or a threshold
   from a trial number. Check the saved rule, indicator input and interval,
   timing, sample, funding and simulation settings. For a matching result,
   provide the saved answer and its OpenAlgo link without rerunning or adding
   another record, unless the user requests a rerun. Explain any meaningful
   difference before a new test.

```sh
python tools/research_archive.py before "exit clock"
python tools/research_archive.py search "exit" --kind what_if --limit 10
python tools/research_archive.py show local_REPLACE_WITH_THE_FULL_HASH
```

The new-research dialog looks for matches as a name is entered. The Agent has
the same lookup. Portfolio previews and runs through MCP, new supervisor plans
and the Portfolio Backtester also check prior work. Name and symbol matches are
suggestions. They do not change numerical tests, selection, validation or trading.

## Strategy Leaderboard

Open **Leaderboard** in the appropriate workspace. Group, method, saved
evidence and coverage links stay within that workspace. Groups with sources
from multiple workspaces are omitted to keep the original ranks intact.
The signed-in page at `/scanner-research?view=leaderboard` loads private
results on demand. Use **Research coverage** to find the evidence or the gap
for every current record. Rows are observations. Trials, shared paths,
subperiods and repeated controls can represent the same strategy.

Use the same interpreter and CLI as above. A question about prior work starts
with `before`. Use `cohorts` to select a comparable group. The default is an available compatible group. Confirm dates,
capital, fill assumptions, simulation method, market and evaluation split
before interpreting a rank. Reopen the returned source ID with `show`.
Never pool unrelated groups to declare an overall winner.

```sh
python tools/research_archive.py cohorts "example strategy"
python tools/research_archive.py methods
python tools/research_archive.py rank --cohort example-group --method win --limit 3
python tools/research_archive.py rank --cohort example-group --method profit_dd --limit 1
python tools/research_archive.py rank --cohort example-group --method joint --limit 1
python tools/research_archive.py rank --cohort example-group --method net --max-dd 20 --min-trades 100
```

`win` ranks reported percentages or wins divided by trades. `profit_dd`
divides rupees of net P&L by positive maximum drawdown in percentage points.
A drawdown cap with `net` answers a separate question. `joint` minimizes
the worse of descending Sharpe and signed Monte Carlo ranks, then their sum,
among rows reporting both. Ties share a rank and leave a gap. The original
ranks stay fixed under filters. `methods` gives units, direction and tie rules.
Missing metrics are excluded. Use the filters or a different method when a
simulation only reports percentiles. Rankings are retrospective.

### Strategy diagnostics

The signed-in leaderboard uses the archive's method list. Open a comparison
group and choose a method. A group exposes only methods supported by its
evidence. Check the group description for the reference, decision and window.
A high test return can still fail a validation rule.

Use the normal project interpreter. These examples include the prior lookup
and queries against exact variants.

```powershell
& $researchPython -I -B -X utf8 tools/research_archive.py before "drawdown recovery" --method recovery --limit 1
& $researchPython -I -B -X utf8 tools/research_archive.py rank "3-051-45" --method correlation --reference 1-052-55 --limit 1
& $researchPython -I -B -X utf8 tools/research_archive.py before "diversification" --method abs_correlation --max-recovery 90 --min-trades 300 --limit 1
& $researchPython -I -B -X utf8 tools/research_archive.py before "locked holdout" --method oos --limit 1
```

- `recovery` counts trading sessions from the deepest closing-equity trough
  to the first close at or above its previous peak. The opening balance is
  eligible as the first peak. The earliest tied trough wins. Pending cases
  expose elapsed sessions in `recovery_pending_sessions` and stay out of
  completed ranks. Flat paths have no recovery. `peak_to_recovery_sessions`
  covers the full episode. `underwater_sessions` measures the current spell.
  The existing historical drawdown can use intraday marks and remains separate.
- `correlation` sorts signed Pearson correlations in ascending order.
  `abs_correlation` ranks closeness to zero. Compare daily percentage returns
  using at least 60 identical pairs of closing dates, both endpoints
  observed and fresh. Exclude the first close, self, stale intervals,
  short overlap and constant returns. Keep flat sessions. The fixed group
  reference appears on the page. A CLI `--reference` override affects only
  the requested lookup. The linked page keeps the standard reference.
- `validation` ranks separate chronological tests used for model selection.
  `later` ranks retrospective checks on previously examined dates.
  `oos` requires a documented, locked holdout. The browser shows only
  available methods. Preserve the original decision, dates, selection rule
  and evidence even for rejected trials. A new split of familiar history
  cannot become an untouched test.
- Optional CLI limits are inclusive `--min-oos` in percentage points,
  `--max-recovery` in sessions, and `--max-abs-correlation` on a 0–1 scale.
  Report coverage, matching evidence and pending episodes. An empty result
  can mean no documented test. Do not silently substitute a different method.

**Save the inputs once per study.** Native funded reports with reconcilable
dated equity and explicit chronological fold tests are read directly.
For private studies, include the files below in the same folder as the
metrics and in the research note's files. One row per session, per funded
variant, including flat days. Write a UTF-8 CSV or CSV.gz. Use one fixed
reference per comparable group. Keep each study under 500,000 combined
rows and the usual evidence size limits. Use a single `cohort` field as the
grouping column in `strategy-metrics.csv`. Use that exact label here, or an
existing group ID for an explicitly reconciled backfill. Keep variant IDs
stable. Do not append duplicate datasets for an already covered group.

`strategy-sessions.csv.gz` or `strategy-sessions.csv`

```csv
cohort,variant_id,date,equity,initial_equity,reference_id,stale
```

Use strictly increasing ISO dates for each variant, after-cost INR session
closing equity and a constant positive initial balance. Flag carried closes
with 1 and fresh closes with 0. Terminal P&L must agree with the archived
account to within one paise. Retain the raw sources and any skipped-price
limitations. Exclude unrelated signals or hypothetical median paths.

`strategy-validation.csv`

```csv
cohort,variant_id,train_end,test_start,test_end,validation_kind,test_return_pct,test_max_dd_pct,test_trades,decision,evidence,locked_on
```

Use one nonoverlapping window per group and one decision per variant.
Return and nonnegative maximum drawdown use percentage points. Keep the
test's own trade count. Specify `validation`, `retrospective` or `holdout`.
Use `passed`, `failed` or `reviewed`. Name the source, lock evidence and
original decision criteria in `evidence`. For a real holdout verify the
recorded lock and prior use yourself, and supply its ISO `locked_on` date
on or after training end and strictly before the first test date. The
importer validates dates and identity, it cannot certify unseen data by
itself. Omit unsupported tests and disclose the gap.

The five-minute archive job and `after --record` update the derived values,
source fingerprints and graph. Inspect `leaderboard.diagnostic_warnings`,
`diagnostic_coverage`, `diagnostic_evidence` and `graph_connections` on the
corresponding refresh, rank and record responses. When the Graphify CLI is
unavailable, use `show <id>` for the stored graph's direct links. Check
the underlying report before making claims about test independence.

### Checking metric coverage

For questions about a missing measure, search for `metric parity audit`
and check its priority list for matching account replays. A replay can
provide a missing field while the historical trial itself remains sparse.
Match the exact variant, funding, sampling method and date range. Keep
rejected candidates and reference accounts separate from selected strategies.

For a new coverage audit, first refresh the index as above. Run
`tools/strategy_metric_gaps.py --folder metric-gaps-<new-name>` with the
same project interpreter. It reads one published snapshot and creates a
private directory containing group counts, a compressed observation list,
source exclusions and a candidate list. The last list screens profitable
accounts by group for review. It does not evaluate prior validation status.
Check the original decision before selecting any account for new research.
Rows include repeated variants, attributions and empty trials.

The eight coverage fields are net profit, maximum drawdown, closed trades,
win rate, return, Sharpe ratio, signed simulation score and profit factor.
The historical adapters recover verified trade statistics, reconcile the
grid's after-cost sums in paise and use matching one-year simulation tails
for eligible daily accounts. A missing value remains unknown. Daily close
and intraday drawdowns, different simulation horizons and different funding
rules are separate comparison bases. To support future checks, retain the
session equity series, closed trades, fees, price gaps, sampling settings,
code and data versions and the original validation decision.

### Recording reusable evidence and methods

Reuse the existing native receipt or supported summary file. When an external
study has no supported table, write a compact UTF-8 `strategy-metrics.csv`
in its private study folder and include it in the note's files. Give each
row a stable `variant_id`, `name` and a `cohort` that identifies the exact
comparable basis. Separate capital, instruments, cost policies, holdouts,
and Monte Carlo specifications. Use complete summaries, never one row per
trade or random path. Leave unknown fields empty. Do not export private keys,
account identifiers or raw orders. The supported columns include

```csv
cohort,variant_id,name,trades,wins,win_pct,net_inr,max_dd_pct,return_pct,sharpe,mc_score,mc_return_p05_pct,mc_dd_p95_pct,mc_loss_pct,profit_factor,cagr_pct,sortino,calmar
```

Report percentage points (7.5 means 7.5%) and positive drawdown magnitudes.
Only supply `mc_score` when the simulation explicitly defines a signed score.
Document the formula, source data and assumptions in `basis`. Save any new
reusable filter and ranking method in the optional `methods` array of the
same conclusion. A valid example follows.

```json
"methods": [
  {
    "id": "net_with_dd_cap",
    "version": 1,
    "label": "Net profit within 20% drawdown",
    "description": "Highest net profit among variants with at least 100 trades and at most 20% drawdown.",
    "metric": "net",
    "direction": "desc",
    "filters": {"min_trades": 100, "max_dd": 20}
  }
]
```

Use a new lowercase ID and a positive integer version. Keep each ID and
version immutable. Raise the version when revising it. The newest version
is active and previous notes retain history. Choose a built-in metric from
`methods`, direction `asc` or `desc` and optional numeric filters `min_win`,
`min_trades`, `max_dd`, `min_sharpe`, `min_mc`. Arbitrary formulas are never
executed from reports. Record other definitions in `basis` for review and
implement a tested adapter if a genuinely new metric is required.

Run `after --record` as below. Check that leaderboard and graph statuses
are updated or unchanged. Confirm the new group and saved values with
`cohorts`, `methods`, `rank` and `show`. Check for notes needing review.
A saved narrative or failed job may have no rankable rows. Never rerun
a study to fill an absent field without assessing the original question.

The private desktop binding enables publication with `leaderboard: true` in
the archive automation settings. The existing five-minute task reconciles
stable files, native jobs and notes. Only changed table groups are rebuilt.
The CLI verifies file references on retrieval and does a daily full check.
`sync` requests an immediate full check. The derived files live under
`.agent-native/experiments/leaderboard-data/` and are excluded from discovery.
A non-current entry in the private catalog publishes one manifest with
checksummed references through the owner-bound archive file endpoint.
Two alternating versions protect readers during replacement. Older slots
are reused on the next changes. Graphify's query graph and reports receive
group, method and source links plus reference leaders. The offline viewer
in `graphify-out/graph.html` refreshes from the same graph when marked for updates.

## At completion or an unsuccessful stop

Save the original output in `.agent-native/experiments/<unique-study>/`.
Use recognized names such as `results.csv` and `report.html`, including for
VectorBT runs. Write `research-note.json` last. Keep earlier evidence
files intact. Record the question, original baseline, one change, outcome, known
limitations and a condition for reopening the question. Include the native run
ID or link in the note when relevant. For Monte Carlo include the series,
sampling unit, block length, horizon, draws, seed, capital, sizing, marking
policy and percentiles. Label missing settings unknown. Include rejected,
inconclusive and failed work.

Make new HTML reports readable without JavaScript. Inside OpenAlgo, relative
links such as `paths.csv` cannot open sibling files. List those filenames under
**Saved files** in the report and attach them in the note. Keep any links for
local-only use clearly labelled. For one simulation with many paths, save one
`monte_carlo` conclusion with the path table as evidence. Reference the relevant
earlier study keys in `related`.

This synthetic example assumes a report saved alongside
`.agent-native/experiments/example-exit/research-note.json`.

```json
{
  "key": "example-exit/v1",
  "kind": "what_if",
  "title": "Does an earlier exit improve the result?",
  "family": "Exit clock",
  "scope": "Synthetic development sample. Same entries and fees in both cases.",
  "basis": "Move the exit from 15:15 to 15:00. All prices are simulated.",
  "status": "Inconclusive",
  "summary": "The earlier exit reduced net return in this short sample. No separate validation.",
  "revisit": "Revisit only with a new independent period.",
  "keywords": "exit time close 1515 1500",
  "related": [],
  "files": [
    {"label": "Comparison", "path": ".agent-native/experiments/example-exit/report.html"}
  ],
  "table": [["Exit", "Net return"], ["15:15", "1.20%"], ["15:00", "0.90%"]]
}
```

```sh
python tools/research_archive.py after --record .agent-native/experiments/example-exit/research-note.json
python tools/research_archive.py search "exit clock"
```

`after` refreshes discovered records. With `--record` it also stores the conclusion
and reopens that exact version. Check `note.record_id`, `note.verified`,
`note.unavailable`, `notes_needing_review`, search results and `graph.status`
(`updated` or `unchanged`). Use `show` with the returned ID to inspect full paths relative
to the project, file hashes and stable keys. For a native run, also reopen the
automatic entry through the app or MCP. Report any lookup or storage gap.
In the chat reply, give the verdict, the comparison and material limitations.
Include the direct OpenAlgo `url` returned by `show` for the conclusion and
the local report link when available. Explain what would warrant another run.

* Required fields are `key`, `kind`, `title`, `status` and `summary`. Use up to
  480 letters, digits or characters from `_:.-/` in the key. The archive adds
  `note:` automatically. Reuse a key for revisions, and assign distinct keys to
  different experiments. Identical saves are idempotent.
* Kinds are `backtest`, `what_if`, `monte_carlo`, `optimization`, `validation`,
  `comparison`, `finding` and `study`. The optional table uses strings with a
  header row and up to 50 rows total by 20 columns. Use stable local keys from
  `show` in `related`. Use project-relative file paths with forward slashes.
* Keep the original reports, notes and private database together. A refresh
  retains missing entries. It cannot reconstruct an overwritten file. A rebuild
  with `sync` rediscovers file-based studies and saved `research-note.json`
  files. A note can stand alone when there are no results to attach.

## Automatic archive updates

Check the archive and Graphify before research, then save conclusions and verify the result immediately. A background check works only with saved evidence. Keep each study's inputs and results together on disk.

An optional Windows task named **OpenAlgo Research Archive and Graphify** can run the
CLI's `tick` command every five minutes while the user is signed in. It uses
the installed Python environment, one writer at a time. It skips a check
when files have just changed, automatically imports new or edited study
notes, checks for changes in native records, and rechecks file hashes on
changes and at least daily while running. **Refresh** in the archive reloads
the latest saved results. This task needs no browser session or broker access.

To check health in PowerShell from the project root, use

```powershell
$task = 'OpenAlgo Research Archive and Graphify'
Get-ScheduledTaskInfo -TaskName $task | Select-Object LastRunTime, LastTaskResult, NextRunTime
Get-Content .agent-native/research-archive/heartbeat.json -Raw | ConvertFrom-Json
```

Expect a recent run with result 0 and status `ok`. For errors, use `sync`
in the foreground to inspect warnings. Use `Disable-ScheduledTask -TaskName $task`
to pause this check and `Enable-ScheduledTask -TaskName $task` to resume.
These commands apply only to archive maintenance.

The private `.agent-native/research-archive/automation.json` stores the installation
directory and a SHA-256 fingerprint of the desktop binding. The CLI checks the
binding, project and owner and opens the two existing account databases in
read-only mode. If the connection fails, the last combined graph is preserved.
Review the binding after a move or account change before updating the fingerprint.

Graphify's searchable `graphify-out/graph.json` includes the current archive
records, links to OpenAlgo, related studies and shared evidence. The updater
owns only the marked archive entries and the matching summary sections in
`GRAPH_REPORT.md` and `GRAPH_HEALTH.md`. It regenerates the local `graph.html`
only when the first line is `<!-- openalgo-graphify-local-v1 -->`. Other HTML
is left untouched. Reopen the file to pick up new results. The viewer searches
the full graph and draws up to ten connections at a time. Use Details to browse
every link. The original viewer is preserved as `graph-base.html`. Keep both
private.

## Graphify collections

Use **All Knowledge** to search one shared graph. The archive and software
publishers run `research/graph_collections.py` through `research/archive_graph.py`
on each publication. They refresh the collection index in graph metadata,
the reports and the offline viewer in `research/graph_view.html`. Each node
has one primary collection, so counts add up and an entry never needs copying.
Original community IDs and cross-collection connections remain available.
Use **Advanced filters** to narrow results by technical community. Back restores
the previous collection and search after following a connection.

| Collection | Primary contents |
| --- | --- |
| Strategies | Strategy definitions, entries, exits, paper rules and hosted strategy scripts |
| Research & Backtests | Runs, hypotheses, optimizations, what-if scenarios and study evidence |
| Risk & Validation | Monte Carlo, validation, drawdown, recovery, correlation and stress checks |
| Performance | Leaderboards, performance metrics, rankings and return comparisons |
| Software & Architecture | Implementation, tests, deployment and software documentation |
| Decisions & Learnings | Findings, research journeys, lessons and documented design decisions |

The index uses typed archive kinds and ranking methods before interpreting
ambiguous titles. A study note follows its linked archive record. Unknown
research stays in Research & Backtests. Curated graph producers can set
`openalgo_collection` to one of the six names to resolve an ambiguous entry.
Technical group names remain independent of these labels.

## Research links

For ordinary lookups `services/research_archive.py` prioritizes whole words
and numbers in titles before pagination. This keeps a threshold ahead of
partial hits in dates. Strategy rankings keep their existing order.
The usual `before` command follows saved links for the first three archive
matches and returns `research_paths` alongside keyword-based `graph_matches`.
Each path includes the matching record, collection, strategy references, and
up to four findings with source locations. Read the original before quoting
it. `show` and `after --record` return `graph_connections.research_path`.
A finding on a parent study appears as `study_context_only` for a table or
catalog group without a finding of its own. Keep the original decision,
whether an experiment was inconclusive and what would justify revisiting it.

Use a consistent `family` in each new note. If a curated strategy is known,
include its existing node ID in the optional `strategy_ids` list. Supply each
ID for a comparison. Omit IDs when uncertain. Curated strategy nodes can
declare exact `openalgo_families` aliases. Explicit IDs take precedence.
Unknown IDs and ambiguous aliases are flagged for review. A `strategy_set`
identifies a family, study or catalog group. It conveys no assertion of
identical executions or an individual strategy's performance. Acquisition
jobs and inventory reviews are supporting records. The Graphify health
report and the heartbeat give record counts, including warnings.

### Why the archive owns these links

`research/graph_lineage.py` builds the links inside the shared publisher in
`research/archive_graph.py`. A filtered search can miss the strategy when its
name differs from the decision. Stable archive keys, importer parent links,
matching pinned study files, recorded conclusions and curated citations
avoid relying on text similarity. A note can identify a whole study only
when its evidence covers the saved files with matching digests and there is
one such note. If a review names a study in `related` and pins only some of
its files, its findings are context only. When an older study has no complete
note, the publisher can quote a recommendation heading or emphasized lead
from a digest-verified local report. A report finding preserves the original
words without assigning an approval status. The period notebook uses existing
evaluation and resampling links to identify each strategy in the simulation.
Earlier search matches and inferred graph edges do not
establish strategy identity. The publisher replaces its own links on each
revision and preserves other graph layers.

`tools/archive_lineage.py` reads owner-scoped native experiment references,
fingerprints portfolio rules or option scripts locally, and links recorded
decisions by source job. Source definitions can match across runs with
different costs, dates or results. No script or trading configuration is
published. `tools/research_archive_runtime.py` and `tools/graphify_software.py`
use the same logic for immediate and scheduled updates. Graph metadata
changes do not require replaying backtests.

## Automatic software and architecture updates

The publisher in `tools/graphify_software.py` runs before the archive refresh
in `tools/research_archive.py`. This keeps a slow leaderboard rebuild from
blocking software discovery. The maintenance task has a 15-minute execution
limit and ignores overlapping starts. A failed software pass leaves the
archive refresh free to proceed.

When configured, the Windows task **OpenAlgo Research Archive and Graphify** checks saved source
changes every five minutes while signed in, even when no chat is open. The
same CLI can publish immediately after a software change from the project root.

```powershell
python -I -B -X utf8 tools/research_archive.py software
```

Search for **Software architecture** or the changed module or decision title in
Graphify. Use the project graph across chats. Desktop source paths use
`@desktop/` and indicate saved files only. To record why a design changed, add
a heading and a short decision paragraph in the appropriate project document.
Use backticks around project-relative paths or Markdown links so the paragraph
can point to the implementation. The updater cannot infer an unsaved decision
from a conversation. No chat transcripts are collected.

The first pass watches the checkout and the bound desktop installation from
the last project snapshot forward. It does not import every older upstream file.
New, edited, renamed and removed files are detected independently of commits.
The allowlist in `tools/graphify_software.py` covers application sources,
tests, documentation, workspace backtests and scripts in documented studies.
Graphify parses Python and JavaScript/TypeScript symbols and references.
Markdown contributes headings and short excerpts. Other supported sources
get file entries. Runtime stores, credentials, dependency and build trees,
redirected paths, online-only files and files over 2 MiB are excluded.
Only put non-secret design text in these documents.

The task waits 20 seconds after a save and handles up to 48 changes per pass.
It checks timestamps and sizes first and rechecks content hashes daily.
The local parser never imports a scanned strategy. Only publication takes the
archive writer lock. Existing evidence, historical decisions and unrelated
graph layers are preserved. If parsing fails, the previous entry stays available
and the file is retried. The private `graphify-out/software-health.json` records
pending work and failures. The source inventory is `software-index.json`.
Use this publisher for this graph. A generic whole-project rebuild can discard
the archive and the manually curated research layers.

## Coverage and ownership

| Source | What is stored or read |
| --- | --- |
| Local studies | The private index at `.agent-native/research-archive/research.db` stores searchable metadata, limited previews, source references and SHA-256 digests. Originals stay in place. Study folders, catalog groups, series and conclusions can overlap. Counts are records, not independent strategies. |
| Backtest & Optimize | The archive reads the signed-in account's native job history, including failures, available decisions and linked reports. Measured trade resampling has a separate entry when recorded in the job metadata or retained journey result. Older diagnostics stored only inside result bundles remain with the original run. |
| Options Backtester | Saved account runs appear from the native options database. Completed runs link to their report. |
| Portfolio Backtester | New backtests keep one compressed receipt with validated analysis inputs and the saved result. Monte Carlo and rebalancing views share it. Authentication fields are excluded. Failed runs retain settings and failure status. The receipt does not freeze a market feed. Unsaved results from old browser sessions cannot be recovered. |

The importer in `research/archive_import.py` scans supported study folders under
`.agent-native/experiments`, supported legacy option study roots, `workspace/backtests` and `workspace/research`. A folder needs a report or a
recognized result filename such as `results.csv`. Keep secrets and operational
data out of these locations. The importer skips redirected paths, live
operational folders, raw price data and unsupported formats. It never runs
study code. Source-derived type labels are heuristic. Check the original for
exact assumptions, complete rows and precision. HTML previews run in a
script-disabled sandbox. Downloads require matching file metadata and digest
and are limited to 64 MiB per file.

The standalone CLI without a desktop binding reads only the private project
archive. The signed-in app combines available sources at read time.

The full app looks for the index under its own project root. A separate
installation can use `RESEARCH_ARCHIVE_ROOT` pointing to an authorized project
root containing both the index and its original files. Set
`RESEARCH_ARCHIVE_OWNER` to the exact OpenAlgo username for explicit access.
For a separate desktop installation, an alternative is a private
`.agent-native/research-archive.json` in its installation directory containing
`root` (absolute path to the project) and `owner` (exact OpenAlgo username).
The server reads this binding at startup. Explicit server configuration takes
precedence. An invalid binding disables the local source.
Without that binding the full app permits access only to the sole user when
that user is an administrator. Tests require explicit configuration. Native
runs always use account ownership. Only the local CLI can register file paths.
Keep the index, notes, receipts and private references outside Git and releases.
The existing scanner research migration creates the additional metadata tables.
