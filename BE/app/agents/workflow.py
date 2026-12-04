"""LangGraph multi-agent War Room workflow:
User Input -> Scout -> Battle Strategist -> Critic -> (conditional Revision -> Strategist) -> Chief Reviewer.
"""
from __future__ import annotations

from typing import Callable

from langgraph.graph import END, START, StateGraph

from app.agents.chief_reviewer_agent import run_chief_reviewer
from app.agents.critic_agent import run_critic
from app.agents.scout_agent import run_scout
from app.agents.state import WarRoomState
from app.agents.strategist_agent import run_strategist
from app.core.config import settings
from app.integrations.llm.provider import LLMProvider, get_llm_provider


def _route_after_critic(state: WarRoomState) -> str:
    if state.get("needs_revision"):
        return "revise"
    return "approve"


def build_war_room_graph(
    llm: LLMProvider | None = None,
    max_retries: int | None = None,
    on_step: Callable[[str, dict], None] | None = None,
):
    provider = llm or get_llm_provider()
    retries = settings.AGENT_MAX_RETRIES if max_retries is None else max_retries

    def _wrap(name: str, fn):
        def node(state: WarRoomState) -> dict:
            res = fn(state, provider, retries)
            if on_step:
                on_step(name, res)
            return res

        return node

    graph = StateGraph(WarRoomState)
    graph.add_node("scout", _wrap("scout_agent", run_scout))
    graph.add_node("strategist", _wrap("strategist_agent", run_strategist))
    graph.add_node("critic", _wrap("critic_agent", run_critic))
    graph.add_node("chief_reviewer", _wrap("chief_reviewer_agent", run_chief_reviewer))

    graph.add_edge(START, "scout")
    graph.add_edge("scout", "strategist")
    graph.add_edge("strategist", "critic")
    graph.add_conditional_edges("critic", _route_after_critic, {"revise": "strategist", "approve": "chief_reviewer"})
    graph.add_edge("chief_reviewer", END)
    return graph.compile()
