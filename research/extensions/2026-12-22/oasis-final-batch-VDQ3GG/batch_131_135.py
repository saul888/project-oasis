"""OASIS 131–135: bounded CPU simulation and paired replay suite.

Run from the original simulator's repository root. The script is frozen
before fresh scenes are generated. No network access or GPU required.
"""
import os
import sys
import json
import lzma
import random
from pathlib import Path
from dataclasses import replace
import numpy as np

ROOT = Path.cwd()
OUT = Path(os.environ["OUT"])
P129 = ROOT / "research/extensions/2026-12-21/oasis-strategy-129-TF6MX0"
P130 = ROOT / "research/extensions/2026-12-22/oasis-outcome-130-nAkGJB"
os.environ["CAL"] = str(ROOT / "research/extensions/2026-12-21/oasis-selective-learning-USW5m0")
sys.path.insert(0, str(P129))
import strategy_generation as old

START = 132500
BLOCKS = 8
N = BLOCKS * 8
REPLAYS = 256
BOOT = 400
BOOT_REPLAYS = 12
HAZARD = .04
COST = .01
# agreement, observation noise (m), camera range (m)
CONDITIONS = {
    "normal": (.70, .002, .15),
    "intermediate": (.50, .002, .15),
    "degraded": (.35, .002, .15),
    "unseen_low": (.15, .002, .15),
    "unseen_high": (.85, .002, .15),
    "noise": (.50, .006, .15),
    "noise_camera": (.50, .006, .25),
}
TRAIN = tuple(CONDITIONS)[:3]
NAMES = tuple(CONDITIONS)
MODES = {"nominal":"nominal", "opposite":"opposite",
         "read":"read", "reverse_read":"read"}
POLICIES = ("original", "always_hidden", "always_read", "always_reverse",
            "pooled_two", "pooled_three", "discounted_three",
            "adaptive_two", "adaptive_three", "adaptive_first_only",
            "adaptive_side_blind", "adaptive_explore",
            "privileged_nearest_model")
# Each tuple defines successive equal-duration segments, forecast law,
# and whether the forecast is miscalibrated.
SCENARIOS = {
    "stationary_normal": (("normal",), "uniform", False),
    "stationary_intermediate": (("intermediate",), "uniform", False),
    "stationary_degraded": (("degraded",), "uniform", False),
    "deterioration": (("normal","degraded"), "uniform", False),
    "recovery": (("degraded","normal"), "uniform", False),
    "repeated": (("normal","intermediate","degraded","normal"), "uniform", False),
    "unseen_extremes": (("unseen_high","unseen_low","unseen_high","unseen_low"), "uniform", False),
    "matched_intermediate": (("intermediate",), "uniform", False),
    "noise_only": (("noise",), "uniform", False),
    "noise_and_camera": (("noise_camera",), "uniform", False),
    "low_availability": (("normal","degraded","normal","degraded"), "low", False),
    "high_availability": (("normal","degraded","normal","degraded"), "high", False),
    "forecast_error": (("normal","degraded","normal","degraded"), "uniform", True),
    "forecast_matched_control": (("normal","degraded","normal","degraded"), "uniform", False),
}
PRIMARY = ("deterioration","recovery","repeated")
CONTRASTS = ("adaptive_two","always_hidden","pooled_three","discounted_three",
             "original","adaptive_first_only","adaptive_side_blind","adaptive_explore")

def save(name, obj):
    (OUT/name).write_text(json.dumps(obj, indent=2, allow_nan=False)+"\n")

def load(path):
    table = {}
    with lzma.open(path, "rt") as handle:
        for line in handle:
            entry = json.loads(line)
            row = entry["run"]
            key = (entry["regime"],row["scene"]["seed"],entry["mode"],row["side"])
            assert key not in table
            table[key] = row
    return table

def cube(table, names):
    seeds = sorted({k[1] for k in table})
    assert len(seeds) == N
    result = np.empty((len(names), N, 2, 3, 2), dtype=float)
    for c, condition in enumerate(names):
        for i, seed in enumerate(seeds):
            for j, side in enumerate((-1,1)):
                for a, mode in enumerate(("read",old.route(1,side),"reverse_read")):
                    result[c,i,j,a] = old.components(table[condition,seed,mode,side])
    assert np.all((result == 0) | (result == 1))
    assert np.all(result.sum(axis=-1) <= 1)
    return seeds, result

def calibrate(data):
    # Three disjoint terminal categories: first success, rescue, neither.
    # Symmetric Dirichlet smoothing prevents zero likelihoods.
    return (data.sum(axis=1)+.5)/(data.shape[1]+1.5)

def jobs(model):
    for name, (agreement, noise, camera) in CONDITIONS.items():
        for scene, meta, arm, side in old.design121(blocks=BLOCKS,start=START,experiment=122):
            if arm != "read":
                continue
            rng = random.Random(8132500+scene.seed)
            pre = 1 if meta["initial_gain"] > 0 else -1
            post = pre if rng.random() < agreement else -pre
            scene = replace(scene, gear=post*abs(scene.gear))
            meta = dict(meta)
            meta["noise"] = noise
            meta["camera_y"] *= camera/.15
            for mode, actual_arm in MODES.items():
                yield name, mode, model, (scene, dict(meta), actual_arm, side)

def simulate():
    old.START, old.BLOCKS, old.WORKERS = START, BLOCKS, 3
    old.REGIMES = CONDITIONS
    old.MODES = MODES
    old.jobs = jobs
    model = json.loads((P129/"frozen_model.json").read_text())
    table = old.simulate(model)
    assert len(table) == len(CONDITIONS)*N*2*len(MODES)
    return table

def draws(samples, repeats, law, incorrect, seed):
    rng = np.random.default_rng(seed)
    # Each row is an entire episode. Sampling blocks is done outside.
    order = np.repeat(samples, repeats, axis=0)
    order = np.take_along_axis(order, rng.random(order.shape).argsort(axis=1), axis=1)
    shape = order.shape
    side = rng.integers(0,2,size=shape)
    if law == "low":
        q = rng.beta(2,5,size=shape)
    elif law == "high":
        q = rng.beta(5,2,size=shape)
    else:
        q = rng.random(shape)
    p_open = .20+.50*q if incorrect else q
    shutter = rng.random(shape) < p_open
    explore = rng.random(shape) < .05
    random_action = rng.integers(0,3,size=shape)
    return order,side,q,shutter,explore,random_action

def schedule(segments, names):
    assert N % len(segments) == 0
    return np.repeat([names.index(s) for s in segments], N//len(segments))

def replay(data, model, names, spec, samples, repeats, seed, policies):
    segments, law, incorrect = spec
    regimes = schedule(segments,names)
    order, sides, qs, shutters, explores, random_actions = draws(samples,repeats,law,incorrect,seed)
    batch = len(order)
    idx = np.arange(batch)
    pooled = model.mean(axis=0)
    sideblind = np.repeat(model.mean(axis=1,keepdims=True),2,axis=1)
    # Discounted baseline learns selected-action outcomes without regime labels.
    prior = pooled.copy()
    prior[:,:,1] /= 1-prior[:,:,0]
    results = {}
    for policy in policies:
        belief = np.tile([.90,.05,.05],(batch,1))
        sums = np.zeros((batch,2,3,2))
        counts = np.zeros_like(sums)
        successes = np.zeros(batch)
        probes = np.zeros(batch)
        for t, c in enumerate(regimes):
            side, q, shutter = sides[:,t], qs[:,t], shutters[:,t]
            m = sideblind if policy == "adaptive_side_blind" else model
            conditional = m[:,side,:,:].transpose(1,0,2,3)
            if policy.startswith("adaptive_"):
                belief = (1-HAZARD)*belief + HAZARD/2*(1-belief)
                coeff = (belief[:,:,None,None]*conditional).sum(axis=1)
            elif policy == "discounted_three":
                counts *= .97
                sums *= .97
                beta = (8*prior[side]+sums[idx,side])/(8+counts[idx,side])
                coeff = beta.copy()
                coeff[:,:,1] *= 1-coeff[:,:,0]
            elif policy == "privileged_nearest_model":
                # True condition supplied to reference only. Unseen values
                # are mapped to closest calibrated agreement, not fitted on test.
                agreement = CONDITIONS[names[c]][0]
                nearest = min(range(3),key=lambda k: abs(CONDITIONS[TRAIN[k]][0]-agreement))
                coeff = model[nearest,side]
            else:
                coeff = pooled[side]
            if policy == "original":
                action = np.where(q < 4/7,0,1)
            elif policy in ("always_hidden","always_read","always_reverse"):
                action = np.full(batch,{"always_read":0,"always_hidden":1,"always_reverse":2}[policy])
            else:
                value = coeff[:,:,0]+coeff[:,:,1]*q[:,None]
                if policy in ("adaptive_two","pooled_two"):
                    value[:,2] = -np.inf
                action = value.argmax(axis=1)
                if policy in ("discounted_three","adaptive_explore"):
                    action = np.where(explores[:,t],random_actions[:,t],action)
            pair = data[c,order[:,t],side,action]
            first = pair[:,0].astype(bool)
            rescue = pair[:,1].astype(bool)
            success = first | (shutter & rescue)
            successes += success
            probes += action != 1
            if policy.startswith("adaptive_"):
                selected = conditional[idx,:,action,:]
                f, r = selected[:,:,0], selected[:,:,1]
                if policy == "adaptive_first_only":
                    likelihood = np.where(first[:,None],f,1-f)
                else:
                    # Exogenous shutter terms cancel from the posterior.
                    likelihood = np.where(first[:,None],f,
                        np.where(~shutter[:,None],1-f,
                            np.where(rescue[:,None],r,1-f-r)))
                belief *= likelihood
                belief /= belief.sum(axis=1,keepdims=True)
                assert np.isfinite(belief).all()
            elif policy == "discounted_three":
                counts[idx,side,action,0] += 1
                sums[idx,side,action,0] += first
                observed = (~first) & shutter
                counts[idx,side,action,1] += observed
                sums[idx,side,action,1] += observed & rescue
        results[policy] = np.stack((successes/N, probes/N, (successes-COST*probes)/N),axis=1)
    return results

def point_report(data, model, names, scenarios):
    out = {}
    for name, spec in scenarios.items():
        rr = replay(data,model,names,spec,np.arange(N)[None,:],REPLAYS,2027131,POLICIES)
        out[name] = {p:{k:round(100*float(v[:,i].mean()),4)
                       for i,k in enumerate(("success","probe_rate","utility"))}
                     for p,v in rr.items()}
        print("Replay completed:",name,flush=True)
    return out

def bootstrap(data, model):
    rng = np.random.default_rng(2027135)
    blocks = rng.integers(0,BLOCKS,size=(BOOT,BLOCKS))
    sample = (blocks[:,:,None]*8+np.arange(8)[None,None,:]).reshape(BOOT,N)
    points = ("adaptive_three",)+CONTRASTS
    metrics = []
    for s in PRIMARY:
        # Same block samples and common random numbers across policies
        # and primary scenarios. Replay the whole trajectory in each draw.
        r = replay(data,model,NAMES,SCENARIOS[s],sample,BOOT_REPLAYS,2027135,points)
        metrics.append({p:v.reshape(BOOT,BOOT_REPLAYS,3).mean(axis=1) for p,v in r.items()})
        print("Paired bootstrap completed:",s,flush=True)
    avg = {p:np.mean([x[p] for x in metrics],axis=0) for p in points}
    return {p:{"ci95_success_pp":(100*np.percentile(avg["adaptive_three"][:,0]-avg[p][:,0],[2.5,97.5])).tolist(),
               "ci95_utility_pp":(100*np.percentile(avg["adaptive_three"][:,2]-avg[p][:,2],[2.5,97.5])).tolist()}
            for p in CONTRASTS}

def average(report, scenarios):
    return {p:{k:round(float(np.mean([report[s][p][k] for s in scenarios])),4)
               for k in ("success","probe_rate","utility")}
            for p in POLICIES}

def selftest():
    # Check indexing and policy behavior on a deterministic toy benchmark.
    toy = np.zeros((3,N,2,3,2))
    toy[:,:,:,1,0] = 1
    m = calibrate(toy)
    assert m.shape == (3,2,3,2)
    assert np.all(m.sum(axis=-1)<1)
    r = replay(toy,m,TRAIN,SCENARIOS["deterioration"],np.arange(N)[None,:],2,42,POLICIES)
    assert all(v.shape==(2,3) and np.isfinite(v).all() for v in r.values())
    assert np.all(r["always_hidden"][:,0]==1)
    assert np.all(r["always_read"][:,0]==0)
    assert np.all(r["adaptive_three"][:,0]==1)
    assert np.all(r["adaptive_two"][:,0]==1)
    print("Synthetic indexing and policy checks passed",flush=True)

def main():
    selftest()
    training = load(P129/"fresh_runs.jsonl.xz")
    development = load(P130/"fresh_runs.jsonl.xz")
    assert len(training)==2304 and len(development)==1536
    train_seeds, train = cube(training,TRAIN)
    dev_seeds, dev = cube(development,TRAIN)
    assert not set(train_seeds)&set(dev_seeds)
    assert not (set(train_seeds)|set(dev_seeds))&set(range(START,START+N))
    model = calibrate(train)
    assert np.all(model>0) and np.all(model.sum(axis=-1)<1)
    save("FROZEN_MODEL.json",{"states":TRAIN,"actions":["read","hidden","reverse_read"],
         "model_F_R":model.tolist(),"training_seeds":train_seeds,
         "hazard":HAZARD,"initial_belief":[.90,.05,.05]})
    save("PROTOCOL.json",{
        "status":"prospective_exploratory_batch_not_external_preregistration",
        "source_commit":"125ab7453af5b7ef9926b1d8e8ae4963e4bcc701",
        "training":"129","development":"130","fresh_start":START,
        "blocks":BLOCKS,"fresh_scenes":N,"fresh_runs":len(CONDITIONS)*N*8,
        "conditions":CONDITIONS,"scenarios":SCENARIOS,"policies":POLICIES,
        "primary_scenarios":PRIMARY,"primary_comparisons":["adaptive_two","always_hidden"],
        "primary_endpoint":"expected stable task success in replays",
        "secondary_cost":COST,"replays":REPLAYS,"bootstrap_draws":BOOT,
        "bootstrap_replays_per_draw":BOOT_REPLAYS,
        "limitations":["known action library, not unrestricted strategy generation",
        "simulated stable outcome and shutter feedback assumed observable",
        "availability is hypothetical and scene-independent conditional on forecast",
        "block intervals conditional on frozen training model; exploratory, no multiplicity correction",
        "only eight scene blocks; replay repetitions are not independent physics",
        "privileged reference sees condition and uses nearest calibrated model"]})
    # Retrospective development evaluation, no parameter tuning.
    dev_specs={k:v for k,v in SCENARIOS.items() if all(s in TRAIN for s in v[0])}
    print("=== 131: ARCHIVED MULTIMODAL DEVELOPMENT CHECK ===",flush=True)
    save("EXPERIMENT_131_DEVELOPMENT.json",point_report(dev,model,TRAIN,dev_specs))
    print("=== 132–134: FRESH PAIRED PHYSICS ===",flush=True)
    table = simulate()
    test_seeds, fresh = cube(table,NAMES)
    assert test_seeds==list(range(START,START+N))
    report = point_report(fresh,model,NAMES,SCENARIOS)
    save("EXPERIMENT_132_ADAPTATION.json",{s:report[s] for s in SCENARIOS if s.startswith("stationary") or s in PRIMARY})
    save("EXPERIMENT_133_UNSEEN.json",{"unseen_extremes":report["unseen_extremes"]})
    save("EXPERIMENT_134_ROBUSTNESS.json",{s:report[s] for s in SCENARIOS if s not in PRIMARY and not s.startswith("stationary")})
    print("=== 135: PAIRED SCENE-BLOCK STATISTICS ===",flush=True)
    ci = bootstrap(fresh,model)
    primary = average(report,PRIMARY)
    comparisons = {p:{"point_success_pp":round(primary["adaptive_three"]["success"]-primary[p]["success"],4),
                      "point_utility_pp":round(primary["adaptive_three"]["utility"]-primary[p]["utility"],4),
                      **ci[p]} for p in CONTRASTS}
    summary = {"status":"completed_exploratory_batch","fresh_physics_executions":len(table),
               "fresh_scenes":N,"independent_blocks":BLOCKS,
               "primary_average":primary,"paired_comparisons":comparisons,
               "scenario_results":report}
    save("EXPERIMENT_135_STATISTICS.json",comparisons)
    save("FINAL_BATCH_RESULTS.json",summary)
    print(json.dumps({"fresh_physics_executions":len(table),"fresh_scenes":N,
                      "primary_average":primary,"paired_comparisons":comparisons},indent=2))
    print("OASIS 131–135 ANALYSIS COMPLETE",flush=True)

if __name__=="__main__":
    main()
