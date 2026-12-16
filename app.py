"""Model router demo. Run: start.bat, then open http://127.0.0.1:8020"""
import json
import threading
from contextlib import asynccontextmanager
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import decider


def _load_all():
    for engine in decider.BUILD:
        try:
            decider.load(engine)
        except Exception as e:  # the page shows the reason; the other engine still loads
            print("could not load %s: %s" % (engine, e), flush=True)


@asynccontextmanager
async def lifespan(app):
    threading.Thread(target=_load_all, daemon=True).start()
    yield


app = FastAPI(title="Model router demo", lifespan=lifespan)


class Ask(BaseModel):
    text: str = Field(min_length=1, max_length=20000)
    engine: Literal["vega", "encoder"] = "vega"
    raise_for_stakes: bool = True


@app.get("/")
def page():
    return FileResponse(decider.HERE / "static" / "index.html")


@app.get("/api/info")
def info():
    metrics = {}
    for engine in decider.BUILD:
        path = decider.HERE / "results" / (engine + ".json")
        if path.exists():
            metrics[engine] = json.loads(path.read_text(encoding="utf8"))["summary"]
    return {"models": decider.MODELS, "status": decider.status, "metrics": metrics}


@app.post("/api/decide")
def decide(ask: Ask):
    if not ask.text.strip():
        raise HTTPException(422, "Type a request first.")
    if decider.status[ask.engine] != "ready":
        raise HTTPException(503, "This engine isn't ready yet (%s)." % decider.status[ask.engine])
    return decider.decide(ask.text.strip(), ask.engine, ask.raise_for_stakes)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8020)
