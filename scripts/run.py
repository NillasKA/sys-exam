"""Schedule independent curl batches at absolute 100 ms deadlines, then reconcile both logs."""
import concurrent.futures as futures
import itertools, json, os, pathlib, subprocess, sys, tempfile, time, uuid

checkout, recommendations = os.environ["CHECKOUT"], os.environ["RECOMMENDATIONS"]
strategies = ["baseline", "simple", "bounded", "breaker"]
steady = ["healthy", "intermittent", "outage", "slow"]
curl = ["curl", "--silent", "--show-error", "--noproxy", "*", "--max-time", "12"]

def control(api, path, method="GET"):
    return subprocess.check_output(curl + ["-f", "-X", method, f"{api}/{path}"], text=True)

def wave(directory, uid, scenarios, i):
    # One independent process per tick, with one parallel transfer per lane.
    cmd = curl + ["--parallel", "--parallel-immediate", "--write-out", "%{url_effective},%{http_code},%{time_total}\n"]
    for scenario, strategy in itertools.product(scenarios, strategies):
        cmd.extend(["-o", f"{directory}/{scenario}-{strategy}-{i}", f"{checkout}/checkout/{uid}/{scenario}/{strategy}/{i}"])
    results = []
    for line in subprocess.check_output(cmd, text=True).splitlines():
        url, code, seconds = line.split(",")
        scenario, strategy, row = url.split("/")[-3:]
        body = json.loads(pathlib.Path(f"{directory}/{scenario}-{strategy}-{row}").read_text())
        assert code == "200" and int(row) == i and body["product"] == "Wireless headphones", line
        assert body["fallbackUsed"] == (body["recommendations"] == []) == (body["outcome"] != "recommended")
        results.append(dict(scenario=scenario, strategy=strategy, id=i, http=int(code),
                            latency_ms=round(float(seconds)*1000, 3), result=body["outcome"]))
    assert len(results) == len(scenarios) * len(strategies)
    return results

def run(scenarios, ticks, target=None):
    uid = uuid.uuid4()
    start = time.time_ns() // 1_000_000 + 500
    for api in [checkout, recommendations]:
        control(api, f"start/{uid}/{start}", "POST")
    try:
        with tempfile.TemporaryDirectory() as directory, futures.ThreadPoolExecutor(max_workers=48) as pool:
            jobs = []
            for i in range(ticks):
                due = (start + 100*i) / 1000
                time.sleep(max(0, due-time.time()))
                jobs.append(pool.submit(wave, directory, uid, scenarios, i))
            client = [r for f in jobs for r in f.result()]
        log = json.loads(control(checkout, f"events/{uid}"))
        calls = json.loads(control(recommendations, f"events/{uid}"))
        replies = [r for r in log if "id" in r]
        states = [r for r in log if "state" in r]
        assert len(client) == len(replies) == ticks * len(scenarios) * len(strategies)
        assert sum(r["attempts"] for r in replies) == len(calls)
        print(f"{target or 'warm-up'}: {len(client)} checkouts, {len(calls)} downstream, "
              f"max arrival offset {max(abs(r['t']-100*r['id']) for r in replies)} ms", flush=True)
        if target:
            payload = dict(start_unix_ms=start, ticks=ticks, client=client, checkout=replies,
                           recommendations=calls, transitions=states)
            target.write_text(json.dumps(payload, separators=(",",":"))+"\n")
    finally:
        for api in [checkout, recommendations]:
            control(api, f"runs/{uid}", "DELETE")

if __name__ == "__main__":
    run(steady, 12)  # JIT, connections, first retry, timeouts, breaker. No measured state reused.
    if sys.argv[1:] == ["--smoke"]:
        sys.exit()
    out = pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "results")
    out.mkdir(exist_ok=False)
    for rep in range(1,4):
        run(steady, 300, out/f"steady-{rep}.json")
        run(["recovery"], 450, out/f"recovery-{rep}.json")
