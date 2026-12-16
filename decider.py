"""Ask Laya which tier of model a request needs, and turn the answer into a pick."""
import json
import os
import pathlib
import threading
import time

import laya
import torch
from laya import fitted

# Every logical core: 15 to 20% quicker than torch's default here, for both engines.
torch.set_num_threads(os.cpu_count())

HERE = pathlib.Path(__file__).parent
TIERS = ["fast", "capable", "frontier"]
MODELS = json.loads((HERE / "models.json").read_text(encoding="utf8"))
# Laya's own "model-routing" questions. Vega's fitted heads match on this exact wording.
QUESTIONS = fitted.questions("model-routing")
BUILD = {
    "vega": lambda: laya.Agent(vegaml=True, device="cpu"),
    "encoder": lambda: laya.load("english", device="cpu"),
}

_agents = {}
_lock = threading.Lock()  # one forward pass at a time, so timings never include a neighbour's work
_load_lock = threading.Lock()
status = {name: "waiting" for name in BUILD}


def load(engine):
    with _load_lock:
        if engine not in _agents:
            status[engine] = "loading"
            try:
                agent = BUILD[engine]()
                with _lock:
                    agent.predict("warm up", QUESTIONS)  # the first call is slower than the rest
                _agents[engine] = agent
            except Exception as e:
                status[engine] = "failed: %s" % e
                raise
            status[engine] = "ready"


def decide(text, engine, raise_for_stakes=True):
    with _lock:
        start = time.perf_counter()
        answers = _agents[engine].predict(text, QUESTIONS)["answers"]
        ms = (time.perf_counter() - start) * 1000
    route = answers["route"]
    stakes = float(answers["high_stakes"]["noul"])
    tier = route["choice"]
    # The policy on top: a costly mistake buys the next model up.
    raised = bool(raise_for_stakes and stakes >= 0.5 and tier != TIERS[-1])
    final = TIERS[TIERS.index(tier) + 1] if raised else tier
    return {
        "engine": engine,
        "tier": tier,
        "probabilities": {t: float(route["probabilities"][t]) for t in TIERS},
        "high_stakes": stakes,
        "raised": raised,
        "final": final,
        "model": MODELS[final],
        "decision_ms": round(ms, 1),
    }
