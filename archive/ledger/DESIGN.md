# What a second prover should be able to reuse

A search that spends its entire budget on a theorem may still prove a useful lemma. A later solver needs the lemma, a checkable artifact, the assumptions and toolchain that accepted it, and a way to tell which part of the goal remains open. Ledger proposes storing those items in a per-problem directory. The [record specification](SCHEMA.md) gives the wire format. This document describes how the proposed service would use it.

## One attempt, three kinds of progress

A proposer supplies a proof step, lemma, countermodel, or way to break down a problem. The proposer can be a person, a language model or an automated theorem prover. The original design assigns the following responsibilities.

1. A **fact** carries an artifact accepted under a specific Lean and axiom policy. Checking a hash on resume identifies the artifact, and changing the environment triggers rechecking. Reusing a previously certified artifact requires the exact required inputs and policy. Tactic closures need a trusted check even if their text is familiar.
2. A **conjecture** carries evidence and a grade. A syntactically valid proof, sampled model or derivation from an external prover may be worth saving immediately. If a later candidate is weaker, preserve the stronger one. An accepted check can promote the recorded candidate. A failed check should carry the diagnostic.
3. An **attempt** records its target, instrument, configuration, consumed budget, stopping condition and proposed next action. A depth cap, a timeout, an exhausted finite model family and an interrupted judge each imply different next actions. Record whether a failure was about one subgoal, a particular search family or the whole problem.

The agenda links alternatives and dependencies. A useful proposal matches the measured reach of the current proof engine. If a prover cannot infer a conclusion in one jump, it might establish several smaller intermediate statements. Each checked one should survive even if the final step fails.

## How the proposed runtime would work

A single writer per problem locks the store, checks a proposed update and appends an event. The manifest and indexes can be rebuilt by replaying those events. A crash between the append and the index update should require only replay. Put a content digest, parent records, tool versions and policy identifier on a result. Record contradictions and retractions as events, so an earlier conclusion and the reason it changed can be audited.

The write path accepts certified facts, banks promising candidates, records a bounded stop, reports a rejected proof with its diagnostic, or records an infrastructure failure. Only an approved verifier can certify a fact. Launch the inherited solver in its own process to isolate per-problem state and resource limits. A cached proof check must account for the statement, declarations, artifact bytes, toolchain and policy. Recheck when any input relevant to trust changes.

On resume, recheck stale facts, skip already-disproved proposals and reopen blocked nodes only when a recorded limit or premise has changed. Show the proposer a compact view of the ledger. Preserve a complete event history for audit and deterministic replay. Give each fallback a separate budget and report when it supplies the accepted result. Otherwise aggregate scores can hide both repeated failures and machines on which the primary route never finishes.

A separate library would hold patterns transferable across problems. Record which proposer supplied a useful idea and which final verifier accepted it. Before replacing a proposal strategy with a fixed mechanical rule, compare both on held-out problems. This distinguishes a general discovery from a rule that happens to fit familiar examples. A simpler deterministic route can be tried first at runtime once its evidence supports that choice.

## Cases that shaped the records

| Case | What the ledger should distinguish |
|---|---|
| Direct proof | A trusted check establishes the goal. Separate the route that supplied it from other attempted routes. A sufficient proof may contain unnecessary lemmas. |
| Failed finite search | Which model family and sizes were tried? A finite search can miss a countermodel with an infinite carrier. An example from the [public SAIR record](../../evidence/case_study_hard2_0027_symbolic_countermodel.md) illustrates the distinction. |
| Candidate awaiting a judge | A quick checker may accept a plausible body before the full judge is available. Retain the candidate and grade. A later acceptance or rejection belongs to a new event. |
| External refutation replay | Split an external prover's trace into proposed lemmas, then check them individually. Record which steps were reconstructed and how much time that took. |
| A new signature | The [group input](examples/group-inverse/group.p) has multiplication, an inverse operation and an identity. Associativity, left identity and left inverse imply right inverse. E derives an inconsistency from the axioms plus a counterexample assumption. This leaves a proposed Lean replay with no Ledger-certified facts yet. |

## Scope beyond magma

Generalize the term representation to a signature giving each symbol's arity, argument sorts, result sort and notation. The magma operator then becomes one binary symbol on one sort. Normalize names deterministically within each statement and keep registry IDs as aliases. Structural equivalence under renaming can help detect duplicates, while a proof certificate must still name the actual statement and signature.

Term traversal, substitution, matching and goal decomposition are candidates for reuse. Equation orientation, solver-specific shortcuts, one-operation tables, and model checking need separate treatment when new symbols and sorts are introduced. For a finite interpretation, check each operation's arity and carrier, exhaust the hypotheses across all variable assignments, and retain a concrete witness for a refuted goal. Unit-equational group problems are a small first extension. Predicates, non-unit clauses, Skolem functions and induction add proof obligations that the magma adapter cannot express. A later first-order interface could accept TPTP problems, ask mature provers for candidate derivations, and reconstruct what it can in Lean.

## First implementation step

Implement a validator and event replay for a small, hand-authored ledger before adding search or model calls. Use a checked SAIR case and the group example above. Include deliberately corrupted records: a conjecture marked certified without a proof, a bounded search misreported as a refutation, an orphaned agenda node, a changed artifact digest and a cached verification whose toolchain no longer matches. Interrupt replay partway and check that restarting gives the same manifest and artifacts.

Then compare a resumed search with a fresh search on the same held-out problem and budget. Record newly checked facts, time and verifier calls saved, unsuccessful continuations, which fallbacks mattered and the fraction of the saved agenda that could actually be pursued. Compare two identical replay runs for repeatability. Benchmark results from the competition describe the predecessor solver; the proposed service needs this independent test.
