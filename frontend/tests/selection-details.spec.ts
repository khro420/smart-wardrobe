import { test, expect } from "@playwright/test";
import { scorePercentage, scoreState, selectionScores, selectionFactors } from "../lib/selection-details";
import { assessmentCopy } from "../lib/recommendation-presentation";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import RecommendationOverview from "../components/RecommendationOverview";
import type { IntegratedRecommendation, RecommendationEvidenceAssessment } from "../lib/api";

test("exact percentages round once without changing the supplied ratio", () => {
  for (const [n, d, expected] of [[1, 3, "33.3%"], [2, 3, "66.7%"], [1, 16, "6.3%"], [0, 1, "0.0%"], [1, 1, "100.0%"], [3, 5, "60.0%"]]) {
    const value = { numerator: n, denominator: d }; const original = JSON.stringify(value);
    expect(scorePercentage(value)).toBe(expected); expect(JSON.stringify(value)).toBe(original);
  }
  expect(scorePercentage({ numerator: "9".repeat(300), denominator: "9".repeat(301) })).toBe("10.0%");
  expect(scorePercentage("1")).toBe("100.0%"); expect(scorePercentage("0")).toBe("0.0%");
  for (const value of [null, {}, "0.6", "1/0", "2/1", { numerator: true, denominator: 1 }, { numerator: 1.5, denominator: 2 }, { numerator: Number.MAX_SAFE_INTEGER + 1, denominator: 1 }]) expect(scorePercentage(value)).toBeNull();
});

test("unknown, zero, not applicable and unavailable remain distinct", () => {
  expect(scoreState("Unknown", null)).toBe("Unknown");
  expect(scoreState("NotApplicable", null)).toBe("Not applicable");
  expect(scoreState("Available", "0")).toBe("0.0%");
  expect(scoreState("Partial", "1/2")).toContain("incomplete evidence");
  expect(scoreState("Available", null)).toBe("Unavailable");
});

for (const version of ["recommendation-evidence-assessment-1.0.0", "recommendation-evidence-assessment-1.0.1", "recommendation-evidence-assessment-1.1.0"]) {
  test(`complete current/historical assessment catalogue ${version}`, () => {
    const mappings = { request_facts_satisfied: "Matches your requirements", ranked_combination: "Selected from your wardrobe", context_requirements_only: "Request conditions checked", appearance_unknown: "Style match uncertain", recorded_target_match: "Matches your requested style", ranking_tradeoff: "Better overall combination", available_style_compromise: "Closest available style", required_evidence_missing: "Some clothing details need checking", no_required_match: "No matching outfit found", unavailable: "Assessment unavailable" };
    for (const [kind, expected] of Object.entries(mappings)) {
      const input = { version, kind, target: "sporty", title: "Internal title", explanation: "Original evidence", assumptions: ["Guest role assumed."] } as RecommendationEvidenceAssessment;
      const before = JSON.stringify(input); const copy = assessmentCopy(input);
      expect(copy?.title).toBe(expected); expect(copy?.text).toContain("Guest role assumed."); expect(JSON.stringify(input)).toBe(before);
    }
    expect(assessmentCopy({ version, kind: "recorded_target_match", target_authority: "prototype_convention", target: "classic" } as RecommendationEvidenceAssessment)?.title).toBe("Matches the suggested style");
  });
}

test("no scoring metadata is fabricated from old SQL floats or explanation text", () => {
  const result = { score_metadata: null, total_score: .99, compatibility_score: .8, provenance: { text: "score 100%" } } as unknown as IntegratedRecommendation;
  expect(selectionScores(result)).toEqual({ rows: [], total: null });
  expect(selectionScores({ ...result, score_metadata: { profile_name: "unknown", total: { numerator: 1, denominator: 1 } } })).toEqual({ rows: [], total: null });
});

test("explicit likes/dislikes differ from neutral preference and no-pair evidence", () => {
  const component = (state: string, value: unknown) => ({ summary: { state, value }, details: [] });
  const metadata = { profile_name: "wardrobe_quality_scoring_v1", total: { numerator: 3, denominator: 5 }, request_match: component("Available", "1"), compatibility: { ...component("NotApplicable", null), decision: { basis: "NoPairReference" } }, preference: { ...component("NoPreferences", null), decision_version: "exact-outfit-preference-decision-1.0.0", feedback: null as string | null } };
  const project = () => selectionScores({ score_metadata: metadata } as unknown as IntegratedRecommendation);
  expect(project().rows[1].value).toBe("Not applicable"); expect(project().rows[1].note).toContain("neutral");
  expect(project().rows[2].value).toBe("Neutral preference"); expect(project().total).toBe("60.0%");
  metadata.preference.feedback = "dislike"; expect(project().rows[2].value).toBe("0.0% · previously disliked");
  metadata.preference.feedback = "like"; expect(project().rows[2].value).toBe("100.0% · previously liked");
});

test("historical scoring displays preserve missing measurements and available factors", () => {
  for (const version of ["assistant-scoring-display-2.0.0", "assistant-scoring-display-2.1.0", "assistant-scoring-display-2.2.0", "assistant-scoring-display-3.0.0", "assistant-scoring-display-4.0.0"]) {
    const components = [{ name: "R", state: "Available", contribution: "1/2", raw_value: { numerator: "1", denominator: "2" } }, { name: "C", state: "Unknown", raw_value: null, contribution: "1/2" }, { name: "P", state: "Available", contribution: "1/2" }];
    const input = { scoring_display: { version, components, total: { numerator: "2", denominator: "3" } } } as unknown as IntegratedRecommendation;
    const original = JSON.stringify(input), result = selectionScores(input);
    expect(result.total).toBe("66.7%"); expect(result.rows.map(r => r.value)).toEqual(["50.0%", "Unknown", "Unavailable"]);
    expect(result.rows[2].note).toContain("not recorded separately"); expect(JSON.stringify(input)).toBe(original);
  }
  const old = { scoring_display: { version: "assistant-scoring-display-1.0.0", kind: "Decision", raw_state: "NotApplicable", raw_value: null, basis: "NoPairReference", decision_contribution: { numerator: 1, denominator: 2 } } } as unknown as IntegratedRecommendation;
  expect(selectionScores(old).rows[0].value).toBe("Not applicable"); expect(selectionScores(old).total).toBeNull();
  expect(selectionFactors({ score_metadata: { profile_name: "experimental_compatibility_decision_v1", compatibility: { details: [{ name: "colour_coordination", state: "Available", value: { numerator: 1, denominator: 4 } }, { name: "style_consistency", state: "Unknown", value: null }] } } } as unknown as IntegratedRecommendation)).toEqual([{ label: "Colour coordination", value: "25.0%" }, { label: "Style coordination", value: "Unknown" }]);
});

test("optional preference outcomes never replace the recorded style assessment", () => {
  for (const [state, expected] of [["Satisfied", "Your optional preference was met."], ["Unsatisfied", "Your optional preference wasn’t met by this outfit."], ["Unverifiable", "There isn’t enough saved information to check your optional preference."]]) {
    const assessment = { version: "recommendation-evidence-assessment-1.1.0", kind: "available_style_compromise", target: "sporty", optional_state: state } as unknown as RecommendationEvidenceAssessment;
    const before = JSON.stringify(assessment);
    const html = renderToStaticMarkup(createElement(RecommendationOverview, { assessment, items: [] }));
    expect(html).toContain(expected); expect(html).toContain("Closest available style");
    expect(html).not.toContain("Matches your requested style"); expect(JSON.stringify(assessment)).toBe(before);
  }
});
