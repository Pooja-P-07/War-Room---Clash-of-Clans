"""Explainable AI builder: turns agent outputs into structured, auditable StrategyExplanation rows."""
from __future__ import annotations

from typing import Any


def build_explanations(state: dict[str, Any], source: str = "mock_llm") -> list[dict[str, Any]]:
    scout = state.get("scout_output", {})
    strat = state.get("strategist_output", {})
    critic = state.get("critic_output", {})
    chief = state.get("chief_output", {})
    explanations: list[dict[str, Any]] = []

    best_entry = (scout.get("entry_points") or [{}])[0]
    explanations.append({
        "scope": "decision",
        "agent_name": "scout_agent",
        "recommended_action": f"Enter from {best_entry.get('side', 'recommended side')}",
        "reason": best_entry.get("reason", "Lowest defensive threat density along this perimeter."),
        "supporting_observations": [
            f"High-threat defenses: {', '.join(scout.get('high_threat_defenses', [])) or 'none identified'}",
            *[w.get("description", "") for w in scout.get("weaknesses", [])[:2]],
        ],
        "strategic_objective": "Avoid early heavy splash/single-target fire during initial troop funnel.",
        "expected_benefit": "Preserves army HP for core breach.",
        "potential_risks": scout.get("missing_information", []),
        "confidence": None,
        "confidence_is_estimated": True,
        "confidence_method": "spatial_exposure_ranking",
        "related_step_number": 1,
        "source": source,
    })

    explanations.append({
        "scope": "decision",
        "agent_name": "strategist_agent",
        "recommended_action": f"Use {strat.get('name')} ({strat.get('attack_style')})",
        "reason": "; ".join(strat.get("reasons", [])) or "Highest compatibility with TH and player troops.",
        "supporting_observations": [f"Troops: {strat.get('troop_composition', {})}", f"Spells: {strat.get('spells', {})}"],
        "strategic_objective": "Match army strengths to base layout weaknesses.",
        "expected_benefit": "Higher 2-3 star probability vs alternative compositions.",
        "potential_risks": critic.get("risks", []),
        "confidence": strat.get("estimated_confidence"),
        "confidence_is_estimated": True,
        "confidence_method": "rule_based_archetype_scoring",
        "related_step_number": 2,
        "source": source,
    })

    explanations.append({
        "scope": "decision",
        "agent_name": "critic_agent",
        "recommended_action": "; ".join(critic.get("recommended_adjustments", [])) or "Proceed with proposed plan",
        "reason": f"Audited army vs player levels and {len(scout.get('high_threat_defenses', []))} high-threat defenses.",
        "supporting_observations": critic.get("risks", []) or ["No critical mismatches detected."],
        "strategic_objective": "Catch troop mismatches and defensive counters before deployment.",
        "expected_benefit": "Prevents avoidable 1-star fails or mis-timed spells.",
        "potential_risks": critic.get("risks", []),
        "confidence": None,
        "confidence_is_estimated": True,
        "confidence_method": "deterministic_consistency_audit",
        "related_step_number": 4,
        "source": source,
    })

    fe = chief.get("final_explanation") or {}
    explanations.append({
        "scope": "final",
        "agent_name": "chief_reviewer_agent",
        "recommended_action": fe.get("recommended_action", f"Execute {strat.get('name')}"),
        "reason": fe.get("reason", "Synthesized from Scout, Strategist, and Critic outputs."),
        "supporting_observations": fe.get("supporting_observations", []),
        "strategic_objective": fe.get("strategic_objective", "Maximize stars and destruction."),
        "expected_benefit": fe.get("expected_benefit", "Balanced risk/reward."),
        "potential_risks": fe.get("potential_risks", []),
        "confidence": fe.get("confidence"),
        "confidence_is_estimated": True,
        "confidence_method": fe.get("confidence_method", "rule_based_weighted_score"),
        "related_step_number": None,
        "source": source,
    })
    return explanations
