"""Critic Agent: audits proposed strategy against player troops, base threats, and missing info."""
from __future__ import annotations

import time
from typing import Any

from app.agents.state import WarRoomState
from app.integrations.llm.provider import LLMError, LLMProvider
from app.utils.game_knowledge import ARCHETYPES


def run_critic(state: WarRoomState, llm: LLMProvider, max_retries: int = 2) -> dict[str, Any]:
    t0 = time.perf_counter()
    scout = state.get("scout_output", {})
    strat = state.get("strategist_output", {})
    player = state.get("player", {})
    rev = state.get("revision_count", 0)
    max_rev = state.get("max_revisions", 2)

    player_troops = (player.get("army_levels") or {}).get("troops", {})
    player_spells = (player.get("army_levels") or {}).get("spells", {})
    player_th = player.get("town_hall_level")
    sname = strat.get("name", "")
    arch = ARCHETYPES.get(sname, {})

    risks: list[str] = []
    missing: list[str] = list(scout.get("missing_information", []))
    adjustments: list[str] = []

    if player_troops:
        missing_troops = [t for t in strat.get("troop_composition", {}) if t not in player_troops]
        if missing_troops:
            risks.append(f"Player profile lacks recorded levels for: {', '.join(missing_troops)}.")
            adjustments.append(f"Verify or substitute {', '.join(missing_troops)} before training army.")
    if player_spells:
        missing_spells = [s for s in strat.get("spells", {}) if s not in player_spells]
        if missing_spells:
            risks.append(f"Spell levels missing for: {', '.join(missing_spells)}.")

    if player_th and arch.get("min_th") and player_th < arch["min_th"]:
        risks.append(f"Strategy {sname} expects TH{arch['min_th']}+; player is TH{player_th}.")
        adjustments.append("Switch to a lower-TH-compatible army archetype.")

    high_threats = set(scout.get("high_threat_defenses", []))
    counters = high_threats.intersection(set(arch.get("weak_vs", [])))
    if counters:
        risks.append(f"Enemy base has counters to {sname}: {', '.join(sorted(counters))}.")
        adjustments.append(f"Reserve Freeze/Heal spells specifically for {', '.join(sorted(counters))}.")

    if not strat.get("steps"):
        risks.append("Deployment sequence has no steps.")
        adjustments.append("Generate ordered deployment steps.")

    # Trigger one revision if there is a TH mismatch or empty steps and we still have revision budget.
    needs_revision = (
        rev < max_rev
        and (
            (player_th is not None and arch.get("min_th") and player_th < arch["min_th"])
            or not strat.get("steps")
        )
    )

    prompt = f"Critique {sname}: {len(risks)} risks, needs_revision={needs_revision}."
    llm_resp: dict[str, Any] = {}
    last_err = None
    attempt = 0
    for attempt in range(1, max_retries + 2):
        try:
            llm_resp = llm.complete_json("Critic Agent", prompt, {"risks": risks, "needs_revision": needs_revision})
            last_err = None
            break
        except LLMError as exc:
            last_err = str(exc)

    elapsed = round((time.perf_counter() - t0) * 1000, 2)
    out = {
        "approved": not needs_revision,
        "needs_revision": needs_revision,
        "flagged_strategy": sname if needs_revision else None,
        "risks": risks,
        "missing_information": missing,
        "recommended_adjustments": adjustments,
        "narrative": llm_resp.get("narrative") or f"Critic found {len(risks)} risk(s); revision={'yes' if needs_revision else 'no'}.",
        "source": llm.name,
    }
    msg = {
        "agent_name": "critic_agent",
        "message_type": "error" if last_err else "critique",
        "content": last_err or out["narrative"],
        "payload": out,
        "attempt": attempt,
        "duration_ms": elapsed,
    }
    statuses = {**state.get("agent_statuses", {}), "critic_agent": "failed" if last_err else "completed"}
    errors = list(state.get("errors", []))
    if last_err:
        errors.append(f"critic_agent: {last_err}")
    return {
        "critic_output": out,
        "needs_revision": needs_revision,
        "revision_count": rev + (1 if needs_revision else 0),
        "agent_statuses": statuses,
        "messages": [*state.get("messages", []), msg],
        "errors": errors,
    }
