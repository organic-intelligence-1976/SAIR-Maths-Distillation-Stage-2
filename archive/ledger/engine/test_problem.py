"""Minimal checks for the Problem object. Run: python3 -m engine.test_problem"""

from engine.problem import Problem


def test_normalization_and_star_notation():
    p = Problem.implication("x = x*y", "x   =  x ◇ x")
    assert p.hypotheses == ("x = x ◇ y",)
    assert p.goal == "x = x ◇ x"


def test_seed_shape_roundtrip():
    # Synthetic identifiers exercise the adapter independently of the competition registry.
    spec = {
        "id": "fixture_roundtrip",
        "eq1_id": 900001,
        "eq2_id": 900002,
        "equation1": "x = x ◇ (y ◇ x)",
        "equation2": "x = x ◇ x",
        "answer": True,
    }
    p = Problem.from_seed_problem(spec)
    assert p.provenance.label == "fixture_roundtrip"
    assert p.provenance.eq_ids == (900001,)
    assert p.provenance.goal_eq_id == 900002
    assert p.provenance.answer is True
    out = p.to_seed_problem()
    assert out == {
        "id": "fixture_roundtrip",
        "equation1": "x = x ◇ (y ◇ x)",
        "equation2": "x = x ◇ x",
    }


def test_equations_are_identity_ids_are_optional():
    p = Problem.implication("x ◇ y = y ◇ x", "x ◇ x = x")
    assert p.provenance.eq_ids == ()
    assert p.provenance.goal_eq_id is None
    assert p.to_seed_problem()["id"] == "adhoc"


def test_multi_hypothesis_representable_but_gated_at_seed_boundary():
    p = Problem(hypotheses=("x ◇ y = y ◇ x", "x ◇ x = x"), goal="x ◇ (y ◇ x) = y ◇ x")
    assert len(p.hypotheses) == 2
    try:
        p.to_seed_problem()
    except ValueError:
        pass
    else:
        raise AssertionError("expected the single-hypothesis gate to fire")


def test_bad_equation_rejected():
    for bad in ("x y", "x = y = z", " = x"):
        try:
            Problem.implication(bad, "x = x")
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected rejection: {bad!r}")


if __name__ == "__main__":
    tests = [fn for name, fn in sorted(globals().items()) if name.startswith("test_")]
    for fn in tests:
        fn()
        print(f"ok {fn.__name__}")
    print(f"all {len(tests)} problem tests passed")
