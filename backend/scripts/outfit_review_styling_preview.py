"""E12: concise offline styling hypotheses from the E6/E11 evidence only.

This is a presentation experiment, not an aesthetic oracle. Repetition/recorded
style hypotheses reuse E6; focal-point and pattern-competition judgments abstain.
No human opinions, new visual observations, replacements or scores are created.
"""
from copy import deepcopy

import outfit_review_manual_visual_feedback as e11

VERSION = "goal-aware-styling-preview-e12-0.1.0"
ASSESSMENTS = ("colour_connection", "style_goal", "focal_point", "pattern_competition")
POLICY = {
    "colour_connection": "E6's conditional colour-link hypothesis requires a scoped explicit goal, confirmed shared colours and reviewed placement. It is not a harmony verdict.",
    "style_goal": "E6's recorded-style continuity or intentional-mix hypothesis requires the exact explicit goal and known scoped labels. Different labels are not automatically a clash.",
    "focal_point": "Named colours and a central graphic do not establish whole-outfit salience. Withhold dominance/attention judgments without a reviewed styling opinion.",
    "pattern_competition": "Pattern names/counts do not establish scale, visual competition or the user's desired complexity. Withhold busy/clashing judgments and pattern-reduction advice.",
    "action": "Preserve existing requirement checks and clarification; never infer a clothing replacement. No justified change is not proof of a perfect outfit.",
}


def feedback(case, candidate, options=None, *, requested_assessments=ASSESSMENTS, **e11_inputs):
    if (not isinstance(requested_assessments, (tuple, list)) or not requested_assessments
            or any(not isinstance(x, str) or x not in ASSESSMENTS for x in requested_assessments)
            or len(set(requested_assessments)) != len(requested_assessments)):
        raise ValueError("Unsupported styling judgment; no aesthetic verdict or prescribed score is accepted")
    previous = e11.feedback(case, candidate, options, **e11_inputs)
    # Preserve all old output bytes/meaning when reviewed visual support or an
    # unambiguous representable goal is missing. Never invent a goal for a photo.
    if "manual_visual_evidence" not in previous:
        return previous
    goals = {g["criterion"]: g for g in case["goals"]}
    palette = goals.get("palette_goal_cohesion")
    style = goals.get("style_goal_relationship")
    def clear(goal):
        return bool(goal and goal["direction"] not in ("ambiguous", "out_of_scope") and not goal.get("unresolved_modifiers"))
    if not clear(palette) and not clear(style):
        return previous
    refs = previous["source_references"]
    layout_ref = refs.get("visual.manual.colour_placement")
    if layout_ref is None:
        return previous
    layout = layout_ref["typed_transcription"]
    garments = {g["id"]: g for g in case["garments"]}
    names = {id: e11.e6.words(g["category"]) for id, g in garments.items()}
    anchor, below = layout["garment_id"], layout["below_garment_id"]
    sections = {s["id"]: s for s in previous["sections"]}
    statements = []
    withheld = []
    supported = []

    def add(level, text, ids, evidence, policy):
        evidence = sorted(set(evidence))
        if any(ref not in refs for ref in evidence):
            raise ValueError("Missing styling interpretation premise")
        statements.append(dict(level=level, text=text, garment_ids=list(ids), evidence_ids=evidence,
            policy=policy, provenance="deterministic_presentation_of_reviewed_facts" if level == "fact" else
            "unvalidated_goal_dependent_hypothesis" if level == "subjective_interpretation" else "existing_procedural_boundary",
            reviewer_opinion=False))

    if "colour_connection" in requested_assessments and clear(palette) and {anchor, below} <= set(palette["scope"]):
        lower = garments[below]["colours"]
        shared = [a for a in layout["areas"] if lower["state"] == "observed" and a["colour"] in lower["values"]]
        basis = sections["colour"]["evidence_ids"]
        if shared and sections["colour"]["status"] == "owner_reviewed_layout_provisional_interpretation" and not (options or {}).get("intentional_colour_difference"):
            colours = e11.e6.join(a["colour"] for a in shared)
            add("subjective_interpretation", "The shared " + colours + " may help the " + names[anchor] + " and " + names[below] +
                " look connected for your coordination goal.", [anchor, below], basis, "colour_connection")
            supported.append("colour_connection")
            for area in shared[:1]:
                add("fact", area["colour"].capitalize() + " appears across the " + e11.e6.join(e11.LOCATIONS[p] for p in area["locations"]) +
                    " of the " + names[anchor] + " and in the " + names[below] + ".", [anchor, below], basis, "colour_connection")
            distinct = [a for a in layout["areas"] if a not in shared and "lower_front" in a["locations"]]
            if distinct:
                add("fact", "The " + e11.e6.join(a["colour"] for a in distinct) + " lower-front area sits above the " + names[below] + ".",
                    [anchor, below], basis, "colour_connection")
        else:
            add("uncertainty", "These details do not establish the colour relationship you want; different colours need not clash.",
                palette["scope"], basis, "colour_connection")
            withheld.append(dict(kind="colour_connection", reason="Unknown, incomplete, conflicting goal or no supported shared-colour relationship"))

    if "style_goal" in requested_assessments and clear(style):
        items = [g for g in case["garments"] if g["id"] in style["scope"]]
        known = len(items) >= 2 and all(g["style"]["state"] == "observed" and g["style"]["values"] for g in items)
        common = set.intersection(*(set(g["style"]["values"]) for g in items)) if known else set()
        basis = sections["style"]["evidence_ids"]
        ids = [g["id"] for g in items]
        if known and style["direction"] == "continuity" and common:
            add("subjective_interpretation", "The shared " + e11.e6.join(e11.e6.words(v) for v in sorted(common)) +
                " styles also plausibly support the consistent look you want.", ids, basis, "style_goal")
            supported.append("style_goal")
        elif known and style["direction"] == "intentional_contrast" and len({tuple(sorted(g["style"]["values"])) for g in items}) > 1:
            add("subjective_interpretation", "The differing style labels fit your intention to mix styles; whether the contrast works visually still needs your judgment.", ids, basis, "style_goal")
            supported.append("style_goal")
        else:
            add("uncertainty", "The style information does not establish the look you asked for. Different styles alone do not mean the outfit clashes.", ids, basis, "style_goal")
            withheld.append(dict(kind="style_goal", reason="Unknown style or the recorded relationship does not establish the selected goal"))

    graphic = refs.get("visual.manual.graphic_concentration")
    if graphic and supported:
        g = graphic["typed_transcription"]
        tone = "" if g["tone"] == "not_recorded" else g["tone"] + " "
        add("fact", "The " + tone + "graphic sits at the " + e11.GRAPHIC_LOCATIONS[g["location"]] + " of the " + names[g["garment_id"]] + ".",
            [g["garment_id"]], ["visual.manual.graphic_concentration"], "focal_point")
    for kind in ("focal_point", "pattern_competition"):
        if kind in requested_assessments:
            withheld.append(dict(kind=kind, reason=POLICY[kind]))
    if not supported and any(k in requested_assessments for k in ("focal_point", "pattern_competition")):
        add("uncertainty", "I cannot judge where attention falls or whether patterns compete from these details alone.",
            [anchor, below], ["visual.manual.colour_placement"], "focal_point")
    conflict = sections["occasion"]["status"] == "verified_requirement_conflict"
    if conflict:
        add("procedural_action", sections["improvements"]["text"], sections["improvements"]["garment_ids"], sections["improvements"]["evidence_ids"], "action")
    elif case["known_requirements"]:
        add("procedural_action", "Check your stated requirements before deciding whether to change clothing; no replacement has been verified.", [], ["context.requirements"], "action")
    else:
        add("procedural_action", "No specific clothing change is justified by these details.", [anchor, below], ["visual.manual.colour_placement"], "action")
    limits = ["Overall balance is a matter of personal taste."]
    if not any(g["role"] == "footwear" for g in garments.values()) and not (options or {}).get("footwear_outside_review"):
        limits.append("Footwear is not confirmed.")
    if not conflict:
        limits.append("Event requirements have not been verified.")
    if sections["colour"]["status"] == "unresolved" or sections["style"]["status"] == "unresolved":
        limits.append("Some colour or style information is incomplete or unclear.")
    ordinary_text = " ".join(s["text"] for s in statements) + " " + " ".join(limits)
    result = deepcopy(previous)
    result["version"] = VERSION
    result["styling_preview"] = dict(text=ordinary_text, statements=statements, supported_hypotheses=supported,
        withheld_judgments=withheld, limitations=limits, aesthetic_verdict=None, reviewer_opinions=[],
        independent_styling_validation=False, human_opinion_needed_for_global_verdict=True,
        suggestion_state="existing_requirement_check" if conflict or case["known_requirements"] else "no_change_justified",
        policy=dict(version=VERSION, hypotheses=deepcopy(POLICY), reused_basis=deepcopy(previous["rule_basis"])),
        evidence_scope="Saved facts and separately owner-reviewed manual observations; no new visual understanding")
    return result
