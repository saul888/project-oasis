import os
import json
import lzma
from collections import defaultdict
from statistics import mean
from panel_replication import design121, trial
from analyze_coverage import audit
from availability_policy import route, THRESHOLD
from availability_study import integrate

scores = defaultdict(list)
count = 0
folder = os.environ["PILOT"]

with lzma.open(folder + "/runs.jsonl.xz", "xt") as out:
    for condition in ("baseline", "shifted"):
        table = {}
        for scene, meta, arm, side in design121(
            blocks=1, start=124500, experiment=122
        ):
            if arm not in ("read", "nominal", "opposite"):
                continue

            meta = dict(meta)
            if condition == "shifted":
                meta["noise"] = 0.004
                meta["camera_y"] = (
                    0.20 if meta["camera_y"] >= 0 else -0.20
                )

            job = (scene, meta, arm, side)
            row = trial(job)
            audit(row, job)
            table[scene.seed, arm, side] = row
            out.write(json.dumps({
                "condition": condition, "run": row
            }) + "\n")
            count += 1
            print(f"Completed {count}/96", flush=True)

        for seed in range(124500, 124508):
            for side in (-1, 1):
                read = table[seed, "read", side]
                hidden = table[seed, route(1, side), side]

                scores[condition, "always_probe"].append(
                    float(integrate(read, 0, 1)[0])
                )
                scores[condition, "hidden_first"].append(
                    float(integrate(hidden, 0, 1)[0])
                )
                scores[condition, "OASIS_rule"].append(
                    float(
                        integrate(read, 0, THRESHOLD)[0]
                        + integrate(hidden, THRESHOLD, 1)[0]
                    )
                )

summary = {
    "status": "exploratory_pilot",
    "executions": count,
    "distinct_scenes": 8,
    "threshold": THRESHOLD,
    "expected_success_percent": {
        f"{c}/{p}": round(100 * mean(v), 2)
        for (c, p), v in scores.items()
    }
}

with open(folder + "/summary.json", "w") as f:
    json.dump(summary, f, indent=2)

print(json.dumps(summary, indent=2))
print("Evidence folder:", folder)
print("PILOT COMPLETE")
