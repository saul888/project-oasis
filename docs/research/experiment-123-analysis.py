"""Descriptive paired analysis; no physical results supplied."""
import csv
import sys
from collections import defaultdict
from statistics import mean

def analyze(path):
    groups = defaultdict(list)
    seen = set()
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if not r["trial_id"] or r["trial_id"] in seen:
                raise ValueError("Missing or duplicate trial ID")
            seen.add(r["trial_id"])
            if not all(r[k] for k in ("scene_id", "camera_condition", "assigned_policy")):
                raise ValueError("Missing grouping field")
            if r["first_success"] not in ("0", "1") or r["final_success"] not in ("0", "1"):
                raise ValueError("Missing or invalid outcome; resolve before complete-case analysis")
            first, final = int(r["first_success"]), int(r["final_success"])
            if first > final:
                raise ValueError("First success exceeds final success")
            groups[r["camera_condition"], r["assigned_policy"], r["scene_id"]].append((first, final))
    if not groups:
        raise ValueError("No observations: no experimental result can be reported")
    cameras = sorted({k[0] for k in groups})
    policies = sorted({k[1] for k in groups})
    for camera in cameras:
        for policy in policies:
            rows = [v for k,v in groups.items() if k[:2] == (camera, policy)]
            if rows:
                print(camera, policy, "scenes", len(rows), "first", mean(mean(x[0] for x in v) for v in rows), "final", mean(mean(x[1] for x in v) for v in rows))
        for i,a in enumerate(policies):
            for b in policies[i+1:]:
                scenes = sorted({k[2] for k in groups if k[:2] == (camera,a)} & {k[2] for k in groups if k[:2] == (camera,b)})
                if scenes:
                    delta = mean(mean(x[1] for x in groups[camera,a,s])-mean(x[1] for x in groups[camera,b,s]) for s in scenes)
                    print(camera, a, "minus", b, "matched scenes", len(scenes), "final difference", delta)

if __name__ == "__main__":
    analyze(sys.argv[1])
