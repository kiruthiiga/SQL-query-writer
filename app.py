from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from agents import app_graph, MAX_SQL_ATTEMPTS
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Query(BaseModel):
    text: str


@app.get("/", response_class=HTMLResponse)
async def read_index():
    with open("index.html", "r") as f:
        return f.read()


@app.post("/ask")
async def ask_agent(query: Query):
    inputs = {"question": query.text, "history": [], "trace_log": [], "iterations": 0}
    # Cap recursion so a misbehaving graph cannot loop forever and burn the rate limit.
    config = {"recursion_limit": MAX_SQL_ATTEMPTS + 5}
    try:
        result = app_graph.invoke(inputs, config=config)
    except Exception as e:
        return {
            "answer": f"The workflow stopped: {e}",
            "sql": "",
            "schema": "",
            "data": {},
            "trace_log": [],
            "iterations": 0,
            "max_iterations": MAX_SQL_ATTEMPTS,
        }

    return {
        "answer": result.get("final_answer", ""),
        "sql": result.get("sql", ""),
        "schema": result.get("schema", ""),
        "data": result.get("raw_results", ""),
        "trace_log": result.get("trace_log", []),
        "iterations": result.get("iterations", 0),
        "max_iterations": MAX_SQL_ATTEMPTS,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
