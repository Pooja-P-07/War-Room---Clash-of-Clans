"""Scout Agent: inspects enemy base analysis and produces structured scouting observations."""
from __future__ import annotations

import time
from typing import Any

from app.agents.state import WarRoomState
from app.integrations.llm.provider import LLMError, LLMProvider
from app.services.spatial_analysis import full_spatial_analysis
from app.utils.game_knowledge import CORE_STRUCTURES, DEFENSES


def run_scout(state: WarRoomState, llm: LLMProvider, max_retries: int = 2) -> dict[str, Any]:
    t0 = time.perf_counter()
    base = state.get("enemy_base", {})
    analysis = state.get("analysis", {})
    player = state.get("player", {})
    th = base.get("town_hall_level", 1)

    structures = analysis.get("structures") or []
    if not structures and base.get("known_defenses"):
        structures = [
            {
                "structure_type": d["type"],
                "level": d.get("level"),
                "x": d.get("x", 0.5),
                "y": d.get("y", 0.5),
                "source": "manual",
            }
            for d in base["known_defenses"]
        ]

    spatial = (
        {
            "entry_points": analysis.get("entry_points", []),
            "threat_zones": analysis.get("threat_zones", []),
            "weaknesses": analysis.get("weaknesses", []),
            "attack_routes": analysis.get("attack_routes", []),
        }
        if analysis.get("entry_points")
        else full_spatial_analysis(structures, th)
    )

    high_threats = [
        s["structure_type"]
        for s in structures
        if DEFENSES.get(s["structure_type"], {}).get("threat", 0) >= 0.75
    ]
    core_found = [s["structure_type"] for s in structures if s["structure_type"] in CORE_STRUCTURES]
    missing_info = []
    if not structures:
        missing_info.append("No defensive structure coordinates provided; scouting relies on Town Hall level only.")
    if not base.get("image_path"):
        missing_info.append("No enemy base screenshot uploaded.")
    if not player.get("army_levels", {}).get("troops"):
        missing_info.append("Player troop levels not set.")

    prompt = (
        f"Scout enemy TH{th} base for TH{player.get('town_hall_level', '?')} attacker. "
        f"High threats: {sorted(set(high_threats))}. Weaknesses: {len(spatial['weaknesses'])}."
    )
    llm_resp: dict[str, Any] = {}
    last_err = None
    attempt = 0
    for attempt in range(1, max_retries + 2):
        try:
            llm_resp = llm.complete_json("Scout Agent", prompt, {"th": th, "weaknesses": spatial["weaknesses"]})
            last_err = None
            break
        except LLMError as exc:
            last_err = str(exc)

    elapsed = round((time.perf_counter() - t0) * 1000, 2)
    scout_out = {
        "enemy_town_hall": th,
        "high_threat_defenses": sorted(set(high_threats)),
        "core_structures": sorted(set(core_found)),
        "threat_zones": spatial["threat_zones"],
        "weaknesses": spatial["weaknesses"],
        "entry_points": spatial["entry_points"],
        "attack_routes": spatial["attack_routes"],
        "missing_information": missing_info,
        "narrative": llm_resp.get("narrative") or f"Scouted TH{th} base; {len(spatial['entry_points'])} entry points.",
        "source": llm.name,
    }
    msg = {
        "agent_name": "scout_agent",
        "message_type": "error" if last_err else "observation",
        "content": last_err or scout_out["narrative"],
        "payload": scout_out,
        "attempt": attempt,
        "duration_ms": elapsed,
    }
    statuses = {**state.get("agent_statuses", {}), "scout_agent": "failed" if last_err else "completed"}
    errors = list(state.get("errors", []))
    if last_err:
        errors.append(f"scout_agent: {last_err}")
    return {"scout_output": scout_out, "agent_statuses": statuses, "messages": [*state.get("messages", []), msg], "errors": errors}
