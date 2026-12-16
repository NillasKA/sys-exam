"""Show one request at a time. These examples are separate from the measured runs."""
import json
import time
import uuid

from run import checkout, control, recommendations


def show(scenario, strategy, request_id, expected_calls, expected_outcome):
    path = f"checkout/{run_id}/{scenario}/{strategy}/{request_id}"
    response = json.loads(control(checkout, path))
    calls = json.loads(control(recommendations, f"events/{run_id}"))
    statuses = [
        call["plannedStatus"] for call in calls
        if (call["scenario"], call["strategy"], call["id"]) == (scenario, strategy, request_id)
    ]
    assert statuses == expected_calls and response["outcome"] == expected_outcome, (statuses, response)
    attempts = ", ".join(map(str, statuses)) or "no call"
    items = ", ".join(response["recommendations"]) or "no suggestions"
    print(f"{strategy:10} {attempts:16} {response['outcome']:12} {items}")
    assert response["product"] == "Wireless headphones" and response["price"] == 799


run_id = uuid.uuid4()
started = []
try:
    start_ms = time.time_ns() // 1_000_000
    for api in (checkout, recommendations):
        control(api, f"start/{run_id}/{start_ms}", "POST")
        started.append(api)

    print("\nEvery checkout below returns Wireless headphones at 799.")
    print("The status codes are from the recommendations service.\n")
    print("Strategy   Attempts         Outcome      Recommendations")
    show("healthy", "baseline", 1, [200], "recommended")
    print("\nThe first attempt fails for checkout 4")
    show("intermittent", "baseline", 4, [503], "unavailable")
    show("intermittent", "simple", 4, [503, 200], "recommended")
    print("\nOutage with a circuit breaker, four consecutive checkouts")
    for number in range(1, 4):
        show("outage", "breaker", number, [503, 503, 503], "unavailable")
    show("outage", "breaker", 4, [], "open")
    print("\nThe fourth checkout used the fallback without calling recommendations.")
finally:
    for api in started:
        control(api, f"runs/{run_id}", "DELETE")
