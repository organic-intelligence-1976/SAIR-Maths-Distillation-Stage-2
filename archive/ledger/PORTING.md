# Engineering notes for a signature-general solver

Use the [frozen packed solver](https://github.com/organic-intelligence-1976/SAIR-Maths-Distillation-Stage-2/blob/3912098e99ac931b08b6c108a5da730d6ee3a73c/baby_solver.py) for these function names and line numbers. The proposed extension has three term operations: read a symbol, iterate its children, and rebuild a term with substituted children. A variable carries its name and sort. An application carries a symbol and a sequence of argument terms. A constant is a zero-argument application. The running [adapter](engine/problem.py) still represents equations as strings.

| Frozen implementation | What the proposed port would change |
|---|---|
| `parse_term` (1071), `term_to_str` (1104) | Parse variables declared by the signature. Use each symbol's arity, notation and precedence for Lean and TPTP rendering. |
| `pc_canon` (6458), `pc_unify` (6488), `pc_positions` (6514), `pc_replace_at` (6522) | Traverse children of arbitrary arity. Make rigid variables or constants explicit. Compare symbols and sorts during unification. Preserve the direction of non-equational statements. |
| `pc_paramodulants` (6557), `pc_saturate` (6603), `pc_render` (6998) | Keep each inference's substitution, position, parents and direction. Render a chain that a judge can independently check. The existing size/key ordering bounds the search; completeness would need a separate argument. |
| `ordered_completion_discover` (7144) | Map discovered edges to dependency nodes. Record a blocked edge with its parents so that failure to reconstruct one step can be revisited. |
| `prove_with_assumptions_detailed` (9442) | Check extra hypotheses through its named-assumption parameter. A first test would prove a two-hypothesis magma problem before adding groups or multiple sorts. |
| `make_true_code` (1288), `make_false_code` (1313), `eval_term` (1361), `goal_directed_model_finder` (2755) | Derive the Lean preamble from the signature and policy. Give each sort its own carrier and each operation its own table. Test model checking on a valid countermodel and on a deliberately incorrect table. |
| `MidpointBudgetPolicy` (244), `RenewableBudgetBroker` (353), `CandidateBlackboard` (5116), `classify_judge_failure` (5541) | Keep separate budgets per route and a record of which limit stopped it. Translate solver outcomes into evidence grades, attempts and agenda updates. |

## Operations that need new designs

Magma lemmas and infinite-countermodel families can live in a library whose entries declare the required signature. Collapse certificates would need a carrier per sort. Replace text-similarity comparisons with structural term distances so the choice of notation does not reorder related subgoals. A new scheduler would select agenda items based on the available instruments, budget and previous evidence.

Both sorts and operations matter to finite model checking. Enumerate a variable's carrier for its own sort and evaluate each function over its argument carriers. Exhausting assignments to a fixed model establishes a property of that model. Exhausting a bounded set of candidate models establishes only what the declared enumeration covered.

Unit equational reasoning is the first proposed extension. For larger first-order problems, an external prover could supply a TSTP derivation, a reconstruction step could propose a sequence of lemmas, and Lean could check each under a stated budget. Capture unproved lemmas alongside successful ones. Predicate logic, clause handling, and induction each need new proof support before claiming results in those settings.

## Candidate exit tests

- Compare matching, unification, replacement and canonicalization with the frozen solver on generated magma terms. Include noncommutative examples and multi-sort binder fixtures.
- Deliberately corrupt a finite operation table and check both acceptance and rejection under identical policy. Track the axioms of the rendered Lean certificate.
- Re-run a fixed suite with and without the proposer and compare the solved sets as well as work done by fallback routes. A truncated proposer response is a distinct event.
- Produce one checked non-magma certificate and one informative unfinished ledger for a different problem. Use the [group example](examples/group-inverse/group.p) as a first input.
- Interrupt and resume a partially solved case. Compare the full event sequence and resulting artifacts with a cold run. Measure whether saved facts reduce subsequent judge calls.
