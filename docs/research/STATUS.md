# OpenAlgo Research status

Preview.44 integrates the 2.0.4.4 host and the reviewed upstream main through 28 December 2026. The native Research validation, search budgets and saved-result contracts retain their existing semantics. The [integration and qualification notes](releases/0.1.0-preview.44.md) record the provider lifecycle transition, calendar and broker fixes, archive and leaderboard source reconciliation, and focused offline tests. The previous preview.43 remains the published installer.
The [OpenAlgo 2.0.4.1 upgrade review and decision plan](WORK_PLAN_20261210.md)
records the newer upstream release, the Research sign-in compatibility gap
and the proposed ownership of overlapping features.

## OpenAlgo 2.0.4.0 host integration

Local preview.40 installs the cumulative upstream release through 2.0.4.0.
Windows uses LiteLLM 1.108.17 LTS with its supported Python provider path.
The host SDK is 2.4.1. New Research indicator inputs record that version,
and saved reports keep their original dependency evidence. A disposable
installation passed setup, small VectorBT/Optuna work, exact replay, reinstall,
and byte-for-byte exports after restart. The in-place upgrade preserved the
154 existing research job identities and the installed configuration.

The optional backtesting and trade-resampling worker remains pinned to SDK
2.3.0. Its startup probe now reports the Windows Application Control block
before making an engine or diagnostic available. SDK 2.4.1's shared account
matched VectorBT on admitting the two saved ABB orders and rejecting the second
when cash was insufficient. It grouped two entries into one closed trade for
the same strategy. Fees and the prototype's opening exit timing also changed
the result. The optional adapter remains disabled on this Windows host.

An older checkpoint rejected the new indicator recipe as intended. Completed
saved evidence remains readable. The old checkpoint needs its original SDK and
an explicit runtime selection before resuming; the controller can still reach
this guard after reserving a model call.
See the [upgrade impact and work plan](WORK_PLAN_20261203.md).

The installed feedback fix preserves configuration values in shared columns
when the model payload approaches its existing 40,000-byte limit. The fresh
two-signal ABB study reached ChatGPT, recorded its structural validation stop,
and reopened exactly through the installed 2.0.4.0 runtime. In a separate
paired check using the same saved twelve-option frontier, ChatGPT chose funding
without a supplemental receipt and a shorter holding period with the receipt.
The model's reasons cited the native checks. One pair does not establish the
receipt's effect on decision quality.

The five-stock study used 68 frozen signals and ran all 408 proposals. It used
501 of 512 native accounts and 20 of 24 model calls, including eight adaptive
decisions. ChatGPT first selected a joint funding and sizing repair. Native
execution raised the capital from ₹100,000 to ₹199,000, changed order size
from 100% to 24.7686%, and increased closed trades from 35 to 42. The repair
failed validation. ChatGPT used those failures to choose trailing-stop,
holding-period and risk-allocation comparisons. The overall result recorded
no passing setup and a native-budget stop: 11 accounts remained, and the next
complete check required 14. The installed runtime reopened the exact outcome
without additional calculations.

## Data readiness and decision evidence

The editable plan displays prepared usable and pending signals, exclusions and
proven history limits. The saved decision details compare the predicted change
with the native outcome and distinguish feasibility repairs from performance.

With optional SDK 2.3.0 installed, a completed automatic result can carry a
trade-resampling receipt beside its sealed native report. The offline worker
uses 200 fixed-seed paths drawn from closed net trade P&L at fixed rupee size, on samples
of 30 to 2,000 trades. It starts no backtests, gives no validation verdict and
uses a 15-second worker deadline. AI receives the latest receipt as supplemental
context where it fits beside the complete checked frontier. Reopen uses the
saved receipt. Older saved reports remain readable without this field.

On the five-stock saved study, 35 closed trades produced a measured diagnostic
while the native performance verdict remained rejected. The two-trade ABB case
recorded insufficient evidence without starting an SDK worker. Both isolated
result bundles saved and reopened exactly. No scanner, fresh native financial
account or live model call was needed for this qualification.

## Research engine compatibility checks

The development checkout qualifies the optional OpenAlgo backtest SDK 2.3.0
in a versioned, offline overlay. Its 19 connector tests pass. On a frozen
two-signal ABB case, 2.3.0 matches 2.2.0 on the ledger, equity, account totals
and attribution. The result saved and reopened without recalculation. The SDK's
trade-resampling diagnostic marked two closed trades as below its minimum of 30.
The current app continues to use its existing validation and search budgets.

Optuna 5.1.0 reproduced all six paired seeded Grid and TPE runs in an isolated
check. Its cross-version guard rejected all six 5.0.0 checkpoints before a
calculation, so the dependency remains on 5.0.0 for resumable work. NautilusTrader
1.231.0 remains the latest stable release checked for this batch.

In an isolated VectorBT 1.2.1 probe on five stocks and 68 frozen signals,
the original and funded configurations matched 0.28.5 for trades, fees and
equity at both normal and higher costs. The constraint evidence changed only
its version-bound hashes. This probe opened the presentation version guard
inside the test process. Application compatibility still needs qualification
with the required NumPy and pandas upgrades. The custom order loop still uses
Numba, so the default VectorBT pin stays at 0.28.5.

## Preview.39 publication — 20 November 2026

The tested decision-loop and OpenAlgo 2.0.3.4 integration are packaged as
preview.39. Validation, search allowances and historical saved studies retain
their contracts. [Release scope and qualification](releases/0.1.0-preview.39.md).
The public release records the exact new GitHub build and installation checks.

## OpenAlgo 2.0.3.4 host update — 20 November 2026

Integrated the latest official release (`9c850e5c7`), retaining the diagnosed
decision loop, all search allowances, validation and saved evidence. Charts
advance to 2.7.3; scheduling, latency reporting, Nuvama support and patched
dependencies follow upstream. Focused backend checks, research/chart UI checks
and the combined production build pass. No full scanner or new search ran.
See [scope, qualification and limits](UPSTREAM_UPDATE_20261120.md).

## Diagnosed tests and repeated-failure screening — 18 November 2026

New automatic experiments require an origin-bound failed check, supported cause,
measurable prediction and falsifier. Actual native outcomes are fed back against
that hypothesis. Feasibility repairs are distinguished from performance passes;
matching normal cash trades at different capital are disclosed as observations,
not proof of equivalent stress or risk behavior.

The worker checks prior owned, sealed validation checkpoints across branches.
If a normal match leads to the same audited mandatory higher-cost failure under
the identical frozen baseline, three charged accounts establish an early
rejection. The other eleven checks are explicitly unrun; no acceptance or full
scenario equivalence is claimed. Different capital, stress results, constraints,
missing proof or a meaningful change retain the unchanged complete programme.

Real five-stock/68-signal historical-prefix replay reproduced the wider-trail
repeat and rejected it in3 rather than14 accounts. Connected ChatGPT then gave
three structured hypotheses, distinguished a blocked setup from performance
failure, requested funding/sizing recovery, and selected a different exit test.
Funding used15 accounts and the different exit point used the full14. Neither
passed performance validation. The qualification was saved and reopened exactly
with no new calculations; it ended at its small-case scope, not exhaustion or an
AI assertion that no options remained. Source studies were not modified.

The replay retained443 historical accounts and16 total model reservations,
finishing at476/512 accounts and19/24 reservations. Search408, native acceptance,
full admission reserves,600 response tokens and64,000 prompt characters remain
unchanged. Lossless repeated-fact/identifier references preserve the complete
review within the existing allowance. Diagnosis and early-rejection reasons are
visible in the existing decision details. No full scanner or initial search ran.
Retain ignored `.agent-native/diagnostic-loop/` as current qualification evidence
until the next qualification supersedes it; immutable inputs use hardlinks and
no dependency environment or dataset was copied.

## Option-by-option stop review — 15 November 2026

A checked-frontier model stop now requires a separate explanation and a recorded
failed-check or feasibility reference for every remaining option. Reviews bind
to the exact sealed frontier and complete candidate identities. Up to six are
reviewed per unchanged 600-token completion; partial reviews persist and use
only remaining calls in the existing grant. A fresh execution guard verifies
complete coverage before any model stop is recorded. Stale, duplicate, generic
copied, missing or unbound reviews cannot authorize a stop.

Saved stopping metadata separates model judgment, model-call exhaustion, native
validation-budget exhaustion and incomplete review. Simultaneous model judgment
and exhaustion are recorded independently. The UI displays the cause, remaining
unreviewed options and each skip explanation; saving/reopening retains the audit.
The existing 24-call/512-account limits, full native validation and search budget
are unchanged. Existing stopped studies are not silently resumed or relabeled.

A separate connected ChatGPT decision-only qualification used the exact saved
five-stock/68-signal evidence. The old blanket stop was rejected. ChatGPT chose
funding/ticket-size recovery for the distinct 0.25-risk-budget configuration
instead of endorsing that stop. This was one new qualification completion, with
no financial calculation or claim the proposed configuration passes. The source
study remains at 24/24 reservations and 476/512 accounts. Small isolated metadata
cases verify full and partial reviews, last-call causes, invalid-stop rejection,
unchanged allowances, and exact saving/reopening. No full scanner run occurred.

## Complete checked-branch decisions accepted — 15 November 2026

The adaptive controller now offers the union of supported experiments from the
original account and every verified rejected/blocked branch. Each choice carries
its immutable source artifact and complete capital, sizing and exit settings.
Equivalent configurations, no-effect probes, missing required evidence, failed
attempts without a verified report and insufficient full-validation reserves
remain explicitly unavailable. A stop is not overridden automatically; explicit
same-study review retains every proposal, spent account and charged model call.

The model receives all branch scorecards, complete configuration comparisons and
exclusion reasons before choosing or stopping. Identical repeated structured
facts are represented once with lossless references if needed to fit the same
64,000-character allowance. No options or validation measurements are truncated;
an incomplete/oversized review requires attention without a provider debit.

Actual connected ChatGPT resumed the same five-stock/68-signal saved case with
70 accounts and seven calls remaining. Its first review included ten choices
across four branches. It tried risk fraction 0.50→0.25; trailing 3.12→4.69 and
3.12→10.97 with native funding/sizing repairs; then trailing disabled at the
original capital/sizing. Four attempts were blocked by operating checks; the
two repaired configurations completed unchanged native validation and failed.
The final review covered ten branches and nine remaining options. ChatGPT
explicitly stopped after explaining persistent cost, neighboring-setting and
prefix failures and why the remaining mechanisms lacked support. None passed.

This continuation used seven real model calls (including its explicit stop) and
34 native accounts: 24/24 total model reservations and 476/512 native accounts,
with all prior usage retained. Saving and exact reopening matched without a new
job, provider call or calculation. No initial search, price acquisition or full
scanner run was started; the existing 147-stock result remains untouched.
Acceptance evidence reuses `.agent-native/post-validation/` and its existing
environment/store; no dependency environment or source copy was created.

## Post-validation feedback loop accepted — 15 November 2026

Initial-search scorecards now expose their sealed failed checks and thresholds
to the configured model. They remain ineligible for ranking against complete
child validation. Failed neighboring-setting robustness supplies concrete,
supported holding, trailing and sizing experiments. A pinned model chooses
among them, including funding repairs after measured failures; every changed
configuration still receives the original native validation programme.

Frozen preparation exclusions require exact signal/reason identity proof before
they are distinguished from missing execution/sizing evidence. Excluded rows,
native counts and financial receipts are unchanged. Unknown required gaps stop
with their own reason; an empty catalogue is no longer automatically blamed on
user locks. Catalogue upgrades preserve budgets and recorded stop decisions.

Actual connected ChatGPT completed a post-validation-only acceptance on the
existing real five-stock/68-signal saved case: funding/sizing, trailing disabled,
then holding 71→23 sessions. Each native validation rejected the changed setup;
the model received those failed checks and then explicitly stopped, explaining
the strongest near miss and why the remaining 83-session option lacked a useful
new mechanism. Four model calls and 43 native accounts were added to the
retained 13 reservations/399 accounts: 17/24 model reservations and 442/512
accounts overall, leaving seven calls and 70 accounts unused. Saving and exact
reopening matched with no new calculation. No initial search or scanner run was
started. The old full 147-stock result was not resumed or recalculated.

Acceptance uses isolated metadata under ignored `.agent-native/post-validation/`
and immutable artifact hardlinks to the existing small control, with zero copied
artifact bytes, live databases or dependency environments. Retain this current
decision-loop evidence until the next qualification supersedes it. Checks passed:
140 decision/feedback regressions, 130 validation/storage/budget checks, and
48 final evidence/stop-preservation guards (overlapping coverage).

## Controller recovery accepted — 15 November 2026

Installed controller v2 locally over preview.38. The same failed 147-stock job
resumed from its saved checkpoint; no new scanner capture or price acquisition
was requested. The original 351 proposal records remained byte-for-byte equal.
All 57 remaining proposals had distinct effective configurations (11 AI-domain,
46 explicitly attributed to the reviewed native domains). The full programme
finished at 408 proposals and 175/512 native accounts. Model accounting retained
12 normal reservations plus one charged correction within the global 24-call
allowance. The original compiler rejection is an explicitly attested legacy
event; its missing response body and stream receipt are not fabricated.

Actual connected ChatGPT repaired the rejected grid, testing 22/46/70-session
holding periods with 15/30/45-percent stops. Its following decision identified
the losing tighter-stop results and proposed two untested wider stops. Every
completed configuration and core outcome is now included in bounded prefix-only
feedback; indexed configuration and metric schemas preserve exact values.
Duplicate sampler suggestions are pruned before admission, with unseen approved
native settings used when the smaller AI grid is exhausted. Validation and
scientific controls are unchanged.

The saved result honestly reports that no tested setup passed validation:
neighbor robustness supported only two of four challenges. Capacity variants
also remained constrained by fixed position limits; no funding recommendation
was promoted. Saving and exact reopening matched with zero new calculations.
Two isolated small controls (scripted model replies, real native engines) also
completed 408 proposals each, recovered a rejected response, and saved/reopened
both a historically passing synthetic case and a real-data no-pass case.

Regression suites passed: 124 controller/journey checks, 80 focused recovery and
feedback checks, 67 budget/resource checks, and 97 storage/retention checks
(overlapping coverage, not a unique-test count). Retention now follows exact
feedback/recovery checkpoint dependencies and fails closed on damaged evidence.
Private receipts and the two current small saved controls remain under ignored
`.agent-native/recovery-v2/`; retain them until the next controller qualification
supersedes them. No dependency environment or source-directory copy was created.

## Full-scale installed-app acceptance — failed, 15 November 2026

User-authorized fresh hands-off run of the existing full Chartink import used
147 stocks and1,879 dated signals (2 March–23 October2026). This was not a fresh
Chartink browser capture. Native preparation reused19,807 candles, downloaded
1,917 missing candles and disclosed four signal exclusions for unavailable
ICICIPRULI prices. Preparation took854.3s (14m14s).

The reviewed408-proposal/512-account programme started in signed-in Chrome.
Leaving and reopening the study preserved the same active run. ChatGPT proposed
meaningful holding and stop tests, including22/34/46/58-session caps to address
position congestion. The run then failed after351/408 proposals and108 completed
native simulations. Ten plans compiled; the eleventh reserved model response
proposed a value outside the frozen search grid. The compiler correctly rejected
it. Automatic recovery then mislabeled the known rejection as an interrupted
call and could not continue. Research until failure took590.94s (9m51s); elapsed
preparation-to-failure including review was1497.04s (24m57s).

No completed result artifact was created, and final validation, capital/trade-size
selection, saving and reopening were not verified on this full cohort. The
failed checkpoint and all debits remain intact; no budget was reset and no
second scanner run was launched. Existing saved choices were preserved.

Read-only checkpoint review also confirmed a decision-feedback defect. One AI
block completed28 proposals but only three distinct configurations, reusing
25 results. Their measured returns were worse than the anchor, and all other
controls matched. Those outcomes were omitted from the next model context,
which included top performers and a completion count. The model therefore
lacked its own failed-test outcomes and explicitly deferred. The progress bar
also restarted between preparation stages and hid the concrete feature work.

The full-scale flow is not yet qualified. Next work must distinguish completed
invalid proposals from uncertain provider calls, provide measured outcomes for
each prior hypothesis, avoid equivalent tests, and improve preparation/progress.
Use this preserved evidence and small cases for repairs rather than another
full scanner rerun. Private compact proof is under ignored
`.agent-native/unified-flow/full-scanner.json` and `full-scan-feedback.json`.
No source/runtime changes were made during this acceptance run; only this
qualification record was added afterward.

## Unified replay and research controls — 15 November 2026

The shared reviewed flow now supports exact replay and improvement of unchanged
scan signals. Hands-on runs the chosen settings exactly; guided pauses before
each new AI/native recovery experiment; hands-off continues automatically.
Seven per-field permissions control capital, ticket size, holding, stop, target,
trailing and allocation. Related sizing/ATR controls and native funding recovery
respect locks, while financial validation and diagnostic perturbations remain
unchanged. Replay saves an unqualified backtest, a user stop saves its actual
reason, and accepted automatic research still requires the native financial
gates. There is no new subset-research or automatic optional-engine routing.

Fresh native-worker qualification used only the existing small saved cohorts:

| Mode | Evidence | Saving and reopening |
|---|---|---|
| Hands-on | Real five-stock/68-signal cohort; one exact backtest, zero model calls and no optimization | Saved as replay, never as a validated winner; exact reopen |
| Guided | Same real cohort; actual ChatGPT proposed holding 23/35 sessions with other selected fields fixed; approved first block, stopped at the second proposal |39 proposals before explicit user stop, original408/512 allowance retained; exact reopen and no new jobs |
| Hands-off | Synthetic three-stock/90-signal control; actual configured model at12 checkpoints, all408 proposals and unchanged512-account allowance | Automatically selected a native passing result, saved and reopened; synthetic engineering evidence only |

Reopening forbade model construction, VectorBT and Optuna entry points. Saved
hashes matched and no case created a new financial account or job. No full
scanner, new broker download or live trading occurred. The new permission binding
initially disagreed with the development evidence writer; both research cases
stopped before planning. The writer was corrected and the same frozen-input
checkpoints resumed, preserving failed-attempt charges. No saved financial
evidence was edited or validation weakened.

Checks passed:78 focused native search/recovery/journey regressions;59 permission,
approval and journey checks;9 reviewed-authority/user-stop checks;45 UI checks;
TypeScript, lint, frontend build and source compatibility. These suites overlap.
Safe pause, stale/duplicate approvals, crash-after-resume, zero-provider plan
replay, continuation parking and locked funding/ATR semantics have targeted
regressions. Database sessions and model streams close on success/failure;
approval history and planning metadata are bounded. No new dependency environment
or full source/release copy was created. Private proof and installation manifests
are under ignored `.agent-native/unified-flow/`.

Installed locally over preview.38:112 reviewed files updated and73 obsolete
frontend assets removed. The launcher reports the web app and research worker
ready, and signed-in Chrome loaded the Research library. File installation
preserved `.env`, application databases and research databases byte-for-byte.
The installed base release remains preview.38. This is a local patch,
not a newly published GitHub/website release; installation completion is recorded
in `.agent-native/unified-flow/installed.json` and the installed
`LOCAL_PATCH_MANIFEST.json`. Existing configuration, databases and saved research
matched before and after file installation. Superseded failure logs were removed;
the three small saved-case stores, exact receipts and active launcher logs remain.
The previous blocked dependency
junction cleanup remains manual; no bypass was attempted.

## Hands-off fixed-signal AI loop — development, 15 November 2026

New reviewed journeys now preserve the imported scan cohort while researching
supported trading settings. The configured model plans numeric domains inside
the existing six-fit Optuna/VectorBT programme, receives measured training-only
feedback, and can search, explicitly defer to approved native domains, or stop.
The compiler locks source identities, style, costs, engine and hard risk limits.
The 408-proposal/512-account allowance and native financial checks are unchanged;
planning is not another search campaign. Twelve initial model reservations and
the later continuation share a bounded 24-call allowance. Strict continuation
keeps its existing three-call phase cap. Existing unmarked saved runs retain
their prior programme. This checkpoint was initially source-only and was later
included in the unified local patch above; it is not a published release. Subset
filtering and automatic optional-engine routing remain pending.

Two small native-worker journeys used the actual configured
`chatgpt/gpt-6.1-sol`, reviewed Start, saved observations and real Optuna/VectorBT:

| Case | Search and AI evidence | Saved outcome |
|---|---|---|
| Real, five stocks / 68 signals | All 408 proposals; 12 initial planning calls, six search plans covering 173 proposal slots; three later model decisions | None passed validation; exact rejection and report reopened |
| Synthetic control, three stocks / 90 signals | All 408 proposals; 12 initial planning calls, two search plans covering 56 proposal slots | Native accepted selection saved and reopened; engineering control only |

The real AI tested holding caps of 23/35/47 sessions and stop distances of
22.5/33.75/45%. After the stop tests left admissions at 22, it changed mechanism
to shorter holdings targeting measured position congestion. Later continuation
tested funding/sizing, turnover and temporal remedies. Its stop identified
neighbor support of only 1/4 and failed improvement in all three historical
prefixes; shortening to 23 sessions worsened support to 0/4. No winner was forced.
The synthetic control's acceptance is not evidence of a profitable market edge.
Existing available-history admission determines applicable checks; this batch
does not manufacture a longer history or independent final holdout.

An initial integration defect required an exact original-control screening row
that the native categorical screens did not guarantee. The fix chooses an actual
screened, supported anchor while preserving source/style/capital/cost/risk locks.
The same real study resumed its checkpoint; failed attempts stayed charged.
Separate reopening checks forbade provider/model building and Optuna/VectorBT
calculation entry points: hashes matched and neither case created a new job or
financial account. No scanner run, new broker request or live trading occurred.

Validation: 84 existing search/recovery/resource/save regressions; 62 planner,
provider and reviewed-journey checks; 19 focused runtime checks; and 11 focused
binding/model-budget checks passed. These sets overlap. The 34 journey UI checks,
TypeScript, focused lint and source compatibility check also passed. Provider
streams and scoped database sessions close on success and failure; planning
metadata and reservations are bounded. Existing strategy atexit logging emitted
closed-stream messages after successful pytest exit; no test failed.

Private receipts, actual model traces and the two small saved stores are retained
under ignored `.agent-native/hands-off-flow/` for this candidate's review and
recovery. Reused dependencies/environments avoid new installations. Superseded
diagnostic logs were removed; saved results and their referenced artifacts remain.
The previously blocked dependency-junction cleanup is still manual and pending
under the existing reviewed helper; it was not retried by another mechanism.

## Integrated AI research plan and bounded capability proof — 15 November 2026

The [integrated implementation plan](INTEGRATED_AI_RESEARCH_PLAN.md) separates
research intent from involvement, preserves imported signals and fixed risk
boundaries, and defines a versioned hypothesis/compiler/search/feedback contract.
It includes causal subset research, the existing 408/512 programme, durable
authority and exact saving. The wider intent/involvement matrix, subset research
and automatic optional-engine routing remain proposed; the fixed-signal slice
was subsequently implemented and qualified above.

A fresh engineering probe used the configured `chatgpt/gpt-6.1-sol` through the
native decision adapter, two real saved signals and five sessions. With capital
100000 and 1% tickets, VectorBT could not fund either entry. The model selected
an offered 674000-capital experiment, preserving tickets, source signals, exits
and costs. The second real VectorBT account entered and closed both signals.
Unchanged native automatic-design admission rejected sample, date coverage and
stock concentration. The actual second model response read that feedback and
stopped: the remaining holding alternatives could not repair those failures.
The model selected a supplied amount; it did not independently estimate it.

Two actual provider calls and two financial accounts were used; no fallback
decision, model-response substitution, broker request or scanner run occurred.
Reports and model trace reopened exactly with provider/calculation entry points
forbidden and zero new accounts. Only the bounded capability harness was tested:
its small action catalogue/dispatcher is not the production durable worker or
the proposed full research compiler. Optuna and the optional engines were not
selected or exercised in this fresh model loop. Mandatory admission failed, so
full financial validation and profitable-strategy qualification are not claimed.
The production budget and checks were not changed. Existing native funding
decisions remain distinct from this actual model choice. Private evidence is
under ignored `.agent-native/ai-loop-proof/`; the existing model connection was
used in place, with read-only model metadata and credential mirroring disabled
only in the probe so no credential or live database was copied or modified.

## Optional OpenAlgo engine — development, 15 November 2026

An explicit OpenAlgo Rust preview connector uses isolated SDK 2.2.0 without
upgrading the main SDK 2.0.5 or changing VectorBT automatic research. Daily
disjoint signal windows, native charges, explicit opening holding exits, shared
cash and saved account evidence have focused qualification. Overlapping repeated
signals and unsupported settings fail closed; no signals are merged or discarded
to fit the engine. Existing 408/512 research and financial gates are unchanged.
See [supported scope and differences](OPENALGO_ENGINE.md). This source addition
is not included in the published preview.38 ZIP.

Small real saved-data qualification used one stock, two signals and five frozen
sessions. Both engines retained the same entry quantities and prices; differing
holding exits and charge policies fully explained the account difference.
VectorBT kept overlapping signals independent; the optional engine refused them
before calculation. Three reports and the rejection reopened with exact saved
hashes while financial calculation entry points were forbidden. No broker calls,
downloads or scanner runs occurred; the original saved database was unchanged.
Focused Windows checks passed: 121 backend regressions, then 19 final optional
engine/workflow checks, and 142 frontend checks. These sets overlap and are not
additive. TypeScript, lint and source/runtime compatibility checks passed.
Temporary worker directories were removed and the disposable SDK probe was
deleted. The small qualification store and optional SDK are retained. A temporary
frontend dependency junction still awaits manual cleanup after automatic approval
blocked its removal; the reviewed helper defaults to preview. Shared dependencies
were preserved. Private comparison evidence and the helper remain ignored.

## Preview.38 distribution — 14 November 2026

Preview.38 packages the tested browser plan-refresh fix below. It refreshes a
pre-Start review after metadata or preparation changes, reusing the current native
preparation. The Start fences, immutable running/completed evidence, engine pins,
all financial validation and the408/512 search programme are unchanged. Only
`services/research_journey.py` changes runtime behavior relative to preview.37;
the distribution version and documentation change separately. Frontend reuse
requires identical source inputs, dependency locks and verified asset provenance.
The26 focused checks and fresh browser case qualify this change; preview.37's
full CI is a baseline, not a claim of a new full preview.38 matrix result.

## Browser qualification — 14 November 2026 local follow-up

Signed-in Chrome reviewed and started a fresh five-stock,68-signal saved-data
case through the native UI. The full408 proposals and512-account allowance were
preserved. Native funding recovery changed capital from100000 to199000 and the
searched ticket from100% to24.7685578605%; ChatGPT then disabled trailing and
tested83-to23 holding sessions using measured exit and validation evidence.
It stopped explicitly after higher-cost, neighborhood and prefix checks still
failed. No winner was forced. The rejected outcome, complete decisions and exact
tested report were saved and reopened through the library. All367 financial
accounts remained unchanged, with145 remaining and zero new accounts on reopen.
Private receipts and screenshots are under `.agent-native/release37/browser-*`.

This exposed and fixed a pre-Start review bug: metadata-only revisions and a
replacement native preparation pointer left the plan stale. The narrow refresh
uses the current preparation without reacquiring data; all Start fences and
running/terminal evidence remain unchanged.26 focused reviewed-journey/exact-save
tests pass. This local service fix is installed and tested in the isolated browser
workspace; it is not included in the previously published preview.37 ZIP.

The qualification reused the existing isolated store and immutable observations,
with broker requests prohibited at its acquisition boundary. Before isolation,
opening an older six-stock study automatically refreshed missing history; this
was not a saved-only acquisition check. No full scanner or orders were run.
The isolated web process on5087 is retained solely for the user's result review;
stop it when that review is finished. No app, dataset or dependency environment
was copied. Six obsolete logs/control files remain for the existing reviewed
manual cleanup helper, whose read-only preview passed; deletion is not claimed.

## Release qualification batch — 14 November 2026

Published preview.37 repairs post-upgrade test contracts, current Fyers volume
producer provenance, early compiled-library checks and fresh-install diagnostics.
Optional per-study completion notices reuse native Slack/Discord Alerts, default
off and never automatically replay an uncertain delivery. See [release notes](releases/0.1.0-preview.37.md).
The complete Windows/Linux matrix, package/Docker and both fresh-install,
reinstall and restart checks passed in [run43580662494](https://github.com/mamamiya7/openalgo-research/actions/runs/43580662494)
at tested source `810a59f1e505b698ede6e52d2a90d1b1b6fdf5dd`.
The [installable release](https://github.com/mamamiya7/openalgo-research/releases/tag/research-v0.1.0-preview.37)
and installed4452 managed files share ZIP SHA256
`a4898b3f6aa1921dd5dd22aae239999773ee948d358d4a6477738377f9bb82af`.
Existing configuration and database contents were preserved at installation.

Fresh small saved-data native journeys each kept all408 proposals and the512
account ceiling. The real-data v8 case cleared whole-share funding failures,
completed all13 validation accounts, then received two actual ChatGPT changes
and an explicit reasoned stop. Its failed checks stayed failed. The separate
synthetic engineering control passed, automatically selected and saved its exact
candidate, and used one additional reserved reconstruction account within512.
Separate-process reopening of accepted and rejected cases forbade new native
calculations and preserved exact results and accounting. Deferred analysis queues
were completed without financial account execution. Private receipts remain under
ignored `.agent-native/release37/`; no real-market passing edge is claimed.

ATR capital policy v8 consumes recorded native entry risk and skips unsupported
or equivalent repairs. Frozen v3–v7 plans retain their original reconstruction;
backup/restore checks cover old and new ledgers. Exact saving pins the accepted
parent, settings, inputs and validation before its one-account reservation, and
recovers the same queue/Keep request after interruption.

Targeted verification includes218 integrated release/journey/storage checks,
158 capital/supervisor checks and109 journey/findings interface checks; these
overlapping sets are not summed. This published release qualification preceded
browser interaction; the local follow-up above records the later browser check.
Search allowances, engine pins and financial validation remain unchanged. No full
scanner, new broker download or external notification send was performed.

Review limitation: Available data describes prepared price/feature coverage.
Research-horizon purges are retained consistently for every candidate and shown
in results, but the review does not yet preview that separate research cohort.
This does not change trade eligibility or validation.

Cleanup removed153 reviewed obsolete files (62,524,985bytes), retaining the current
preview.37 and preview.36 rollback. Five earlier policy-blocked logs remain for
manual cleanup through the existing reviewed helper. Unique saved evidence and
datasets were retained; no new local dependency environment or checkout was made.

## Decision feedback and visible changes — 12 November 2026

Published preview.36 adds measured development scorecards to model decisions,
conservative checked-branch comparison and verified actual parameter deltas in
the journey. 254 focused backend checks and 122 frontend checks pass, alongside
TypeScript and Vite. The exact engine/save/reopen test passed on retry after an
initial Windows native-library policy block, with no security or validation
changes. [Plan and constraints](DELIVERY_PLAN.md#decision-feedback-batch--12-november-2026),
[release notes](releases/0.1.0-preview.36.md). Fresh saved-data qualification
and installation receipts are private under `.agent-native/decision-quality/`.

## OpenAlgo host update — 12 November 2026

Local preview.35 integrates OpenAlgo 2.0.3.3 and reviewed upstream main through
`be6c3bbe4887a615d66eeafe9dbf3b1294f29bc0`, including Fyers failure handling,
cached instrument output, charts 2.7.1 and security fixes. Our strict history
guards and all Research validation/search contracts are preserved. There is no
new AI decision engine in this upstream interval. See [changes, direct reuse
and qualification](releases/0.1.0-preview.35.md). The public download remains
preview.34 until separately published. Private receipts are under
`.agent-native/upstream35/`; no private data belongs in Git.

## OpenAlgo update and publication — 4 November 2026

Preview.34 incorporates official OpenAlgo2.0.3.2 through
`e2797fd3c08d3a177ed9d62cfd2698803ed4361a` (69 upstream commits since the previous
baseline), charts2.6.9 and the locked LiteLLM1.106.6 compatibility shims. Research
host-call signatures are unchanged. The reviewed decision loop, full408/512
search allowance, financial validation and immutable results remain in place.
All previously uncommitted research fixes were checkpointed in41720f3ad before
the upstream merge.

The installer now applies November quantity limits, Muhurat sessions and the
additive broker-key/session schema. The new upstream broker configuration and
revocation-aware login flow are retained. A malformed non-object JSON request
to save broker keys is rejected with400 rather than crashing. Isolated startup
subprocess tests explicitly load their fixture .env while the parent test suite
continues to disable ambient private configuration.

Targeted Windows checks:582 backend tests passed;9 optional/platform-specific
checks skipped. This includes five isolated-startup checks rerun after correcting
their inherited dotenv-disable test environment.132 broker/auth/research UI
checks, TypeScript and Vite passed using the existing environment and supported
Node24.22.1. Source and installed-dependency compatibility passed. No full scanner
or new research search was run. Fresh Linux/WSL qualification is not claimed by
this update; its numerical contracts and supported scope remain documented.

Release notes: [preview.34](releases/0.1.0-preview.34.md). Private install,
saved-result, packaging and publication receipts belong under the existing
ignored `.agent-native/upstream-update/` directory; credentials and runtime data
are excluded from Git and release assets.

## Paired saved-data controls — 29 October 2026

The current installed loop freshly tested the existing predeclared synthetic G
control:90 signals,3 stocks, actual normal/stressed baselines, then one ChatGPT
choice to extend holding1→2. All14 native challenge accounts passed. The app
automatically kept/chose/saved the result and reopened its exact financial and
settings identities with0 calculations. Total16 accounts and1 model call. This
is favorable synthetic engineering evidence, not real-market edge or independent
later validation. Holding improved the synthetic result; fees/trade count did
not decrease, so the original cost-drag hypothesis is not an observed fee saving.

The negative control fixed the first/last real saved signal for each of5 stocks
before outcomes:10 opportunities total,5 eligible closed trades initially.
Validation rejected all4 later changes; ChatGPT stopped after5 calls. Its58
accounts, original native evidence and exact saved/reopened rejection are retained.
This exposed a planning defect: ten fixed opportunities cannot produce the native
minimum30 closed trades, regardless of funding, size or exit settings.

The controller now detects that upper bound from the sealed pre-outcome recipe
under the reviewed fixed-signal VectorBT contract. It preserves the thirty-trade
minimum, returns an exact data-shortfall reason, offers no futile experiments and
does not revisit older branches. Unknown/legacy contracts are not assumed to obey
the bound. Focused structural-stop, blocked-recovery and continuation checks:
33 passed. A separate decision-only replay uses the exact same saved native
baseline to qualify automatic stopping/saving/reopening without recalculations;
it does not reset either original case's debits. Private evidence and replay:
`.agent-native/research-supervisor32/agreed-journey-evidence/saved-outcome-pair.json`
and `.agent-native/research-supervisor32/saved-outcome-pair.py`.

The corrected stop replay completed through the installed native dispatcher with
zero new accounts and zero provider calls; the exact sample-shortfall reason
saved and reopened. Browser qualification also exposed a baseline-only report
without optimizer check rows. The report now opens with an explicit no-search
label rather than crashing or implying successful optimization. All85 focused
findings UI tests, TypeScript and the actual Vite build passed in the reused
environment. The direct test fixture's draft-plan metadata was normalized for
the ordinary UI without changing financial controls or recalculating evidence.

## Blocked-attempt recovery batch — 29 October 2026

Blocked native outcomes now preserve a separate feasibility-only recovery source;
they do not replace the last fully checked performance branch. The native blocked
plan exports bound capacity counts/constraints. Legacy checkpoints are verified
against owner, proposal, immutable native report, checkpoint identity/policy and
the unchanged deterministic validation planner before their counts may be used.
Only native funding/sizing repair can use a blocked seed; its P&L and execution
fingerprints are excluded from performance decision evidence. Every resulting
account still requires the complete original financial validation programme.

Funding suppression now compares complete effective source/result settings;
one earlier funding attempt cannot disable repairs for changed holding/exit rules.
The repair starts from the actual blocked capital. Failed/duplicate/unavailable
repairs return to fully checked branches where possible. Stop reasons distinguish
missing evidence, exact native blockers, unavailable repairs, resource limits,
and exhausted alternatives. Explicit model stops still cannot be overridden.
The same48-account saved case resumed and finished at105/512 accounts, zero
lost, and8 total model calls. Native recovery raised capital517000→1034000 and
reduced order size1.5%→0.75%, retaining a nominal7755 trade target. Its15-account
repair cleared the unresolved feasibility constraints; unchanged position limits
still exclude requests. Full validation rejected that repair on sample,
concentration, cost, neighboring-setting and historical-prefix checks.

ChatGPT then selected three distinct complete configurations: holding40→10,
percent exits→ATR2/4, then holding10→40 under ATR. Each received all14 native
validation accounts and was rejected. ChatGPT explicitly stopped: the remaining
15-session ATR candidate offered no distinct mechanism beyond failed10/40-session
tests. That reason is saved verbatim;407 accounts remain, so this is neither
budget exhaustion nor a claim that no registered option exists.

The result was automatically saved, reopened in the installed Chrome UI and
verified against its exact artifact/settings with0 new calculations. Original
signals, saved prices, risk limits, prior proposals and the separate exhausted
512-account study are unchanged. No scanner, optimizer search or new baseline
ran during recovery. Qualification includes201 continuation/catalogue/memory/
storage checks,58 native/journey/model checks and8 recovery tests (some overlap).
Private proof: `.agent-native/research-supervisor32/agreed-journey-evidence/`
`fresh-small-decision.json` and `06-recovered-saved-decision-outcome.png`.

## Fresh actual saved-data decision test — 29 October 2026

New study `5804364ac5d2471ab3942d153f0e0f6b` ran through the installed worker,
four fresh ChatGPT selections, native calculations, automatic saving and exact
reopening. It used the same5-stock/68-signal real history with a predeclared
20-session baseline. Two new native baseline accounts were calculated; no scanner,
optimizer search, new prices or old-budget reset ran. The old512-account study
remains byte-identical. The new case used48/512 accounts, zero lost, and4 model calls.

Native funding estimated capital100000→517000 and trade size3%→1.5%, admitting44
closed trades versus34 initially. The allocation-only model choice addressed65.4%
profit concentration but had exactly no economic effect; its one probe was
rejected. ChatGPT then widened trailing6.25→9.4 and holding20→40, each receiving
all14 native accounts. Holding40 passed the main gates but failed a historical
prefix, so no setup was accepted. Disabling trailing next yielded21 closed trades
and3.0097% return, but its one feasibility probe hit41 `percentage_policy`
constrained requests; further financial challenges were not admitted.

**Historical gap, fixed by the recovery batch above:** a `blocked` native outcome stopped the controller rather than
re-diagnosing or returning to a fully checked branch. It stopped with464 accounts
and5 registered options remaining; no model stop was issued. The generic UI claim
that no supported unspent remedy remains is inaccurate for this case. Native
validation correctly refused acceptance, but this is not a fully intelligent
automatic recovery loop. Funding is also suppressed globally once attempted,
rather than reconsidered when later complete execution settings change.

The rejected/blocked reports, reasons and exact settings saved and reopened with
0 calculations. Every child native seal/risk binding was checked. Private proof:
`.agent-native/research-supervisor32/agreed-journey-evidence/fresh-small-decision.json`.

## Respecting model stops and complete configurations — 29 October 2026

The forced `registered_fallback` was removed. A valid configured-model stop is
retained with its reason/source and ends the durable operation normally; it
does not request user action or spend another native account. Automatic branch
exploration cannot override that stop. Only a fresh explicit authorization may
clear the stop marker, without resetting existing counters.

The model receives complete current settings and lossless configuration patches
for candidates and up to24 actual prior setups, including actual funding outcomes.
Closest full-configuration comparisons distinguish repeated scalar values from
different exit/risk combinations. Observed fill/equity matches and exact economic
identities are separate: different stop-risk states are disclosed and never
silently treated as equivalent. Prompt context remains bounded at64K characters.

Safe planning equivalence suppresses duplicate settings before a trial, ignoring
only inactive trailing distance and percentage exits under proven supported
VectorBT ATR execution. Active capital, sizing, holding, ATR/trailing, ordering
and hard risk controls remain distinct. Version/engine-bound equivalence memory
uses the actually validated settings. Native report identities, no-effect risk
comparisons and every financial acceptance gate remain unchanged.

Qualification:190 focused controller/model/configuration/memory/native checks;
18 stop/save/reopen checks overlap that suite and include replaying all seven
actual recorded stop replies. All seven now stop without proposals or additional
backtests. Two fresh connected-ChatGPT decisions were replayed at historical
saved-data cutoffs with complete configuration context and no later test outcomes.
They identified distinct ATR/percentage-exit combinations; these proposed tests
were not executed. This qualifies decision context and control, not profitability.
The original study remains512/512 and its result remains rejected. No scanner,
search, new baseline, price acquisition or financial-account run was performed.

Private proof: `.agent-native/research-supervisor32/agreed-journey-evidence/controller-fix-qualification.json`.

## Earlier automatic continuation batch (superseded stop policy) — 29 October 2026

The former4-experiment/3-model-call stop left154/512 numerical accounts unused.
Reviewed exploratory journeys now use `adaptive-feedback-v1`: after each native
rejection the worker rebuilds the concrete catalogue from checked failures,
actual exits and negative settings memory, then selects and validates the next
supported change without another user message. Existing studies require an
explicit recorded authorization to adopt it; prior counters and artifacts remain.
Every candidate must afford its entire14-account validation (17 for funding)
before a model call or probe. No-effect probes remain charged and skip only
duplicated further calculations. The original512/64 numerical/lost-account limits
and all acceptance gates are unchanged. A separate24-record/24-call safety bound
matches the bounded candidate ledger; reaching it reports unused numerical budget.
Model abstention cannot silently end an affordable supported test: a transparent
registered-catalogue fallback retains the model's advice and its actual selection.
Provider/authentication/interrupted-call errors remain explicit operational stops.
If the latest branch has no affordable option, the controller inspects earlier
fully checked developmental branches before stopping. Source-bound branch
transitions retain all negative settings, counters and native proof; a no-effect
probe or exposed later-period result cannot become a developmental branch.

Terminal saved journeys now display why research stopped, distinguishing lack of
supported changes from insufficient complete-validation budget. The batch passed
123 focused backend/native checks and12 journey UI checks, plus TypeScript/Vite.
The installed same5-stock/68-signal case then tested11 additional concrete
changes, each with all14 native accounts: trailing9.4/10.97/off, registered
ATR2/4 exits, and binding holding horizons23/35/83 in different complete settings.
Three source-bound branch transitions explored supported alternatives on earlier
checked results. Selection metadata distinguishes four model-selected changes
from seven transparent registered fallbacks after model abstention; all11 actual
provider requests remain charged. Every new candidate was rejected. The original
four proposals and326 carried account attempts were preserved:358 previous plus
154 new accounts equals512/512, zero lost; model use3 previous plus11 new equals14.
The final reason explicitly states that no complete14-account validation can fit
the remaining0 budget. No scanner, search rerun, new baseline or new prices ran.
The exact saved result reopened with0 calculations, both through native checks
and Chrome. Every child seal, risk binding, original ordered signal row, frozen
price, volume/capacity feature and receipt was checked. Native window subsets
and exclusion annotations were distinguished from original market observations.

Private proof: `.agent-native/research-supervisor32/agreed-journey-evidence/adaptive-qualification.json`.
The final90 continuation/journey/storage tests include23 adaptive cases and
overlap the123 earlier backend/native checks;12 UI tests and TypeScript/Vite
also passed. These reused outcomes qualify this bounded workflow, not independent
investment performance or a profitable setup. The app remains running.

## Concrete feedback-driven experiments — 29 October 2026

The old model selected a remedy name; the controller mapped lower turnover to
the nearest higher frozen holding point46→47. New guided plans instead build up
to8 concrete source-bound options from actual failed checks, native exit timings
and prior rejected/no-effect settings. ChatGPT selects an exact registered option
ID; server and worker independently reconstruct its complete settings before
calculation. No arbitrary parameters, signals, style, risk or validation changes
are accepted. Existing frozen plans retain their old semantics until explicitly
replanned. Memory records the actually validated settings identity, including
funding outcomes, rather than only the original request.

The same5-stock/68-signal case was resumed without a new baseline or search.
Saved evidence showed27/29 exits were trailing stops, maximum observed holding38
sessions, and the47-session probe was economically identical. Longer-holding
repeats and the completed funding repair were excluded. ChatGPT first selected
the registered allocation mode to address52.7% profit concentration. Its one
probe was again identical and was retained as negative evidence. The next actual
model call selected hold23, citing two intersected observed exits and the sample
shortfall. All14 native accounts completed: closed trades changed29→30, while
return fell1.8962%→1.3989%. Full cost, neighborhood and historical-prefix gates
rejected the candidate. No accepted setup was promoted; all reports saved and
reopened exactly with zero new calculations.

New concrete plans allow one native feasibility repair plus the existing three
bounded model decisions (at most4 experiments), preserving the512 attempted
account and64 lost-attempt limits. This removes the old premature stopping point
where native funding consumed a model-experiment slot. Explicit replan receipts
preserve all prior counters and immutable proposals. This case now totals358/512
accounts, zero lost accounts and3/3 model calls; this batch added15 accounts and
two actual provider selections. No scanner, optimizer rerun or new prices ran.

Private proof: `.agent-native/research-supervisor32/agreed-journey-evidence/meaningful-qualification.json`.
Focused qualification includes123 planner/model/journey tests,59 native-program/
effect/storage checks and69 final allowance/continuation tests (overlapping
suites; not additive). These reused historical observations establish this bounded
decision workflow, not independent trading performance or a profitable winner.

## Reviewed journey and connected-model control — 29 October 2026

The installed five-stock/68-signal saved Chartink case completed its full408
proposals with322 actual native accounts. The first start exposed a missing
26/17-slot reservation path for the already declared v3 operating checks. The
guard now recognizes those frozen phases, retains the512 ceiling and64 lost
attempt limit, and rejects non-v3 requests. No account ran before that failure;
the retry chain and failed receipt remain retained. Reviewed input checkpoints
now use the native identity/policy envelope and publish outside the SQLite writer.

The completed search failed validation. Its nested native capital-diagnosis
envelope had hidden actionable counts from the controller; that reader is fixed
without changing financial evidence. An explicitly resumed sizing attempt ran
two accounts and remained blocked. A predeclared original-settings control then
used the identical frozen observations and carried324 spent accounts forward,
adding two native baseline accounts,16 funding/validation accounts and one
model-selected probe:343/512 total, zero lost accounts. The completed search was
not repeated. The control retained only two further remedy slots, so the entire
qualification used three remedy experiments.

Native sizing changed capital INR100,000 to INR491,000 and trade size3% to1.5%.
All16 accounts completed; sample, concentration, cost, neighborhood and historical
prefix checks rejected the result. Connected ChatGPT GPT-6.1-Sol made one actual
call and selected lower turnover. The controller chose the next valid frozen-grid
holding point46→47. Its native probe produced identical economic execution,
recorded no_effect, rejected the change and skipped13 redundant challenges.
No accepted setup was promoted. Both saved reports reopened with matching hashes
and zero calculations; the installed UI reports exactly "None of the tested
setups passed validation."

Private proof is `.agent-native/research-supervisor32/agreed-journey-evidence/`
(`verified.json`, `control-verified.json` and the declared admissions). Focused
checks passed:10 journey,56 attempt accounting,50 supervisor,25 continuation/
playbook, and11 journey UI tests; the earlier31 library UI and29 acceptance-proof
cases also passed. TypeScript/Vite built with the existing dependencies. These
are reused historical observations, not independent trading validation. The
existing Node24.15 build is below the package's declared24.22.1 floor; production
toolchain/Linux/Git qualification and a fresh live CSV/acquisition journey remain
separate. No scanner, price download, dependency environment or public push ran.

## Holding remedies and ineffective-change skips — installed real-case correction

The same five-stock/68-signal frozen Chartink inputs were rerun without changing
prices, volume receipts, search ranges, risk limits or validation thresholds.
Connected ChatGPT selected temporal stability; the controller moved hold46 to
the valid frozen-grid hold35 and completed all14 native accounts. Funding/sizing
and the changed holding account both remained rejected by the existing gates.
Earlier account usage remains charged to the original512-account ceiling.

The first corrected run revealed that a settings-bound gate receipt ID hid an
otherwise exact economic match. Both receipt IDs are now preserved in the proof
while the filter hypothesis and all economic rows still must match. One explicit
native allocation regression at the already checked35-session setting then
completed exactly1 charged account, recorded no_effect and skipped13 challenges.
It was rejected, never promoted. Native results saved and reopened exactly with
zero new calculations. No full scanner, download or optimizer ran.

81 focused tests and the existing native worker integration pass. Private
qualification is `.agent-native/research-supervisor32/real-probe-evidence/fix-qualification.json`;
the preceding failed skip attempt and its diagnostic remain retained. These
specific fixes are qualified; they do not establish independent trading evidence
or complete broader production/Git qualification.

## Real saved Chartink small-case check — 28 October 2026

Five stocks selected alphabetically from the saved 147-stock Hull Moving Average
scan supplied 68 actual signals across 40 dates. Exact Historify price/context
and broker-volume records were reused; no scanner, download or full optimizer
ran. Native funding/sizing changed INR100,000 / 3% to INR491,000 / 1.5%.
After rejection, connected ChatGPT selected causal diversification automatically.
Both experiments completed (16 + 14 new accounts), failed unchanged validation
and remained saved experiment evidence; no accepted setup was promoted. Their
reports reopened exactly without recalculation. The improved cash P&L did not
establish improvement: percentage return fell from 3.53% to 1.90%, only 29 trades
closed, profit was concentrated, and cost/neighbor/prefix gates failed.

This real case does not qualify the decision layer as production-ready. The
automatic compiler generated hold23..83 step12 around hold46, leaving the actual
baseline off its own grid; both holding-period remedies became unavailable.
The diversification experiment also produced identical equity and summary to
the funded account. These are specific remaining decision-planning gaps; do not
replace them with the earlier synthetic positive-path qualification. Private
proof is in `.agent-native/research-supervisor32/real-loop-evidence/`.

The small-case extractor initially dropped existing volume receipts. They were
restored exactly before this completed run; failed inputs/audit are retained,
and both earlier native accounts remain charged. No prices, settings or gates
were tuned to obtain a pass.

## Automatic saved-data decision loop — preview.33 installed qualification

The real connected ChatGPT model selected a legal holding-period experiment;
the native worker passed all fourteen required checks/accounts, saved the accepted
historical result, and reopened the exact capital/settings/summary with zero new
calculations. The saved 1% exposure-cap regression now reaches all performance
checks using INR103,000 / 0.0990989009% sizing; its weak financial sample correctly
fails. Missing prices and exhausted remedies stop safely. No full scanner or
optimizer ran, and no search budget or validation threshold was reduced.

Durable automatic continuation, executable remedy filtering, versioned capital
v7 causal diagnosis and bounded configured-model decisions close the observed
feature gaps. See [preview.33 evidence and scope](releases/0.1.0-preview.33.md),
including the synthetic fixture repairs, token refresh, exact saved IDs and runtime
limitations. This does not qualify independent investment evidence or production
host/Git publication. The older failed-live receipts below remain historical.

## ChatGPT connected — actual decision loop not qualified

The connected `chatgpt/gpt-6.1-sol` model passed authentication and a real UI
research-tool call. Six small controlled cases expose incomplete autonomy:
five needed one explicit continuation; the affordability case still submitted
nothing. Sizing reached three native accounts but remained infeasible; cost and
temporal remedies were advertised without an executable frozen alternative.
Fixed limits and missing prices were correctly retained. No accepted result
was produced, so this live batch did not exercise accepted save/reopen.

Qualification fixed a real compaction bug that dropped `research_evidence` from
all six cases; the same preflight and 20 affected tests pass. The
[live qualification report](CHATGPT_LIVE_QUALIFICATION_20261024.md) separates
unassisted behavior, corrective prompts and controlled diagnostic inputs. No
full scanner, original search or trading action ran; budgets and validation
were not weakened. Reliable automatic capital/size selection remains incomplete.

## Bounded AI Agent research supervisor — preview.32 candidate

The existing Agent now has complete research evidence and an owner/conversation
bound finite plan. The worker executes queued remedies, validates changed
capital/settings and saves the first accepted result. Attempts survive retries
and restore; missing evidence stops numerical remedies. Original search, risk
limits and validation remain intact; supervisor prefixes have a stronger pass
gate. Small native tests verify capital/size changes and correct rejection,
checkpoint reuse, and separate exact accepted save/reopen. No full scanner ran.

The Agent selects registered actions, not arbitrary generated strategy code.
`awaiting_plan` needs another Agent turn; there is no background model wake-up.
Real-provider tool use now works, but the live tests above do not qualify
autonomous decision quality. Broader production host qualification and public
delivery remain pending. See [preview.32 notes](releases/0.1.0-preview.32.md).

## Complete bounded decision loop — preview.31 candidate

The [batch scope](releases/0.1.0-preview.31.md) closes diagnosis, native remedy,
exact-setting validation and saved replay. Capital v5 fixes the common
quarter-size estimate previously reused for larger sizes and retains exact
request prices for zero-fill sizing. One funding-selected point faces the
unchanged cost, neighborhood, sample/design and available chronological gates;
failed or incomplete evidence retains the original result. Accepted historical
candidates save/reopen their actual checked capital and sizing. They never
inherit independent status from reused observations.

Verification is deliberately small: isolated policy/receipt/recovery examples,
tiny native accounts and read-only saved v7 metadata. No new full scanner or
408-proposal search was run. The saved 68-trial/ten-dimension study reconstructs
exactly with no calculations or sampling, fixing the optional v7 analysis gap
recorded below. Search allowance and hard limits remain unchanged. Public
release and the broad Linux host gate remain incomplete.

## Checkpoint ownership and sizing diagnosis — preview.30 installed acceptance

The encoder now releases recursive closure ownership immediately, including
exception paths. The original generic reproducer completes 408 proposals,
321 native calculations and 750 checkpoint publications, with 495.6 MiB peak
RSS and a flat later-calculation plateau. Its saved result reopens exactly with
zero new calculations. All 175 focused checkpoint regressions pass.

New editable requests opt into automatic actions v2 / capital diagnosis v4.
Normal fulfillment of the native stop-risk target is no longer mistaken for
failure to fund the larger cash ceiling. Legacy v3 semantics remain frozen.
The 91 distinct capital checks include real native fee/slippage and hard-cap
cases; 77 findings UI checks pass. Missing exact sizing evidence remains an
explicit limitation and cannot establish sufficient capital.

The corrected preview.30 candidate is installed with all 4,230 package hashes
verified and settings/research records preserved. The actual Chartink journey
imports 1,879 signals / 147 stocks, completes all 408 proposals in six 68-proposal
fits, and retains 337 native calculations / 346 reserved attempts (nine lost
attempts), within the original 512-attempt ceiling. Native risk limits and the
design/decision thresholds were independently checked without changes.

The first pass exposed the activity recorder's missing active-allocation enum;
the exact published choice was added, all 63 activity regressions passed, and
the same study resumed from its verified checkpoint. No new search allowance
was created. Active allocation was tested ten times; original allocation won.
The installed full scanner worker peaked at approximately 1.21 GiB RSS and its
later-window memory remained broadly level. The smaller generic reproducer's
495.6 MiB figure above is not the full scanner's measurement.

Capacity actions tested the original account, a larger account, then half size.
The chosen historical operating point uses INR 3,303,000 and a 1.5% cash ticket,
removing the recorded affordability and percentage blockers. It still has 395
position-limit exclusions and four unavailable records, so sufficient funding
is not verified. The changed operating point is not performance-validated. This
actual selected account uses cash sizing; stop-risk intent is covered by the
focused native regressions, not claimed as the selected full-scanner case.

The candidate report was materialized once from saved prices, saved as a chosen
setup, reloaded, and reopened through decision history. Its summary and basis
match exactly; reopening adds no proposals or native calculations. The verdict
remains insufficient independent evidence, with cost and nearby-setting checks
passed. The scanner's repainting provenance is retained.

Known remaining gap: optional study analysis rejects the v7 execution descriptor
with "Recorded execution descriptor differs from its programme version". This
does not prevent the completed study or exact saved report. The new broad Linux
host run remains incomplete; no additional broad suite, source commit or push
was performed after the user requested concise verification. Full production
qualification is not claimed. Fresh Linux qualification scratch was removed;
the superseded pre-repair package remains listed in the preview-first manual
cleanup script because automatic deletion review blocked its removal.

## Automatic capacity actions — 24 October 2026, preview.29

The [industry research and implementation](AUTOMATIC_ACTIONS_20261024.md) adds
active-opportunity allocation, bounded native diagnosis/action/retest and an
automatically chosen capital/size operating point. Existing performance, cost,
sample, concentration and chronological validation remain intact. The search
still completes all 408 proposals within 512 attempts; capacity checks retain
their original three/four-account reservation. Saved v1/v2 capital and older
allocation contracts remain unchanged.

The new operating point is a historical capacity result, not silent promotion of
changed capital or size under a previous performance verdict. Native tests cover
real affordability and risk-target remedies. The small three-signal native
programme completes 408 proposals/322 accounts and saves/reopens exactly with
zero new calculations. The [release scope](releases/0.1.0-preview.29.md) records
the narrower dataset and preceding generic-harness checkpoint memory failure.
Full scanner memory/production qualification is not claimed.

Targeted policy checks pass (119), as do the corrected native/action/recovery
group (59), saved-library/history/action integration (63), 44 distinct allocation
cases, legacy capital checks and the affected UI groups. These suites overlap;
their counts are not an additive total. The production frontend builds and source
compatibility passes. Local preview.29 candidate installation verifies all 4,228
manifest files and preserves application settings and research-record counts.

The required Linux gthread host suite was rerun from an isolated Linux source
snapshot: 1,449 passed, 8 failed, 3 errors and 3 skipped. The failures are the same
inherited Docker-launcher, shell-attribute and concurrency-review-list problems
recorded for preview.28. No host assertion or financial validation was weakened.
The host suite is not green; production qualification remains incomplete.

## Automatic decision policy — 24 October 2026, preview.28

The [decision-layer research and implementation](AUTOMATIC_DECISION_RESEARCH_20261024.md)
compares five established open-source/agent engines and records the new
`automatic_decision_v1` opt-in for editable runs. It uses the existing pinned
Optuna engine with named admission constraints, pre-outcome goals, all 408
proposals, automatic cost/neighbor challenges, honest historical conclusions,
separate cash/noncash capital diagnosis and durable decision recovery. Existing
studies keep their frozen behavior. The 512-account ceiling and hard validation
rules are unchanged. The [installation acceptance](INSTALLED_DECISION28_ACCEPTANCE_20261024.md)
records the clean installed correction, preserved settings and records, platform
checks and the completed installed Chartink journey: 147 stocks, 1,879 signals,
408 proposals and 335 native accounts, followed by saving and reopening the exact
tested report. A saved-setup policy handoff defect found during acceptance is
fixed and covered by 59 affected library/history checks. The historical candidate
passes cost and neighbor challenges but correctly retains insufficient independent
evidence. The fresh philosophy review records remaining autonomous diagnosis,
allocation and capital-planning gaps; Linux production-host qualification remains
incomplete.

## Immediate production execution plan — 23 October 2026

The [production implementation plan](PRODUCTION_IMPLEMENTATION_20261023.md)
has an implemented local preview.27 runtime batch: complete compiled execution,
immutable preparation and exact canonical-byte reuse, preserved financial
validation, and bounded ownership/cleanup. The final installed 146-stock search
completed all 408 proposals and 328 native accounts in **126.506 worker seconds**.
Its complete scientific result matches earlier candidates exactly.

The one-minute full-journey target is **not met**. Encoding/canonical processing
still costs 57.955 seconds; simulation costs 11.371 seconds including initial
compilation. The [candidate notes](releases/0.1.0-preview.27.md) record all buckets,
test coverage and host-suite limitations. The plan explicitly records remaining
structural canonical/receipt work. Public release is not qualified by this batch.

## Automatic design and capital planning - candidate 23 October 2026

Preview.27 records a new automatic-design policy for editable runs. It permits
risk sizing above the original order-size reference within unchanged hard
limits, requires adequate historical sample/date spread and bounded stock-profit
concentration, and retains the baseline when no changed setup qualifies. Actual
complete-entry dates determine calendar thirds before outcomes are examined.
The complete 408-proposal programme and 512-account ceiling remain fixed.

Separate capital planning preserves the original initial rupee order amount and
checks a bounded set of account sizes using the same native engine and hard
limits. The estimate and verified sufficiency are distinct; position, liquidity,
whole-share and missing-evidence blockers remain visible. Capital planning never
reranks the primary selection or changes its reported capital/returns. Saved
receipts retain their numerical policy and are checked on recovery. Focused
qualification and a 5.092-second, three-calculation capital/save/reopen smoke
test pass. A separate three-stock CSV test also completed through saved report
and browser reload/reopen. An earlier full candidate search was cancelled at the user's
request; later completed runtime acceptance is recorded above. Details are recorded in the
[candidate notes](releases/0.1.0-preview.27.md).

## Available-history automatic research - 23 October 2026

Preview.26 treats the CSV or Chartink history supplied by the trader as the
available research dataset. New editable v16 runs record an explicit
available-history policy. Complete chronological comparisons are retained when
the dates support them and are labelled historical. Shorter histories use the
same six fits and 408 proposals over expanding prefixes and full-history seed
repeats. The primary full-history choice is frozen; diagnostics cannot select a
better-looking seed. No independent later-period test or recommendation is
invented. Trading rules, search ranges, 512-account ceiling, causal features,
holding boundaries, coverage and risk checks remain intact. Old frozen studies
and exact replay keep their original contracts.

257 backend and 210 frontend checks pass. The installed acceptance and runtime
limits are recorded in the [release qualification](releases/0.1.0-preview.26.md).
The actual 146-stock scanner completed all 408 proposals and retained 325
recorded account simulations. Its tested setup was saved, reloaded and reopened
with the historical scope visible. The full automatic one-minute target is not
met; the acceptance includes interruption and exact checkpoint recovery.
The Linux host-suite retains pre-existing launcher/annotation failures described
there; complete Linux host qualification is not claimed.

## Large-scanner preparation correction - 23 October 2026

Preview.25 removes repeated causal window serialization, volume seal checks,
context encoding and discarded history copies while preserving all checks and
exact financial receipts. Large contexts retain bounded validation reuse, and
large scanner clocks fit the existing private feature owner with a bounded heap.
Daily v16 can reuse fresh complete preparation through the guarded handoff;
its complete recipe and evaluation-date reservation remain mandatory.
Large receipts now use bounded canonical fragments for size, hashing and seal
checks rather than Python token streaming. Cached leaves share bounded durable
publication. 364 focused tests pass, with two Windows skips. The installed
146-stock / 1,869-signal cached fixed-backtest journey took 58.859 seconds from
opening through saved result (54.367 seconds from preparation creation), with
exact financial equality. Save, reload and reopen passed. Full v16 correctly
rejected this scan's insufficient history; budgets and validation stay unchanged.
[Qualification](releases/0.1.0-preview.25.md).

## Early Chartink input preparation - 23 October 2026

Preview.24 starts background data preparation when a saved Chartink setup opens
in the native application. It uses the existing bounded worker and broker/cache
path. Matching fixed daily runs can consume fully validated prepared inputs;
automatic and minute modes reuse downloaded prices through the ordinary cache.
Run waits for matching preparation across download batch yields. Changed settings
cancel obsolete preparation, and source/calendar changes prevent stale reuse.
No calculation, search budget, setup version or financial result is created just
by opening the page. [Qualification](releases/0.1.0-preview.24.md).

## Chartink fixed-backtest journey correction - 23 October 2026

Preview.23 corrects both frontend preview and saved-library launch when a fixed
backtest retains an automatic recipe's versioned account limits. Matching implicit
reference policies are carried explicitly; original rules, selected policies and
backend validation remain unchanged. 109 frontend journey and 42 server library
tests passed, including actual HTTP launch/version/idempotence regressions.

Installed Chartink import, fixed backtest, tested setup save, reload and saved
report reopen passed. A full cached repeat retained identical financial evidence.
The larger Chartink case still exceeds one minute: preparation before engine
initialization dominates. The earlier six-stock timing is not a universal result.
[Correction and qualification](releases/0.1.0-preview.23.md).

## Hashing and processing correction - 23 October 2026

Preview.22 removes repeated canonical encoding, unused trial recipe copies and
repeated stock/market preparation, with bounded private reuse and strict fallback.
Native financial callbacks remain compiled; their outer report dispatch loops
avoid first-use compilation. Features, financial semantics, full validation and
configured 408-proposal/512-account maximum remain frozen.

The installed Windows application completed a new full cached-data research job
in **45.089s** from creation to completion (**46.014s** from click), including price
preparation, all 272 applicable proposals, 296 accounts and saved evidence. All
365 required execution candles were cached. The separate exact tested report was
saved and its setup reopened after a browser reload. This is a measured six-stock
case, not a guaranteed time for other inputs or new broker downloads.
[Measurement and qualification](releases/0.1.0-preview.22.md).

## Measured bookkeeping correction - 23 October 2026

Preview.21 reserves every account durably, groups completed evidence saves and
reuses a private detached execution receipt after full validation. Per-account
checks, strict storage admission, live fences and pause/restart checks remain.
The same prepared real evidence completed all 272 applicable proposals and
296 accounts in 91.347s, versus 552.340s before grouped publication. The final
scientific checkpoint is identical. Cold native warm-up added 25.752s outside
that clock. Initial price preparation/download, browser and human review are
excluded. The one-minute target is not met. The configured 408/512 maximum and
validation remain unchanged. The installed Windows app completed the same full
cached-data job in 156.014s, with an identical final checkpoint and all 294
histories independently verified. Exact tested report: 2.763s; analysis: 1.258s.
A named setup was saved, reloaded and reopened in Chrome. 347 checks passed
(three symlink-fixture checks skipped for Windows permissions).
[Measured buckets and qualification](releases/0.1.0-preview.21.md).


## Runtime patch and completed CSV journey - 23 October 2026

Preview.20 removes repeated opportunity-receipt and bounded JSON work, with
strict quota scans checking regular files first. The opportunity cache has at
most two resident frozen periods; current-account evidence is always rebuilt.
145 focused checks passed. Matched continuations retained exact checkpoint hashes;
the noisy short timings do not establish a stable whole-run speedup percentage.

Chrome completed the existing 83-signal / six-stock historical study after resume:
272 proposals, 296 accounts and all 294 development histories verified. The
configured 408/512 maximum is unchanged; conditional extra seeds were inapplicable
after unsupported checks. Resumed execution took 15m21.218s, or 15m32.967s from click;
including the initial pre-patch active segment gives about 18m10s, excluding the
pause/investigation. All 362 required execution candles were cached, none downloaded.
The 4.408s exact tested report was saved as a named setup, reloaded and reopened
in Chrome. Original settings remain the reference; historical checks did not
support a reliable improvement. No orders or mode changes.
[Patch scope, timing limits and Windows setup policy limit](releases/0.1.0-preview.20.md).

## OpenAlgo host refresh — 22 October 2026

Research preview.19 integrates official OpenAlgo main through f3e7de829
(22 October), updating the platform 2.0.2.7 →2.0.2.9 and charts 2.6.0 →2.6.7.
The official 2.0.2.9 release is dated 17 October; this snapshot also includes
subsequent official Strike Profile and dependency fixes. The combined native /
Research interface is rebuilt with the new lock and patched private Node 24.22.1.
Daily/minute research history, calculation pins, frozen evidence and search budgets
are retained. Setup includes the new idempotent index freeze-limit migration.
193 focused backend checks and 99 frontend checks passed, with TypeScript and
production build. No broker calls, orders or mode changes in qualification.
[Inventory, numerical limits and upgrade details](UPSTREAM_UPDATE_20261022.md).

## Cached stock preparation — 22 October 2026

Preview.17 groups recovery publication for up to 16 fully cached daily stock
warmup records. Every candle, receipt, calendar and completed record still passes
its existing validation; activity and symbol progress remain current. Before a
broker request and after each response, native acquisition checkpoints still save
immediately, including any preceding cached prefix. An interrupted uncommitted
cache group may repeat at most 16 local stock checks; recorded broker progress
and existing saved evidence remain intact. No new cache, thread or connection.
61 focused checks passed, including legacy checkpoint recovery and exact final
evidence. A short matched real-data preparation comparison (three original stocks
plus NIFTY) took 9.601 →6.237s, 35.0% less; strict scans fell 47 →22. This is not a
full-file, fresh broker download or complete optimisation timing. A repeat with
changed settings and reused immutable leaves measured 4.433 →2.247s (49.3% less),
34 →12 scans, again identical final evidence. Features and
search budgets remain frozen; the last complete sample automatic time is still
6m50.091s on preview.15.

## Trial bookkeeping correction — 22 October 2026

Preview.16 hashes and publishes the same bounded detached checkpoint tree instead
of copying it twice. Every cancellation callback still reads current ownership
and job state; the owner thread reuses one scoped autocommit connection. Independent
helper/heartbeat connections and atomic pause acknowledgement remain intact.
122 focused checks passed. Matched native-worker continuations produced identical
scientific checkpoint hashes: three late proposal observations took median
3.935 →3.005s (23.6% less); whole short continuation 10.412 →8.647s (16.9% less).
These are warmed short comparisons, not a new complete-run measurement. The last
complete cached real-sample automatic job remains 6m50.091s below. No feature,
search-budget, financial-version or dependency changes; no live orders.

## Complete preview.15 real-sample journey — 22 October 2026

Chrome acceptance completed the same 149 original CSV rows /29 stocks /149 signal
dates with the unchanged automatic programme: 272 proposals, 296 accounts and all
294 development histories verified. The fresh automatic job took **6m50.091s**,
including preparation; the exact tested report took **4.155s**. CSV confirmation
through named setup save was **9m21.844s**; through verified Chrome reload it was
**10m10.242s**, including operator setup/review and the existing historical-mode
choice. All 875 executable daily candles were reused and exactly matched native
Historify. Development/final numerical summaries match the prior complete sample.
No pauses, code changes, new features or live orders during this acceptance.
This is a cached real-data sample, not a full-file/fresh-download timing promise.
The earlier interrupted 21m17s active sample is now a historical measurement.
[Verification](VERIFICATION.md#complete-preview15-real-sample-journey--22-october-2026).

## Validation and replay performance correction — 22 October 2026

Preview.15 reuses only fully content-matched bundle validation within one bounded
job scope, skips verified unchanged fit/control saves and removes normal replay
writer reservations while retaining atomic pause acknowledgement and live fences.
158 focused checks passed. Matched short native-worker comparisons preserved
exact scientific checkpoints: early continuation 7.783 →6.661s; late continuation
13.785 →10.141s (26.4% shorter), mostly recovery/setup. New proposal work alone
changed 3.982 →3.851s. These are warmed isolated-write continuations with read-only
ordinary-store quota scans, not a new full-journey timing. Growing checkpoint
cost remains; the earlier interrupted 21m17s sample is still the complete timing.
Features remain frozen. [Verification](VERIFICATION.md#validation-and-replay-correction--22-october-2026).

## Remaining bottlenecks measured — 22 October 2026

Profiling only; preview.14 runtime code is unchanged. Two early and two late
real-evidence worker continuations produced exact matching scientific checkpoints
within each pair. Early continuation: 7.952s total, including 5.526s setup/recovery;
late continuation: 13.685s total, including 9.660s setup/recovery. These are warmed,
isolated-write short segments, not new complete-journey timings. Remaining targets
are repeated full-bundle admission (nine validations /four recipe compilations),
growing checkpoint encoding and recovery-only republishing, then redundant writer
reservations during seeded replay. Preserve every financial, evidence, live fence,
attempt-budget and quota check. No features, installation or publication changed.
See [runtime attribution](VERIFICATION.md#current-runtime-attribution--22-october-2026).

## Bounded remaining-work correction — 22 October 2026

Preview.14 combines consecutive account/proposal publications and uses bounded
C JSON encoding for medium evidence, retaining exact bytes and all admission,
failure/recovery, attempt-budget, financial and validation checks. 75 focused
checks pass. Two alternating real-checkpoint worker pairs produced identical
scientific checkpoint hashes: three new proposal observations took 5.029 →3.942s;
whole worker replay including verification took 14.963 →13.553s. Writes were
isolated; normal-store scans were read-only. No broker calls, credentials or
orders. These short comparisons are not a new full optimisation timing claim.
The earlier 21m17s active complete journey remains the last such measurement.
Feature development stays frozen. [Verification](VERIFICATION.md#remaining-repetition-profile--22-october-2026).

## Small automatic journey and remaining runtime limit — 22 October 2026

Chrome acceptance completed a labelled real-CSV subset: 149 original rows,
29 stocks, every original signal date, unchanged v16 budgets/checks, 272 proposals
and 296 accounts. All 294 development histories, 875 native executable candles,
saved report and named reusable setup verified. No new downloads or live orders.
Original settings were retained under the historical-only label.

Optimisation took 21m17s active /32m04s elapsed, including 10m47s paused for measured
corrections; the exact report took 9.869s. Complete-cache saves and duplicate
per-bar pause writes are corrected in preview.13, with exact evidence/native
report comparisons and 94 focused passing checks. This interrupted sample is not
an uninterrupted latest-build or full-file runtime benchmark. Functional acceptance
passes; quick-run performance remains a consumer-readiness limitation. See
[verification](VERIFICATION.md#small-real-csv-chrome-acceptance--22-october-2026).
Feature development remains frozen.

## Before-search data preparation — 22 October 2026

The original full-CSV run checked all 9,028 executable candles from cache in about
20 seconds. Most of the subsequent roughly twelve-minute preparation was stock
warm-up and index context acquisition, not repeated execution-price downloads.
A read-only repeat of all 144 stocks now checks 37,584 exact cached warm-up candles
in 40.733 seconds, with broker calls, native writes and volume capture prohibited.
This measurement covers stock context and checkpointing, not the complete job.

Preview.12 overlaps at most two missing daily stock-context history windows
through the existing native history service and its shared rate limiter.
Persistence, readback, admission and checkpoints remain ordered on the caller.
Requests stay within the same budgets; already returned bounded responses finish
across a soft segment deadline. Cancellation, errors and native timeouts still
apply. An in-flight sibling may already have been queried when the first fails;
its result is never admitted after that failure. The job owns and joins its two
threads on every exit. Single-window and standalone acquisition stay serial.

One-day correlation inputs are reused during derived preparation, preserving
ordered numerical operations and the exact receipt. Actual 144-stock preparation
fell from 65.515 to 48.151 seconds. All warm-up horizons, causal features and volume
provenance checks remain. First-use live broker timing after overlap is not yet
measured; controlled two-response overlap is not a whole-job timing promise.

## Optimisation runtime batch — 22 October 2026

Preview.11 removes repeated whole-receipt admission from each automatic account
without changing its candidate checks, report values or evidence IDs. Six matched
real-data accounts were exactly equal; their median calculation pipeline fell
from 10.054 to 5.977 seconds, after a 3.126-second one-time preparation. Bounded
artifact reads also reduced frozen-input/report loading and large temporary
allocations. [Verification](VERIFICATION.md#optimisation-processing-correction--22-october-2026)
records measured scope and focused integrity/recovery/resource checks. These are
component measurements, not another full-search runtime claim. The historical
mode and live-progress changes below are included in the same delivery batch.

## Real automatic journey and visible progress — 22 October 2026

Chrome acceptance completed the unchanged real CSV (1,850 signals, 144 symbols)
through automatic v16 research, its saved report and a named reusable setup.
The user explicitly permitted **Historical optimisation — not independently
validated** because these dates had already been used. The flag is saved in the
recipe and mandate; older strict recipes and their evidence remain unchanged.
Strict date admission now occurs before broker preparation.

The run evaluated 272 proposals and 296 accounts, retaining all 294 development
histories separately from later-period outcomes. No reliable improvement qualified,
so the original settings were retained. All 9,028 required daily candles matched
native Historify, all 144 acquisition receipts verified, and 69 prior runs and
trading activation/configuration remained unchanged. No live orders were placed.
Wall time was **3,583.205 seconds**, including a pause/install/recovery check;
the exact reusable report took a further 120.351 seconds. Functional acceptance
passes; this runtime remains a consumer-readiness limitation.

The subsequent focused visibility update reads committed checkpoints to show
current-fit counts, latest/best development return and drawdown, the original
reference, recorded later-check reasons and measured same-fit pace. Scores never
compete across different windows; interim results are not recommendations.
Completed studies retain these facts in Activity. No generated thinking narrative,
new simulation or whole-programme time promise is added.

Live profiling also found repeated portfolio-receipt serialization. Combining
size and SHA checks preserves IDs and byte limits; one real 48 MB check measured
1.122 seconds versus 1.863 seconds previously. This is a guard benchmark, not an
equivalent whole-run speedup. Relevant historical/recovery, receipt-integrity and
live-progress checks pass. Feature expansion remains frozen; next work should
address measured waiting time and complete preparation estimates.

## Broker-backed acceptance — 22 October 2026

Feature development remains frozen. Chrome acceptance on the normal installation
passed fresh Fyers daily and minute downloads, shared Historify persistence,
identical fresh-job cache reuse and exact native OHLC/result comparisons using a
real CSV. Full daily scope was 1,850 signals/144 symbols; the bounded intraday
scenario used four actual dated observations with explicit next-session execution.
This does not establish full intraday scanner history or a new automatic-search
runtime benchmark. [Verification](VERIFICATION.md#broker-history-and-cache-acceptance--22-october-2026)
records scope and timing separately from earlier controlled-fixture acceptance.

One measured runtime defect was corrected: portfolio progress no longer scans
the complete research store every quarter second. Strict evidence-publication
quotas and cancellation/lease fencing remain in place. Warm daily runtime fell
from 37.387 to 13.885 seconds with identical prices and summaries; minute reuse
took 1.153 seconds with zero broker requests. 36 affected checks passed, two
platform-specific checks skipped. The correction is installed locally and included in the
[preview.10 installation package](releases/0.1.0-preview.10.md). No new methods
or UI work were added.

## Essential one-click patch — 22 October 2026

The active [delivery plan](DELIVERY_PLAN.md#remaining-implementation-order) remains
limited to the complete one-click journey. The queued browser run exposed four
handoff gaps missed by service-focused qualification: current automatic job
identity, the admitted daily-price lifecycle marker, recording the registered
v16 allocation choice, and the diagnostic process execution descriptor. These
are fixed without weakening frozen-price, mandate or parameter validation. An
older checkpoint keeps its original input identity through calculation and
publication. Trial settings now name actual execution, sizing, timing and
trailing choices; inactive percentage exits are hidden when ATR exits apply.

Current automatic findings include descriptive development and separate final
market-condition cohorts from already-frozen context. No new broker downloads,
account simulations, numerical recipe, search budget or selection policy is added.
Broader methods, assets, adaptive regimes and calibration remain outside this batch.

81 distinct focused backend checks and 89 frontend checks pass, with production
build, source/dependency compatibility and applicable lint/type checks. The locked
package build matches the 395 production assets used for the browser check.
Actual import, automatic research, worker restart/resume, analysis, tested report,
named save, library reopen and reused-setup backtest passed with controlled native
Historify data. The completed original artifact and mandate remain unchanged.
This is one combined installation/restart, source push and versioned download batch.
The [preview.9 notes](releases/0.1.0-preview.9.md) record patch qualification
separately from historical preview.8 acceptance below. Screenshot capture is
unavailable; this establishes functional behavior, not a new visual-layout audit.

## Supported preview.8 completed — 22 October 2026

The finite [release closure](RELEASE_FINISH_20261022.md) is complete for its
supported scope. Local installation `1b9fdde1e` has the same application Git source
and dependency locks as `2c52c262d`, with separately built local frontend assets;
only two test fixtures differ between those source revisions. All 63 existing
runs, configuration and Historify bytes were preserved. Current
Windows/Linux compatibility, fresh installation/reinstallation/restart, synthetic
populated update/backup restoration and the browser consumer loop are qualified.
See [release acceptance](RELEASE_ACCEPTANCE_20261022.md) for evidence and limits.
Public preview.8 uses OpenAlgo 2.0.2.7 and v16 automatic research. Broader methods,
regimes, allocations and assets below are future product work, not release gates.

The [reconciled implementation plan](DELIVERY_PLAN.md#remaining-implementation-order)
separates qualified foundations from remaining work. Native full-procedure
synthetic calibration and the initial whole-procedure seed qualification are now
complete for their bounded engineering scope. The first portfolio-wide
allocation slice is implemented below; broader allocation, applicable method
expansion and regime policy research follow.
The latest controlled v15 qualification below remains complete for its own scope.

## Portfolio-wide allocation — 21 October 2026

The [v16 allocation slice](PORTFOLIO_ALLOCATION_20261021.md) introduces one causal
cluster/inverse-volatility alternative, new execution policy v5/native adapter v6,
and matched original-allocation controls. It preserves six fits, 408 proposals,
512 account attempts, fixed risk/capital and prior recipe identities. Frozen
opening marks independently reconcile actual held exposure, cash and whole-share
fills; saved replay and alternate minute clocks are covered.

[Runtime was measured first](PORTFOLIO_RUNTIME_20261021.md). Evidence JSON
validation and report statistics are material costs; checkpoint writes are small
in the measured prefix. No wider search budget was introduced. Scoped original
and new-original native accounts have exactly equal orders/summary/equity; the
allocation warm-account median is 0.742 s versus 0.725 s for original allocation.
Those small nonbinding accounts do not predict whole-search throughput.

400 distinct scoped backend checks and 276 frontend checks pass. The
separately declared two-model native full-procedure regression passes: independent
noise keeps original settings (272 proposals), and the positive control supports
a change (408 proposals) while adverse final outcomes cannot select settings.
Both verify exact committed-proposal pause/resume. There are 636 account requests,
634 actual native calculations and two exact reuses. This is two generated
datasets, not a complete v16 five-model/alternate-programme calibration or a
probability of profit. Earlier v15 qualification remains separate.

The full controlled-account service journey passes, including six-fit retention,
completed resume without recalculation, altered-evidence rejection and a failed
validation fallback. It qualifies service/persistence separately from genuine
native fills. Report-only v16 method-coverage/reconstruction fixes have separate
checks, including the 75-axis bound and exact old v15 coverage identity. All
other calculation source remains identical to the frozen native test source.

Locally installed/restarted from implementation `1af6c2e04`. Existing account,
rebuilt UI, protected route, installed compatibility and fresh worker heartbeat
pass; all63 saved runs, configuration and Historify bytes are unchanged. Source
and frontend rollback copies remain local. No normal research/trading job or
order was started. No dependency or database schema changed; the complete
Windows installer matrix was not repeated for this numerical/UI slice. Public
release ZIPs remain unchanged; branch is `codex/native-research-refinement`.

## Native full-procedure qualification — 21 October 2026

The [native extension](NATIVE_CALIBRATION_20261021.md) uses genuine VectorBT fills,
actual constraint audits, immutable development histories and committed-proposal
pause/resume on generated markets. Three sealed sampler programmes cover all six
fits. The grouped receipt counts independent datasets, not repeated seed paths;
alternate programmes cannot replace the canonical choice. The controlled-account
runner and earlier evidence remain separately identified.

233 scoped backend checks pass, including current and prior service recovery,
native fixture/cache checks and actual seeded proposal replay. The frozen
five-dataset/fifteen-programme suite passes: all twelve null-programme outcomes
retain unchanged settings, and all three positive-control programmes support a
change while adverse final outcomes cannot rerank the choice. There are 4,442
actual native calculations and 17 exact report reuses. All programmes verify
native pause/resume, and the frozen source digest stays unchanged.

Counts remain five independent datasets, not fifteen independent observations.
One null dataset per model gives a wide 95% one-sided upper bound after zero
events. This is native engineering qualification, not general false discovery
control or live strategy confidence. The initial controlled-model receipt remains
separate. Scoped resource repetitions release every cache on success/error;
handles do not grow and later memory samples plateau. No new production default,
UI, dependency or database schema is introduced.

Locally activated from qualified build `1273be244` (native implementation
`d43bc4d1f`). Existing account, served UI, authenticated route, installed
compatibility and fresh worker heartbeat pass. All 63 saved run identities,
configuration and Historify bytes remain unchanged. Source rollback files remain
local; no normal research/trading job or order was started. The source branch is
`codex/native-research-refinement`; public release ZIPs remain unchanged.

## Search-seed stability and controlled calibration — 21 October 2026

The [v15 core increment](SEARCH_SEEDS_20261021.md) adds two fixed-seed repeats of
the final development search. The compiler records the actual screening and
adaptive counts before outcomes; all searches share prices, domains and hard
limits. Matching native accounts/history are reused. Repeats can veto the
primary seed 0 choice but cannot select a luckier replacement. All earlier
chronological, cost, neighbour, constraint and symbol/date gates remain.
Earlier failure skips repeats. New automatic studies use v15, up to 408 proposals
and 512 calculation attempts; saved older recipes retain their contracts.

Compact native support/audit facts bind repeat winners to immutable development
histories. Exact seeded replay verifies recovery before the frozen final check.
Research details adds three compact search-repeat comparisons; skipped fits are
explicitly not needed. Ordinary automatic setup needs no new choices.

The [offline calibration protocol](SEARCH_CALIBRATION_PROTOCOL.md) measures full
procedure false recommendations under independent generated-account models,
separately by null stratum, with a positive control to reject always-reference
behaviour. Actual Optuna/native causal gates and full development shards compose
with explicitly controlled accounting and a stubbed native audit. Genuine
native accounting and populated service recovery are qualified separately.
These are conditional engineering checks, not general FDR control, independent
market replication or live strategy confidence. Larger model suites and
whole-process seed stability remain pending.

Qualification passes 466 distinct scoped backend and 270 frontend checks,
including genuine native constrained accounts, full v15 pause/resume and exact
completed recovery, rejection of altered support facts, baseline fallback and
unchanged v13/v14 contracts. TypeScript, lint, production build and source
compatibility pass. One hundred seed assessments keep handles at 205 and retain
zero traced bytes in the scoped resource check.

The frozen 20-programme controlled calibration passes: zero changed recommendations
in 16 null cases (four per model), and changed recommendations in all four
persistent-edge controls. Each positive control completes 408 proposals; null
cases stop after 272 because earlier checks reject changed settings. The initial
suite failed its positive controls because the test audit double used incompatible
consumer metadata. Its failed receipt is retained. Correcting only that test
interface, with explicit model-only evidence and consumer-contract checks, allowed
the same declared cases to pass; application thresholds were not retuned.
Four replicates per null model still give a wide 52.7% one-sided 95% upper bound:
this does not establish a 5% false-recommendation guarantee or general FDR control.

Activated locally from `9399cf2e9`: the new UI, existing account, authenticated
route, installed compatibility and fresh worker heartbeat pass. All 63 saved run
identities, configuration and Historify bytes are unchanged. Source/UI rollback
files remain local; no normal research or trading job was started. The source
branch is `codex/native-research-refinement`; public release ZIPs remain unchanged.

## Symbol and date sensitivity — 21 October 2026 local activation

The [v14 core increment](SYMBOL_DATE_SENSITIVITY_20261021.md) adds four
predeclared development masks: two complementary symbol groups and earlier/later
date halves. A supported development choice and its unchanged reference are
rerun as actual native accounts with fixed capital, allocations, costs and all
existing constraints. This requires at most eight additional accounts within the
unchanged 272-proposal/384-calculation ceiling, using frozen prices. Earlier
recommendation failure skips the extra work; insufficient or failed challenges
retain the reference. Final-period outcomes never choose settings.

Immutable account histories retain the native support/audit facts needed to
verify recovery. The existing Research details view shows four compact matched
comparisons; saved older recipes remain unchanged. Native sizing comparisons
also render for the already-recorded execution findings v4.

542 distinct scoped backend and 256 frontend checks pass. Qualification includes
25 actual native constrained subset accounts, a complete 272-proposal service
controller with real Optuna/causal gates/history persistence and controlled
economics, pause inside sensitivity, exact completed recovery, rejection of
altered saved support facts and reference fallback on a deliberately weak date
half. Prior v13 contract hashes and its complete recommendation/recovery journey
remain unchanged. Resource repetitions have stable handles and 53 KB retained
memory. TypeScript, lint, source compatibility and the production build pass.
Activated locally from `c6a40e85a`: the existing account, newly served UI,
authenticated route, installed compatibility and fresh worker heartbeat pass.
All 63 saved run identities, configuration and Historify bytes are unchanged.
Source/UI rollback files are retained locally; no normal research or trading job
was started. The source branch is `codex/native-research-refinement`;
public release ZIPs remain unchanged.
These are historical stress checks, not independent replication or calibrated
search-adjusted confidence. Wider search-seed/false-discovery calibration remains
the next package 5 dependency.

## Volume provenance and constrained allocation — 21 October 2026 local activation

The [v13 core increment](PORTFOLIO_CAPACITY_20261021.md) retains native broker-volume
provenance, adds a shared symbol/session participation budget and clips new
allocation to directly correlated held exposure. It composes with existing cash,
exposure, stop-risk, priority and turnover limits. New automatic studies use v13;
saved older studies keep their versions. The programme remains 272 proposals and
at most 384 native accounts.

The participation model initially qualifies reviewed Fyers daily NSE equity
volume under explicitly declared historical coordinates, not executable
liquidity or point-in-time corporate-action parity. Other brokers can retain
correlation controls with participation off. Native cached windows without
provenance receive a once-only ordinary History upgrade; matching evidence is
reused. The strict earlier volume-admission contract remains unchanged.

All 16 development comparison roles require supported constraint audits before
changed settings can be recommended. Saved recovery verifies the canonical audit;
final results cannot select settings. Exact replay, named setup persistence and
reuse retain both controller modes, limits and frozen source evidence.

884 distinct scoped backend checks and 263 frontend checks pass, including full
native VectorBT/Optuna service recovery, a deliberately adverse final result,
constraint reconciliation, acquisition reuse and exact replay without broker or
archive access. Legacy native report identities remain unchanged. Resource
repetitions show stable handles and bounded retained memory. TypeScript, lint,
source compatibility and the production build pass. Controlled fixtures are not
represented as fresh broker downloads. Activated locally from `b15b557ed`: the
existing account, newly served UI, authenticated route, installed compatibility
and fresh worker heartbeat pass. All 63 saved run identities, configuration and
Historify bytes are unchanged. Source/UI rollback files are retained locally;
no normal research or trading job was started. The source branch is
`codex/native-research-refinement`; public release ZIPs remain unchanged.
Broader producer profiles, covariance/sector
allocation and search-seed/false-discovery calibration remain planned.

## Saved alternatives and volume admission — 21 October 2026 local activation

The [next core increment](TRADEOFFS_VOLUME_20261021.md) adds **Compare alternatives**
to supported completed automatic studies. It reads saved final-development
accounts on demand, shows return/drawdown/closed-trade trade-offs and opens exact
settings in the existing dialog. The recommendation and final-period evidence
remain separate; inspection does not calculate or acquire data.

A pure, strict volume-admission contract is implemented as a prerequisite for
capacity work. Current frozen native prices lack supplied-field, provider/unit
and quantity-basis evidence, so old snapshots remain unavailable and **no
volume-based capacity limit is enabled**. The next package 4 step is retaining
qualified provenance through acquisition and freezing, then testing causal
participation-limited execution. Wider recommendation calibration remains planned.

319 distinct scoped backend checks and 33 frontend checks pass, including the
connected v12 programme/recovery, exact settings inspection, owner/result races,
volume admission and resource repetitions. TypeScript, source compatibility and
the production build pass. Activated locally from `6f4b9cd43`: the existing
account, newly served UI, authenticated alternatives route, installed compatibility
and fresh worker heartbeat pass. All 63 saved run identities, configuration and
Historify bytes are unchanged. Source/UI rollback files are retained locally;
no research or trading job was started. Pushed to `codex/native-research-refinement`;
public release ZIPs remain unchanged.

## Turnover and recommendation evidence — 21 October 2026 local activation

The [v12 core increment](TURNOVER_RECOMMENDATION_20261021.md) adds a fixed daily
buy-notional budget based on first-opening account equity. Actual buys consume
it; sells never replenish it and exits remain unrestricted. New automatic studies
also challenge their development winner using paired daily-return ranges,
higher costs and actual nearby settings before freezing a recommendation.
Weak, sparse or incompatible evidence retains the unchanged reference.

The programme remains 272 proposals and at most 384 native accounts. Original
opportunity attestations allow intentional entry-filter differences while
retaining strict data/account comparability. Saved recovery, old report identities,
515 distinct scoped backend checks, 237 frontend checks, native/resource checks
and the complete service journey are qualified in the dated contract. TypeScript,
source compatibility and the production build pass. Activated locally from
`ee5279766`: existing account, newly served UI, authentication boundary and fresh
worker heartbeat pass. All 63 saved run identities, configuration and Historify
bytes are unchanged. Source/UI rollback files are retained locally; no normal
research or trading job was started. Pushed to `codex/native-research-refinement`;
public release ZIPs remain unchanged. Core capacity/allocation
and broader recommendation calibration remain ahead of general UI polish.

## Competing-entry research — 21 October 2026 local activation

The [v11 priority increment](PRIORITY_CORE_20261021.md) tests source order,
reversed source order and lower modeled stop-risk first for simultaneous entries,
while preserving hard limits and causal opening prices. New automatic studies
use 272 proposals across four independent fits within the existing 384-account
ceiling; saved recipes retain their versions. Native reports add actual filled
trading value, fees and daily fill activity. CSV addition and scanner recapture
preserve account-wide policies and selected allocation/execution settings.

235 frontend checks, targeted backend/native/service checks, a complete real
VectorBT/Optuna programme with 284 accounts, source compatibility and the production
build pass. Full v10 result/state/evidence/registry hashes remain identical.
Qualification and remaining turnover/capacity scope are recorded in the contract.
Activated locally from `9f384f959` and pushed to
`codex/native-research-refinement`. The served UI, existing account, authenticated
method route, source compatibility and fresh worker heartbeat pass. All 63 saved
run identities, configuration and Historify bytes are unchanged. Source/UI rollback
files are retained locally; no normal research or trading job was started.

## Execution-aware portfolio research — 21 October 2026 local activation

The [v10 core increment](EXECUTION_CORE_20261021.md) adds native ATR exits,
distinct stop-risk sizing and hard entry limits on gross/symbol exposure,
positions and stop risk. New automatic research uses 256 proposals across four
independent fits with a 384-calculation ceiling, retains matched original-sizing
development accounts and keeps the final period separate. Saved replay and setup
reuse preserve execution policies and limits. Plain percentage backtests with
caps do not acquire unnecessary ATR history. Selected ATR/stop-risk optimisation
follow-up preserves those rules through Custom search.

495 distinct backend and 230 frontend checks passed, plus a full real
VectorBT/Optuna programme with 268 native accounts, compatibility and production
build checks. Resource repetitions and independent numerical review are recorded
in the contract. Activated locally from `95d654bae` and pushed to
`codex/native-research-refinement`. The existing account, served UI, authenticated
route and worker heartbeat passed startup checks. All 63 saved run identities,
configuration and Historify bytes were preserved. A local source/UI rollback
snapshot is retained; no new research or trading job was started.
Existing saved numerical identities remain unchanged. Public
release ZIPs are unchanged; this is a bounded first execution/portfolio increment,
not completed capacity, turnover, correlation-allocation or live resizing work.

## Core method expansion — 21 October 2026 development and local activation

The [v9 numerical method expansion](METHOD_EXPANSION_20261021.md) adds 10/60-session
momentum with zero/2% thresholds: 108 registered stock/market choices across 32
families. Every fit explicitly probes all four added stock conditions; total work
remains 192 proposals and at most 320 calculations. Existing Historify warmup and
the earlier/later/final validation boundaries are reused. The saved-method view,
trial diagnostics, fixed-condition replay and setup reuse recognise the new
version. Complete v8 golden hashes remain unchanged. Core research features take
priority over a presentation-polish pass; broader methods and portfolio constraints
follow the feature delivery order. This increment is activated locally from
`6f9e4d55b`; the prior locally activated milestones are recorded below.

Qualification passes 522 distinct scoped backend cases and 243 frontend cases,
TypeScript, lint and a production build. A complete isolated native gate /
VectorBT 0.28.5 / Optuna 5.0.0 run completes 192 proposals and 204 accounts;
completed service recovery reproduces results without new accounting calls.
The v9 causal receipt identity is invariant to gate-cache warmup and eviction,
with full actual account settings still bound. Broader minute-runtime and live
broker claims retain their separately recorded qualification scopes.

All 183 installed source/package compatibility checks pass. The existing account,
new served UI, authenticated method route and fresh worker heartbeat were checked.
All 60 saved run identities, configuration and Historify bytes were preserved;
no new normal research or trading job was started. A source/UI rollback snapshot
is retained locally. Public ZIPs remain unchanged.

## Method admission foundation — 20 October 2026 development source

The first [package 3 slice](METHOD_ADMISSION_20261020.md) adds a typed explanatory
registry for the pinned v8 methods and an optional **Methods considered** view
inside Research details. Saved metadata distinguishes tested training accounts,
reused proposals and untried conditions across the four fits. Missing feature
checks are reported without claiming unique price gaps. The read-only route
verifies owned checkpoint metadata without reading candles/history shards or
starting calculations. Numerical v8 domains, budgets and saved identities are
unchanged. Broader methods remain next; this is not a new optimisation recipe.
This slice is activated locally from `2993c4184`, on top of the v8 validation
update described below. All 182 installed source/package compatibility checks
pass. The served UI, authenticated-route boundary and fresh worker heartbeat
were checked; all 60 saved run identities, configuration and Historify bytes
remain unchanged. No new normal research or trading job was started. Qualification
passes 150 distinct scoped backend cases and 76 frontend cases, plus TypeScript,
lint and a production build. Public ZIPs remain unchanged.

## Expanding validation — 20 October 2026 development and local activation

The [v8 expanding-refit workflow](WALK_FORWARD_20261020.md) follows the frozen
mandate/evidence foundation. Three independent earlier-prefix Optuna fits are
checked on their next windows, then a fourth fit uses the full development prefix.
All three ordinary/higher-cost checks must pass before its choice advances to the
separate final period. Final results never rerank settings. There are 192 proposals,
at most 320 reserved calculations, fresh equal cash per account, and no pooled
continuous-return claim. The existing details panel shows actual per-fold choices
and results; Optuna plots describe only the final 48-proposal fit.

New unconfigured VectorBT setups select v8 in development source. Explicit v2–v7
scopes, checkpoints and reports retain their identities. A job-local validated
context avoids repeated full history validation without changing gate receipts;
legacy public gates remain fully validating. The normal Windows installation was
updated from `f39f0a1b7`, including the mandate/evidence foundation, and the
development branch was pushed. All 60 saved run identities, configuration and
Historify bytes were preserved. The existing account, new served UI and fresh
research-worker heartbeat were checked; no new research or trading job was run.
A source/UI rollback snapshot is retained locally. Public ZIPs remain unchanged.
The explanatory method registry follows this validation foundation; numerical
method expansion remains next.

Qualification: 587 distinct current targeted backend cases and 217 frontend cases
passed, plus TypeScript, scoped lint and a production build. A complete isolated
native VectorBT/Optuna run executed 192 proposals and 204 accounts, preserving
separate final evidence and correctly retaining original settings when the
synthetic prices supplied no supported improvement. Resource and performance
measurements, intraday boundary scope and remaining limits are recorded in the
[v8 contract](WALK_FORWARD_20261020.md).

## Research evidence foundation — 11 October 2026 development source

The first [feature foundation](DEVELOPMENT_EVIDENCE_20261011.md) is implemented:
new VectorBT automatic hypothesis runs freeze their mandate before scoring and
retain bounded immutable full development account histories. Resume verifies their
source, settings, costs, scored evaluation and causal condition; backup/pruning
preserve the references. Existing Research details adds a compact saved-history
count and honest partial/unavailable states. Legacy results and checkpoints retain
their original numerical contract. This foundation is now installed with the
v8 validation update above; public ZIPs remain unchanged. Its original dated
qualification describes the v7 numerical contract.

## Remaining research features after the human audit

The [updated feature implementation order](DELIVERY_PLAN.md#feature-development-order-after-the-human-audit)
starts with the implemented frozen mandate and bounded development evidence,
then the implemented expanding-validation slice, qualified method expansion,
constrained portfolio research,
robust selection and regime suitability. Native rule-source and wider asset admission
follow; the audit's workflow refinements are the final consolidation pass. Existing
causal preparation, period-use reservations, v7 timing and engine adapters are reused.
The later packages remain planned; v8 is locally activated development, not a new
public ZIP release.

The fresh normal-app audit inspected the library, setup, saved custom study and
report, trials/settings, trade chart/replay and save dialog. Controlled evidence
covered CSV preview, automatic findings, chosen-setup reuse and a rejected short
history. Observed remaining friction includes an enabled ineligible run action,
legacy result/setup guidance, generic saved names and stopped-progress styling.
No new normal broker acquisition, completed optimisation, resume or saved decision
was performed in that audit. The qualification below retains its recorded scope.

## Workflow refinement — 11 October 2026

The current increment implements the [comprehensive workflow plan](WORKFLOW_REFINEMENT_20261011.md):
structured checkpoint recovery, preserved daily session hours, independently
verified selected reports, one-action named tested-setup saving and reuse,
CSV-first entry, simplified navigation and chosen-setup history. Financial
findings publish before optional bounded Optuna diagnostics; those diagnostics
have independent cancellation/retry and lower queue priority than calculations.
New compatible automatic findings retain aligned original/selected account curves.
Older artifacts and numerical engine/search identities remain unchanged.

Controlled Chrome acceptance covers CSV counts/dates/duplicate preview, opening
a draft without starting acquisition, automatic scope selection, preparation of
the unchanged original report, saving/reopening its named chosen setup and reuse
with the recorded minute holding rule. That walkthrough found and fixed an
intraday date conversion defect: setup date bounds now use exchange session
dates, while saved evidence and trading timestamps remain untouched. Narrow
Setup has no horizontal document overflow at a 390px viewport. These checks do
not certify the entire accessibility matrix or a new real-broker download.

Qualification includes 114 recovery/backend cases and 61 independent-diagnostics
cases in their scoped suites, a final 681-case research/native-layout frontend regression, and a
191-case follow-up covering the revised report/header/history path. A final
14-case backend rerun checks materialisation priority, progress and intraday
saved dates; eight save/report lifecycle cases include a late-response fence.
Seventy-seven independently reviewed UI cases additionally cover save/report
lifetime fences, reuse, comparisons and chart replay. These suite counts overlap
and are not an additive distinct-case total.
TypeScript, source lint and the production build pass. Native fd-audit includes
200 recovery reads and actual diagnostic timeout/cancellation process reaping.

Cached native stock-context preparation has also been profiled using 2,020
signals and 143 synthetic cached stocks. Repeating a common calendar per stock
issued 95,667 calendar SQL statements. A bounded shared preparation scope reduces
that to 669 and DuckDB opens from 143 to nine, retaining the exact same bundle
hash and issuing zero broker requests. Measured fresh/repeat durations improved
from 42.12/28.58s to 30.03/17.98s. These are isolated measurements, not a promise
about live broker latency; artifact/checkpoint persistence remains material.
The preparation seam passes 97 distinct targeted cases, including matching
artifact/receipt identities, original-calendar recovery, durable missing-window
verification and 100 measured scope exits with balanced connections and bounded
retained memory.

Normal-app activation from `c9db75be1565` preserves all 60 saved runs and their
artifact identities, existing account/Historify and configuration. The matching
interface is installed, the app/worker are ready, and all 172 installed source
and dependency compatibility checks pass. A rollback source/interface backup is
retained locally; no real broker download or trading operation was initiated.

Public preview.7 is unchanged. The development branch now joins public preview
history while retaining the previously reconciled OpenAlgo 2.0.2.7 tree and its
public installation/onboarding/extension support. The composed preview.8
Windows/Linux runtime and package qualification is recorded below; broader
human/a11y journey coverage remains future scope. A source push or local
activation is not a public ZIP release.

The initial package job stopped at the dependency audit on the
[braces advisory](https://github.com/advisories/GHSA-vfj7-8cjw-p6xm), reached
through the test-only Jest type chain. A scoped lock refresh selects `expect`
30.5.2 and removes that vulnerable chain; the subsequent npm audit reports zero
advisories. All 673 research frontend cases, TypeScript and build pass again.
No Python engine, installer or numerical source changes accompany this dependency
follow-up. Its package/fresh-install checks can run separately from the unchanged
runtime matrix; both receipts are required before public release.

The corrected package/fresh-install run
[38125956498](https://github.com/mamamiya7/openalgo-research/actions/runs/38125956498)
passes on Windows and Linux, including calculation, reinstall and restart. The
broader Linux run found 47 failures alongside 2,463 passes: older assertions
counted optional diagnostics as financial jobs, tried maintenance with queued
analysis, or treated a result artifact as a resumable checkpoint. Updated tests
complete real bounded diagnostic jobs and retain numerical artifact, concurrency,
export and backup identities; 192 affected workflow checks pass locally. Another
87 packaging, build-reuse and automatic-policy checks pass, with one expected
platform skip. Two
packaging fault injections now target the owned temporary-directory cleanup
boundary, preserving real read-only/long-path and scoped removal checks. An
unsupported-policy assertion now uses an actually unknown version rather than
the implemented v7. These are test-only corrections; public release still needs
the corrected full platform qualification. The running installed financial
runtime and frontend are unchanged by this follow-up.

Windows broad qualification exceeded the useful single-runner budget: only 36%
of the suite completed in 42 minutes. The same complete test inventory now runs
in four deterministic, non-overlapping Windows slices on separate runners, so
their databases and temporary files cannot collide. Linux retains one complete
suite. All slices include newly added test modules automatically; coverage and
invalid-slice admission pass eight workflow tests. Host migration/shutdown checks
run once per platform, and package/fresh-install checks retain their original
gates. This changes CI scheduling, not application execution or installation.

The corrected candidate's package and actual fresh-install/calculation/reinstall/
restart checks pass on Windows and Linux in run
[38128158644](https://github.com/mamamiya7/openalgo-research/actions/runs/38128158644).
Windows slices 0 and 1 also pass. Slice 3 exceeded the default 60-second test
limit while executing a complete real VectorBT/Optuna joint search; the same
bounded search completes locally in 55.02 seconds with all financial assertions
passing. That test now uses the existing heavy-search allowance of 300 seconds.
No application or search budget changes accompany this correction. A guarded
manual slice recheck preserves the remaining full-run evidence only when runtime,
dependency files and the complete test-module inventory match the qualified
candidate. It cannot independently qualify a package or either complete platform.

The final controlled keyboard walkthrough found and corrected focus return when
closing Save tested setup or New research with Escape. Legacy `view=results`
links now resolve the viewed job's kind before the latest result, preserving the
correct optimisation/backtest return destination. Keyboard/lifetime/alias
regressions, TypeScript, build and dependency audit pass. The existing reduced-
motion rule now belongs to the research layout and covers library dialogs too.
Invalid, timed and mixed CSV previews do not start a calculation or acquisition;
browser Back/reload retain the inspected study/trial context. Chosen setup and
report pages also avoid document overflow at 390px. Browser controls did not
expose actual 200% zoom or reduced-motion emulation, so these checks remain
targeted evidence rather than a complete accessibility certification.

Composed Windows runtime qualification now passes all four slices: 2,504 core
cases pass and 46 platform/optional cases skip, with the 173 host migration,
shutdown and chart-contract cases also passing. Slices 0-2 are recorded in
38128158644; the guarded corrected slice 3 passes in
[38129762477](https://github.com/mamamiya7/openalgo-research/actions/runs/38129762477).
The unchanged numerical source and complete module inventory are retained.
Linux completes with 2,516 passes, 33 skips and one packaging-test collision:
mocking the shared stdlib `time.sleep` also intercepted subprocess's POSIX wait
loop. The tests now replace only the packaging module's time binding; real
subprocess waits remain untouched. All 30 packaging cases and 32 workflow
qualification cases pass locally. A guarded follow-up runs those contracts on
both operating systems and the Linux post-core checks skipped by that failure;
it retains the original failed run as evidence and cannot qualify unrelated
source changes. This is test/CI-only work and requires no app restart.

Final qualification is complete for this increment. The installed final UI source
`bc68f2ce0` passes package, image dependency probes and actual Windows/Linux fresh
install, calculation, reinstall and restart in
[38130441366](https://github.com/mamamiya7/openalgo-research/actions/runs/38130441366).
The guarded unchanged-runtime follow-up
[38130930162](https://github.com/mamamiya7/openalgo-research/actions/runs/38130930162)
passes both operating systems' corrected package/workflow contracts, plus Linux
host migration/shutdown/chart checks, the production eventlet boundary, real
Nautilus fills/process cleanup and repeated core-to-side-runtime calculations.
Together with the complete core inventory and corrected Windows slice recorded
above, these receipts establish composed qualification; the original full run's
two failures remain visible rather than being relabelled as a successful run.
Later changes are test/CI/documentation only. All 60 saved runs and their artifacts
remain preserved, 172 installed compatibility checks pass, and the matching UI is
installed without restarting calculations. Public main and the preview.8 ZIP
remain separate publication steps; public preview.7 is unchanged.

## Automatic trade timing — 11 October 2026

`automatic-hypotheses-v7` integrates joint stock/market conditions, trailing and
registered entry/exit clocks within the existing 128-proposal/320-calculation
budget. New unconfigured VectorBT studies choose this scope; saved older recipes
and custom searches retain their identity. Daily inputs stay daily. Timed inputs
prepare one native Historify union and a fixed missing-price cohort, with period
purging across all scheduled maximum deadlines and causal gates at actual entry.
Findings, recorded Optuna analysis, trial inspection and replay retain the frozen
clock settings. See the [implementation contract](AUTOMATIC_TIMING_20261011.md).

Focused qualification passes 234 distinct backend cases, 173 frontend cases,
TypeScript, the production build and 161 source compatibility checks. The full
controlled native short-session study completed 128 proposals and 166
calculations, pausing at 102 committed trials and resuming after a process restart.
It retained the original settings when profitable clock candidates failed
stability checks. Exact replay matches its summary, ledger, equity and settings.
A saved 09:30 candidate reproduced its recorded summary and actual entry
timestamps, and its named setup retained those clocks. Regular-session
preparation/recovery also passed through the native worker. These are controlled
fixtures, not fresh broker-download or real-market performance acceptance.

Normal-app activation preserves all 60 saved runs, artifact identities and
configuration, reuses the existing account and Historify, and passes all 165
installed compatibility checks. Public preview.7 remains unchanged; draft PR6 still requires
public-main reconciliation and complete preview.8 Windows/Linux release checks.
Next dependencies are independent bounded diagnostics and aligned candidate
comparison curves, followed by broader asset qualification and native authoring
parity. Older checkpoints below retain their dated scope and activation counts.

## Shared timing price evidence — 11 October 2026

The next source increment implements bounded timing choices, one shared native
Historify price union and a fixed evidence cohort. Missing required candles
exclude the same opportunity across branches; intentional clock-rule filters
remain branch-specific. The opt-in preparation helper reuses native archive and
broker-history services with immutable, resumable acquisition checkpoints. It
adds no endpoint or automatic recipe and does not change ordinary v2–v6 runs.
See the [implementation and qualification contract](TIMING_UNION_20261011.md).

`automatic-hypotheses-v7` remains planned. Its next dependency is integration with
joint conditions/trailing search, causal context, bounded optimisation and the
full worker/findings/replay journey. The current normal application remains the
installed v6/timing-preflight build; this internal foundation has no new consumer
screen to activate. Public preview.7 and draft PR6's integration gate remain
unchanged.

## Native timing admission — 11 October 2026

The next development increment adds a bounded presentation-only timing receipt to
native preflight. Actual CSV timestamps and configured clocks/deadlines explain
the selected daily/minute interval; mixed portfolios retain each strategy’s
signal rule. Setup keeps the explanation collapsed under **Why these candles?**.
No new clock search or asset support is claimed. The calendar-aware diagnostic
uses recorded native NSE hours; setup previews retain pending calendar/coverage
status and do not initiate acquisition. See the
[contract and next search prerequisites](TIMING_ADMISSION_20261011.md).

The completed v6 upgrade and matching frontend are pushed on
`codex/native-research-refinement`; [draft integration PR6](https://github.com/mamamiya7/openalgo-research/pull/6)
records the divergent public-main ancestry. Public preview.7 remains unchanged. Normal-app activation preserves59 saved runs and configuration;162 installed compatibility checks pass. The actual2020-signal daily setup was checked in Chrome without starting a job.


## Automatic trailing selection — 11 October 2026

The next increment implements `automatic-hypotheses-v6`: new unconfigured VectorBT
optimisations jointly search trailing off or a positive distance, stock/market
conditions, targets, stops and the active holding limit. All32 families receive
off/low/high screening, followed by refinement within the unchanged128-proposal
and320-calculation bound. The original account risk, clocks, costs and exact dormant
trailing setting remain the separate reference. Saved v2–v5 scopes retain their
identity; Nautilus does not gain unsupported trailing or stock-condition execution.

The complete controlled native browser run passed:170 synthetic signals,128
proposals,118 distinct portfolios, pause at85 committed trials and resume to
finished findings. The selected enabled3.5% trailing state appears in report
Settings. Findings now show selected TP/SL/holding/trailing settings directly in
one compact line. Candidate inspection, exact-state replay, causal daily/minute
native ledgers, independent multi-strategy states, conditional recorded charts
and on/off selection through later/cost/stability checks pass focused regressions.
Frontend checks and the production build pass. These controlled fixtures are not
fresh broker-download or real-market performance acceptance.

See the [implementation and acceptance contract](AUTOMATIC_TRAILING_20261011.md).
Normal-app activation passed the idle-worker and saved-evidence checks: all58
saved runs, artifact identities and configuration are preserved, and all161
installed compatibility checks pass. Public preview.7 remains unchanged; broader asset/timing admission,
comparison curves, native authoring and background diagnostic execution remain
separate planned increments. Older checkpoints below describe their dated state.

**11 October development:** OpenAlgo 2.0.2.7 source is integrated at upstream `12e111465`. New, unconfigured VectorBT optimisations now choose stock-and-market research automatically; older saved recipes and custom ranges retain their identity. Research scopes are under Advanced research options. Preflight distinguishes automatic decisions, fixed financial assumptions, unsearched methods and pending checks. New CSV uploads reject explicitly unsupported exchanges/assets before native price acquisition. See [upstream notes](UPSTREAM_UPDATE_20261011.md) and the current human-flow audit checkpoint below. Public download remains preview.7; local activation is recorded separately.


**7 October implementation:** native Values with causal indicator-preserving replay, new bounded stock-and-market research, and source/package reconciliation. See [implementation contract](NATIVE_REFINEMENT_20261007.md). Public download remains preview.7; the new development version is preview.8.

**Local activation and package acceptance:** the normal app preserves its account, configuration and 58 saved runs;160 installed compatibility checks pass. The exact preview.8 ZIP also passes fresh Windows setup, native calculations, exact replay and reinstall/restart with identical saved exports. The full public runtime matrix and fresh preview.8 Linux acceptance remain separate gates. Qualified source is recorded on the local `codex/native-research-refinement` branch; original worktree changes are preserved.

## Local activation — 11 October 2026

The normal app is installed on the combined OpenAlgo2.0.2.7/Research preview.8 source. All160 installed compatibility checks pass;58 saved runs and configuration are preserved. The broad default applies to new, unconfigured optimisation requests; saved automatic and custom recipes keep their identity. Source checks, typed frontend build, focused UI/backend qualification and the current browser walk-through qualify this increment. The controlled browser run uses synthetic native-route inputs with the real VectorBT/Optuna worker; it is not a new live broker-download acceptance. A fresh broker download requires an active connected broker session. Automatic final checks now expose completed native calculations separately from proposal counts; the displayed limit is a ceiling, not an exact workload. Display-enabled and display-disabled runs retain identical results and checkpoints. Final report preparation is a separate visible stage. Native fANOVA importance is admitted only when every categorical axis has at most eight choices; broad hypothesis studies explain its absence and retain other native charts. This prevents optional analysis blocking a finished numerical recommendation. Existing saved reports remain unchanged. Preflight and submission also canonicalise exact registered entry rules after browser JSON number round trips, so a threshold represented as60 rather than60.0 does not lose its chosen rule; changed descriptors still fail validation. Saved report Settings and saved-setup View rules show the retained stock/market entry rule beside exit settings. The controlled browser journey completed automatic search, pause/resume, findings, separate later-period report, exact replay, Keep/Choose, replacement CSV upload and a reused fixed backtest. Public preview.7 and the wider Windows/Linux release gates remain separate.

## Planning checkpoint — 7 October 2026

The [native product refinement plan](DELIVERY_PLAN.md#native-product-refinement-plan--7-october-2026) owns the development order. The implementation contract above records the completed increment; remaining phases retain their own acceptance gates. Neither a local implementation nor an installation receipt constitutes a public release. Older dated sections below remain historical evidence.

Historical checkpoint: 25 September 2026. Published release at that checkpoint: **`0.1.0-preview.6`**, targeting OpenAlgo 2.0.2.5.

## Reusable entry conditions — 25 September 2026 (development)

The [integrated six-priority plan](DELIVERY_PLAN.md#current-execution-order--25-september-2026)
now owns the next delivery order. The separate-installation idea remains parked.
This first development increment implements the fixed-backtest part of priority 1;
it has not been installed in the normal app or published as a release.

An existing condition-test result now offers **Use these settings**. Its supported
trend or volatility rule becomes part of the strategy, appears in Settings and the
saved report, and can be removed explicitly. New conditioned VectorBT backtests
can be shortlisted, kept, chosen and reused with another CSV without dropping the
rule. Unconditioned settings keep their existing saved identities; legacy
exploratory reports retain their original evidence and promotion restrictions.

New runs prepare Nifty daily context, including the existing 160-session warmup,
through the native Historify/history path. Matching history is reused; interrupted
index preparation retains execution prices and its own committed observations.
Every entry uses the completed daily context available before that session opens,
including minute entries. Unknown conditions remain exclusions. Each candidate
runs the complete shared account; filtering does not edit an old trade ledger.
Exact replay verifies the original gate using frozen evidence, with no downloads.

Condition-aware optimization, automatic condition search, later-period validation
and Nautilus condition execution remain **pending** and are rejected explicitly.
They must not silently remove a saved rule. Next implement the priority 4 recovery
foundation and priority 2 search contract before broadening automatic research.

Scoped acceptance covers condition identity, legacy conversion, differently
conditioned strategies sharing cash, minute decision timing, native archive cold
and warm use, real acquisition-batch worker recovery, save/keep/choose/new-CSV reuse,
owner separation and backup/restore with offline replay. Frontend checks cover
rule preservation, explicit removal, unsupported actions, progress and focus;
the final focused run passed **33 backend tests** (17 new entry-condition cases
and 16 evaluation-basis cases) and **122 frontend tests**. The production UI build,
changed-file Ruff/Biome and whitespace checks pass. Earlier targeted benchmark,
market-condition, portfolio, reuse and legacy-condition checks also passed.
Browser acceptance passed **18 checks** using actual components at 1440 px and
390 px with controlled API fixtures; initial focus on the noninteractive drawer
heading has an additional component regression. These are isolated checks, not live-broker,
full-app, cross-host release or predictive-performance acceptance.

Resource review: this increment uses the existing context-managed native archive
and artifact store; it adds no clients, executors or process-wide caches. Native
cold/warm/retry checks assert all opened archive connections close. Retained gate
membership grows with admitted signals, not signals times strategies. Static
review found no new resource-release path; no long-running RSS/handle soak was run.

## Chartink entry and extension onboarding — 17 September 2026

The Research library and empty setup now offer **Import from Chartink**, with a
compact guide to install the Chrome connector, copy the current OpenAlgo origin,
and send a scanner's official historical CSV into a named saved experiment.
Opening the guide does not create an experiment or start calculations. The existing
CSV and saved-source workflows remain available. Clipboard denial keeps the address
selectable; dialog focus returns to its opener.

Extension **0.1.2** has a separate versioned download and clearer popup next steps.
It supports Research preview.5 and newer; preview.6 includes the in-app guide.
Chrome Web Store submission remains pending. Installation still uses Developer
mode and **Load unpacked**. No broker credentials or extension permissions are added.

See [extension installation](../../extensions/chartink/README.md) and
[preview.6 release notes](releases/0.1.0-preview.6.md). Release compatibility and
fresh Windows/Linux installation are checked by the distribution workflow.

## Guided installation and preview.5 package — 16 September 2026

The preview.5 package includes the current research application and prebuilt UI,
including saved-trade charts, plus **Setup.cmd** and **Start.cmd** for Windows x64
and equivalent Linux x86_64 scripts. Setup installs private Python 3.12 and frozen
dependencies, verifies release files, creates unique configuration only when
absent, applies native migrations and starts the app and research worker together.
Users choose their broker and finish account/credential setup in the native UI.
The Connect Broker screen offers a focused **Add broker credentials** dialog
before broker OAuth. It accepts a fresh, verified account login (including any
required TOTP), with a 30-minute setup window. This route-local permission does
not authenticate trading or unlock network configuration. Connected sessions
retain their existing validation. Saving keys prompts a launcher restart.

The local launcher waits for both services, refuses duplicate/occupied ports,
binds locally with debug disabled, rotates logs, checkpoints the worker on stop
and reaps owned processes. Windows Job Object ownership also covers abrupt
console closure. Configuration and populated databases remain private.

Optimization cancellation checks retain immediate lease fencing while heartbeat
writes happen once per monitor interval, eliminating repeated writes on every
candle. First-run broker validation admits empty keys so the native credentials
page is reachable; malformed supplied keys are still rejected.

See [release notes](releases/0.1.0-preview.5.md) and [installation](RUNTIME.md).
Local Windows regression validation passed **1,658 tests with 49 skips**; the
final targeted installer/launcher/package checks passed **99 with one skip**.
The compatibility workflow now also installs the exact packaged ZIP on fresh
Windows and Linux runners and exercises account creation, native archive reuse,
real VectorBT/Optuna calculations, exact replay, reinstall and restart. Its
redacted receipts are retained with the workflow artifacts.

A private install on the maintainer's existing Windows host downloaded the
runtime and dependencies; Windows Application Control rejected uv's generated
Python launcher. Setup reports this restriction and leaves security policy
unchanged. The public runner checks cover ordinary clean Windows/Linux
installation, not every organization's application-control policy.

Historical preview.4 entries below describe the evidence available at those
milestones; preview.5 supersedes that package.

## Saved trade charts — development implementation, 16 September 2026

Completed native portfolio reports now offer **Trades → View on chart**, using
the shared OpenAlgo chart with exact frozen candles and recorded entry/exit
markers. Visual indicators and bounded bar replay stay within the loaded report
section; earlier/later periods and original ledger-row identities are preserved.
No broker/archive read, recalculation or evidence write occurs. Drawings remain
temporary and are cleared on replay. Long trades expose explicit candle sections.

[The saved chart contract](SAVED_TRADE_CHARTS.md) records daily/minute timestamp
mapping, missing-data behavior, OHLC execution limits and section warmup limits.
Forty-one unique backend and 133 unique frontend checks pass, along with
TypeScript and the production build. Native browser acceptance verifies daily
and minute markers, EMA/RSI, replay movement and future-information hiding,
settings and close/focus restoration, with zero console errors and unchanged
artifact hashes. The chart dialog fits desktop and 390 px viewports; broader
host-page overflow remains. Long section paging has automated coverage.
Installed in the normal application on 16 September: 57 saved jobs and existing
account/settings are preserved, with source/assets updated and no dependency or
schema migration. This increment is included in the current source; the published
preview.4 ZIP remains unchanged. Historify navigation and causal
indicator admission to automatic research remain separate planned work.

## OpenAlgo host update — 16 September 2026

Development source now integrates OpenAlgo **2.0.2.5** through upstream commit
`d858c2384cbd6a9bdb09d0fb42c1a08b46c48c29`, including the post-release chart
updates. The Python SDK is 2.0.5 and `openalgo-charts` is 2.3.2. Research engine
versions and immutable saved-result contracts remain unchanged. The published
preview ZIP above remains the older release; the current source manifest records
the new host baseline.

The combined frontend builds and all 2,653 frontend tests pass. Another 485
targeted upstream checks cover migrations, agent/voice, shutdown, chart data and
broker corrections. The normal Windows installation now runs this source with
updated locked Python/frontend dependencies. All 57 saved research jobs and their
metadata fingerprints are preserved, along with existing account/mode/settings
and the local market-status guard. The three native agent migrations are
idempotent against the populated normal database; a rollback backup remains in
that installation. The app, existing login and research worker are verified
online. Agent/voice setup remains optional.

The distribution workflow records the full research, Linux/eventlet/Nautilus and
container acceptance for each published commit. It now also exercises native
upgrade migrations and shared chart contracts. Local browser acceptance here
covers the existing login page and rebuilt assets; no real broker trade or
agent-provider request was made to validate an upgrade.

The [upstream inventory and reuse plan](UPSTREAM_UPDATE_20260916.md) covers all
157 upstream commits. First feature reuse is now implemented in development as
the [saved trade chart](SAVED_TRADE_CHARTS.md), fed by frozen report prices, with
trade markers, visual indicators and bar replay; native browser acceptance passes.
Native Historify inspection follows; Python indicator
admission to automatic research needs its own causal calculation contract.


## Benchmark, market conditions and condition tests — 16 September 2026

The installed update combines the saved Nifty benchmark, historical market-condition
analysis and **Test condition** in one native research journey. In a saved
VectorBT report, Performance offers the two analyses. A known trend or volatility
cohort can launch an exploratory backtest on the same saved prices and period.
The bounded worker applies the condition before entry to every original signal
of the chosen strategy and reruns the complete shared cash account. Existing
price exclusions remain; unavailable conditions exclude entries. Other strategies
keep their original rules. The new report compares return, drawdown and closed
trades with the saved original, with entry counts under details.

The test is saved under the same research experiment with pinned inputs,
condition recipe and analysis. Exact replay retains the condition without another
download. Condition tests are explicitly exploratory: selecting a condition from
a viewed report is not untouched validation. Setup restore, copying to an
optimizer and shortlist promotion are blocked until those contracts can retain
entry conditions. Original reports and automatic trade-management rankings remain
unchanged. The next dependency is bounded condition search with a frozen choice
and genuinely untouched evaluation, followed by optional shadow monitoring.

The normal app received 28 runtime source files and a production interface built
against its own dependencies. All 57 saved runs and research metadata fingerprints
are unchanged; account, broker/history code and local customizations are preserved.
The app and bounded worker are online. The native worker, owner/archive admission,
atomic library linking, causal gate, backup/restore and exact replay checks pass.
Controlled browser acceptance covered the condition comparison, reload and 390 px
light/dark layouts: two history windows prepared context, and neither condition
replay nor reload downloaded again. Original report/export remained unchanged.
This fixture uses controlled prices, not real broker or investment validation.

Release receipts live in the ignored workspace. The distribution compatibility
workflow checks Windows, Linux and packaging for the published commit. The Windows
automatic-journey timeout correction preserves all 50 proposals and assertions.

## Historical market conditions — implemented 12 September 2026

**Included in the 16 September update described above.** A saved tear sheet offers
**Analyze market conditions**, with separate historical trend/volatility strips,
per-strategy entry cohorts and a conservative saved-sample finding. It acquires
160 preceding daily Nifty sessions through native Historify/history and freezes
the calendar, recipe, source prices and receipts independently of the original
backtest and benchmark. Completed reports reopen and survive backup/restore
without another acquisition. Incomplete or conflicting classifications remain
visible as partial coverage; known dimensions remain useful.

The classifier uses 150 completed closes and 90 strictly prior feature
observations. Native SMA20/60, momentum, efficiency, realized volatility and
drawdown describe market context; they do not forecast a crisis. Trade cohorts
use prices available before entry and report net trade returns, not simulated
filtered portfolio returns. Distinct entry dates govern sample checks. Earlier
and published later periods remain separate, and reserved unpublished final
periods are not acquired for this analysis.

The full requested direction and delivery gates are in
[REGIME_RESEARCH_PLAN.md](REGIME_RESEARCH_PLAN.md): actual conditional native
replay is now implemented, followed next by bounded Optuna condition search and untouched
validation, then separately gated shadow monitoring and risk controls. This
increment does not resize positions, place orders, start a schedule or alter
automatic optimization rankings.

Validation: **84 backend checks** pass across causal features, trade attribution,
native saved-context acquisition/retry, prior benchmark/analysis, storage,
report contracts and worker shutdown. This includes a restored partial download
that preserves 300 committed candles and their receipts despite a changed archive.
The report frontend passes **182 unique checks across targeted runs**, TypeScript, lint and production
build; **122 source compatibility checks** pass. Fixtures use deterministic broker
responses with the native worker and Historify, not real market acceptance.

## Benchmark and warmup foundation — implemented 12 September 2026

**Included in the 16 September update described above.** A saved report now
offers **Add Nifty 50 benchmark** in Performance. This explicit action prepares
daily index prices through native Historify/history, freezes separate evidence
and adds a saved comparison. Opening a report does not download a benchmark.
The comparison shows matching dates, returns and relative statistics; incomplete
coverage is labelled, and an unsuccessful preparation keeps the existing report
readable. Pinned and archived reports remain read-only.

The underlying auxiliary-series contract also supports bounded daily stock
warmup with recorded session-close availability. It does not add indicators to
the automatic search yet. Execution prices, original report statistics, saved
results and Optuna rankings are preserved. The next dependency is causal feature
calculation and conditional search, followed by the broader reliability checks
in [the automatic research plan](AUTOMATED_RESEARCH_PLAN.md#benchmark-and-warmup-foundation--12-september-2026).

The complete frontend suite passes **1,941 checks across 114 suites**;
TypeScript, production build and scoped lint pass. The preceding Windows CI
failure was a 180-second test timeout during a progressing 50-proposal native
journey. Its Windows test allowance is now 600 seconds; the actual proposal
count, persistence and assertions remain unchanged. The three native journey
checks pass locally. Controlled Chrome acceptance exercised the explicit action,
135 matched sessions, all eight comparison statistics, refresh without another
history request and unchanged original report/export. Desktop and 390 px layouts
were reviewed in light/dark themes without browser errors. Native acquisition,
math/calendar, saved-overlay and worker regressions pass; exact sets are in
[the delivery receipt](DELIVERY_PLAN.md#benchmark-and-warmup-foundation--12-september-2026).
The fixture used deterministic history responses and was stopped after verification;
no live broker acceptance or new automatic benchmark ranking is claimed.

## Automatic trade-management research — installed 12 September 2026

The substantive first automatic mode is installed in the normal app. **Optimize
→ Automatic → Research settings** resolves supported exit/holding ranges, freezes
the source/price/settings recipe, runs real Optuna and native portfolio simulations,
checks up to three candidates on two later development windows and at higher costs,
then evaluates the fixed choice on the final period. It can retain the unchanged
baseline or report insufficient evidence. Trial count, actual simulation count and
final-period comparison are distinct. Progress survives native Pause/Resume.

This is automatic **trade management**, not indicator/regime discovery. The recipe
uses 50 proposals and at most 70 simulations, fixed capital/sizing/cost assumptions,
100 or more exchange sessions and maximum-horizon purging. The final choice is
committed before final-period outcomes are evaluated; the last period never
re-ranks the candidates. An exact backtest connects the choice to the existing
shortlist/decision journey without inventing a baseline trial. Details and the
remaining boundaries are in [the automatic research plan](AUTOMATED_RESEARCH_PLAN.md#first-executable-mode--12-september-2026).

The update applied 19 runtime source files and the production interface built
against the installation's frontend dependencies. All 57 saved runs and research
metadata fingerprints are unchanged; the account, broker/history code, configuration
and local UI customizations are preserved. No schema migration was needed. The
worker, served automatic-mode assets and authentication/CSRF gates are verified.
This installation check did not launch a new broker calculation.

The implementation passes **261 distinct backend checks**, **517 frontend checks
across 43 suites**, **119 compatibility gates**, TypeScript, production build and
scoped lint. Exact native replay and the saved decision/shortlist bridge were
exercised on deterministic prices. A separate 59-check continuation/activity/native
automatic regression passes, overlapping those checks. It repairs the six stale
test-contract failures from the preceding GitHub run without changing production
calculations; remote CI must validate this new source checkpoint. Source publication is being prepared; the
versioned preview ZIP remains **preview.4**. Older receipts below describe the
preceding increments. Broader consumer/broker acceptance remains open.

## Study continuation foundation — installed 12 September 2026

The first D2 dependency for automatic research is implemented: **Add trials** on
a completed library study creates a linked saved continuation. It restores the
exact sampler history and frozen prices, evaluates only new configurations, and
preserves the previous result, setup, reservation and current draft. Scientific
search identity is now separate from proposal budget. Old compatible checkpoints
remain usable; interrupted children resume from their own durable work.

The progress interface has subtle cyan/violet stage accents and motion tied to
real activity, with reduced-motion styles. The compact continuation dialog shows
existing and total trials, retains exact retry requests, and supports keyboard
and mobile use. A continued study links back to its previous study.

This is a completed-study continuation slice, not the full D2/automatic mode.
Partial-result publication, benchmark
and indicator warmup, causal conditions and the broader automatic protocol
remain pending. Existing scalar ranking is unchanged. A continuation never makes
previously used later data unseen. See the [implementation receipt](DELIVERY_PLAN.md#study-continuation-foundation--12-september-2026).
This increment is installed in the normal application. All 57 saved runs and
research metadata are unchanged; account settings, broker/history adapters and
local interface customizations are preserved. The worker and new served assets
are verified. Source publication is recorded in the local installation receipt.

## Cooperative study pause — installed 12 September 2026

Optimization now offers **Pause** once its calculation inputs are saved. It finishes
the current proposal, commits its checkpoint and acknowledges **Study paused**.
**Resume run** restores the exact study; completed proposals are not evaluated
again. Paused studies stay saved across worker restarts and backup/restore and
remain accessible from the research library. Pause/Resume preserve the original
return route and ignore stale client responses after account/navigation changes.

Preparation and old combined train/test studies do not offer Pause. A failing
calculation, publication failure or lost worker keeps its existing recovery behavior;
Pause never invents a completed report. The broader D2 protocol and partial results
remain pending. See the [implementation receipt](DELIVERY_PLAN.md#cooperative-study-pause--12-september-2026).

The normal application now serves this update with its existing account and all
57 saved runs unchanged. Fifteen runtime files and the production interface were
installed; only the new status handling was merged into the locally customized
legacy scanner page. **319 backend checks** pass (ten POSIX-only skips on Windows),
**506 frontend checks across 42 suites** pass, and **117 compatibility gates** pass.
The controlled browser journey extended six trials to twenty, paused at eleven,
reopened the same saved study and resumed to 20/20 with distinct paused/completed
activity records. No new broker calculation was started in the normal app.

## Latest native installation — 12 September 2026

The A1–A4, B1–B3, C1/manual-CSV C2 and C3 increments below are now installed in
the existing OpenAlgo application. The update applied 51 runtime source files
and a production interface built against the installation's existing frontend.
Existing research records, account configuration, broker/history code and UI
customizations were preserved. The worker is online, new metadata tables are
empty, authentication/CSRF gates respond correctly and the served assets match
the installation manifest. See the [installation receipt](DELIVERY_PLAN.md#native-installation-and-publication-checkpoint--12-september-2026).

The implemented runtime matches its 211-check frontend/controlled-browser
acceptance. A subsequent packaging guard registers six new required modules;
38 distribution/package checks pass, with one Windows symlink-privilege skip,
and all 116 structural compatibility checks pass. The GitHub frontend workflow now
includes the seven new suites; its exact command passes **461 checks in 40 suites**
locally, overlapping the earlier 211-check set. This is a populated-installation
smoke check, not a fresh broker calculation or complete release acceptance.
The versioned preview ZIP remains preview.4; this update is a newer source
checkpoint. The automatic indicator/regime mode remains the proposal below.

## One-click research requested and specified

The [automatic research contract](AUTOMATED_RESEARCH_PLAN.md) records the new
requested outcome: one click tests bounded trading rules and causal market/stock
conditions, checks chronology and robustness, and returns supported findings or
no reliable improvement. This is a proposal following specialist/code review;
no automatic indicator/regime mode was implemented in this planning step. Current
Optimize remains numeric execution/sizing search. Required recovery, benchmark,
warmup, evaluation and conditional-search work maps to existing D/M4b/M5 packages
in DELIVERY_PLAN. No runtime, broker calculation or deployment changed.

## Chosen setup and repeat-use implemented

The [chosen setup increment](DELIVERY_PLAN.md#chosen-setup-and-explicit-reuse-receipt--12-september-2026)
completes C1 and the manual CSV branch of C2 in the worktree. A retained candidate
can become a named chosen setup on Overview. Use its exact rules with explicitly
reviewed new CSVs, refine a new search, or replay its original evidence separately.
Previous drafts become saved versions; choices, reasons and exact reports remain
linked. New input dates, intervals and reserved periods use native preflight.

**211 integrated frontend checks**, production build, type checks and scoped lint
pass. Native chosen/library/storage checks, explicit daily/minute reuse, retries,
revision conflicts, populated restore and the controlled browser journey are
recorded in the receipt. No new broker acquisition was used for those calculations.

This increment's initial checks used the development checkout; its subsequent
normal-app installation is recorded above. Next are chosen-setup inheritance for related Chartink captures,
data recovery and durable study continuation; D–F and release/all-asset acceptance
remain pending. The published checkpoint below still describes the earlier runtime.

## Connected trader review implemented

The next [execution-worklist increment](DELIVERY_PLAN.md#connected-review-implementation-receipt--12-september-2026)
is implemented in the worktree: A4 matching baselines, B1–B3 exact candidate
validation/direct decisions, and C3 navigation around five primary destinations.
You can review and test the original reserved period, reopen its saved result,
return to the exact chosen trial, and Keep/Reject/Revisit directly from a report.
The matching-baseline recipe preserves original rules and recalculates on the
study's frozen eligible signals and timeline before offering a fair comparison.

Displayed result/analysis identities are checked before decision save and again
before committing; newer unseen analysis cannot silently become the decision's
evidence. Existing comparison decisions, accepted retries and old exports remain
usable. Native worker calculations, source/account fences, populated backup/restore
and controlled browser journeys are checked; **175 integrated frontend checks** pass.
The delivery receipt records the exact verification scope and limitations.

This increment's initial checks used the development checkout; it is now included
in the installation recorded above. C1 and manual CSV repeat-use follow it; operations, investigation,
benchmark, portable output and exact-release/all-asset acceptance remain pending.

## Trader-audit foundation implemented

The [A–F execution worklist](DELIVERY_PLAN.md#execution-worklist--foundation-first)
now records all audit recommendations with dependencies and acceptance gates.
The first A1–A3 increment is implemented and checked in this worktree: distinct
baseline/study/candidate/later-test/replay identities, recorded result dates,
return navigation that retains the study view and table position, compact
signal-date/candle previews and trading rules, inherited new-idea names, and
removal of the 15 proven account-summary aliases from metric choices. A recent
resumable stopped run takes precedence over an older completed result on Overview.

The preview uses existing native preflight, including its signal-date partition;
it does not acquire prices. Tested result dates use the recorded evaluation
timeline, which can extend beyond the final signal to finish holding periods.
Legacy list entries with unknown tested dates show signal dates explicitly.
Original values, exports, research records and broker adapters are preserved.

Controlled native browser checks covered daily-to-minute preview changes,
named idea creation, saved rules, distinct result lists, plot/trial report return,
shortlist return, custom metric columns and a 390 px setup. The integrated
frontend suite passed **117 checks**, with **18 library checks rerun** after the
last naming correction; those counts overlap. Backend identity/library checks
passed **51**, with broader worker/candidate/period regressions recorded in the
[foundation receipt](DELIVERY_PLAN.md#foundation-implementation-receipt--12-september-2026).
Type checking, scoped lint and the production frontend build passed.

This increment is now included in the installation recorded above. Its original
acceptance did not complete A4–F or establish broker, all-asset or exact-release
acceptance. A4/B followed as recorded above. Older installed checkpoints below
describe the corresponding earlier accepted runtime.

## Latest trader audit and next priority

The [12 September pro-trader audit](PRO_TRADER_AUDIT.md) and its
[26-screen walkthrough](pro-trader-audit.html) distinguish fresh controlled UI
observations from code-only or untested journeys across J01–J34. The installed
runtime checkpoint `52ee878` was verified against its 11 installed source hashes,
healthy web/worker and 57 retained jobs; it already matched `origin/main` when
this audit began. No additional runtime feature or broker calculation was deployed
as part of the audit.

The [revised execution order](DELIVERY_PLAN.md#10-trader-audit-priorities--12-september-2026)
starts with canonical result/period identity, understandable rules and forward/back
navigation; then exact chosen-candidate validation and direct single-result
decisions; then chosen reusable setup and repeat-use. Lifecycle, investigation,
native benchmark, portable handoff and exact-release acceptance follow their
dependencies. Existing engine/report/study/shortlist/decision work remains credited.
The audit and proposed UI structure are not shipped product changes or claims of
fresh broker, extension, multi-asset or unaided-user acceptance.

## Current development increment

The [consolidated backlog and delivery sequence](DELIVERY_PLAN.md#9-execution-order-and-completion-reporting)
reconciles all 34 journey entries with the library, progress, Chartink and analytics
increments. It separates the next report/study work, first complete cash-equity
release, professional research depth, asset admission and optional connectors.
The first dependency-ordered implementation is now in the worktree: stable
report/configuration/period identities; an optional **Reserve a later period**
setting for baseline or search; explicit frozen-input evaluation linked back to
the chosen study/trial; a continuous Report page; and version-2 risk analytics.
Reserved dates are frozen before price acquisition. The initial run evaluates
only the selection period; later evaluation is an explicit new linked run.
Replay and another replay retain the original candidate identity. Original
summary/objective/export evidence is preserved.

The new Report places performance and underwater charts beside grouped statistics,
then consistency, rolling risk, drawdown episodes and trade/capital sections.
Lower charts mount near the viewport. Advanced statistics remain collapsed.
Daily return quantiles and 21/63/126-session Sharpe, volatility and Sortino use
complete account observations. Analysis v2 deliberately treats a nonpositive
previous account equity as an undefined percentage return, rather than silently
dropping that observation; original summary/ranking values do not change.
Older analysis remains readable and has an explicit **Update report** action.

The next report slice is now implemented: **Customize** saves headline/side
statistics, view/log scale, rolling window and expanded sections with the account.
Stale tabs cannot overwrite newer preferences. Month cells and drawdown rows open
saved-window charts and actual trades in a dialog; Settings also opens in place.
New evaluations record their exact ordered signals, admitted cohort, timestamps,
prices, calendar and instrument basis, with capital/cost/engine context kept
separate. This supports future fair comparison; an old result without that
descriptor remains unverified. No saved financial values are rewritten.

Verification includes real VectorBT/Optuna calculations with controlled frozen
prices, reserved baseline and candidate evaluation without another acquisition,
old-analysis upgrade, populated library backup/restore and release inventory
checks. Frontend interaction tests, TypeScript, scoped lint and production build
passed. Chromium checks covered light/dark desktop, 390px mobile, chart expansion,
focus restoration, rolling-window changes and trial settings; no page exceptions
or horizontal page overflow were observed. See the exact
[first receipt](REPORT_EXPERIENCE_PLAN.md#11-first-implementation-receipt--11-september-2026)
and [next-slice receipt and remaining work](REPORT_EXPERIENCE_PLAN.md#12-preferences-investigation-and-evaluation-basis--11-september-2026).
The latest slice passed 74 frontend checks, 41 preference API/storage checks,
22 focused evaluation-basis/contract checks and 7 existing period regressions.
Distribution/package checks passed 38 with one environment skip. A fresh-browser
test verified preferences, inline and expanded heatmap investigation, settings
and drawdown focus restoration, mobile layout and unchanged original export.
The report increments were installed into the existing app on 11 September,
after confirming zero active calculations. The existing supervisor restarted
the app and worker; all 56 prior research job records and all pre-existing
research-table fingerprints were preserved. Configuration, broker adapters and
local frontend customizations stayed unchanged. The new report build is served,
the preference table exists, authentication is enforced and the worker is online.
Automated Chrome interaction stopped because the browser address could not be
reliably identified; no fresh signed-in click-through is claimed. Optional
Nautilus acceptance and a versioned release of these increments remain pending.

The next R4 slice is now implemented and observed in the controlled browser:
**Study Overview / Parameters / Trials / Activity**, linked native observations,
sortable scalar columns, distinct portfolios versus actual proposals, and exact
candidate reports. The best report opens immediately; other candidates prepare
once from retained prices/settings through the bounded worker. Original summaries,
native statistics and evaluation basis are checked before publication of a child
report. Study exports and ranking do not change. Reports are library-linked and
survive restart/backup. Candidate admission/resume respects archive state.
Study section, table scope/sort/page, chosen parameters and selected trial return
with the user; the best report has its own URL state and browser-history entry.
Library job refresh preserves unsaved setup edits and conflict state.
See [the R4 receipt and precise limits](REPORT_EXPERIENCE_PLAN.md#14-connected-study-and-exact-candidate-reports--12-september-2026).

The next R4 slice now records durable **trial activity** separately from scientific
checkpoints. New executions retain actual proposed settings, outcomes, failures,
cancellations and interruptions. Recovery preserves the prior attempt; replayed
proposals do not appear as fresh calculations. A worker lost without a recorded
finish retains an unknown end time. The Activity view has bounded pages, attempt
filtering and in-place settings; active or failed runs open it on demand. Original
result exports, scores and seeded recovery remain unchanged. Native failure/resume,
storage recovery and controlled desktop/mobile browser checks passed; see
[the activity receipt](REPORT_EXPERIENCE_PLAN.md#16-durable-study-activity--12-september-2026).
The first R5 slice now adds a saved **Shortlist** to each experiment. Save an actual
study trial or fixed backtest, rename it, add a note and return to its exact settings
and report. Native metadata preserves its original result/configuration/period and
first saved proposal; duplicate saves reuse the same candidate. A full-period
baseline stays distinct from a selection-period trial. Saving does not calculate,
download, change the winning trial or invalidate the setup draft. Report preparation
remains explicit. Archive viewing, bounded pages, stale-edit protection and
backup/restore are covered. See the [shortlist receipt](REPORT_EXPERIENCE_PLAN.md#17-exact-saved-shortlists--12-september-2026)
for 90 backend and 77 frontend checks and the controlled native desktop/mobile journey.
The activity and shortlist slices were installed into the existing app on
12 September: 21 runtime files and the native frontend build, with all 57 saved
jobs and every pre-existing research-table fingerprint preserved. The three new
activity/shortlist tables start empty, the worker is online, and authentication
and CSRF checks passed. Configuration, broker/history data and local UI
customizations remain intact. See the [installation receipt](REPORT_EXPERIENCE_PLAN.md#18-activity-and-shortlist-installation--12-september-2026).

The next R5 slice now adds **Comparisons**: choose two to four ready shortlisted
reports and a reference, save the group, inspect its original statistics and open
each exact report. Matching test conditions enable original return curves and
differences; mismatches remain inspection-only. Saved membership and report/analysis
versions survive later bookmark changes and analysis updates. Name/note revisions,
archive, retries and backup retention are covered. The native browser journey
created no new calculation and preserved the original export; see the
[comparison receipt](REPORT_EXPERIENCE_PLAN.md#19-saved-fair-comparisons--12-september-2026).
It was then installed into the existing app on 12 September: 22 runtime files,
the main-compatible frontend build and one empty additive comparison table.
All 57 prior jobs and research-table fingerprints were preserved; current assets,
worker heartbeat, native authentication and CSRF checks passed. Configuration,
broker/history data and local UI customizations remain intact.

The next R5 slice adds **Decisions**: Keep, Reject or Revisit an exact comparison
member, attach its existing verified later result, add a reason and reopen every
revision with its original reports. Explicit report openings and recorded period
use are distinguished from unknown earlier viewing. Native retries, archive and
backup preserve this history. The controlled four-job browser journey created no
new calculations and preserved original financial evidence. See the
[decision receipt and limits](REPORT_EXPERIENCE_PLAN.md#20-saved-decisions-and-evidence-use--12-september-2026).
The decision increment is installed in the normal app: 11 runtime files and its
matching interface, four additive tables, current worker/assets and native
authentication/CSRF. All 57 saved jobs and prior metadata fingerprints were
preserved, with configuration, broker/history and local customizations unchanged.

**Next work:** comparison-to-validation launch using the canonical original
study/configuration and frozen reservation, then the chosen immutable setup link.
Ordinary report-wide opening history and independent-period work remain distinct
follow-ons. R3 independently frozen benchmark evidence can proceed separately.
Full reference-field mapping, real optional Nautilus acceptance and broader
normal-account journey acceptance remain open.
The [report experience specification](REPORT_EXPERIENCE_PLAN.md)
defines a continuous tear sheet, connected Optuna study dashboard, candidate reports,
benchmark comparison, shortlist and saved validation/decisions. It records exact
page contents, score/count semantics, data ownership and R0–R6 acceptance. The
optional QuantStats connector is pinned there as **QS-01**, to evaluate before
choosing the final report export implementation. R0–R2 have the bounded
implementation receipts above; they are not claimed fully accepted. R4's connected
study/candidate and durable-activity slices, and R5 shortlists/comparisons/decisions, are
journey-observed on controlled data; broader acceptance and the full R3/R5/R6
packages remain open. On 12 September,
the authorized 20-file study update was
built against and installed into the existing app. All 57 saved jobs and every
pre-existing research-table fingerprint were preserved; the candidate table was
added, the app/worker restarted, the current bundle is served, and native login/
CSRF protection was verified. Configuration and local UI customizations remain
unchanged. This is installation smoke acceptance alongside the controlled browser
journey, not a new normal-account calculation. Source publication includes the
complete prebuilt UI; the packaged release remains preview.4.

The full [tear-sheet increment](TEARSHEET_PLAN.md) is implemented: 121 VectorBT
and 88 Nautilus catalog entries, extended scalar metrics saved per distinct new
trial, native Optuna plots, and frozen
OHLC charts with recorded fills. Metric definitions distinguish daily marked
account returns from native closed-position returns. Unsupported benchmarks and
undefined samples retain explicit nulls. Older studies can prepare separate
versioned analysis artifacts without broker downloads or changes to the original
result. Its former Summary/Tear sheet views are now combined in Report in this
worktree. Native testing and installation are recorded in the plan's acceptance
section; this increment has not been published as a versioned public release.

Optimization results open each trial's settings in a dialog and offer a
compact **Columns** chooser. Win rate and profit factor join the default table;
the chooser exposes the 15 saved summary fields and separate objective score
where present. Preferences stay account-scoped in this browser, table headers
remain visible while scrolling, and trial pagination survives result-tab changes.
Existing studies can still use their original fields immediately; see the
[metric inventory](TRIAL_RESULTS.md). The preceding table-only increment passed 42 component/journey checks,
6 library checks, TypeScript, scoped Biome and the native production build passed.
The three frontend files were installed into the user's normal application on
11 September without restarting its app or worker. Chrome checks on the existing
saved study confirmed the actual metrics, column persistence and settings-dialog
focus restoration. Original results, backend calculations and data were unchanged.

Chrome connector **0.1.1** now has an original logo, Chrome icons, popup Privacy/Help
links, a bundled policy, license/notices and a reproducible Web Store ZIP with its
manifest at the root. Optional HTTP access is limited to loopback; remote hosts
require HTTPS. Verification: 26 extension checks and 6 package checks passed;
one private-export fixture check was skipped. Artwork was visually inspected.
The user reports the unpacked extension is working; the new 0.1.1 build still
needs a fresh-profile manual check and real store screenshots. The
[publishing guide](CHROME_EXTENSION_PUBLISHING.md) includes store copy, data
disclosures and the specific Chartink export-terms question. No publisher account,
public source release or Web Store submission was created in this preparation.
A compatible versioned app release with import protocol 1 remains necessary.
The extension source, policy and preparation documents accompany the current
source update; this does not submit the extension to the Chrome Web Store.

The first [Chartink connector](../../extensions/chartink/README.md) increment is
implemented in this worktree: scoped Chrome pairing/capture, native authenticated
import, a saved named experiment, original CSV/source evidence, duplicate-safe
retry, related experiments for changed history, and suggested optimization ranges.
Real VectorBT/Optuna integration passed using isolated native daily Historify data;
the audited official export also opens in the native setup with its 365 signals
and 111 symbols. On 11 September, the matching source and a frontend built against
the existing installation were installed into the user's normal app, followed by
a verified restart. Existing research records, configuration and customizations
were preserved, and the worker returned online. Chrome's browser security policy blocked
automated extension installation, so the installed-extension click-through remains
a manual acceptance step. The full [journey](CHARTINK_JOURNEY.md) is still broader
than this increment; presets, rich study exploration, shortlists and saved
comparisons are not claimed complete.

The native Research library, server-saved experiment drafts, setup versions,
revision conflict recovery, archive/restore and result-to-setup/study/replay
transitions are implemented in the development worktree. The integrated browser
journey passed with actual VectorBT/Optuna calculations and controlled native
Historify prices. The increment was installed into the user's existing instance
for native testing on 10 September; it is included in the development source and
has not yet been packaged as a new versioned release.
Native testing exposed a price-download deadline failure before optimization.
Automatic download continuation and compact animated stage/counter reporting
are now implemented, specified in [run progress](RUN_PROGRESS.md). The progress
increment passed controlled browser acceptance and was installed into the user's
normal app on 10 September. Existing configuration and saved runs were preserved;
no active job was interrupted. The latest packaged release remains `0.1.0-preview.4`.
On 11 September, progress was refined to show accepted signal dates, the exact
unique candle requirement before archive checks finish, and a compact holding-window
explanation. It was installed and checked on the active native run without a
restart; no data acquisition or calculation behavior changed.
Daily price preparation now groups bounded archive reads and nearby missing
requests, initializes Historify once per acquisition scope and reduces repeated
artifact storage scans. Tests preserve required prices, cached candles, minute
behavior, cancellation and old checkpoint recovery. Controlled local acquisition
timing improved from 19.51s to 3.53s for a synthetic 16-symbol case; this is not a
live broker speed guarantee. The five-file research update was installed into the
normal app on 11 September after the active backtest completed. Restart checks
confirmed the worker online and all prior research records, broker code,
configuration and frontend build contents preserved. Native startup regenerated
compressed asset copies, verified against their unchanged original contents.
See [download performance](DOWNLOAD_PERFORMANCE.md) for the scope and limits.
Calendar exclusions now show the affected signal date and the saved calendar
range, distinguishing dates before/after that range from missing sessions within
it. Complete saved curves also supply neighboring session dates. This display
update was installed and checked in Chrome on 11 September; it clarifies existing
reports without changing stored exports, prices or calculations. Targeted checks:
19 result/HTTP tests and 18 packaging tests passed, with one Windows skip.
See the [implementation checkpoint](EXECUTION_STATUS.md)
for working journeys, remaining M1/M2 work and verification boundaries.

Frontend verification for the library increment: **41 tests passed** across the existing
portfolio journey checks, draft persistence/recovery and new library navigation;
TypeScript, scoped Biome and a production build passed. Browser checks also
covered light/dark layouts, keyboard focus restoration, deletion cancellation,
notes search and old-report access. Automated accessibility checks reported no
WCAG A/AA violations on the checked library, setup and study surfaces; this is
bounded coverage, not a whole-application accessibility certification.

The subsequent progress increment passed **62 frontend tests**, native acquisition
and Optuna regressions, controlled price preparation, a cache-only repeat,
selected exact replay and restart checks. Detailed counts and scope are recorded
in the [implementation checkpoint](EXECUTION_STATUS.md).

Backend verification: **52 library/storage tests passed**, including real
Optuna/VectorBT calculation, selected replay, concurrent edit/submission races,
ownership, populated migration, retention and backup/restore. A Windows
maintenance failure with long destination paths was reproduced and corrected;
deep backup/restore, failure cleanup and containment have regression coverage.
The 100-cycle handle check remained within its bound. Ruff and whitespace checks
passed. A final native-harness restart preserved authentication, drafts, versions,
study/replay links and the original export bytes.

## Published preview baseline

The native **Backtest & Optimize** workflow is implemented: CSV inputs, automatic
native price preparation, shared-account VectorBT backtests, Optuna searches,
later-period checks and exact saved replay. An optional NautilusTrader Linux/WSL
runtime uses the same workflow with its declared execution rules.

This is an installable preview of the declared scope. Broader broker, Docker and
cross-version upgrade acceptance remains open. [Release notes](releases/0.1.0-preview.4.md),
[installation](DISTRIBUTION.md) and the [system map](SYSTEM_MAP.md) describe the
public distribution.

## What is delivered

| Area | Implemented scope |
| --- | --- |
| Portfolio | One to eight long NSE cash-equity CSV signal strategies, separate rules and allocations, one shared engine account. |
| Inputs | Upload CSV or reuse account-scoped saved signals; selecting a saved source starts no download. Daily and timed CSV examples are available in a collapsed help section. |
| Data | Automatic daily/one-minute selection, finest required interval across the account, full search-window planning, Historify reuse and missing-only native broker acquisition. |
| VectorBT | Real 0.28.5 portfolio calculations, daily/intraday/multiday execution, native fills, cash and fees, with reconciled strategy contributions. |
| NautilusTrader | Real 1.231.0 Linux BacktestEngine, independent strategy/position identities, shared INR cash and daily/minute inputs under a recorded OHLC model. |
| Optimization | Real Optuna 5.0.0 TPE or grid over selected settings and allocations, bounded trials, objectives and version-bound recovery. |
| Coverage | A fixed eligible signal cohort before trials; explicit price/instrument exclusions and no invented prices. |
| Later period | Earlier-only selection and a separate later simulation with fresh capital; positions cannot cross the boundary. |
| Results | Combined account, strategy contributions, Trades/Trials/Settings, saved runs and exact evidence export. |
| Replay | Recorded settings and frozen inputs; no new download or optimization. |
| MCP | Twelve account-scoped research tools through existing OpenAlgo authentication, explicit remote research scopes and bounded responses. |
| Handoff | Selected strategy-definition export with execution disabled. |

VectorBT and Optuna TPE are defaults. Nautilus is available in advanced settings
when its runtime is installed. Unsupported settings are not silently changed.
Older scanner reports retain their original evidence and execution policies.

Preview.4 also corrects recognized native NSE calendar seed errors with an
idempotent migration that preserves custom entries. Calendar planning follows
actual entry and holding requirements, including special sessions and optimizer
ranges. Worker shutdown preserves resumable progress. The ordinary Fyers history
adapter accepts its explicit successful no-data response and propagates exhausted
or malformed requests instead of returning a partial success.

## Verification at this preview

| Check | Result and scope |
| --- | --- |
| Final Windows research suite | **774 passed, 42 skipped**, with one existing Pydantic warning. Platform/optional checks remain separate from this run. |
| Additional targeted checks | Native calendar: **30 passed**. Fyers/history/acquisition targets: **105 passed**. These overlap the full suite and are not additive totals. |
| Native interface | **29 focused journey checks**, TypeScript, scoped Biome and production build; desktop/mobile keyboard interaction and CSV example downloads exercised. |
| Fresh Windows preview.4 ZIP | A fresh extracted directory and new locked environment passed setup/login, built assets, two-strategy real VectorBT calculation, real Optuna trials, exact selected replay, restart and export preservation. **40 artifact checks passed**. Graceful shutdown left no owned processes, listening test ports or worker lease. |
| Windows installation boundary | The fresh-directory check used an existing Windows host and cached packages with controlled Historify candles. It was not a clean OS image or a real broker login. |
| Linux installation | Earlier preview installation with new locked core/Nautilus environments passed setup, real HTTP/worker calculations, exact replay and an idempotent populated reinstall. Account, configuration and exported reports survived reinstall; owned processes and ports were cleaned up. |
| Nautilus boundary | **29 real native Linux checks** and **10 instrument-metadata checks**, plus cancellation, malformed response and repeated-run cleanup coverage. Real calculations through the Windows/WSL bridge completed. |
| Real broker path | Fyers daily preparation and acquisition of an absent minute window were exercised in an existing OpenAlgo installation. Frozen OHLC matched its native Historify archive; replay and subsequent archive reuse were verified. |

The daily archive-reuse check still made requests for uncovered windows that
returned no usable new candles. Zero newly stored candles does not imply zero
broker requests. Exact saved replay performs no new acquisition.

The final Windows installation check preceded publication preparation and frontend
dependency patches. Its calculation code and Python dependency locks remain the
tested preview.4 baseline; the frontend is rebuilt and checked after its updates.
Release assets contain a file-hash manifest and checksums identifying their final
contents. Historical checks are recorded in [VERIFICATION.md](VERIFICATION.md).
Private inputs, accounts, databases and machine-specific receipts are excluded
from Git and release inventories.

## Data and execution rules

Historify remains the mutable native price archive. Missing required coverage goes
through the connected broker's OpenAlgo history service, is saved and read back
there, then is frozen for calculation. Date-only signals with daily execution
rules remain daily. Timestamped signals or explicit intraday rules select
one-minute data. Stops, targets and trailing rules alone do not force minute data.

Price and instrument eligibility consider each strategy's maximum allowed holding
window before optimization. A successful absent-price response or unavailable
master symbol can record an exclusion. Authentication, rate-limit, server and
unknown request failures remain resumable acquisition errors.

VectorBT entry-bar protection and Nautilus's modelled OHLC matching are distinct
policies. OHLC-derived events are not observed ticks. Nautilus checks raw prices
against supplied native instrument metadata without rounding or guessing historic
tick sizes. Shared-account results and strategy attribution reconcile to the
selected engine's results. See [CONNECTORS.md](CONNECTORS.md).

## Remaining boundaries

- Calendar admission covers 2025–2026 and rejects required special sessions with
  unconfirmed hours. Security-specific auction eligibility, closing-auction
  behavior and exchange matching chronology are outside this model.
- Real broker acceptance covers the recorded Fyers daily/minute cases. Other
  adapters have controlled checks, not universal live-account certification.
- Public CI built the Docker image and probed both locked Python environments.
  Full container setup, application startup, restart and restore acceptance remain
  separate from these build and dependency checks.
- The targeted NSE calendar migration and populated same-version reinstall are
  verified. Broad cross-version update, restore and rollback coverage, clean OS
  installation and unaided consumer acceptance remain open.

The connector does not import arbitrary engine programs or implement shorts,
derivatives, leverage, shared margin, corporate-action cashflows or observed-tick
replay. Nautilus additionally excludes trailing stops and configured nonzero
slippage. Optuna Dashboard and a general rolling walk-forward builder are outside
this preview. Research export does not activate paper/live strategies.


---

## Published source record retained during reconciliation

The following 30 September record describes public preview.7, not the newer development build.

# OpenAlgo Research status

## Bounded remaining-work correction — 22 October 2026

Preview.14 combines consecutive account/proposal publications and uses bounded
C JSON encoding for medium evidence, retaining exact bytes and all admission,
failure/recovery, attempt-budget, financial and validation checks. 75 focused
checks pass. Two alternating real-checkpoint worker pairs produced identical
scientific checkpoint hashes: three new proposal observations took 5.029 →3.942s;
whole worker replay including verification took 14.963 →13.553s. Writes were
isolated; normal-store scans were read-only. No broker calls, credentials or
orders. These short comparisons are not a new full optimisation timing claim.
The earlier 21m17s active complete journey remains the last such measurement.
Feature development stays frozen. [Verification](VERIFICATION.md#remaining-repetition-profile--22-october-2026).

## Small automatic journey and remaining runtime limit — 22 October 2026

Chrome acceptance completed a labelled real-CSV subset: 149 original rows,
29 stocks, every original signal date, unchanged v16 budgets/checks, 272 proposals
and 296 accounts. All 294 development histories, 875 native executable candles,
saved report and named reusable setup verified. No new downloads or live orders.
Original settings were retained under the historical-only label.

Optimisation took 21m17s active /32m04s elapsed, including 10m47s paused for measured
corrections; the exact report took 9.869s. Complete-cache saves and duplicate
per-bar pause writes are corrected in preview.13, with exact evidence/native
report comparisons and 94 focused passing checks. This interrupted sample is not
an uninterrupted latest-build or full-file runtime benchmark. Functional acceptance
passes; quick-run performance remains a consumer-readiness limitation. See
[verification](VERIFICATION.md#small-real-csv-chrome-acceptance--22-october-2026).
Feature development remains frozen.

Updated: 30 September 2026. Release candidate: **`0.1.0-preview.7`**, targeting OpenAlgo 2.0.2.5.

## Preview.7 package — 30 September 2026

This candidate packages the committed Historify cache improvement and Axios
1.20.0 fix on the existing OpenAlgo 2.0.2.5 baseline. It retains Setup/Start,
broker-credential onboarding, Chartink import and saved-report compatibility.
Python locks, engine versions, schemas and installers are unchanged. The newer
local OpenAlgo 2.0.2.6 condition/recovery work is separate unpublished development.
See [release notes](releases/0.1.0-preview.7.md) for qualification and limits, and
[the reconciliation plan](PACKAGE_RECONCILIATION.md) for that next package.

An explicitly selected package-only workflow verifies the final ZIP, frontend,
Docker image and fresh Windows/Linux installation; it does not claim a new engine
matrix run. Runtime qualification is attributed to the prior unchanged-code
[compatibility run](https://github.com/mamamiya7/openalgo-research/actions/runs/36746646691).
Pushes and pull requests retain the full runtime matrix. Earlier preview assets
remain unchanged; release checksums identify the new versioned package.

## Frontend dependency update — 30 September 2026 (source update)

The package CI advisory check identified the older Axios dependency. Source now
locks Axios 1.20.0, the patched version documented in the
[Axios advisory](https://github.com/advisories/GHSA-vh66-26gq-q6x8). The dependency
audit reports zero vulnerabilities, the production build passes and 477 focused
API/research frontend tests pass. Result-review regressions wait for completed
navigation; the newer local test was adjusted to retain that same guarantee.
Runtime acceptance is tracked separately from the new preview.7 package; the
older preview.6 ZIP has not been replaced.

## Historify cache checks — 30 September 2026 (source update)

Existing OHLC checks now use bounded groups of 16 native windows and one recovery
save per group. Candle qualification, missing-window broker downloads and frozen
replay retain their contracts. Read-only database sampling and a large saved-file
fixture confirm reduced connection and storage-scan overhead; they do not promise
a complete run time. See [measurements and next delivery order](HISTORIFY_CHECKS.md).
The older preview.6 release ZIP remains unchanged; preview.7 packages this fix.
Newer condition/recovery work in the local development app is not part of this
public source increment.

## Chartink entry and extension onboarding — 17 September 2026

The Research library and empty setup now offer **Import from Chartink**, with a
compact guide to install the Chrome connector, copy the current OpenAlgo origin,
and send a scanner's official historical CSV into a named saved experiment.
Opening the guide does not create an experiment or start calculations. The existing
CSV and saved-source workflows remain available. Clipboard denial keeps the address
selectable; dialog focus returns to its opener.

Extension **0.1.2** has a separate versioned download and clearer popup next steps.
It supports Research preview.5 and newer; preview.6 includes the in-app guide.
Chrome Web Store submission remains pending. Installation still uses Developer
mode and **Load unpacked**. No broker credentials or extension permissions are added.

See [extension installation](../../extensions/chartink/README.md) and
[preview.6 release notes](releases/0.1.0-preview.6.md). Release compatibility and
fresh Windows/Linux installation are checked by the distribution workflow.

## Guided installation and preview.5 package — 16 September 2026

The preview.5 package includes the current research application and prebuilt UI,
including saved-trade charts, plus **Setup.cmd** and **Start.cmd** for Windows x64
and equivalent Linux x86_64 scripts. Setup installs private Python 3.12 and frozen
dependencies, verifies release files, creates unique configuration only when
absent, applies native migrations and starts the app and research worker together.
Users choose their broker and finish account/credential setup in the native UI.
The Connect Broker screen offers a focused **Add broker credentials** dialog
before broker OAuth. It accepts a fresh, verified account login (including any
required TOTP), with a 30-minute setup window. This route-local permission does
not authenticate trading or unlock network configuration. Connected sessions
retain their existing validation. Saving keys prompts a launcher restart.

The local launcher waits for both services, refuses duplicate/occupied ports,
binds locally with debug disabled, rotates logs, checkpoints the worker on stop
and reaps owned processes. Windows Job Object ownership also covers abrupt
console closure. Configuration and populated databases remain private.

Optimization cancellation checks retain immediate lease fencing while heartbeat
writes happen once per monitor interval, eliminating repeated writes on every
candle. First-run broker validation admits empty keys so the native credentials
page is reachable; malformed supplied keys are still rejected.

See [release notes](releases/0.1.0-preview.5.md) and [installation](RUNTIME.md).
Local Windows regression validation passed **1,658 tests with 49 skips**; the
final targeted installer/launcher/package checks passed **99 with one skip**.
The compatibility workflow now also installs the exact packaged ZIP on fresh
Windows and Linux runners and exercises account creation, native archive reuse,
real VectorBT/Optuna calculations, exact replay, reinstall and restart. Its
redacted receipts are retained with the workflow artifacts.

A private install on the maintainer's existing Windows host downloaded the
runtime and dependencies; Windows Application Control rejected uv's generated
Python launcher. Setup reports this restriction and leaves security policy
unchanged. The public runner checks cover ordinary clean Windows/Linux
installation, not every organization's application-control policy.

Historical preview.4 entries below describe the evidence available at those
milestones; preview.5 supersedes that package.

## Saved trade charts — development implementation, 16 September 2026

Completed native portfolio reports now offer **Trades → View on chart**, using
the shared OpenAlgo chart with exact frozen candles and recorded entry/exit
markers. Visual indicators and bounded bar replay stay within the loaded report
section; earlier/later periods and original ledger-row identities are preserved.
No broker/archive read, recalculation or evidence write occurs. Drawings remain
temporary and are cleared on replay. Long trades expose explicit candle sections.

[The saved chart contract](SAVED_TRADE_CHARTS.md) records daily/minute timestamp
mapping, missing-data behavior, OHLC execution limits and section warmup limits.
Forty-one unique backend and 133 unique frontend checks pass, along with
TypeScript and the production build. Native browser acceptance verifies daily
and minute markers, EMA/RSI, replay movement and future-information hiding,
settings and close/focus restoration, with zero console errors and unchanged
artifact hashes. The chart dialog fits desktop and 390 px viewports; broader
host-page overflow remains. Long section paging has automated coverage.
Installed in the normal application on 16 September: 57 saved jobs and existing
account/settings are preserved, with source/assets updated and no dependency or
schema migration. This increment is included in the current source; the published
preview.4 ZIP remains unchanged. Historify navigation and causal
indicator admission to automatic research remain separate planned work.

## OpenAlgo host update — 16 September 2026

Development source now integrates OpenAlgo **2.0.2.5** through upstream commit
`d858c2384cbd6a9bdb09d0fb42c1a08b46c48c29`, including the post-release chart
updates. The Python SDK is 2.0.5 and `openalgo-charts` is 2.3.2. Research engine
versions and immutable saved-result contracts remain unchanged. The published
preview ZIP above remains the older release; the current source manifest records
the new host baseline.

The combined frontend builds and all 2,653 frontend tests pass. Another 485
targeted upstream checks cover migrations, agent/voice, shutdown, chart data and
broker corrections. The normal Windows installation now runs this source with
updated locked Python/frontend dependencies. All 57 saved research jobs and their
metadata fingerprints are preserved, along with existing account/mode/settings
and the local market-status guard. The three native agent migrations are
idempotent against the populated normal database; a rollback backup remains in
that installation. The app, existing login and research worker are verified
online. Agent/voice setup remains optional.

The distribution workflow records the full research, Linux/eventlet/Nautilus and
container acceptance for each published commit. It now also exercises native
upgrade migrations and shared chart contracts. Local browser acceptance here
covers the existing login page and rebuilt assets; no real broker trade or
agent-provider request was made to validate an upgrade.

The [upstream inventory and reuse plan](UPSTREAM_UPDATE_20260916.md) covers all
157 upstream commits. First feature reuse is now implemented in development as
the [saved trade chart](SAVED_TRADE_CHARTS.md), fed by frozen report prices, with
trade markers, visual indicators and bar replay; native browser acceptance passes.
Native Historify inspection follows; Python indicator
admission to automatic research needs its own causal calculation contract.


## Benchmark, market conditions and condition tests — 16 September 2026

The installed update combines the saved Nifty benchmark, historical market-condition
analysis and **Test condition** in one native research journey. In a saved
VectorBT report, Performance offers the two analyses. A known trend or volatility
cohort can launch an exploratory backtest on the same saved prices and period.
The bounded worker applies the condition before entry to every original signal
of the chosen strategy and reruns the complete shared cash account. Existing
price exclusions remain; unavailable conditions exclude entries. Other strategies
keep their original rules. The new report compares return, drawdown and closed
trades with the saved original, with entry counts under details.

The test is saved under the same research experiment with pinned inputs,
condition recipe and analysis. Exact replay retains the condition without another
download. Condition tests are explicitly exploratory: selecting a condition from
a viewed report is not untouched validation. Setup restore, copying to an
optimizer and shortlist promotion are blocked until those contracts can retain
entry conditions. Original reports and automatic trade-management rankings remain
unchanged. The next dependency is bounded condition search with a frozen choice
and genuinely untouched evaluation, followed by optional shadow monitoring.

The normal app received 28 runtime source files and a production interface built
against its own dependencies. All 57 saved runs and research metadata fingerprints
are unchanged; account, broker/history code and local customizations are preserved.
The app and bounded worker are online. The native worker, owner/archive admission,
atomic library linking, causal gate, backup/restore and exact replay checks pass.
Controlled browser acceptance covered the condition comparison, reload and 390 px
light/dark layouts: two history windows prepared context, and neither condition
replay nor reload downloaded again. Original report/export remained unchanged.
This fixture uses controlled prices, not real broker or investment validation.

Release receipts live in the ignored workspace. The distribution compatibility
workflow checks Windows, Linux and packaging for the published commit. The Windows
automatic-journey timeout correction preserves all 50 proposals and assertions.

## Historical market conditions — implemented 12 September 2026

**Included in the 16 September update described above.** A saved tear sheet offers
**Analyze market conditions**, with separate historical trend/volatility strips,
per-strategy entry cohorts and a conservative saved-sample finding. It acquires
160 preceding daily Nifty sessions through native Historify/history and freezes
the calendar, recipe, source prices and receipts independently of the original
backtest and benchmark. Completed reports reopen and survive backup/restore
without another acquisition. Incomplete or conflicting classifications remain
visible as partial coverage; known dimensions remain useful.

The classifier uses 150 completed closes and 90 strictly prior feature
observations. Native SMA20/60, momentum, efficiency, realized volatility and
drawdown describe market context; they do not forecast a crisis. Trade cohorts
use prices available before entry and report net trade returns, not simulated
filtered portfolio returns. Distinct entry dates govern sample checks. Earlier
and published later periods remain separate, and reserved unpublished final
periods are not acquired for this analysis.

The full requested direction and delivery gates are in
[REGIME_RESEARCH_PLAN.md](REGIME_RESEARCH_PLAN.md): actual conditional native
replay is now implemented, followed next by bounded Optuna condition search and untouched
validation, then separately gated shadow monitoring and risk controls. This
increment does not resize positions, place orders, start a schedule or alter
automatic optimization rankings.

Validation: **84 backend checks** pass across causal features, trade attribution,
native saved-context acquisition/retry, prior benchmark/analysis, storage,
report contracts and worker shutdown. This includes a restored partial download
that preserves 300 committed candles and their receipts despite a changed archive.
The report frontend passes **182 unique checks across targeted runs**, TypeScript, lint and production
build; **122 source compatibility checks** pass. Fixtures use deterministic broker
responses with the native worker and Historify, not real market acceptance.

## Benchmark and warmup foundation — implemented 12 September 2026

**Included in the 16 September update described above.** A saved report now
offers **Add Nifty 50 benchmark** in Performance. This explicit action prepares
daily index prices through native Historify/history, freezes separate evidence
and adds a saved comparison. Opening a report does not download a benchmark.
The comparison shows matching dates, returns and relative statistics; incomplete
coverage is labelled, and an unsuccessful preparation keeps the existing report
readable. Pinned and archived reports remain read-only.

The underlying auxiliary-series contract also supports bounded daily stock
warmup with recorded session-close availability. It does not add indicators to
the automatic search yet. Execution prices, original report statistics, saved
results and Optuna rankings are preserved. The next dependency is causal feature
calculation and conditional search, followed by the broader reliability checks
in [the automatic research plan](AUTOMATED_RESEARCH_PLAN.md#benchmark-and-warmup-foundation--12-september-2026).

The complete frontend suite passes **1,941 checks across 114 suites**;
TypeScript, production build and scoped lint pass. The preceding Windows CI
failure was a 180-second test timeout during a progressing 50-proposal native
journey. Its Windows test allowance is now 600 seconds; the actual proposal
count, persistence and assertions remain unchanged. The three native journey
checks pass locally. Controlled Chrome acceptance exercised the explicit action,
135 matched sessions, all eight comparison statistics, refresh without another
history request and unchanged original report/export. Desktop and 390 px layouts
were reviewed in light/dark themes without browser errors. Native acquisition,
math/calendar, saved-overlay and worker regressions pass; exact sets are in
[the delivery receipt](DELIVERY_PLAN.md#benchmark-and-warmup-foundation--12-september-2026).
The fixture used deterministic history responses and was stopped after verification;
no live broker acceptance or new automatic benchmark ranking is claimed.

## Automatic trade-management research — installed 12 September 2026

The substantive first automatic mode is installed in the normal app. **Optimize
→ Automatic → Research settings** resolves supported exit/holding ranges, freezes
the source/price/settings recipe, runs real Optuna and native portfolio simulations,
checks up to three candidates on two later development windows and at higher costs,
then evaluates the fixed choice on the final period. It can retain the unchanged
baseline or report insufficient evidence. Trial count, actual simulation count and
final-period comparison are distinct. Progress survives native Pause/Resume.

This is automatic **trade management**, not indicator/regime discovery. The recipe
uses 50 proposals and at most 70 simulations, fixed capital/sizing/cost assumptions,
100 or more exchange sessions and maximum-horizon purging. The final choice is
committed before final-period outcomes are evaluated; the last period never
re-ranks the candidates. An exact backtest connects the choice to the existing
shortlist/decision journey without inventing a baseline trial. Details and the
remaining boundaries are in [the automatic research plan](AUTOMATED_RESEARCH_PLAN.md#first-executable-mode--12-september-2026).

The update applied 19 runtime source files and the production interface built
against the installation's frontend dependencies. All 57 saved runs and research
metadata fingerprints are unchanged; the account, broker/history code, configuration
and local UI customizations are preserved. No schema migration was needed. The
worker, served automatic-mode assets and authentication/CSRF gates are verified.
This installation check did not launch a new broker calculation.

The implementation passes **261 distinct backend checks**, **517 frontend checks
across 43 suites**, **119 compatibility gates**, TypeScript, production build and
scoped lint. Exact native replay and the saved decision/shortlist bridge were
exercised on deterministic prices. A separate 59-check continuation/activity/native
automatic regression passes, overlapping those checks. It repairs the six stale
test-contract failures from the preceding GitHub run without changing production
calculations; remote CI must validate this new source checkpoint. Source publication is being prepared; the
versioned preview ZIP remains **preview.4**. Older receipts below describe the
preceding increments. Broader consumer/broker acceptance remains open.

## Study continuation foundation — installed 12 September 2026

The first D2 dependency for automatic research is implemented: **Add trials** on
a completed library study creates a linked saved continuation. It restores the
exact sampler history and frozen prices, evaluates only new configurations, and
preserves the previous result, setup, reservation and current draft. Scientific
search identity is now separate from proposal budget. Old compatible checkpoints
remain usable; interrupted children resume from their own durable work.

The progress interface has subtle cyan/violet stage accents and motion tied to
real activity, with reduced-motion styles. The compact continuation dialog shows
existing and total trials, retains exact retry requests, and supports keyboard
and mobile use. A continued study links back to its previous study.

This is a completed-study continuation slice, not the full D2/automatic mode.
Partial-result publication, benchmark
and indicator warmup, causal conditions and the broader automatic protocol
remain pending. Existing scalar ranking is unchanged. A continuation never makes
previously used later data unseen. See the [implementation receipt](DELIVERY_PLAN.md#study-continuation-foundation--12-september-2026).
This increment is installed in the normal application. All 57 saved runs and
research metadata are unchanged; account settings, broker/history adapters and
local interface customizations are preserved. The worker and new served assets
are verified. Source publication is recorded in the local installation receipt.

## Cooperative study pause — installed 12 September 2026

Optimization now offers **Pause** once its calculation inputs are saved. It finishes
the current proposal, commits its checkpoint and acknowledges **Study paused**.
**Resume run** restores the exact study; completed proposals are not evaluated
again. Paused studies stay saved across worker restarts and backup/restore and
remain accessible from the research library. Pause/Resume preserve the original
return route and ignore stale client responses after account/navigation changes.

Preparation and old combined train/test studies do not offer Pause. A failing
calculation, publication failure or lost worker keeps its existing recovery behavior;
Pause never invents a completed report. The broader D2 protocol and partial results
remain pending. See the [implementation receipt](DELIVERY_PLAN.md#cooperative-study-pause--12-september-2026).

The normal application now serves this update with its existing account and all
57 saved runs unchanged. Fifteen runtime files and the production interface were
installed; only the new status handling was merged into the locally customized
legacy scanner page. **319 backend checks** pass (ten POSIX-only skips on Windows),
**506 frontend checks across 42 suites** pass, and **117 compatibility gates** pass.
The controlled browser journey extended six trials to twenty, paused at eleven,
reopened the same saved study and resumed to 20/20 with distinct paused/completed
activity records. No new broker calculation was started in the normal app.

## Latest native installation — 12 September 2026

The A1–A4, B1–B3, C1/manual-CSV C2 and C3 increments below are now installed in
the existing OpenAlgo application. The update applied 51 runtime source files
and a production interface built against the installation's existing frontend.
Existing research records, account configuration, broker/history code and UI
customizations were preserved. The worker is online, new metadata tables are
empty, authentication/CSRF gates respond correctly and the served assets match
the installation manifest. See the [installation receipt](DELIVERY_PLAN.md#native-installation-and-publication-checkpoint--12-september-2026).

The implemented runtime matches its 211-check frontend/controlled-browser
acceptance. A subsequent packaging guard registers six new required modules;
38 distribution/package checks pass, with one Windows symlink-privilege skip,
and all 116 structural compatibility checks pass. The GitHub frontend workflow now
includes the seven new suites; its exact command passes **461 checks in 40 suites**
locally, overlapping the earlier 211-check set. This is a populated-installation
smoke check, not a fresh broker calculation or complete release acceptance.
The versioned preview ZIP remains preview.4; this update is a newer source
checkpoint. The automatic indicator/regime mode remains the proposal below.

## One-click research requested and specified

The [automatic research contract](AUTOMATED_RESEARCH_PLAN.md) records the new
requested outcome: one click tests bounded trading rules and causal market/stock
conditions, checks chronology and robustness, and returns supported findings or
no reliable improvement. This is a proposal following specialist/code review;
no automatic indicator/regime mode was implemented in this planning step. Current
Optimize remains numeric execution/sizing search. Required recovery, benchmark,
warmup, evaluation and conditional-search work maps to existing D/M4b/M5 packages
in DELIVERY_PLAN. No runtime, broker calculation or deployment changed.

## Chosen setup and repeat-use implemented

The [chosen setup increment](DELIVERY_PLAN.md#chosen-setup-and-explicit-reuse-receipt--12-september-2026)
completes C1 and the manual CSV branch of C2 in the worktree. A retained candidate
can become a named chosen setup on Overview. Use its exact rules with explicitly
reviewed new CSVs, refine a new search, or replay its original evidence separately.
Previous drafts become saved versions; choices, reasons and exact reports remain
linked. New input dates, intervals and reserved periods use native preflight.

**211 integrated frontend checks**, production build, type checks and scoped lint
pass. Native chosen/library/storage checks, explicit daily/minute reuse, retries,
revision conflicts, populated restore and the controlled browser journey are
recorded in the receipt. No new broker acquisition was used for those calculations.

This increment's initial checks used the development checkout; its subsequent
normal-app installation is recorded above. Next are chosen-setup inheritance for related Chartink captures,
data recovery and durable study continuation; D–F and release/all-asset acceptance
remain pending. The published checkpoint below still describes the earlier runtime.

## Connected trader review implemented

The next [execution-worklist increment](DELIVERY_PLAN.md#connected-review-implementation-receipt--12-september-2026)
is implemented in the worktree: A4 matching baselines, B1–B3 exact candidate
validation/direct decisions, and C3 navigation around five primary destinations.
You can review and test the original reserved period, reopen its saved result,
return to the exact chosen trial, and Keep/Reject/Revisit directly from a report.
The matching-baseline recipe preserves original rules and recalculates on the
study's frozen eligible signals and timeline before offering a fair comparison.

Displayed result/analysis identities are checked before decision save and again
before committing; newer unseen analysis cannot silently become the decision's
evidence. Existing comparison decisions, accepted retries and old exports remain
usable. Native worker calculations, source/account fences, populated backup/restore
and controlled browser journeys are checked; **175 integrated frontend checks** pass.
The delivery receipt records the exact verification scope and limitations.

This increment's initial checks used the development checkout; it is now included
in the installation recorded above. C1 and manual CSV repeat-use follow it; operations, investigation,
benchmark, portable output and exact-release/all-asset acceptance remain pending.

## Trader-audit foundation implemented

The [A–F execution worklist](DELIVERY_PLAN.md#execution-worklist--foundation-first)
now records all audit recommendations with dependencies and acceptance gates.
The first A1–A3 increment is implemented and checked in this worktree: distinct
baseline/study/candidate/later-test/replay identities, recorded result dates,
return navigation that retains the study view and table position, compact
signal-date/candle previews and trading rules, inherited new-idea names, and
removal of the 15 proven account-summary aliases from metric choices. A recent
resumable stopped run takes precedence over an older completed result on Overview.

The preview uses existing native preflight, including its signal-date partition;
it does not acquire prices. Tested result dates use the recorded evaluation
timeline, which can extend beyond the final signal to finish holding periods.
Legacy list entries with unknown tested dates show signal dates explicitly.
Original values, exports, research records and broker adapters are preserved.

Controlled native browser checks covered daily-to-minute preview changes,
named idea creation, saved rules, distinct result lists, plot/trial report return,
shortlist return, custom metric columns and a 390 px setup. The integrated
frontend suite passed **117 checks**, with **18 library checks rerun** after the
last naming correction; those counts overlap. Backend identity/library checks
passed **51**, with broader worker/candidate/period regressions recorded in the
[foundation receipt](DELIVERY_PLAN.md#foundation-implementation-receipt--12-september-2026).
Type checking, scoped lint and the production frontend build passed.

This increment is now included in the installation recorded above. Its original
acceptance did not complete A4–F or establish broker, all-asset or exact-release
acceptance. A4/B followed as recorded above. Older installed checkpoints below
describe the corresponding earlier accepted runtime.

## Latest trader audit and next priority

The [12 September pro-trader audit](PRO_TRADER_AUDIT.md) and its
[26-screen walkthrough](pro-trader-audit.html) distinguish fresh controlled UI
observations from code-only or untested journeys across J01–J34. The installed
runtime checkpoint `52ee878` was verified against its 11 installed source hashes,
healthy web/worker and 57 retained jobs; it already matched `origin/main` when
this audit began. No additional runtime feature or broker calculation was deployed
as part of the audit.

The [revised execution order](DELIVERY_PLAN.md#10-trader-audit-priorities--12-september-2026)
starts with canonical result/period identity, understandable rules and forward/back
navigation; then exact chosen-candidate validation and direct single-result
decisions; then chosen reusable setup and repeat-use. Lifecycle, investigation,
native benchmark, portable handoff and exact-release acceptance follow their
dependencies. Existing engine/report/study/shortlist/decision work remains credited.
The audit and proposed UI structure are not shipped product changes or claims of
fresh broker, extension, multi-asset or unaided-user acceptance.

## Current development increment

The [consolidated backlog and delivery sequence](DELIVERY_PLAN.md#9-execution-order-and-completion-reporting)
reconciles all 34 journey entries with the library, progress, Chartink and analytics
increments. It separates the next report/study work, first complete cash-equity
release, professional research depth, asset admission and optional connectors.
The first dependency-ordered implementation is now in the worktree: stable
report/configuration/period identities; an optional **Reserve a later period**
setting for baseline or search; explicit frozen-input evaluation linked back to
the chosen study/trial; a continuous Report page; and version-2 risk analytics.
Reserved dates are frozen before price acquisition. The initial run evaluates
only the selection period; later evaluation is an explicit new linked run.
Replay and another replay retain the original candidate identity. Original
summary/objective/export evidence is preserved.

The new Report places performance and underwater charts beside grouped statistics,
then consistency, rolling risk, drawdown episodes and trade/capital sections.
Lower charts mount near the viewport. Advanced statistics remain collapsed.
Daily return quantiles and 21/63/126-session Sharpe, volatility and Sortino use
complete account observations. Analysis v2 deliberately treats a nonpositive
previous account equity as an undefined percentage return, rather than silently
dropping that observation; original summary/ranking values do not change.
Older analysis remains readable and has an explicit **Update report** action.

The next report slice is now implemented: **Customize** saves headline/side
statistics, view/log scale, rolling window and expanded sections with the account.
Stale tabs cannot overwrite newer preferences. Month cells and drawdown rows open
saved-window charts and actual trades in a dialog; Settings also opens in place.
New evaluations record their exact ordered signals, admitted cohort, timestamps,
prices, calendar and instrument basis, with capital/cost/engine context kept
separate. This supports future fair comparison; an old result without that
descriptor remains unverified. No saved financial values are rewritten.

Verification includes real VectorBT/Optuna calculations with controlled frozen
prices, reserved baseline and candidate evaluation without another acquisition,
old-analysis upgrade, populated library backup/restore and release inventory
checks. Frontend interaction tests, TypeScript, scoped lint and production build
passed. Chromium checks covered light/dark desktop, 390px mobile, chart expansion,
focus restoration, rolling-window changes and trial settings; no page exceptions
or horizontal page overflow were observed. See the exact
[first receipt](REPORT_EXPERIENCE_PLAN.md#11-first-implementation-receipt--11-september-2026)
and [next-slice receipt and remaining work](REPORT_EXPERIENCE_PLAN.md#12-preferences-investigation-and-evaluation-basis--11-september-2026).
The latest slice passed 74 frontend checks, 41 preference API/storage checks,
22 focused evaluation-basis/contract checks and 7 existing period regressions.
Distribution/package checks passed 38 with one environment skip. A fresh-browser
test verified preferences, inline and expanded heatmap investigation, settings
and drawdown focus restoration, mobile layout and unchanged original export.
The report increments were installed into the existing app on 11 September,
after confirming zero active calculations. The existing supervisor restarted
the app and worker; all 56 prior research job records and all pre-existing
research-table fingerprints were preserved. Configuration, broker adapters and
local frontend customizations stayed unchanged. The new report build is served,
the preference table exists, authentication is enforced and the worker is online.
Automated Chrome interaction stopped because the browser address could not be
reliably identified; no fresh signed-in click-through is claimed. Optional
Nautilus acceptance and a versioned release of these increments remain pending.

The next R4 slice is now implemented and observed in the controlled browser:
**Study Overview / Parameters / Trials / Activity**, linked native observations,
sortable scalar columns, distinct portfolios versus actual proposals, and exact
candidate reports. The best report opens immediately; other candidates prepare
once from retained prices/settings through the bounded worker. Original summaries,
native statistics and evaluation basis are checked before publication of a child
report. Study exports and ranking do not change. Reports are library-linked and
survive restart/backup. Candidate admission/resume respects archive state.
Study section, table scope/sort/page, chosen parameters and selected trial return
with the user; the best report has its own URL state and browser-history entry.
Library job refresh preserves unsaved setup edits and conflict state.
See [the R4 receipt and precise limits](REPORT_EXPERIENCE_PLAN.md#14-connected-study-and-exact-candidate-reports--12-september-2026).

The next R4 slice now records durable **trial activity** separately from scientific
checkpoints. New executions retain actual proposed settings, outcomes, failures,
cancellations and interruptions. Recovery preserves the prior attempt; replayed
proposals do not appear as fresh calculations. A worker lost without a recorded
finish retains an unknown end time. The Activity view has bounded pages, attempt
filtering and in-place settings; active or failed runs open it on demand. Original
result exports, scores and seeded recovery remain unchanged. Native failure/resume,
storage recovery and controlled desktop/mobile browser checks passed; see
[the activity receipt](REPORT_EXPERIENCE_PLAN.md#16-durable-study-activity--12-september-2026).
The first R5 slice now adds a saved **Shortlist** to each experiment. Save an actual
study trial or fixed backtest, rename it, add a note and return to its exact settings
and report. Native metadata preserves its original result/configuration/period and
first saved proposal; duplicate saves reuse the same candidate. A full-period
baseline stays distinct from a selection-period trial. Saving does not calculate,
download, change the winning trial or invalidate the setup draft. Report preparation
remains explicit. Archive viewing, bounded pages, stale-edit protection and
backup/restore are covered. See the [shortlist receipt](REPORT_EXPERIENCE_PLAN.md#17-exact-saved-shortlists--12-september-2026)
for 90 backend and 77 frontend checks and the controlled native desktop/mobile journey.
The activity and shortlist slices were installed into the existing app on
12 September: 21 runtime files and the native frontend build, with all 57 saved
jobs and every pre-existing research-table fingerprint preserved. The three new
activity/shortlist tables start empty, the worker is online, and authentication
and CSRF checks passed. Configuration, broker/history data and local UI
customizations remain intact. See the [installation receipt](REPORT_EXPERIENCE_PLAN.md#18-activity-and-shortlist-installation--12-september-2026).

The next R5 slice now adds **Comparisons**: choose two to four ready shortlisted
reports and a reference, save the group, inspect its original statistics and open
each exact report. Matching test conditions enable original return curves and
differences; mismatches remain inspection-only. Saved membership and report/analysis
versions survive later bookmark changes and analysis updates. Name/note revisions,
archive, retries and backup retention are covered. The native browser journey
created no new calculation and preserved the original export; see the
[comparison receipt](REPORT_EXPERIENCE_PLAN.md#19-saved-fair-comparisons--12-september-2026).
It was then installed into the existing app on 12 September: 22 runtime files,
the main-compatible frontend build and one empty additive comparison table.
All 57 prior jobs and research-table fingerprints were preserved; current assets,
worker heartbeat, native authentication and CSRF checks passed. Configuration,
broker/history data and local UI customizations remain intact.

The next R5 slice adds **Decisions**: Keep, Reject or Revisit an exact comparison
member, attach its existing verified later result, add a reason and reopen every
revision with its original reports. Explicit report openings and recorded period
use are distinguished from unknown earlier viewing. Native retries, archive and
backup preserve this history. The controlled four-job browser journey created no
new calculations and preserved original financial evidence. See the
[decision receipt and limits](REPORT_EXPERIENCE_PLAN.md#20-saved-decisions-and-evidence-use--12-september-2026).
The decision increment is installed in the normal app: 11 runtime files and its
matching interface, four additive tables, current worker/assets and native
authentication/CSRF. All 57 saved jobs and prior metadata fingerprints were
preserved, with configuration, broker/history and local customizations unchanged.

**Next work:** comparison-to-validation launch using the canonical original
study/configuration and frozen reservation, then the chosen immutable setup link.
Ordinary report-wide opening history and independent-period work remain distinct
follow-ons. R3 independently frozen benchmark evidence can proceed separately.
Full reference-field mapping, real optional Nautilus acceptance and broader
normal-account journey acceptance remain open.
The [report experience specification](REPORT_EXPERIENCE_PLAN.md)
defines a continuous tear sheet, connected Optuna study dashboard, candidate reports,
benchmark comparison, shortlist and saved validation/decisions. It records exact
page contents, score/count semantics, data ownership and R0–R6 acceptance. The
optional QuantStats connector is pinned there as **QS-01**, to evaluate before
choosing the final report export implementation. R0–R2 have the bounded
implementation receipts above; they are not claimed fully accepted. R4's connected
study/candidate and durable-activity slices, and R5 shortlists/comparisons/decisions, are
journey-observed on controlled data; broader acceptance and the full R3/R5/R6
packages remain open. On 12 September,
the authorized 20-file study update was
built against and installed into the existing app. All 57 saved jobs and every
pre-existing research-table fingerprint were preserved; the candidate table was
added, the app/worker restarted, the current bundle is served, and native login/
CSRF protection was verified. Configuration and local UI customizations remain
unchanged. This is installation smoke acceptance alongside the controlled browser
journey, not a new normal-account calculation. Source publication includes the
complete prebuilt UI; the packaged release remains preview.4.

The full [tear-sheet increment](TEARSHEET_PLAN.md) is implemented: 121 VectorBT
and 88 Nautilus catalog entries, extended scalar metrics saved per distinct new
trial, native Optuna plots, and frozen
OHLC charts with recorded fills. Metric definitions distinguish daily marked
account returns from native closed-position returns. Unsupported benchmarks and
undefined samples retain explicit nulls. Older studies can prepare separate
versioned analysis artifacts without broker downloads or changes to the original
result. Its former Summary/Tear sheet views are now combined in Report in this
worktree. Native testing and installation are recorded in the plan's acceptance
section; this increment has not been published as a versioned public release.

Optimization results open each trial's settings in a dialog and offer a
compact **Columns** chooser. Win rate and profit factor join the default table;
the chooser exposes the 15 saved summary fields and separate objective score
where present. Preferences stay account-scoped in this browser, table headers
remain visible while scrolling, and trial pagination survives result-tab changes.
Existing studies can still use their original fields immediately; see the
[metric inventory](TRIAL_RESULTS.md). The preceding table-only increment passed 42 component/journey checks,
6 library checks, TypeScript, scoped Biome and the native production build passed.
The three frontend files were installed into the user's normal application on
11 September without restarting its app or worker. Chrome checks on the existing
saved study confirmed the actual metrics, column persistence and settings-dialog
focus restoration. Original results, backend calculations and data were unchanged.

Chrome connector **0.1.1** now has an original logo, Chrome icons, popup Privacy/Help
links, a bundled policy, license/notices and a reproducible Web Store ZIP with its
manifest at the root. Optional HTTP access is limited to loopback; remote hosts
require HTTPS. Verification: 26 extension checks and 6 package checks passed;
one private-export fixture check was skipped. Artwork was visually inspected.
The user reports the unpacked extension is working; the new 0.1.1 build still
needs a fresh-profile manual check and real store screenshots. The
[publishing guide](CHROME_EXTENSION_PUBLISHING.md) includes store copy, data
disclosures and the specific Chartink export-terms question. No publisher account,
public source release or Web Store submission was created in this preparation.
A compatible versioned app release with import protocol 1 remains necessary.
The extension source, policy and preparation documents accompany the current
source update; this does not submit the extension to the Chrome Web Store.

The first [Chartink connector](../../extensions/chartink/README.md) increment is
implemented in this worktree: scoped Chrome pairing/capture, native authenticated
import, a saved named experiment, original CSV/source evidence, duplicate-safe
retry, related experiments for changed history, and suggested optimization ranges.
Real VectorBT/Optuna integration passed using isolated native daily Historify data;
the audited official export also opens in the native setup with its 365 signals
and 111 symbols. On 11 September, the matching source and a frontend built against
the existing installation were installed into the user's normal app, followed by
a verified restart. Existing research records, configuration and customizations
were preserved, and the worker returned online. Chrome's browser security policy blocked
automated extension installation, so the installed-extension click-through remains
a manual acceptance step. The full [journey](CHARTINK_JOURNEY.md) is still broader
than this increment; presets, rich study exploration, shortlists and saved
comparisons are not claimed complete.

The native Research library, server-saved experiment drafts, setup versions,
revision conflict recovery, archive/restore and result-to-setup/study/replay
transitions are implemented in the development worktree. The integrated browser
journey passed with actual VectorBT/Optuna calculations and controlled native
Historify prices. The increment was installed into the user's existing instance
for native testing on 10 September; it is included in the development source and
has not yet been packaged as a new versioned release.
Native testing exposed a price-download deadline failure before optimization.
Automatic download continuation and compact animated stage/counter reporting
are now implemented, specified in [run progress](RUN_PROGRESS.md). The progress
increment passed controlled browser acceptance and was installed into the user's
normal app on 10 September. Existing configuration and saved runs were preserved;
no active job was interrupted. The latest packaged release remains `0.1.0-preview.4`.
On 11 September, progress was refined to show accepted signal dates, the exact
unique candle requirement before archive checks finish, and a compact holding-window
explanation. It was installed and checked on the active native run without a
restart; no data acquisition or calculation behavior changed.
Daily price preparation now groups bounded archive reads and nearby missing
requests, initializes Historify once per acquisition scope and reduces repeated
artifact storage scans. Tests preserve required prices, cached candles, minute
behavior, cancellation and old checkpoint recovery. Controlled local acquisition
timing improved from 19.51s to 3.53s for a synthetic 16-symbol case; this is not a
live broker speed guarantee. The five-file research update was installed into the
normal app on 11 September after the active backtest completed. Restart checks
confirmed the worker online and all prior research records, broker code,
configuration and frontend build contents preserved. Native startup regenerated
compressed asset copies, verified against their unchanged original contents.
See [download performance](DOWNLOAD_PERFORMANCE.md) for the scope and limits.
Calendar exclusions now show the affected signal date and the saved calendar
range, distinguishing dates before/after that range from missing sessions within
it. Complete saved curves also supply neighboring session dates. This display
update was installed and checked in Chrome on 11 September; it clarifies existing
reports without changing stored exports, prices or calculations. Targeted checks:
19 result/HTTP tests and 18 packaging tests passed, with one Windows skip.
See the [implementation checkpoint](EXECUTION_STATUS.md)
for working journeys, remaining M1/M2 work and verification boundaries.

Frontend verification for the library increment: **41 tests passed** across the existing
portfolio journey checks, draft persistence/recovery and new library navigation;
TypeScript, scoped Biome and a production build passed. Browser checks also
covered light/dark layouts, keyboard focus restoration, deletion cancellation,
notes search and old-report access. Automated accessibility checks reported no
WCAG A/AA violations on the checked library, setup and study surfaces; this is
bounded coverage, not a whole-application accessibility certification.

The subsequent progress increment passed **62 frontend tests**, native acquisition
and Optuna regressions, controlled price preparation, a cache-only repeat,
selected exact replay and restart checks. Detailed counts and scope are recorded
in the [implementation checkpoint](EXECUTION_STATUS.md).

Backend verification: **52 library/storage tests passed**, including real
Optuna/VectorBT calculation, selected replay, concurrent edit/submission races,
ownership, populated migration, retention and backup/restore. A Windows
maintenance failure with long destination paths was reproduced and corrected;
deep backup/restore, failure cleanup and containment have regression coverage.
The 100-cycle handle check remained within its bound. Ruff and whitespace checks
passed. A final native-harness restart preserved authentication, drafts, versions,
study/replay links and the original export bytes.

## Published preview baseline

The native **Backtest & Optimize** workflow is implemented: CSV inputs, automatic
native price preparation, shared-account VectorBT backtests, Optuna searches,
later-period checks and exact saved replay. An optional NautilusTrader Linux/WSL
runtime uses the same workflow with its declared execution rules.

This is an installable preview of the declared scope. Broader broker, Docker and
cross-version upgrade acceptance remains open. [Release notes](releases/0.1.0-preview.4.md),
[installation](DISTRIBUTION.md) and the [system map](SYSTEM_MAP.md) describe the
public distribution.

## What is delivered

| Area | Implemented scope |
| --- | --- |
| Portfolio | One to eight long NSE cash-equity CSV signal strategies, separate rules and allocations, one shared engine account. |
| Inputs | Upload CSV or reuse account-scoped saved signals; selecting a saved source starts no download. Daily and timed CSV examples are available in a collapsed help section. |
| Data | Automatic daily/one-minute selection, finest required interval across the account, full search-window planning, Historify reuse and missing-only native broker acquisition. |
| VectorBT | Real 0.28.5 portfolio calculations, daily/intraday/multiday execution, native fills, cash and fees, with reconciled strategy contributions. |
| NautilusTrader | Real 1.231.0 Linux BacktestEngine, independent strategy/position identities, shared INR cash and daily/minute inputs under a recorded OHLC model. |
| Optimization | Real Optuna 5.0.0 TPE or grid over selected settings and allocations, bounded trials, objectives and version-bound recovery. |
| Coverage | A fixed eligible signal cohort before trials; explicit price/instrument exclusions and no invented prices. |
| Later period | Earlier-only selection and a separate later simulation with fresh capital; positions cannot cross the boundary. |
| Results | Combined account, strategy contributions, Trades/Trials/Settings, saved runs and exact evidence export. |
| Replay | Recorded settings and frozen inputs; no new download or optimization. |
| MCP | Twelve account-scoped research tools through existing OpenAlgo authentication, explicit remote research scopes and bounded responses. |
| Handoff | Selected strategy-definition export with execution disabled. |

VectorBT and Optuna TPE are defaults. Nautilus is available in advanced settings
when its runtime is installed. Unsupported settings are not silently changed.
Older scanner reports retain their original evidence and execution policies.

Preview.4 also corrects recognized native NSE calendar seed errors with an
idempotent migration that preserves custom entries. Calendar planning follows
actual entry and holding requirements, including special sessions and optimizer
ranges. Worker shutdown preserves resumable progress. The ordinary Fyers history
adapter accepts its explicit successful no-data response and propagates exhausted
or malformed requests instead of returning a partial success.

## Verification at this preview

| Check | Result and scope |
| --- | --- |
| Final Windows research suite | **774 passed, 42 skipped**, with one existing Pydantic warning. Platform/optional checks remain separate from this run. |
| Additional targeted checks | Native calendar: **30 passed**. Fyers/history/acquisition targets: **105 passed**. These overlap the full suite and are not additive totals. |
| Native interface | **29 focused journey checks**, TypeScript, scoped Biome and production build; desktop/mobile keyboard interaction and CSV example downloads exercised. |
| Fresh Windows preview.4 ZIP | A fresh extracted directory and new locked environment passed setup/login, built assets, two-strategy real VectorBT calculation, real Optuna trials, exact selected replay, restart and export preservation. **40 artifact checks passed**. Graceful shutdown left no owned processes, listening test ports or worker lease. |
| Windows installation boundary | The fresh-directory check used an existing Windows host and cached packages with controlled Historify candles. It was not a clean OS image or a real broker login. |
| Linux installation | Earlier preview installation with new locked core/Nautilus environments passed setup, real HTTP/worker calculations, exact replay and an idempotent populated reinstall. Account, configuration and exported reports survived reinstall; owned processes and ports were cleaned up. |
| Nautilus boundary | **29 real native Linux checks** and **10 instrument-metadata checks**, plus cancellation, malformed response and repeated-run cleanup coverage. Real calculations through the Windows/WSL bridge completed. |
| Real broker path | Fyers daily preparation and acquisition of an absent minute window were exercised in an existing OpenAlgo installation. Frozen OHLC matched its native Historify archive; replay and subsequent archive reuse were verified. |

The daily archive-reuse check still made requests for uncovered windows that
returned no usable new candles. Zero newly stored candles does not imply zero
broker requests. Exact saved replay performs no new acquisition.

The final Windows installation check preceded publication preparation and frontend
dependency patches. Its calculation code and Python dependency locks remain the
tested preview.4 baseline; the frontend is rebuilt and checked after its updates.
Release assets contain a file-hash manifest and checksums identifying their final
contents. Historical checks are recorded in [VERIFICATION.md](VERIFICATION.md).
Private inputs, accounts, databases and machine-specific receipts are excluded
from Git and release inventories.

## Data and execution rules

Historify remains the mutable native price archive. Missing required coverage goes
through the connected broker's OpenAlgo history service, is saved and read back
there, then is frozen for calculation. Date-only signals with daily execution
rules remain daily. Timestamped signals or explicit intraday rules select
one-minute data. Stops, targets and trailing rules alone do not force minute data.

Price and instrument eligibility consider each strategy's maximum allowed holding
window before optimization. A successful absent-price response or unavailable
master symbol can record an exclusion. Authentication, rate-limit, server and
unknown request failures remain resumable acquisition errors.

VectorBT entry-bar protection and Nautilus's modelled OHLC matching are distinct
policies. OHLC-derived events are not observed ticks. Nautilus checks raw prices
against supplied native instrument metadata without rounding or guessing historic
tick sizes. Shared-account results and strategy attribution reconcile to the
selected engine's results. See [CONNECTORS.md](CONNECTORS.md).

## Remaining boundaries

- Calendar admission covers 2025–2026 and rejects required special sessions with
  unconfirmed hours. Security-specific auction eligibility, closing-auction
  behavior and exchange matching chronology are outside this model.
- Real broker acceptance covers the recorded Fyers daily/minute cases. Other
  adapters have controlled checks, not universal live-account certification.
- Public CI built the Docker image and probed both locked Python environments.
  Full container setup, application startup, restart and restore acceptance remain
  separate from these build and dependency checks.
- The targeted NSE calendar migration and populated same-version reinstall are
  verified. Broad cross-version update, restore and rollback coverage, clean OS
  installation and unaided consumer acceptance remain open.

The connector does not import arbitrary engine programs or implement shorts,
derivatives, leverage, shared margin, corporate-action cashflows or observed-tick
replay. Nautilus additionally excludes trailing stops and configured nonzero
slippage. Optuna Dashboard and a general rolling walk-forward builder are outside
this preview. Research export does not activate paper/live strategies.
