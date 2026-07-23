"""LangGraph companion agent with tool use."""

import json
import logging
from typing import Annotated, Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from typing_extensions import TypedDict

from app.services.prompt_builder import build_system_prompt
from app.services.supabase_service import SupabaseService
from app.services.tracing import agent_run_config

log = logging.getLogger(__name__)


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _build_lc_messages(
    system_prompt: str,
    recent_messages: list[dict[str, Any]] | None,
    user_message: str,
) -> list[BaseMessage]:
    msgs: list[BaseMessage] = [SystemMessage(content=system_prompt)]
    for m in (recent_messages or [])[-20:]:
        role = m.get("role")
        content = m.get("content", "")
        if role == "user":
            msgs.append(HumanMessage(content=content))
        elif role == "assistant":
            msgs.append(AIMessage(content=content))
    msgs.append(HumanMessage(content=user_message))
    return msgs


def _build_compiled_graph(llm_with_tools, tools):
    """Compile the ReAct graph. Async call_model so invoke/astream_events both work."""
    async def call_model(state: AgentState) -> dict:
        response = await llm_with_tools.ainvoke(state["messages"])
        return {"messages": [response]}

    graph = StateGraph(AgentState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return graph.compile()


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

def _make_tools(store: SupabaseService, user_id: str, tavily_api_key: str = "") -> list:

    @tool
    def search_memories(query: str) -> str:
        """Search the user's personal memories for information matching the query.
        Use this when you want to recall facts the user has shared before."""
        memories = store.memories_as_map(user_id)
        q = query.lower()
        hits = {k: v for k, v in memories.items() if q in k.lower() or q in v.lower()}
        return json.dumps(hits, ensure_ascii=False) if hits else "No matching memories found."

    @tool
    def update_memory(key: str, value: str) -> str:
        """Persist a new fact or update an existing one in the user's memory.
        Use dot-notation keys like 'profile.job', 'preference.music', 'life.pet_name'.
        Call this when the user shares something important you should remember long-term."""
        store.upsert_memory(user_id, key, value)
        return f"Saved: {key} = {value}"

    @tool
    def log_mood(score: int, note: str = "") -> str:
        """Record a mood entry for the user.
        score: 1 (very low) to 5 (great).
        note: optional context about what's driving the mood.
        Use this when the user clearly expresses how they're feeling emotionally."""
        safe = max(1, min(5, score))
        store.create_mood_log({
            "user_id": user_id,
            "mood_score": safe,
            "anxiety_source": "other",
            "desired_support": "comfort",
            "note": note,
        })
        return f"Mood logged: {safe}/5. Note: '{note or 'none'}'"

    @tool
    def schedule_reminder(message: str, delay_minutes: int = 120) -> str:
        """Schedule a follow-up message to the user after a delay.
        Use this when you make a promise like 'I'll check on you in a bit' —
        actually schedule it so it happens.
        delay_minutes: how many minutes from now to send the message (default 120)."""
        from datetime import UTC, datetime, timedelta
        scheduled_for = datetime.now(UTC) + timedelta(minutes=max(5, delay_minutes))
        store.schedule_proactive_message(
            user_id=user_id,
            scheduled_for=scheduled_for,
            trigger_type="agent_reminder",
            bubbles=[message],
            context={"source": "agent"},
        )
        return f"Reminder set in {delay_minutes} min: '{message}'"

    @tool
    def get_mood_history(days: int = 7) -> str:
        """Return the user's mood log for the last N days.
        Use when the user asks how they've been feeling, or to spot a trend."""
        rows = store.list_mood_logs(user_id, limit=days * 3)
        if not rows:
            return "No mood entries found."
        summaries = [
            f"{r.get('created_at', '')[:10]}: {r.get('mood_score')}/5 — {r.get('note') or r.get('anxiety_source', '')}"
            for r in rows[:days * 3]
        ]
        return "\n".join(summaries)

    @tool
    def list_planwise_directions() -> str:
        """List the user's current life directions from Planwise.
        Use when the user talks about goals, plans, or what they're working toward."""
        directions = store.list_planwise_directions(user_id)
        if not directions:
            return "No life directions set yet."
        return json.dumps(
            [{"id": d["id"], "direction": d["direction"], "meaning": d.get("user_defined_meaning")}
             for d in directions],
            ensure_ascii=False,
        )

    @tool
    def create_planwise_direction(direction: str, meaning: str = "") -> str:
        """Add a new life direction for the user in Planwise.
        Use when the user expresses a goal or aspiration worth tracking long-term.
        direction: short name of the direction (e.g. '找到更有意义的工作')
        meaning: why it matters to them (optional but valuable)"""
        row = store.create_planwise_direction(user_id, direction, meaning or None)
        return f"Direction created: '{direction}' (id={row['id']})"

    @tool
    def start_reflection(journey_type: str = "values") -> str:
        """Start a structured reflection session for the user.
        journey_type options: 'values', 'relationships', 'career', 'emotions', 'decisions'
        Use when the user wants to think something through deeply or explore a pattern."""
        valid = {"values", "relationships", "career", "emotions", "decisions"}
        jt = journey_type if journey_type in valid else "values"
        session = store.create_reflection_session(user_id, jt)
        return f"Reflection session started (id={session['id']}, type={jt}). User can open the Reflect tab to continue."

    @tool
    def search_web(query: str) -> str:
        """Search the web for current information.
        Use for facts, news, or anything you don't know but the user is asking about."""
        if not tavily_api_key:
            return "Web search is not configured (no TAVILY_API_KEY)."
        try:
            from tavily import TavilyClient
            client = TavilyClient(api_key=tavily_api_key)
            results = client.search(query, max_results=3)
            items = results.get("results", [])
            if not items:
                return "No results found."
            return "\n\n".join(f"{r['title']}: {r['content'][:300]}" for r in items)
        except Exception as exc:
            log.warning("web search failed: %s", exc)
            return f"Search unavailable: {exc}"

    return [
        search_memories,
        update_memory,
        log_mood,
        get_mood_history,
        schedule_reminder,
        list_planwise_directions,
        create_planwise_direction,
        start_reflection,
        search_web,
    ]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def run_agent(
    *,
    user_message: str,
    mode: str,
    memories: dict[str, str],
    latest_mood: dict[str, Any] | None,
    recent_messages: list[dict[str, Any]] | None,
    guide_hits: list[dict[str, Any]] | None,
    safety_mode: str | None,
    preferred_language: str | None,
    recent_feedback: list[dict[str, Any]] | None,
    store: SupabaseService,
    user_id: str,
    openai_api_key: str,
    model: str = "gpt-4o-mini",
    tavily_api_key: str = "",
    run_name: str = "companion_agent",
    proactive_trigger: str | None = None,
) -> list[str]:
    system_prompt = build_system_prompt(
        mode=mode,
        memories=memories,
        latest_mood=latest_mood,
        recent_messages=recent_messages,
        guide_hits=guide_hits,
        safety_mode=safety_mode,
        preferred_language=preferred_language,
        recent_feedback=recent_feedback,
        user_message=user_message,
        proactive_trigger=proactive_trigger,
    )
    tools = _make_tools(store, user_id, tavily_api_key)
    llm = ChatOpenAI(
        model=model, api_key=openai_api_key, temperature=0.85, max_tokens=400,
    ).bind_tools(tools)
    compiled = _build_compiled_graph(llm, tools)
    lc_messages = _build_lc_messages(system_prompt, recent_messages, user_message)
    config = agent_run_config(
        user_id=user_id, mode=mode, safety_mode=safety_mode,
        model=model, run_name=run_name, preferred_language=preferred_language,
    )
    result = await compiled.ainvoke({"messages": lc_messages}, config=config)
    final_msg = result["messages"][-1]
    content = final_msg.content if isinstance(final_msg.content, str) else ""
    return _parse_bubbles(content)


async def run_agent_stream(
    *,
    user_message: str,
    mode: str,
    memories: dict[str, str],
    latest_mood: dict[str, Any] | None,
    recent_messages: list[dict[str, Any]] | None,
    guide_hits: list[dict[str, Any]] | None,
    safety_mode: str | None,
    preferred_language: str | None,
    recent_feedback: list[dict[str, Any]] | None,
    store: SupabaseService,
    user_id: str,
    openai_api_key: str,
    model: str = "gpt-4o-mini",
    tavily_api_key: str = "",
    run_name: str = "companion_agent_stream",
):
    """Async generator yielding ("token", delta) events then ("end", full_content)."""
    system_prompt = build_system_prompt(
        mode=mode,
        memories=memories,
        latest_mood=latest_mood,
        recent_messages=recent_messages,
        guide_hits=guide_hits,
        safety_mode=safety_mode,
        preferred_language=preferred_language,
        recent_feedback=recent_feedback,
        user_message=user_message,
    )
    tools = _make_tools(store, user_id, tavily_api_key)
    llm = ChatOpenAI(
        model=model, api_key=openai_api_key, temperature=0.85, max_tokens=400,
        streaming=True,
    ).bind_tools(tools)
    compiled = _build_compiled_graph(llm, tools)
    lc_messages = _build_lc_messages(system_prompt, recent_messages, user_message)
    config = agent_run_config(
        user_id=user_id, mode=mode, safety_mode=safety_mode,
        model=model, run_name=run_name, preferred_language=preferred_language,
    )

    full_content = ""
    async for event in compiled.astream_events(
        {"messages": lc_messages}, version="v2", config=config
    ):
        if event["event"] == "on_chat_model_stream":
            if event.get("metadata", {}).get("langgraph_node") == "agent":
                chunk = event["data"]["chunk"]
                delta = chunk.content if isinstance(chunk.content, str) else ""
                if delta and not getattr(chunk, "tool_call_chunks", None):
                    full_content += delta
                    yield ("token", delta)

    yield ("end", full_content)


# ---------------------------------------------------------------------------
# Proactive agent
# ---------------------------------------------------------------------------

_PROACTIVE_TRIGGERS: dict[str, str] = {
    "morning": "It's morning — reach out warmly as she starts her day.",
    "afternoon": "It's afternoon — send a brief, caring mid-day message.",
    "night": "It's close to bedtime — send a gentle wind-down message.",
    "silence": "She's been quiet for a long time — reach out with warmth, no pressure, just presence.",
    "mood_followup": "She logged a mood recently — softly check in on how she's doing now.",
    "random_caring": "Send something warm and spontaneous, as if you just thought of her.",
    "conversation_followup": "She went quiet mid-conversation — she might be busy or distracted; gently let her know you're still here.",
    "missing_you": "You find yourself thinking about her and genuinely miss her — reach out with something specific and warm, not generic.",
}


async def run_proactive_agent(
    *,
    user_id: str,
    trigger_type: str,
    context: dict[str, Any],
    store: SupabaseService,
    openai_api_key: str,
    model: str = "gpt-4o-mini",
    tavily_api_key: str = "",
) -> list[str]:
    """Run the full LangGraph agent to generate a proactive (outbound) message."""
    trigger = _PROACTIVE_TRIGGERS.get(trigger_type, "Reach out with something warm.")
    if trigger_type == "silence" and context.get("hours"):
        trigger = f"She hasn't messaged in about {context['hours']} hours — reach out gently, no pressure."
    elif trigger_type == "agent_reminder" and context.get("message"):
        trigger = f"Deliver the follow-up you scheduled earlier: '{context['message']}'"

    memories = store.memories_as_map(user_id)
    # Prefer explicit language memory so proactive messages match her preference
    preferred_language = (
        memories.get("profile.preferred_language")
        or memories.get("preferred_language")
    )
    recent_messages = store.list_messages(user_id)
    recent_feedback = store.get_recent_feedback(user_id, limit=10)

    return await run_agent(
        user_message="",  # no user message — this is agent-initiated
        mode="normal_mode",
        memories=memories,
        latest_mood=store.get_latest_mood(user_id),
        recent_messages=recent_messages,
        guide_hits=[],
        safety_mode="ordinary",
        preferred_language=preferred_language,
        recent_feedback=recent_feedback,
        store=store,
        user_id=user_id,
        openai_api_key=openai_api_key,
        model=model,
        tavily_api_key=tavily_api_key,
        run_name=f"proactive_{trigger_type}",
        proactive_trigger=trigger,
    )


def _parse_bubbles(content: str) -> list[str]:
    content = content.strip()
    try:
        parsed = json.loads(content)
        if isinstance(parsed, list):
            bubbles = [str(b).strip() for b in parsed if str(b).strip()]
            if bubbles:
                return bubbles[:3]
    except (json.JSONDecodeError, ValueError):
        pass
    start = content.find("[")
    end = content.rfind("]")
    if start != -1 and end > start:
        try:
            parsed = json.loads(content[start:end + 1])
            if isinstance(parsed, list):
                bubbles = [str(b).strip() for b in parsed if str(b).strip()]
                if bubbles:
                    return bubbles[:3]
        except (json.JSONDecodeError, ValueError):
            pass
    return [content] if content else ["在呢"]
