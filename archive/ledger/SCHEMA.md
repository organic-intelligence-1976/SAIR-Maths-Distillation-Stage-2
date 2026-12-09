# Proof ledger schema v0

A design for sharing partial progress on a formal proof. The stores, validation rules, exports, and service interfaces in this specification are proposed. The [prototype](README.md) implements the input problem adapter. Paths below under `engine/ledger/`, `engine/judge/` and `judge/policy.py` name proposed components.

The schema was designed against the [frozen competition solver](https://github.com/organic-intelligence-1976/SAIR-Maths-Distillation-Stage-2/tree/3912098e99ac931b08b6c108a5da730d6ee3a73c). Code line numbers referring to the frozen solver use that revision. Record family names and proposed module names are preserved for future implementation. M1 denotes the planned schema-validation milestone. M4 denotes the first planned runtime evaluation, when an engine would size subgoals against measured proof-search capacity.

## 1. Per-problem directory layout

One directory per problem. The event stream is the source of truth; `ledger.json` is a cache
rebuilt by replaying events, so a crash between the two leaves a consistent, replayable state.

```
ledgers/<problem_id>/
  ledger.json         manifest + materialized view (a cache; rebuilt from events.jsonl)
  facts/<id>.json     one FACT record per proven midpoint / result / countermodel
  facts/<id>.lean     the Lean artifact each Fact points at (its VerificationRecord's target)
  conjectures/<id>.json   one CONJECTURE record per formally-stated unproven claim
  attempts.jsonl      append-only ATTEMPT records (failed or non-decisive work)
  agenda.json         the AND/OR DAG of AgendaNodes (decomposition proposals)
  instruments.json    the INSTRUMENT registry + each instrument's self-written status
  events.jsonl        the provenance stream (append-only source of truth)
  artifacts/          TSTP outputs, model tables, raw proposer output, rescued inputs
  lean/               per-problem Lean project (lakefile pinned to the Mathlib rev;
                      Problem.lean declares the signature; Facts/F<id>.lean per Fact)
```

`problem_id` is the sha256 of the canonical form (declared signature + alpha-canonical
statements sorted by canonical key) — a **checked identity, never a registry number**
(engine rule: equations are identity, registry numbers are provenance). The proposed bundle and Lean exports would support interchange. A Lean view would emit checked facts as theorems and open conjectures as stubs.

## 2. Manifest — `ledger.json`

- **`schema_version`** `"ledger-v0"`; **`producer`** `{system, version, host}`.
- **`problem_id`** — sha256 of the canonical statement set (above). **`structural_id`** — the
  same hash after canonical relabeling of sort and symbol names within arity class (exhaustive
  over permutations when ≤6 symbols, else declared names); used for **duplicate detection
  across TPTP files, never for identity** (closes the "same group problem, two ids" gap).
- **`problem`**:
  - `signature` `{sorts:[name...], symbols:{name:{arity, arg_sorts, result_sort,
    notation{kind: infix|prefix|constant, text}}}}`. *Magma instance:* `sorts=[G]`,
    `symbols={◇:{2,[G,G],G,infix}}` — one adapter.
  - `statements:[Statement]`, `goal: Statement`.
  - `forms` `{lean {preamble_id, axiom_policy_id}, tptp {form: CNF|FOF|TF0, text}}`.
  - `provenance_aliases` `{etp_eq_ids?, tptp_name?, harness_label?, known_answer?}` —
    benchmark metadata only; nothing in the engine may require one to function.
- **`Statement`** `= {id, tptp_role, formula_lean, formula_tptp, vars_with_sorts,
  canonical_key}`.
  - `tptp_role ∈ {axiom, hypothesis, conjecture, negated_conjecture, plain, lemma}` — the selected subset used in this design.
  - `canonical_key` is alpha-renamed in traversal order; **converse-merged ONLY for
    equations** (an equation-specific option, not a property of Statement).
- **`problem_status`**: `{szs, level, rung_summary, banked_best, closed_by_route,
  proposer_load_bearing, fallback_load_bearing}`.
  - `szs ∈ {Theorem, CounterSatisfiable, Unknown}` — [SZS ontology](https://tptp.org/UserDocs/SZSOntology/).
  - `level ∈ {proved(fact_id), refuted(fact_id), partial}`.
  - `rung_summary {proved, bound, refuted, open}` records the status of each agenda item (G2).
- **`feedback_regime`** — a STRUCTURED object, never an enum:
  `{label, judge_reachable, feedback_channel ∈ {interactive, deferred, none},
  judge_latency_class ∈ {seconds, minutes, offline}, budget_per_problem_s, parallelism,
  hardware_note}`. Presets in `engine/ledger/regime.py`: `interactive_judge_300s` (Solo),
  `emit_once_no_judge_1000s` (Marathon), `local_lean_unbounded` (LEDGER). **Every reported
  number states its regime hash**; thresholds and difficulty are keyed by regime hash, never
  reused across regimes.
- **`toolchain`** `{lean_version, mathlib_rev, judge_policy_id, seed_kernel_rev,
  instrument_versions}`. Any mismatch on resume marks Facts `stale_needs_recheck`.
- **`reach_profiles`**: `[ReachProfile]` where
  `ReachProfile = {id, instrument, configured_caps {rounds, max_eqs, term_size, depth,
  budget_s, node_cap...}, measured {probe_set_id, fixed_point_facts,
  closure_size_by_cap [(cap, facts)], orientation_effect {facts_with_converse},
  rungs_closed_within_budget, measured_at, event_id} | null}`. This records the instrument’s
  observed reach at a given limit. `AgendaNode.sized_for` points at a profile; G3 warns when
  `measured` is null and *fails* at M4+ when an engine-emitted (not hand-written) ledger sizes
  agenda nodes against unmeasured reach.
- **`library_refs`**: `[{entry_id, kind, consumed|produced, event_id}]`.

---

## The one hard invariant

> **A `Fact` exists only if it points at an artifact file *and* carries a
> `VerificationRecord` from a trusted verifier (a Lean verifier, or byte-identity of an
> already-certified Fact) with declared toolchain and axiom policy. Everything else is a graded
> `Conjecture` with instrument-stamped evidence. Every `Attempt` names the `Bound` that
> stopped it and carries a proposal. Every `AgendaNode` records the measured kernel reach it
> was sized for. Every `Instrument` declares the checks it can certify.**

Python checkers, `is_counterexample`, ATP SZS claims, and LLM text can never write a Fact's
verification. A checker-verified or model-checked certificate is the *ceiling for non-Lean
evidence* — grade 3 `Conjecture` evidence — and is promoted to a Fact only through a Lean
`VerificationRecord`.

---

## 3. `FACT` — `facts/<id>.json` + `facts/<id>.lean`

A proven midpoint, final result, or countermodel.

- **`statement`**, **`scope`** `∈ {problem_local, theory_level (universal over the hypotheses
  only; reusable across problems with the same hypotheses), library}`.
- **`artifact`** `{path, sha256, bytes, artifact_form, lean_shape, lean_module}`:
  - `artifact_form ∈ SZS {Proof, CNFRefutation, Model}`.
  - `lean_shape ∈ {calc_chain, have_ladder, exact, opaque_tactic_close (grind/simp/decide),
    finite_model_table, symbolic_model}`.
  - `lean_module` — module name inside `lean/`.
- **`verification`** — a `VerificationRecord`:
  `{verifier, verifier_version, config {toolchain hash, imports, axiom_allowlist,
  maxHeartbeats, timeout_s}, verdict, axioms_reported, seconds, verified_at, event_id}` where
  `verifier ∈ {lean_kernel_local (engine/judge/lean_judge.py),
  lean_independent (lean4export + lean4checker or nanoda),
  lean_judge_external {name, policy, toolchain_note},
  byte_identity_of(fact_id)}`.
- **`status`** `∈ {certified (lean_kernel_local or lean_independent),
  certified_external (inherited acceptance from a named external judge with recorded policy;
  NOT reusable across sessions until re-checked locally), stale_needs_recheck,
  retracted{cause, event_id}}`.
- **`derivation`** `{route (neutral stamp `instrument:mechanism:params`, e.g.
  `seed_kernel:instantiation_closure:d=3:slots=2:haves=40`),
  producer {kind ∈ {kernel, atp, llm, human, library}, identity, cost {cpu_s, wall_s, tokens,
  usd}}, parents:[fact_ids], proposer_load_bearing, fallback_route, sized_for: reach_profile_id,
  library_entry?}`.
- **`honesty`** `{minimality ∈ {minimal, sufficient_not_minimal, unknown},
  load_bearing_subset: fact_ids|unknown}`.

**F1** — `status certified/certified_external` requires `artifact.sha256` matching the file AND
a `VerificationRecord` whose `verifier` is a Lean verifier or `byte_identity_of` a certified
Fact. Python checkers and `is_counterexample` can NEVER appear in `Fact.verification`.
**F2** — a Fact with `lean_shape = opaque_tactic_close` must have verifier
`lean_kernel_local` / `lean_independent` / `lean_judge_external` (never `byte_identity` alone).
**F3** — `certified_external` Facts become `stale_needs_recheck` the moment a local judge
exists (toolchain-mismatch rule) and cannot be parents of a `certified` Fact.

---

## 4. `CONJECTURE` — `conjectures/<id>.json`

Any formally-stated unproven claim, including banked candidates and claims about the problem.

- **`statement`**; **`kind`** `∈ {midpoint, goal_candidate, countermodel_candidate,
  problem_property (e.g. holds_in_all_finite_models), construction_family_claim}`.
- **`evidence`**: `[Evidence]` (see below).
- **`grade`** — the best evidence grade (ordered, neutral names):
  - **3** — checker/model-verified (a Python checker over calc/exact/have shapes, or
    `is_counterexample` over an explicit finite table). *Ceiling for non-Lean evidence.*
  - **2** — native-explicit (a calc/have chain not yet Lean-checked).
  - **1** — native-bare-grind (a bare grind/simp body, unchecked).
  - **0** — LLM/unverified (LLM text, an ATP SZS claim without replay, a registry entry).
- **`status`** `∈ {open, refuted(attempt_id → countermodel fact_id), promoted(fact_id),
  retracted{cause}}`.

**C1 never-downgrade** — `banked_best` grade is monotone; a later lower-grade candidate for the
same statement is recorded as evidence and never replaces `banked_best`.
**C2** — grade 3 is the ceiling for non-Lean evidence; promotion to a Fact happens only through
a Lean `VerificationRecord`.

### `EVIDENCE` (an entry in `Conjecture.evidence`)

`Evidence = {kind, grade, instrument {name, version, config_hash, flags}, falsified_by (what
observation kills it), event_id, payload}`. Kinds:

- `no_countermodel_to_order_n {n, finder, search_scope}` records the bounds of the search.
- `holds_in_k_instances {k}`.
- `atp_claim {szs_status, prover, proof_format ∈ {tstp_cnfrefutation, twee_text,
  cpc|alethe|lfsc, smtlib2_log}, proof_path}`.
- `unverified_certificate {artifact_path, grade}`.
- `registry_claim {source, entry}`.
- `checker_verified {checker, scope}`.
- `model_checked {model_check_version, two_sided_selftest_passed}`.

---

## 5. `ATTEMPT` — `attempts.jsonl` (append-only)

Failed or non-decisive work at rung or problem level.

- **`target`** `{statement_id, level ∈ {rung, problem}}`.
- **`instrument`** + **`instrument_config`** — judge/prover config on *every* failure.
- **`route`**; **`dedupe_key`** `= hash(target canonical_key, instrument, config_hash)` identifies repeated attempts with the same settings
  (seed `_DECISIVE_TRUE_JUDGE_REJECTIONS`).
- **`budget`** `{requested, consumed, clock ∈ {cpu, wall, cpu_with_wall_cap}, limit_clock}`.
- **`load`** `{parallelism, contention_note}`.
- **`bound`** — a `Bound` (see below). Every Attempt names the bound that stopped it.
- **`completeness_claim`** `∈ {none, exhausted_within_bound, categorical}`, *orthogonal to*
  `bound`.
- **`cause`** — a `Cause` (see below).
- **`decisive`** `: bool` (REFUTED, CATEGORICAL → true; BOUND, EXHAUSTED_FAMILY, DEFERRED →
  false — "counterexample_found is decisive; budget-limited is not false").
- **`five_questions`** `{what_tried, what_proved_or_generated, why_failed, useful_next,
  avoid_repeats[]}`.
- **`proposal`** — an `AgendaNode | null`: *cause of death with a proposal attached*.
- **`telemetry`** `{stop_reason, facts_generated, progress_trend (facts/s over the last quarter
  of the budget), closest[:4], fixed_point_reached: bool}`.

### `BOUND` (the resource limit that stopped an Attempt)

`Bound = {kind, name, value, lifts_by}` where
`kind ∈ {cap, size, depth, clock, no_proposal, no_cp_within_size_N, policy, infrastructure}`
(also `tokens, heartbeats, instance_count, none` as instrument-level refinements), and
`lifts_by ∈ {resource {resource, direction}, clock, rung_split, mechanism_change, instrument_change}`.
A `size` cap owned by judge policy is `policy` code `over_policy_size` (judge/policy.py), never
a schema constant.

### `CAUSE` (the cause-of-death taxonomy)

`Cause = {class, code, szs_status?}` where
`class ∈ {REFUTED, CATEGORICAL, BOUND, EXHAUSTED_FAMILY, KERNEL_REJECTED, INFRASTRUCTURE,
PROPOSER, DEFERRED, POLICY}`. `code` is drawn from the union of three existing vocabularies:

- **SZS no-success** — `{GaveUp, Timeout, ResourceOut, Unknown, Error}` ([SZS ontology](https://tptp.org/UserDocs/SZSOntology/)).
- **Lean-side `classify_judge_failure`** — `{grind_instance_limit, heartbeat_limit,
  lean_timeout, unknown_identifier, type_mismatch, disallowed_sorry,
  unsolved_goals, grind_failed, lean_syntax_error, judge_infrastructure_error}`
  (`frozen baby_solver.py:5541-5569`).
- **kernel/search** — `{small_model_refutation, finite_search_prohibited, search_exhausted,
  max_eqs, max_rounds, time_budget, node_cap, assignment_cap, no_cp_within_size_N,
  duplicate_decisive_rejection, unbound_variable_at_rewrite}`; **proposer** —
  `{no_proposal, truncated, provider_error, protocol_repair_rejected, restated_hypothesis}`;
  **DEFERRED** — `{deferred_unverified_candidate}` (a bank, not a rejection).

**A1** — `bound.kind = clock` rows are never problem-level results.
**A2** — `completeness_claim ≠ none` only if the instrument declares
`reduction_ordering_declared=true` (for `exhausted_within_bound` over a rewrite closure) or the
claim is `categorical` with a proof reference; otherwise the cause is `no_cp_within_size_N`.
**A3** — `INFRASTRUCTURE` never changes any statement's status ("judge=timeout reads like a
verdict").
**A4** — if `bound.kind = clock` then `lifts_by ∈ {rung_split, mechanism_change,
instrument_change}`; `lifts_by = clock` (a bounded clock raise) is permitted **at most once**
per `(target, instrument)` and only when `telemetry.progress_trend > 0` and
`fixed_point_reached = false` (record the measured progress that justifies the extension).
**A5** — every Attempt carries `bound`, `completeness_claim`, `instrument_config`, and
`five_questions`.

---

## 6. `AGENDA` — `agenda.json` (an AND/OR DAG)

Lifted from the seed's `ObligationNode` (`research_system/obligations.py`).

`AgendaNode = {node_id, proposal_type, statement?, family_id, mechanism, depends_on (AND),
alternative_group (OR), advances, status, attempts, reopen_count, reopen_novelty,
sized_for: reach_profile_id, proposer {kind, identity, library_entry?}, priority,
origin_attempt_id}` where
`proposal_type ∈ {statement, construction_family{family, params}, rung_split{of},
instrument_call{instrument, args}, resource_raise{resource, from, to}}` and
`status ∈ {proposed, active, proved(fact_id), refuted(attempt_id), retryable, blocked(reason),
superseded}`.

**G1** — `proved/refuted` require a `fact_id` / `attempt_id`.
**G2** — each agenda item has its own recorded status.
**G3** — `sized_for` must reference a `ReachProfile`; the `measured` block is required for
engine-emitted ledgers from M4 (warning before then).

---

## 7. `INSTRUMENTS` — `instruments.json`

The registry plus each instrument's self-written status.

`Instrument = {name, kind, version, config_hash, availability {installed, path, census_event},
trust_class ∈ {trusted_verifier, untrusted_proposer, routing_only}, cost_model,
reach_profile_id, proof_format_emitted, can_certify:[...], cannot_certify:[...],
reduction_ordering_declared, status}` where
`kind ∈ {kernel_search, model_finder, atp, sat_smt, lean_judge, checker, model_checker,
proposer_llm, proposer_human, proposer_external}` and
`status ∈ {available, blind{reason, evidence_ref}, exhausted_to{bound}, failed{infra,
not_a_verdict:true}}`.

**I1** — status transitions to `blind`/`exhausted` are written by the instrument (or the
scheduler on its behalf) with an `evidence_ref` into *this ledger's own* conjectures/attempts —
never read from problem metadata (this inverts the seed's `finite_status` registry gate,
`baby_solver.py:805-830`).

**Only two components may write a Fact's `VerificationRecord`:** `engine/judge/lean_judge.py`
(verifier `lean_kernel_local`) and `engine/judge/independent.py` (`lean_independent`).
Everything else — seed kernel, ATPs, model finders, checker, model_check, LLM agents, humans,
Aristotle — writes only Conjecture / Attempt / AgendaNode / Event records. Route stamps are an
explicit `with instrument.route(...)` context consumed once; any path not instrumented cannot
commit (fail-safe).

### `LIBRARY` — `library/entries/<id>.json` (referenced by `library_refs`)

`LibraryEntry = {entry_id, kind ∈ {proposer_lesson, mechanical_route, model_family},
signature_scope (MAGMA | pattern over Signature | any), trigger {structural pattern}, payload,
deployability ∈ {candidate, measured_in_distribution, measured_out_of_distribution, deployed},
evidence [ledger_ids, measurement runs with regime hash], supersedes?: entry_id,
origin {fact_ids with proposer_load_bearing=true}}`.

**L1 (promotion rule)** — a `mechanical_route` entry must either carry
`supersedes=<proposer_lesson id>` whose `deployability ≥ measured_out_of_distribution`, or a
`promotion_exception {reason, date}`; the validator fails otherwise. This makes
"LLM-side fix first, then mechanize" executable.

---

## 8. `EVENTS` — `events.jsonl` (the provenance stream, source of truth)

Generalizes the seed's `ATTRIBUTION` lines and the Marathon route stamps. Kinds:
`session_start{regime, preregistration?}`, `session_end`, `proposed`,
`route_fired{route, budget_account, cost, outcome, fallback: bool}`, `verified`, `banked`,
`upgraded`, `retracted{cause}`, `conflict{refuted_after_proved|proved_after_refuted}`,
`toolchain_change`, `reach_measured`, `instrument_status_change`, `resume{lifts_applied}`,
`library_consumed`, `library_produced`.

**E1** — append-only; every Fact/Conjecture/Attempt cites `event_id`s; **retraction is an
event, never a delete**.

### The validator — proposed checker

It would check **F1–F3, C1–C2, A1–A5, G1–G3, I1, L1, E1**, `dedupe_key` uniqueness, the sha256 of
every artifact, and that the corrupted negative cases fail (one negative case for each invariant). A future implementation should reject corrupted records as well as accepting valid ones.
