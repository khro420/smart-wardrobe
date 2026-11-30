"""Schema-only comparator controls; synthetic predicates, no request/model calls.

These cases were authored without consulting reserved acceptance inputs.
"""
from copy import deepcopy

from app.application.outfit_review.review_semantic_comparison import ast_equal


def leaf(value, *, binding=None, category=None):
    return {
        "op": "atom",
        "attribute": "synthetic_attribute",
        "value": value,
        "role": "synthetic_role",
        "category": category,
        "quantifier": "exists",
        "binding": binding,
    }


def conjunction(*children):
    return {"op": "and", "args": list(children)}


def disjunction(*children):
    return {"op": "or", "args": list(children)}


def negate(child):
    return {"op": "not", "arg": child}


def test_alternative_values_do_not_erase_member_category_guard():
    first = disjunction(
        leaf("value_a", binding="member", category="category_a"),
        leaf("value_b", binding="member", category="category_a"),
    )
    second = deepcopy(first)
    for child in second["args"]:
        child["category"] = "category_b"
    assert not ast_equal(first, second)


def test_alternative_value_guard_can_equal_explicit_same_member_category():
    expected = disjunction(
        leaf("value_a", binding="member", category="category_a"),
        leaf("value_b", binding="member", category="category_a"),
    )
    explicit = {
        "op": "member",
        "role": "synthetic_role",
        "quantifier": "exists",
        "binding": "arbitrary_symbolic_id",
        "args": [
            {
                "op": "atom",
                "attribute": "category",
                "value": "category_a",
                "category": None,
                "role": "synthetic_role",
                "quantifier": "exists",
            },
            disjunction(leaf("value_a"), leaf("value_b")),
        ],
    }
    assert ast_equal(explicit, expected)


def test_negated_independent_conjunction_is_not_conjunction_of_negations():
    first = leaf("value_a")
    second = leaf("value_b")
    assert not ast_equal(
        negate(conjunction(first, second)),
        conjunction(negate(first), negate(second)),
    )


def test_demorgan_equivalence_preserves_independent_existential_scope():
    first = leaf("value_a")
    second = leaf("value_b")
    assert ast_equal(
        negate(conjunction(first, second)),
        disjunction(negate(first), negate(second)),
    )


def test_associative_conjunction_preserves_same_member_binding():
    first = leaf("value_a", binding="member")
    second = leaf("value_b", binding="member")
    third = leaf("value_c", binding="member")
    assert ast_equal(
        conjunction(first, conjunction(second, third)),
        conjunction(first, second, third),
    )


def test_conditional_consequent_does_not_erase_binding_relationships():
    original = {
        "op": "if",
        "antecedent": leaf("trigger"),
        "consequent": conjunction(
            leaf("value_a", binding="same"),
            leaf("value_b", binding="same"),
        ),
    }
    independent = deepcopy(original)
    independent["consequent"]["args"][1]["binding"] = "different"
    assert not ast_equal(original, independent)


def test_duplicate_alternative_is_semantically_idempotent():
    first = leaf("value_a", binding="member")
    second = leaf("value_b", binding="member")
    assert ast_equal(disjunction(first, second, first), disjunction(first, second))


def test_optional_condition_cannot_match_a_mandatory_condition():
    condition = leaf("value_a", binding="member")
    assert not ast_equal({"op": "optional", "arg": condition}, condition)


def test_universal_condition_cannot_match_existential_condition():
    existential = leaf("value_a", binding="member")
    universal = deepcopy(existential)
    universal["quantifier"] = "all"
    assert not ast_equal(universal, existential)


def test_binding_names_are_symbolic_when_relationship_is_unchanged():
    first = conjunction(
        leaf("value_a", binding="author_symbol"),
        leaf("value_b", binding="author_symbol"),
    )
    second = deepcopy(first)
    for child in second["args"]:
        child["binding"] = "compiler_symbol"
    assert ast_equal(first, second)


def test_negation_cannot_commute_across_optional_scope():
    condition = leaf("value_a", binding="member")
    assert not ast_equal(
        negate({"op": "optional", "arg": condition}),
        {"op": "optional", "arg": negate(condition)},
    )


def test_conditional_cross_clause_binding_link_cannot_disappear():
    linked = {
        "op": "if",
        "antecedent": leaf("trigger", binding="linked_member"),
        "consequent": leaf("outcome", binding="linked_member"),
    }
    unlinked = deepcopy(linked)
    unlinked["consequent"]["binding"] = "another_member"
    assert not ast_equal(linked, unlinked)


def test_conditional_cross_clause_binding_link_can_be_alpha_renamed():
    original = {
        "op": "if",
        "antecedent": leaf("trigger", binding="first_symbol"),
        "consequent": leaf("outcome", binding="first_symbol"),
    }
    renamed = deepcopy(original)
    renamed["antecedent"]["binding"] = "second_symbol"
    renamed["consequent"]["binding"] = "second_symbol"
    assert ast_equal(original, renamed)


def test_disjunction_of_universals_cannot_become_universal_disjunction():
    first = leaf("value_a", binding="domain")
    second = leaf("value_b", binding="domain")
    first["quantifier"] = second["quantifier"] = "all"
    outer_disjunction = disjunction(first, second)
    inner_disjunction = {
        "op": "member",
        "binding": "domain",
        "role": "synthetic_role",
        "quantifier": "all",
        "args": [disjunction(first, second)],
    }
    assert not ast_equal(outer_disjunction, inner_disjunction)
