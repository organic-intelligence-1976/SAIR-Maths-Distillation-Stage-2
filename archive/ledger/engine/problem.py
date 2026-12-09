"""The Problem object — milestone 0, component 1 (minimal version).

A problem is stated in general mathematical terms: hypothesis equations and a
goal equation over a single binary operation, written as plain strings like
``"x ◇ (y ◇ x) = y"`` (``*`` is accepted and rewritten to ``◇``). Registry and
harness identifiers — ETP equation numbers, competition problem ids, known
answers — are optional *provenance*, never identity: nothing may require them
to function.

The frozen seed solver consumes problems as dicts with keys
``id``/``equation1``/``equation2`` and handles exactly one hypothesis
(baby_solver.py:13711 at revision 3912098). ``to_seed_problem()`` produces that shape and
enforces the restriction, so the general object degrades cleanly to the
current kernel's reach; multi-hypothesis problems are representable now and
wait for a more general kernel adapter.
"""

from __future__ import annotations

from dataclasses import dataclass, field

OP = "◇"


def _normalize_equation(text: str) -> str:
    """Rewrite ``*`` to the magma operator and canonicalize spacing around it."""
    eq = text.replace("*", OP).replace(OP, f" {OP} ")
    eq = " ".join(eq.split())
    if eq.count("=") != 1:
        raise ValueError(f"an equation needs exactly one '=': {text!r}")
    lhs, rhs = (side.strip() for side in eq.split("="))
    if not lhs or not rhs:
        raise ValueError(f"both sides of the equation must be nonempty: {text!r}")
    return f"{lhs} = {rhs}"


@dataclass(frozen=True)
class Provenance:
    """Where a problem came from. Optional labels only — never identity."""

    eq_ids: tuple = ()          # ETP registry numbers for the hypotheses, if known
    goal_eq_id: int | None = None   # ETP registry number for the goal, if known
    label: str | None = None        # e.g. a harness id like "hard3_0060"
    answer: bool | None = None      # known verdict — benchmark metadata, never consumed by solving


@dataclass(frozen=True)
class Problem:
    """hypotheses ⊢? goal, over one binary operation. Equations are strings."""

    hypotheses: tuple
    goal: str
    provenance: Provenance = field(default_factory=Provenance)

    def __post_init__(self) -> None:
        if not self.hypotheses:
            raise ValueError("a problem needs at least one hypothesis equation")
        object.__setattr__(
            self, "hypotheses", tuple(_normalize_equation(h) for h in self.hypotheses)
        )
        object.__setattr__(self, "goal", _normalize_equation(self.goal))

    @classmethod
    def implication(cls, hypothesis: str, goal: str, **provenance) -> "Problem":
        """The v1 shape: does one equation imply another?"""
        return cls(hypotheses=(hypothesis,), goal=goal, provenance=Provenance(**provenance))

    @classmethod
    def from_seed_problem(cls, spec: dict) -> "Problem":
        """Lift a competition-harness dict into the general object."""
        prov = Provenance(
            eq_ids=(int(spec["eq1_id"]),) if "eq1_id" in spec else (),
            goal_eq_id=int(spec["eq2_id"]) if "eq2_id" in spec else None,
            label=str(spec["id"]) if "id" in spec else None,
            answer=spec["answer"] if isinstance(spec.get("answer"), bool) else None,
        )
        return cls(hypotheses=(spec["equation1"],), goal=spec["equation2"], provenance=prov)

    def to_seed_problem(self) -> dict:
        """The dict shape the frozen seed solver consumes (baby_solver.py:13711 at revision 3912098)."""
        if len(self.hypotheses) != 1:
            raise ValueError(
                f"the seed solver takes exactly one hypothesis, got {len(self.hypotheses)}"
            )
        return {
            "id": self.provenance.label or "adhoc",
            "equation1": self.hypotheses[0],
            "equation2": self.goal,
        }
