# When should checkout retry a failed request?

A customer wants the price of a pair of headphones. Checkout asks a second service for optional suggestions. If that service fails, checkout can still return the product and price with an empty list. This experiment measures how long the customer waits, how often suggestions appear and how many calls the second service receives.

## Run it

Open a terminal in the folder containing [compose.yaml](compose.yaml). Use Bash, the .NET 10 SDK, Docker with Compose v2, Python 3.10 or later and curl with parallel transfers. The Python scripts use only the standard library. The first run downloads Polly 8.5.0 and the .NET 10 SDK image if they are missing.

Check the prerequisites before presenting.

```bash
dotnet --version
docker compose version
docker info
python3 --version
curl --help all | grep parallel-immediate
```

**For a live demonstration**, run this command. It sends seven real checkout requests and prints the responses and attempt counts in order.

```bash
bash scripts/run.sh --demo
```

Look for a 503 followed by a 200, then a final checkout with `no call` and `open`. The demo uses its own run ID and saves no measurements.

**For the complete experiment**, allow about four minutes after the build.

```bash
bash scripts/run.sh
```

The script builds the two APIs, starts Docker Compose, waits for both health checks and discards a warm-up. It runs each scenario three times, checks the logs and prints the output path under `runs/`. It shuts down its containers on exit. To name a run, use `bash scripts/run.sh runs/rehearsal`. Choose a fresh directory each time.

**To verify the original evidence offline**, use only Python. This checks the six saved logs against all five CSV files without writing to them.

```bash
python3 scripts/analyze.py
```

The first line should say `Reconciled 19800 checkouts and 26170 recommendation requests.` Fresh runs have the same planned checkout count. Timing and the exact number of calls around circuit changes can vary.

## Where to look

| File or folder | Purpose |
| --- | --- |
| [CheckoutLab.slnx](CheckoutLab.slnx) | Open all three C# projects together. |
| [src/Checkout.Api](src/Checkout.Api) | Returns checkout details, requests suggestions and decides when to retry or fall back. |
| [src/Recommendations.Api](src/Recommendations.Api) | Returns suggestions or simulates a failure or delay. |
| [src/Experiment](src/Experiment) | Handles run IDs, start times and event logs. Each API has its own in-memory log. |
| [scripts](scripts) | Bash starts and stops the lab. Python drives the demo, schedules requests with curl and checks the results. |
| [results](results) | Original measurements used in the synopsis, collected before the controller refactor. |
| `runs/` | New measurements, kept out of Git. |

The two services run in separate containers. The build script puts the compiled applications in `publish/`. Compose mounts each application read-only and starts it with `dotnet`. Checkout calls `http://recommendations:8080/` inside the Docker network. On your computer, Docker assigns two free local ports so other projects can keep their ports.

## If something goes wrong

- If Docker is unavailable, start it and confirm `docker info` works from the same terminal.
- If a previous run left this lab running, inspect it with `docker compose ps`. Use `docker compose logs` for startup errors. Once you have finished that run, use `docker compose down` and try again.
- If you already have both lab services running and want to leave them up, use `bash scripts/run.sh --running --demo`.
- For a short check of the parallel requests and timeouts, run `bash scripts/run.sh --smoke`. It discards the warm-up and stops there.
- A failed assertion means a check did not pass. Keep the original data for your presentation and investigate before quoting new results. Run Python with assertions enabled, without `-O`.

## Course material

The [Week 38 reading](https://moodle.easv.dk/mod/page/view.php?id=385266) covers communication between services. The [Week 44 reading](https://moodle.easv.dk/mod/page/view.php?id=395274) and [reliability activity](https://moodle.easv.dk/mod/page/view.php?id=395279) cover handling failures. The [lecture example](https://github.com/patrickstolc/distributed-counter) uses Polly. The checkout scenario comes from [Week 50, idea 14](https://moodle.easv.dk/course/section.php?id=430660). The delays, timeouts and failure schedule are choices made for this experiment.
