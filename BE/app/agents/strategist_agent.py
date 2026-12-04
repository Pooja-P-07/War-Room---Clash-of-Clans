"""Battle Strategist Agent: generates primary + alternative attack strategies and deployment steps."""
from __future__ import annotations

import time
from typing import Any

from app.agents.state import WarRoomState
from app.integrations.llm.provider import LLMError, LLMProvider
from app.utils.game_knowledge import ARCHETYPES


def _score_archetype(name: str, arch: dict, player_th: int, player_troops: dict,
                     pref_styles: list[str], weaknesses: list[dict],
                     learned_weights: dict[str, float]) -> tuple[float, list[str]]:
    score = 0.5
    reasons = []
    if player_th < arch["min_th"]:
        score -= 0.4
        reasons.append(f"Requires TH{arch['min_th']}+ (player is TH{player_th})")
    if arch["style"] in pref_styles:
        score += 0.15
        reasons.append(f"Matches player preferred style '{arch['style']}'")
    available = sum(1 for t in arch["troops"] if t in player_troops)
    if player_troops:
        ratio = available / max(len(arch["troops"]), 1)
        score += 0.2 * ratio
        reasons.append(f"Player has {available}/{len(arch['troops'])} core troops recorded")
    weak_targets = {w.get("applies_to") for w in weaknesses}
    if arch["targets"] in weak_targets or "both" in weak_targets:
        score += 0.1
        reasons.append(f"Exploits base weakness for {arch['targets']} attacks")
    if name in learned_weights:
        w = learned_weights[name]
        score += max(min(w * 0.1, 0.15), -0.15)
        reasons.append(f"Adjusted by historical player adaptation weight ({w:+.2f})")
    return round(min(max(score, 0.05), 0.95), 3), reasons


def _build_steps(name: str, arch: dict, entry: dict, route: dict | None) -> list[dict[str, Any]]:
    ex, ey = entry.get("x", 0.5), entry.get("y", 0.05)
    waypoints = (route or {}).get("waypoints") or [{"x": ex, "y": ey}, {"x": 0.5, "y": 0.5}]
    core_pt = waypoints[-1]
    mid_pt = waypoints[1] if len(waypoints) > 2 else core_pt

    troops = list(arch["troops"].items())
    spells = list(arch["spells"].items())
    steps: list[dict[str, Any]] = []
    # Step 1: Funnel
    funnel_troop, funnel_qty = troops[-1] if troops else ("Wizard", 4)
    steps.append({
        "step_number": 1,
        "action": f"Establish funnel on {entry.get('side', 'selected').replace('_', ' ')} flank with {funnel_troop}",
        "unit_type": "troop",
        "unit_name": funnel_troop,
        "quantity": min(funnel_qty, 4),
        "deploy_x": round(min(max(ex - 0.08, 0.02), 0.98), 3),
        "deploy_y": round(min(max(ey + 0.04, 0.02), 0.98), 3),
        "purpose": "Clear outside trash buildings so main army paths into the core.",
        "explanation": f"Funneling from {entry.get('side', 'entry')} prevents main troops from walking around the base.",
        "expected_result": "Outer corners cleared within 15 seconds.",
        "risk_level": "low",
        "timing_hint": "0:00 - 0:15",
    })
    # Step 2: Main push / tank
    lead_troop, lead_qty = troops[0] if troops else ("Hog Rider", 10)
    steps.append({
        "step_number": 2,
        "action": f"Deploy main {name} force ({lead_troop}) toward {route.get('first_target', 'core') if route else 'core'}",
        "unit_type": "troop",
        "unit_name": lead_troop,
        "quantity": lead_qty,
        "deploy_x": round(ex, 3),
        "deploy_y": round(ey, 3),
        "purpose": "Breach primary compartment and overwhelm outer defenses.",
        "explanation": entry.get("reason", "Lowest defensive exposure entry point."),
        "expected_result": "Army enters first defensive ring intact.",
        "risk_level": "medium",
        "timing_hint": "0:15 - 0:30",
    })
    # Step 3: Heroes
    steps.append({
        "step_number": 3,
        "action": "Deploy Heroes behind main push to support core breach",
        "unit_type": "hero",
        "unit_name": "Heroes",
        "quantity": None,
        "deploy_x": round(ex, 3),
        "deploy_y": round(ey, 3),
        "purpose": "Add high DPS and tanking for Town Hall / core defenses.",
        "explanation": "Following behind tanking troops keeps heroes alive for core abilities.",
        "expected_result": "Core defenses and Town Hall engaged.",
        "risk_level": "medium",
        "timing_hint": "0:25 - 0:45",
    })
    # Step 4: Primary spell
    if spells:
        sp_name, sp_qty = spells[0]
        steps.append({
            "step_number": 4,
            "action": f"Drop {sp_name} spell over high-threat cluster",
            "unit_type": "spell",
            "unit_name": sp_name,
            "quantity": min(sp_qty, 2),
            "deploy_x": round(mid_pt["x"], 3),
            "deploy_y": round(mid_pt["y"], 3),
            "purpose": "Sustain or accelerate army through heavy defensive DPS.",
            "explanation": "Placed ahead of troop pathing into the highest-threat zone.",
            "expected_result": "Main squad survives core splash/single-target fire.",
            "risk_level": "high",
            "timing_hint": "0:40 - 1:15",
        })
    # Step 5: Cleanup & remaining spells
    steps.append({
        "step_number": len(steps) + 1,
        "action": "Deploy remaining cleanup troops and save Freeze/Hero abilities for Town Hall",
        "unit_type": "troop",
        "unit_name": troops[1][0] if len(troops) > 1 else "Wizard",
        "quantity": troops[1][1] if len(troops) > 1 else 4,
        "deploy_x": round(core_pt["x"], 3),
        "deploy_y": round(core_pt["y"], 3),
        "purpose": "Secure 2-3 stars and prevent time-fail.",
        "explanation": "Cleanup behind cleared compartments avoids defensive aggro.",
        "expected_result": "Remaining perimeter buildings cleared.",
        "risk_level": "low",
        "timing_hint": "1:15 - 3:00",
    })
    return steps


def run_strategist(state: WarRoomState, llm: LLMProvider, max_retries: int = 2) -> dict[str, Any]:
    t0 = time.perf_counter()
    scout = state.get("scout_output", {})
    player = state.get("player", {})
    critic = state.get("critic_output", {})
    pers = state.get("personalization", {})
    rev = state.get("revision_count", 0)

    player_th = player.get("town_hall_level") or scout.get("enemy_town_hall", 10)
    player_troops = (player.get("army_levels") or {}).get("troops", {})
    prefs = player.get("preferences") or {}
    pref_styles = prefs.get("preferred_attack_styles", [])
    learned = prefs.get("learned_weights", {})
    weaknesses = scout.get("weaknesses", [])

    scored = []
    for name, arch in ARCHETYPES.items():
        sc, reasons = _score_archetype(name, arch, player_th, player_troops, pref_styles, weaknesses, learned)
        # If critic flagged a risk on previous primary, penalize it slightly on revision so alternatives can win
        if rev > 0 and critic.get("flagged_strategy") == name:
            sc = round(max(0.05, sc - 0.12), 3)
            reasons.append("Penalized after Critic feedback on prior revision")
        scored.append((sc, name, arch, reasons))
    scored.sort(key=lambda x: -x[0])

    top_sc, top_name, top_arch, top_reasons = scored[0]
    entries = scout.get("entry_points") or [{"side": "south", "x": 0.5, "y": 0.97, "reason": "Default entry"}]
    entry = entries[0]
    routes = scout.get("attack_routes") or []
    route = routes[0] if routes else None

    # Adjust troop composition if critic requested missing-troop fallback
    troops_comp = dict(top_arch["troops"])
    if rev > 0 and critic.get("recommended_adjustments"):
        top_reasons.append(f"Revised per Critic: {critic['recommended_adjustments'][0]}")

    steps = _build_steps(top_name, top_arch, entry, route)
    alternatives = [
        {
            "name": n,
            "attack_style": a["style"],
            "troop_composition": a["troops"],
            "spells": a["spells"],
            "rationale": "; ".join(r),
            "score": s,
            "rejected_reason": f"Scored {s:.2f} vs primary {top_sc:.2f}",
        }
        for s, n, a, r in scored[1:3]
    ]

    prompt = f"Generate strategy (rev {rev}) for TH{scout.get('enemy_town_hall')} -> {top_name} ({top_arch['style']})."
    llm_resp: dict[str, Any] = {}
    last_err = None
    attempt = 0
    for attempt in range(1, max_retries + 2):
        try:
            llm_resp = llm.complete_json("Battle Strategist Agent", prompt, {"strategy": top_name, "rev": rev})
            last_err = None
            break
        except LLMError as exc:
            last_err = str(exc)

    elapsed = round((time.perf_counter() - t0) * 1000, 2)
    out = {
        "name": top_name,
        "attack_style": top_arch["style"],
        "troop_composition": troops_comp,
        "spells": top_arch["spells"],
        "heroes": list((player.get("army_levels") or {}).get("heroes", {}).keys()) or ["Barbarian King", "Archer Queen"],
        "entry_point": entry,
        "steps": steps,
        "alternatives": alternatives,
        "reasons": top_reasons,
        "estimated_confidence": top_sc,
        "personalization_applied": bool(pers),
        "narrative": llm_resp.get("narrative") or f"Proposed {top_name} entering from {entry.get('side')}.",
        "source": llm.name,
    }
    msg = {
        "agent_name": "strategist_agent",
        "message_type": "error" if last_err else "proposal",
        "content": last_err or out["narrative"],
        "payload": {"name": top_name, "style": top_arch["style"], "estimated_confidence": top_sc, "revision": rev},
        "attempt": attempt,
        "duration_ms": elapsed,
    }
    statuses = {**state.get("agent_statuses", {}), "strategist_agent": "failed" if last_err else "completed"}
    errors = list(state.get("errors", []))
    if last_err:
        errors.append(f"strategist_agent: {last_err}")
    return {"strategist_output": out, "agent_statuses": statuses, "messages": [*state.get("messages", []), msg], "errors": errors}
