import os
from typing import TypedDict, List
from langgraph.graph import StateGraph, END
import google.generativeai as genai
from tools import get_schema, run_query

genai.configure(api_key="AIzaSyD3S3Srm5s--9jUi9_IC_1BTQ0OtTm4D4s")
model = genai.GenerativeModel('gemma-3-4b-it')

MAX_SQL_ATTEMPTS = 3


class AgentState(TypedDict, total=False):
    question: str
    schema: str
    sql: str
    raw_results: str
    final_answer: str
    history: List[str]
    trace_log: List[dict]
    iterations: int


def _append_step(state: AgentState, agent: str, action: str, detail: str, status: str = "ok") -> List[dict]:
    log = list(state.get("trace_log", []))
    log.append({
        "step": len(log) + 1,
        "agent": agent,
        "action": action,
        "detail": detail,
        "status": status,
    })
    return log


def schema_expert(state: AgentState):
    schema = get_schema()
    schema_str = str(schema)
    table_names = ", ".join(schema.keys()) if isinstance(schema, dict) else "n/a"
    log = _append_step(
        state,
        agent="Schema Expert",
        action="Inspected database schema",
        detail=f"Tables found: {table_names}",
    )
    return {"schema": schema_str, "trace_log": log, "iterations": 0}


def sql_writer(state: AgentState):
    iterations = state.get("iterations", 0) + 1

    error_context = ""
    prev_results = state.get("raw_results", "") or ""
    if "error" in prev_results.lower() and state.get("sql"):
        error_context = (
            f"\nThe previous SQL `{state.get('sql')}` failed with: {prev_results}. "
            "Fix the syntax and try again."
        )

    prompt = (
        "You are a SQLite expert. Write a single valid SQLite SELECT query that answers the question.\n"
        f"Schema: {state['schema']}\n"
        f"Question: {state['question']}"
        f"{error_context}\n"
        "Return ONLY the raw SQL with no markdown, no explanation, no comments."
    )

    try:
        response = model.generate_content(prompt)
        sql = response.text.replace("```sql", "").replace("```", "").strip()
    except Exception as e:
        sql = ""
        log = _append_step(
            state,
            agent="SQL Writer",
            action=f"Attempt {iterations} failed (LLM error)",
            detail=str(e),
            status="error",
        )
        return {
            "sql": sql,
            "raw_results": f"{{'error': 'LLM call failed: {e}'}}",
            "trace_log": log,
            "iterations": iterations,
        }

    results = run_query(sql)
    results_str = str(results)
    is_error = isinstance(results, dict) and "error" in results

    log = _append_step(
        state,
        agent="SQL Writer",
        action=f"Attempt {iterations}: generated SQL",
        detail=f"SQL: {sql}" + (f"\nDB error: {results.get('error')}" if is_error else ""),
        status="error" if is_error else "ok",
    )

    return {
        "sql": sql,
        "raw_results": results_str,
        "trace_log": log,
        "iterations": iterations,
    }


def storyteller(state: AgentState):
    raw = state.get("raw_results", "")
    iterations = state.get("iterations", 0)
    hit_limit = "error" in raw.lower() and iterations >= MAX_SQL_ATTEMPTS

    if hit_limit:
        prompt = (
            f"Question: {state['question']}\n"
            f"The SQL agent tried {iterations} times but kept failing with: {raw}\n"
            "Apologise briefly and suggest the user rephrase the question. Be concise."
        )
    else:
        prompt = (
            f"Question: {state['question']}\n"
            f"Data Found: {raw}\n"
            "Explain this result simply to the user in 2-3 sentences."
        )

    try:
        response = model.generate_content(prompt)
        answer = response.text.strip()
    except Exception as e:
        answer = f"Could not generate a narrative answer ({e})."

    log = _append_step(
        state,
        agent="Storyteller",
        action="Composed final narrative",
        detail=answer[:160] + ("..." if len(answer) > 160 else ""),
        status="warn" if hit_limit else "ok",
    )
    return {"final_answer": answer, "trace_log": log}


def should_continue(state: AgentState):
    raw = state.get("raw_results", "") or ""
    iterations = state.get("iterations", 0)

    if "error" in raw.lower() and iterations < MAX_SQL_ATTEMPTS:
        return "writer"
    return "story"


workflow = StateGraph(AgentState)
workflow.add_node("expert", schema_expert)
workflow.add_node("writer", sql_writer)
workflow.add_node("story", storyteller)

workflow.set_entry_point("expert")
workflow.add_edge("expert", "writer")
workflow.add_conditional_edges(
    "writer",
    should_continue,
    {
        "writer": "writer",
        "story": "story",
    },
)
workflow.add_edge("story", END)

app_graph = workflow.compile()
