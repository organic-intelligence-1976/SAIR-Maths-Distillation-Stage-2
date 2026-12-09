# Ledger

When a theorem prover times out, what can the next attempt reuse? Ledger grew out of the SAIR equational-theories solver to investigate that question. Its central proposal is a proof ledger that preserves checked intermediate results, promising conjectures and a record of why each attempted route stopped.

| Available here | What it does |
|---|---|
| [Problem adapter](engine/problem.py) | Represents hypotheses and a goal and converts single-hypothesis problems to the competition solver's input format. |
| [Countermodel extractor](engine/tools/extract_closure.py) | Builds a Python module containing the public solver's finite-countermodel search and an entry point for trying it on a pair of equations. |
| [Group example](examples/group-inverse/group.p) and [E proof trace](examples/group-inverse/e-proof.out) | A hand-written, non-magma example with an independently reproducible automated theorem prover result. |
| [Schema](SCHEMA.md) and [design notes](DESIGN.md) | Specify the records, trust rules, proposed runtime, evaluation and steps for continuing this research. The persistent proof store and its validator were still design work. |

The Ledger code and design documents in this archive are released under the repository’s [Apache License 2.0](../../LICENSE). The draft schema is named `ledger-v0`.

## Try it

From this directory, run the five adapter checks. They require only Python 3.10 or later.

~~~sh
python3 -B -m engine.test_problem
~~~

The tests cover normalization, optional registry labels, invalid equations, and round-tripping through the single-hypothesis solver interface. To generate a standalone countermodel module, give the extractor a new output filename. Its default input is the packed solver at the root of this repository.

~~~sh
demo_dir=$(mktemp -d)
python3 -B engine/tools/extract_closure.py "$demo_dir/false_stage.py" &&
python3 -B -c "import runpy, sys; solve = runpy.run_path(sys.argv[1])['false_stage']; certificate, details = solve('x = x', 'x = y', budget=1); print(details); print(certificate)" "$demo_dir/false_stage.py"
~~~

Here the first equation holds in any magma, and a magma with distinct elements refutes the second. The search returns a candidate Lean certificate. The [SAIR solver guide](../../README.md) explains how to set up the official judge for certificate checking. Use the optional [tool census](engine/instruments/census.py) to see which local theorem provers you have installed.

If E is available, the command below reproves the [group example](examples/group-inverse/group.p). It uses a local executable and needs no account. The expected output includes `SZS status Unsatisfiable`. This says that the group axioms and the negated conjecture are inconsistent. The archived trace is evidence from E. Local Lean certification would be a separate step in the proposed ledger.

~~~sh
eprover --auto --proof-object examples/group-inverse/group.p
~~~

## Resume

Start with the record invariants in the [schema](SCHEMA.md) and the [first implementation step](DESIGN.md#first-implementation-step). For extending the proof engine, the [porting guide](PORTING.md) maps each proposed change to a function in the frozen solver. The [frozen SAIR seed](https://github.com/organic-intelligence-1976/SAIR-Maths-Distillation-Stage-2/tree/3912098e99ac931b08b6c108a5da730d6ee3a73c) contains all 117 original seed files. Use that revision for historical reproduction, including line-specific examples. The engineering prototype and research design are Reza Jamei's Ledger project. The seed retains its [SAIR credits](../../CREDITS.md). The original group example was written for Ledger, and its trace was generated with E 3.2.5.
