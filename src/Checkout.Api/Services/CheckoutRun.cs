using System.Collections.Concurrent;
using Experiment;

namespace Checkout.Api.Services;

public sealed class CheckoutRun(long startUnixMs) : ExperimentRun(startUnixMs)
{
    // One circuit across requests, isolated from other scenarios, strategies and runs.
    private readonly ConcurrentDictionary<(string Scenario, string Strategy), RecommendationPolicy> _policies = new();

    public RecommendationPolicy PolicyFor(ExperimentRequest request) =>
        _policies.GetOrAdd((request.Scenario, request.Strategy), key =>
            RecommendationPolicy.Create(key.Strategy, state =>
                Record(new { key.Scenario, key.Strategy, t = ElapsedMs, state })));
}
