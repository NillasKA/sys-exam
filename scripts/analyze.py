"""Reconcile curl, checkout, and downstream records by logical request before summarising."""
import csv, io, json, math, statistics, sys
from pathlib import Path
from collections import defaultdict, Counter

# With no argument, check the original tables without overwriting them.
original = Path(__file__).resolve().parents[1] / "results"
folder = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else original
strategies = ["baseline", "simple", "bounded", "breaker"]
steady = ["healthy", "intermittent", "outage", "slow"]
all_rows = defaultdict(list)
per_run, recovery, circuit, timings = [], [], [], []

def key(row):
    return row["scenario"], row["strategy"], row["id"]

def export(name, rows):
    table = io.StringIO(newline="")
    writer = csv.DictWriter(table, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    path = folder / name
    data = table.getvalue().encode("utf-8")
    if folder == original:
        if path.read_bytes() != data:
            raise ValueError(f"{name} does not match the recorded requests")
    else:
        path.write_bytes(data)

def summarize(rows):
    elapsed = sorted(r["latency_ms"] for r in rows)
    n = len(rows)
    outcomes = Counter(r["outcome"] for r in rows)
    return dict(checkouts=n, downstream=sum(r["attempts"] for r in rows),
                retries=sum(max(0,r["attempts"]-1) for r in rows),
                attempts_timed_out=sum(r["timeouts"] for r in rows),
                recommendations=outcomes["recommended"], fallbacks=n-outcomes["recommended"],
                short_circuited=outcomes["open"],
                fallback_pct=round(100*(1-outcomes["recommended"]/n),2),
                mean_ms=round(statistics.mean(elapsed),3),
                p95_ms=elapsed[math.ceil(0.95*n)-1], max_ms=max(elapsed))

def inspect(file, rep, scenarios, ticks):
    data = json.loads(file.read_text())
    assert data["ticks"] == ticks
    expected = {(s,p,i) for s in scenarios for p in strategies for i in range(ticks)}
    client = {key(r): r for r in data["client"]}
    service = {key(r): r for r in data["checkout"]}
    assert set(client) == set(service) == expected
    assert len(data["client"]) == len(data["checkout"]) == len(expected)
    received = defaultdict(list)
    for call in data["recommendations"]:
        assert key(call) in expected
        received[key(call)].append(call)
    for event in data["transitions"]:
        assert event["strategy"]=="breaker"
        circuit.append(dict(repetition=rep,**event))
    for k in sorted(expected):
        s,p,i = k
        r = service[k]
        seen = sorted(received[k], key=lambda x:x["attempt"])
        assert [x["attempt"] for x in seen] == list(range(1, r["attempts"]+1)), k
        assert client[k]["http"]==200 and client[k]["result"]==r["outcome"]
        assert sum(x["plannedStatus"]==503 for x in seen)==r["failures"]
        assert r["attempts"] == r["failures"]+r["timeouts"]+(r["outcome"]=="recommended"), k
        assert 0 <= r["attempts"] <= (1 if p=="baseline" else 3)
        assert bool(r["attempts"]==0)==(r["outcome"]=="open")
        if not r["attempts"]: assert p=="breaker"
        for attempt in seen:
            fault = (s=="outage" or (s=="recovery" and 10000<=attempt["t"]<30000)
                     or (s=="intermittent" and i%4==0 and attempt["attempt"]==1))
            assert attempt["plannedStatus"] == (503 if fault else 200)
        assert client[k]["latency_ms"] > 0 and r["end"] >= r["t"]
        if s == "healthy":
            assert r["outcome"]=="recommended" and len(seen)==1, k
        elif s == "intermittent":
            should_retry = i%4==0 and p!="baseline"
            assert len(seen)==1+int(should_retry), k
            assert (r["outcome"]=="recommended") == (i%4!=0 or should_retry), k
        elif s == "outage":
            assert r["outcome"] in ("unavailable","open"), k
            assert len(seen)==(0 if r["outcome"]=="open" else 1 if p=="baseline" else 3), k
        elif s == "slow":
            if p in ("simple","baseline"):
                assert r["outcome"]=="recommended" and len(seen)==1, k
            else:
                assert r["outcome"] in ("timeout","open") and r["timeouts"]==len(seen), k
        r["latency_ms"] = client[k]["latency_ms"]
    for s in scenarios:
        transitions = [e for e in data["transitions"] if e["scenario"]==s]
        if s in ("healthy","intermittent"):
            assert not transitions
            continue
        assert transitions and transitions[0]["state"]=="open"
        for a,b in zip(transitions, transitions[1:]):
            if a["state"]=="open":
                assert b["state"]=="half-open" and b["t"]-a["t"]>=4990
            else:
                assert a["state"]=="half-open" and b["state"] in ("closed","open")
        if s=="recovery":
            assert transitions[-1]["state"]=="closed" and transitions[-1]["t"]>=30000
    offsets = sorted(abs(r["t"]-100*r["id"]) for r in service.values())
    timings.append(dict(repetition=rep, batch=file.stem, start_unix_ms=data["start_unix_ms"],
                        p95_abs_offset_ms=offsets[math.ceil(len(offsets)*.95)-1], max_abs_offset_ms=offsets[-1]))
    for s in scenarios:
        for p in strategies:
            rows = [service[s,p,i] for i in range(ticks)]
            all_rows[s,p].extend(rows)
            per_run.append(dict(repetition=rep,scenario=s,strategy=p,**summarize(rows)))
            if s=="recovery":
                # First returned success for a downstream call started after repair, including retries.
                resumed = [r for r in rows if r["outcome"]=="recommended" and received[key(r)][-1]["t"]>=30000]
                assert resumed
                first = min(resumed, key=lambda x:x["end"])
                recovery.append(dict(repetition=rep,strategy=p,
                    outage_calls=sum(10000<=a["t"]<30000 for r in rows for a in received[key(r)]),
                    first_good_call_ms=min(received[key(r)][-1]["t"] for r in resumed)-30000,
                    restored_response_ms=first["end"]-30000,
                    missed_after_repair=sum(r["t"]>=30000 and r["outcome"]!="recommended" for r in rows)))

for rep in range(1,4):
    inspect(folder/f"steady-{rep}.json", rep, steady, 300)
    inspect(folder/f"recovery-{rep}.json", rep, ["recovery"], 450)
summary = [dict(scenario=s,strategy=p,**summarize(rows)) for (s,p),rows in all_rows.items()]
export("summary.csv",summary)
export("per-run.csv",per_run)
export("recovery.csv",recovery)
export("circuit.csv",circuit)
export("timing.csv",timings)
print("Reconciled",sum(r["checkouts"] for r in summary),"checkouts and",sum(r["downstream"] for r in summary),"recommendation requests.")
print((folder/"summary.csv").read_text())
print((folder/"recovery.csv").read_text())
