# Phase 0B.6 results and Phase 0 readiness

**Recommendation.** Begin Phase 1 after owner review. Both integrated
commands passed the currently applicable automated checks. This is evidence
for a development working tree. No production implementation, mathematical
correctness, qualification or release readiness is claimed.

## Checkout and changes

Initial and final HEAD `87e10feca2bea9eded568b8784b2569f8ed5e30ce1db83e3de0d1446b38680f4`
on `main` tracking `origin/main` locally. Initially clean. Index unchanged.
Three modified and four new files remain unstaged.

| File | Change |
| --- | --- |
| `scripts/check.sh` | New POSIX shell entry point, environment, stages and summary |
| `scripts/test.sh` | Optional private handoff of the fresh run directory |
| `scripts/check-coverage.py` | New report status, branch mode, file population and empty execution checks |
| `scripts/check-docs.py` | New offline inline link, fragment and code fence checks |
| `docs/development.md` | Quick start, interpretation, focused reruns and pre-push procedure |
| `docs/software-architecture-part-4.md` | Integrated levels and transition from scaffold to executable subjects |
| `docs/phase-0b-6-results.md` | This report |

No production, dependency, interpreter, wheelhouse, provisioning evidence or
Git hook changes. No installation, network operations, mutation runs or
publication.

## Commands, observations and timing

From the checkout root on the Linux x86-64 development VM, baseline runs
during integration gave the following results. Elapsed times use whole-second
wall clock readings inside the launcher. They are observations, not bounds.

| Command | Exit | Elapsed | Fresh local coverage directory |
| --- | ---: | ---: | --- |
| `sh scripts/check.sh level1` | 0 | 6 s | `coverage/runs/run.b18Whv4g` |
| `sh scripts/check.sh level2` | 0 | 8 s | `coverage/runs/run.9kW9Irrs` |

The following stages each exited 0 in both runs. Each command performed
the common work once. Level 2 replaced the smaller generation budget.

| Stage | Population and observation |
| --- | --- |
| Interpreter | Repository `.venv`, conventional GIL CPython 3.15.3, GIL active, GCC 13.3.0 |
| Development tools | Installed metadata matched direct pins for mypy 2.5.0, Ruff 0.17.8, pytest 9.2.0, Hypothesis 6.177.1 and coverage.py 7.18.0 |
| Architectural dependencies | 13 modules inspected, no forbidden path reported |
| Production mypy | Strict project configuration, 13 files clean |
| Development mypy | Ordinary checking with body checks for tests and scripts, seven files clean |
| Ruff lint | Production and tests, no fixes, clean |
| Ruff format | Diff only, 16 files already formatted |
| Pytest with coverage | Eight passing unittest methods through pytest, three infrastructure and five architecture, including negative import cases and FIFO rejection |
| Coverage review | Both statuses zero, JSON branch mode active, 13 matching source paths, zero statements and destinations |

The selected profiles were `level1` and `level2` with respective per-property
budgets of 100 and 1000. No permanent generated properties exist yet.
No duplicate unittest or uninstrumented suite is run. Whole-suite discovery
will include future unit, regression, integration, capability, negative and
fault-injection tests under `tests/`. Subject-specific selections still
require review.

Additional Level 2 stages all exited 0.

| Stage | Observation |
| --- | --- |
| Amendment 6 | 67 lexical cases, three pairs with 15 vector mutations each and 11 graphs |
| Amendment 6 follow-up | 33 review cases per pair and three updated proposal sets |
| Amendment 7 | Stale recognition, separate rejection, explicit revision and new VALID binding |
| Dependency consistency | pip 26.3 reported no broken requirements |
| Local documentation | README and Markdown under docs, 35 files, no unresolved supported links or unclosed triple-backtick fences |

Each amendment checker also reported 27 graph files, 12 validation checks
and 26 T results. These are the three offline checks identified by Amendment
7. Historical experiments are separate. The document checker covers simple
inline paths, heading fragments and explicit IDs. It cannot establish
semantic agreement or fully emulate Markdown rendering.

## Controls and outcome interpretation

The runner prints the initial HEAD and short Git status with index,
working-tree and untracked changes. Checks use the files on disk, including
eligible untracked sources. Keep the checkout quiescent. For the proposed
revision verify clean status and HEAD before and after the cumulative run
on the controlled Linux VM. Complete all applicable Level 1 and 2 reviews,
including both consumers of shared primitive changes, before pushing.
Retain the revision, command output, selections and applicable reports.

Commands use an allowlisted environment, private scratch home and temporary
directory, explicit local tools, isolated Python with assertions active and
pip configuration and index access disabled. The existing test launcher
controls plugin loading and Hypothesis storage. Inherited coverage startup
variables are absent before Python processes `a1_coverage.pth`. No gremlins
plugin or score is required. Check-only Ruff and the production and development
typing boundaries remain unchanged.

Each stage prints its result and failures retain the underlying exit code
in the summary. The overall failure flag persists across independent checks.
An unavailable interpreter stops dependent work. Incomplete source inspection
prevents downstream source readers from traversing suspect inputs. A failed
test or reporting command prevents coverage acceptance. The run directory
is handed back directly without parsing the terminal report or looking up
a previous run. It retains `.coverage`, `coverage.json`, `run.status` and
`report.status` outside tracked source. No output pipeline decides success.

## Failure demonstrations

Controls used temporary working copies with the current Git identity. The
accepted environment was left intact. The disposable copies were removed
after inspection.

- `sh scripts/check.sh --help` exited 0. Missing level, `invalid` and
  `level1 level2` each produced usage and exit 2.
- Without a local venv, Level 1 reported interpreter exit 127, incomplete
  checks and overall exit 1.
- A new untracked test assigned a string to an integer variable and asserted
  it equaled 2. Level 2 reported development mypy exit 1 and pytest exit 1.
  JSON remained available with run status 1 and report status 0. Coverage
  review was withheld. All three vector checks, pip and documentation passed
  subsequently. The overall exit remained 1.
- An untracked nested production probe with the same assignment error was
  discovered by dependency inspection, strict mypy and coverage. Level 1
  failed with mypy exit 1 and the expected 14 versus 13 scaffold failure.
  A deliberately broken Markdown link separately produced checker exit 1.
- In that copy only, removing the layout test from discovery and using a
  valid but unexecuted assignment let five tests pass. Coverage review still
  failed, overall exit 1. The trace showed the Hypothesis plugin and no
  gremlins registration despite inherited `PYTEST_PLUGINS` requesting it.
  Invalid inherited pytest and coverage settings did not override the run.

## Phase 0 readiness review

- **Established.** The accepted offline baseline and reconstruction procedure,
  reviewable metadata, regular packages, test organization, static boundaries,
  controlled profiles, fresh coverage reports and integrated checks cover the
  initial infrastructure objectives. Prior offline reconstruction evidence
  remains in force. It was not regenerated. Optional mutation experiments
  remain a separate developer choice.
- **Accepted limitations.** Both measured runs retained the visible
  `no-data-collected` warning for the 13 docstring-only initializers. The
  displayed 100% earns no credit. Static imports cannot prove authority or
  independent interpretation. Mypy cannot enforce external Any containment
  by itself. Review validation and assertions. Investigate tool malfunctions
  and unexpected warnings. No new warning disposition is requested.
- **First implementation.** Retire the fixed census in
  `Layout.test_inert_scaffold` and the matching empty exception in
  `scripts/check-coverage.py` together. Keep focused package initialization,
  discovery and shadowing checks. Add independently derived known answers,
  exact boundaries, negative cases and properties. Require zero missing
  statements and branch destinations for applicable deterministic subjects,
  including types, checked constructors and primitives. Review exclusions
  and raw counts. The current helper checks collection, without assigning
  future production categories or enforcing a blended percentage.
- **When subjects exist.** Measure construction and assurance separately,
  accounting for shared code in each. Reconcile test inventories and execution
  contexts, including child processes when applicable. Exercise actual
  authority boundaries, runtime capabilities, required fault injection,
  interoperability and all five verifier objectives in stripped distributions.
  Packaging, supported production versions, release evidence and Level 3
  decisions remain deferred.

No unresolved blocker or additional policy decision was identified for
Phase 1. Owner review of this infrastructure and acknowledgement of the
scaffold transition remain the next decision.
