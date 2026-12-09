# SAIR Mathematics Distillation Challenge

Reza Jamei worked on two stages of this competition. Stage 1 asked a model to predict whether one equation implies another in every magma, a set with a binary operation. Stage 2 asked the solver to produce evidence that a separate Lean judge could check.

## Stage 1 · The submitted prompt

The [final prompt, version 33](stage1/mathematician_v33.txt), was submitted on April 20, 2026. Reza Jamei placed third on the official Stage 1 leaderboard. The submission also appears in SAIR’s contributor network under Reza Jamei’s name as `EQT01-000122` (“MeDone”). The competition permits publication of submitted Stage 1 prompts. [Publication policy](https://github.com/SAIRcompetition/equational-theories-lean-stage2/blob/main/rules/overview.md#publication-policy) · [Official leaderboard](https://competition.sair.foundation/leaderboard/mathematics-distillation-challenge-equational-theories-stage1) · [Contributor network](https://competition.sair.foundation/contributor-network?competition=mathematics-distillation-challenge-equational-theories-stage1)

For a local evaluation of the prompt, use the [official Stage 1 judge and setup instructions](https://github.com/SAIRcompetition/equational-theories-stage1-judge). The prompt begins with algebraic checks. One asks whether a projection or modular operation satisfies the first equation for every input but fails the second for some input. Finding such an operation disproves the implication. If the checks leave the case open, the prompt predicts a verdict using structural features such as how often each variable occurs. A fallback prediction can be wrong; it supplies no certificate.

The earlier v5 prompt generally defaulted to false on unresolved cases. Version 13 replaced that default with a small decision tree. Version 33 retained the tree and asked the model to write out at most two substitutions when trying a derivation. It also compared the operation counts on the two sides of the implication. Later drafts made parts of the instructions more explicit, but those edits reduced accuracy in the project’s development comparisons.

## Stage 2 · The solver and its evidence

For one example, open the [six-element countermodel](../../evidence/case_study_native_skew_hard1_0009.md). It gives the two equations and the complete multiplication table. Substituting all 216 triples verifies the first equation in every case, while the second fails on 54. Other worked cases include a [proof using intermediate lemmas](../../evidence/case_study_hard3_0231_true.md) and a [countermodel using an infinite carrier](../../evidence/case_study_hard2_0027_symbolic_countermodel.md). The [evidence index](../../evidence/README.md) links the associated records.

Four historical single-file solver versions are preserved directly in this repository. Each matches the corresponding archived source byte for byte.

| Source date | Solo | Marathon |
|---|---|---|
| August 31, 2026 | [Solo solver](../../submission/solver.py) | [Marathon solver](../../submission/marathon_solver.py) |
| September 1, 2026 | [Solo GPT-OSS solver](../../submission/solo_gpt-oss.py) | [Marathon GPT-OSS solver](../../submission/marathon_gpt-oss.py) |

The project’s submission log records all four uploads before the deadline in the competition’s Anywhere-on-Earth time zone.

The [project README](../../README.md#environment-setup) explains how to set up the official judge and run the scripted examples. The [credits](../../CREDITS.md) identify the competition infrastructure, the Equational Theories Project corpus and the public solver work that informed the implementation.
