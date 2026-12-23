from fractions import Fraction
from itertools import combinations
from math import factorial


def shapley_vnd(
    member_ids: list[str],
    coalition_values: dict[frozenset[str], int],
) -> dict[str, int]:
    """Calculate exact shares, then distribute residual VND by largest remainder."""
    members = sorted(set(member_ids))
    count = len(members)
    if not 1 <= count <= 10 or count != len(member_ids):
        raise ValueError("provide between one and ten unique members")

    subsets = [
        frozenset(group) for size in range(count + 1) for group in combinations(members, size)
    ]
    if set(coalition_values) != set(subsets):
        raise ValueError("provide a value for every coalition, including the empty set")
    if any(type(value) is not int for value in coalition_values.values()):
        raise ValueError("coalition values must be integer VND")

    exact: dict[str, Fraction] = {}
    for member in members:
        exact[member] = sum(
            (
                Fraction(
                    factorial(len(subset)) * factorial(count - len(subset) - 1),
                    factorial(count),
                )
                * (coalition_values[subset | {member}] - coalition_values[subset])
                for subset in subsets
                if member not in subset
            ),
            Fraction(),
        )

    rounded = {member: value.numerator // value.denominator for member, value in exact.items()}
    total = coalition_values[frozenset(members)] - coalition_values[frozenset()]
    remaining = total - sum(rounded.values())
    ordered = sorted(members, key=lambda member: (-(exact[member] - rounded[member]), member))
    for member in ordered[:remaining]:
        rounded[member] += 1
    return rounded
