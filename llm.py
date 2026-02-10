import json
from openai import OpenAI
from schemas import RECAP_SCHEMA, ENCOUNTER_SCHEMA

client = OpenAI()

# Pricing: $ per 1M tokens (estimate)
PRICES_PER_1M = {
    "gpt-4o": {"in": 2.50, "out": 10.00},
    "gpt-4o-mini": {"in": 0.15, "out": 0.60},
}

SYSTEM_PROMPT = """
You are a Dungeon Master assistant focused on D&D 5e (2024 play style).
Do NOT quote rulebooks or reproduce proprietary text.
Be concise, DM-facing, and consistent with established campaign facts.
"""

def _parse_json_output(resp) -> dict:
    return json.loads(resp.output_text)

def _extract_usage(resp) -> dict:
    """
    Best-effort extraction across SDK shapes.
    openai==2.17.0 typically exposes resp.usage with input/output/total tokens.
    """
    u = getattr(resp, "usage", None)
    if u is None:
        return {"input_tokens": None, "output_tokens": None, "total_tokens": None}

    # usage may be an object with attributes
    input_t = getattr(u, "input_tokens", None) or getattr(u, "prompt_tokens", None)
    output_t = getattr(u, "output_tokens", None) or getattr(u, "completion_tokens", None)
    total_t = getattr(u, "total_tokens", None)

    # if total missing but input/output exist
    if total_t is None and isinstance(input_t, int) and isinstance(output_t, int):
        total_t = input_t + output_t

    return {"input_tokens": input_t, "output_tokens": output_t, "total_tokens": total_t}

def _estimate_cost(model: str, input_tokens: int | None, output_tokens: int | None) -> float | None:
    if model not in PRICES_PER_1M:
        return None
    if not isinstance(input_tokens, int) or not isinstance(output_tokens, int):
        return None
    p = PRICES_PER_1M[model]
    return (input_tokens / 1_000_000) * p["in"] + (output_tokens / 1_000_000) * p["out"]

def recap_session(notes: str, memory_digest: str, model: str = "gpt-4o-mini") -> tuple[dict, dict]:
    resp = client.responses.create(
        model=model,
        instructions=SYSTEM_PROMPT + """
Task: Turn session notes into a structured recap.
Rules:
- Keep session_summary to ~6-10 sentences max.
- Only add NPCs/locations/threads/items that appear or change this session.
- If unclear, be conservative (don't invent).
Return JSON only.
""",
        input=f"SESSION NOTES:\n{notes}\n\nCAMPAIGN MEMORY DIGEST:\n{memory_digest}",
        max_output_tokens=650,
        text={"format": {"type": "json_schema", "name": "recap_response", "schema": RECAP_SCHEMA}},
    )
    data = _parse_json_output(resp)
    usage = _extract_usage(resp)
    usage["model"] = model
    usage["cost_usd_est"] = _estimate_cost(model, usage["input_tokens"], usage["output_tokens"])
    return data, usage

def build_encounter(payload: dict, model: str = "gpt-4o") -> tuple[dict, dict]:
    resp = client.responses.create(
        model=model,
        instructions=SYSTEM_PROMPT + """
Task: Create a table-ready encounter.
Rules:
- Don't quote rulebooks.
- Be tactical, not verbose.
Return JSON only.
""",
        input=json.dumps(payload),
        max_output_tokens=700,
        text={"format": {"type": "json_schema", "name": "encounter_response", "schema": ENCOUNTER_SCHEMA}},
    )
    data = _parse_json_output(resp)
    usage = _extract_usage(resp)
    usage["model"] = model
    usage["cost_usd_est"] = _estimate_cost(model, usage["input_tokens"], usage["output_tokens"])
    return data, usage
