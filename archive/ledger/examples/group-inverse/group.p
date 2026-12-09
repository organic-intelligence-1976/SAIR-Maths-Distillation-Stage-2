% GRP UEQ prelude — a non-magma, multi-symbol unit-equational problem for LEDGER V1(b).
% Signature: mult/2 (infix *), inverse/1, e/0 (three symbols, one sort) — NOT a single magma op.
% Theorem: in a group, the left inverse is a right inverse:  inverse(X) * X = e  |-  X * inverse(X) = e
% Hand-written 2026-09-06 as the first UEQ target; SZS: Unsatisfiable expected (theorem holds).
cnf(left_identity,  axiom, mult(e,X) = X).
cnf(left_inverse,   axiom, mult(inverse(X),X) = e).
cnf(associativity,  axiom, mult(mult(X,Y),Z) = mult(X,mult(Y,Z))).
cnf(goal,           negated_conjecture, mult(a,inverse(a)) != e).
