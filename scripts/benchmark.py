"""Compare task orders on random weeks: does earliest-deadline-first meet more deadlines?

python scripts/benchmark.py  ->  docs/benchmark.json

Each instance is a synthetic week: 6 to 12 tasks of 15 to 240 minutes, about 60% with a
deadline spread over the 7 days, random priorities, 09:00-17:00 working days, 50-minute
focus blocks with 10-minute breaks. The same instances are planned three ways:
  deadline  earliest deadline first, priority breaks ties (what dayblocks does)
  priority  high priority first, then deadline
  listed    the order the tasks were written in
"""
import json
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dayblocks.schedule import Settings, plan  # noqa: E402
from dayblocks.tasks import Task  # noqa: E402

N, SEED = 2000, 20261201
rng = random.Random(SEED)
now = datetime(2026, 12, 7, 9, 0)  # a Monday
st = Settings()
policies = ["deadline", "priority", "listed"]
res = {p: {"on_time": 0, "with_deadline": 0, "all_met": 0, "max_late": []} for p in policies}
for _ in range(N):
    tasks = []
    for i in range(rng.randint(6, 12)):
        due = None
        if rng.random() < 0.6:
            due = now + timedelta(minutes=rng.randrange(60, 7 * 24 * 60, 30))
        tasks.append(Task(f"t{i}", rng.randrange(15, 241, 5), due, rng.choice(["high", "normal", "normal", "low"]), order=i))
    for p in policies:
        pl = plan(tasks, now, st, policy=p)
        late = {id(t): n for t, n in pl.late}
        missing = {id(t) for t, _ in pl.unplaced}
        dl = [t for t in tasks if t.due]
        ok = sum(1 for t in dl if id(t) not in late and id(t) not in missing)
        r = res[p]
        r["with_deadline"] += len(dl)
        r["on_time"] += ok
        r["all_met"] += ok == len(dl)
        r["max_late"].append(max(list(late.values()) + [0]))
out = {"instances": N, "seed": SEED, "policies": {}}
for p in policies:
    r = res[p]
    out["policies"][p] = {
        "deadlines_met": round(r["on_time"] / r["with_deadline"], 4),
        "weeks_with_every_deadline_met": round(r["all_met"] / N, 4),
        "mean_worst_lateness_minutes": round(mean(r["max_late"]), 1),
    }
out["tasks_with_deadline"] = res["deadline"]["with_deadline"]
print(json.dumps(out, indent=2))
Path(__file__).resolve().parents[1].joinpath("docs", "benchmark.json").write_text(json.dumps(out, indent=2) + "\n")
