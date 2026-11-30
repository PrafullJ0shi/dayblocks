# Results

From `python scripts/benchmark.py` (seed 20261201). Raw output: [benchmark.json](benchmark.json).

## Does the order matter?

2,000 synthetic weeks, each with 6 to 12 tasks of 15 to 240 minutes; about 60% of tasks have
a deadline spread over the week (10,927 deadlines in total); random priorities; working
hours 09:00-17:00 every day; 50-minute focus blocks with 10-minute breaks. The same weeks
are planned three ways.

| Order | Deadlines met | Weeks with every deadline met | Mean worst lateness |
|---|---|---|---|
| Earliest deadline first (dayblocks) | **97.8%** | **91.4%** | **21.6 min** |
| Highest priority first | 86.5% | 52.9% | 724.0 min |
| As written in the list | 80.9% | 38.6% | 1,163.2 min |

Worst lateness is the lateness of the latest task in a week (0 when everything is on time),
averaged over weeks; tasks that do not fit in the week at all are counted as missed but not
in lateness.

Working in the order a list was written, which is what most people do with a to-do list,
missed every deadline in a week far more often. Sorting by priority alone helped, but less
than sorting by deadline. In the 8.6% of weeks where dayblocks still misses a deadline, it lists
each late task and by how many minutes before it shows the plan.

## Limits

- The weeks are synthetic. They test the scheduling logic, not whether people follow the
  plan or estimate durations well. People usually underestimate how long tasks take;
  dayblocks uses the estimates it is given.
- Priority only breaks ties. A high-priority task with a later deadline is not moved ahead of
  an earlier deadline. Give it an earlier deadline if it must come first.
- Repeating calendar events are not expanded.
- One person, one task at a time; no dependencies between tasks.
