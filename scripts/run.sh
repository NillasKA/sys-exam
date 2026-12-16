#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# Store new measurements separately from the data used in the synopsis.
if [[ ${1:-} == --running ]]; then
    reuse=true
    shift
else
    reuse=false
fi
if [[ $# -gt 1 ]]; then
    echo "Usage: bash scripts/run.sh [--running] [--demo | --smoke | output-directory]" >&2
    exit 1
fi
out=${1:-runs/$(date +%Y%m%d-%H%M%S)}
case "$out" in
    --smoke|--demo) ;;
    -*) echo "Unknown option: $out" >&2; exit 1 ;;
    *)
        if [[ -e "$out" ]]; then
            echo "Output already exists. Choose a new directory." >&2
            exit 1
        fi
        mkdir -p "$(dirname "$out")"
        ;;
esac

if [[ "$reuse" == false ]]; then
    containers=$(docker compose ps -aq)
    if [[ -n "$containers" ]]; then
        echo "This lab already has containers. Use --running to reuse a live lab." >&2
        exit 1
    fi
    dotnet publish src/Recommendations.Api -c Release -o publish/recommendations
    dotnet publish src/Checkout.Api -c Release -o publish/checkout
    trap 'docker compose down' EXIT
    docker compose up -d
fi

CHECKOUT=http://$(docker compose port checkout 8080)
RECOMMENDATIONS=http://$(docker compose port recommendations 8080)
export CHECKOUT RECOMMENDATIONS
for api in "$CHECKOUT" "$RECOMMENDATIONS"; do
    for try in {1..30}; do
        if curl -fs --max-time 2 --noproxy '*' "$api/health" >/dev/null; then break; fi
        if [[ "$try" == 30 ]]; then echo "Service unavailable at $api" >&2; exit 1; fi
        sleep 0.5
    done
done

case "$out" in
    --demo) python3 -B scripts/demo.py ;;
    --smoke) python3 -B scripts/run.py --smoke ;;
    *)
        python3 -B scripts/run.py "$out"
        python3 -B scripts/analyze.py "$out"
        echo "Results saved in $out"
        ;;
esac
