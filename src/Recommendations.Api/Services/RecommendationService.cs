using Experiment;

namespace Recommendations.Api.Services;

public sealed class RecommendationService
{
    public async Task<string[]?> GetAsync(
        RecommendationRun run, ExperimentRequest request, CancellationToken cancellationToken)
    {
        var arrival = run.ElapsedMs;
        var attempt = run.NextAttempt(request);
        bool unavailable = request.Scenario switch
        {
            "outage" => true,
            "recovery" => arrival is >= 10_000 and < 30_000,
            "intermittent" => request.Id % 4 == 0 && attempt == 1,
            "healthy" or "slow" => false,
            _ => throw new ArgumentOutOfRangeException(nameof(request))
        };

        // Count arrivals even when checkout cancels the HTTP call during the delay.
        run.Record(new
        {
            request.Scenario,
            request.Strategy,
            request.Id,
            t = arrival,
            attempt,
            plannedStatus = unavailable ? 503 : 200
        });

        if (unavailable)
            return null;

        var delay = request.Scenario == "slow" ? TimeSpan.FromSeconds(2) : TimeSpan.FromMilliseconds(50);
        await Task.Delay(delay, cancellationToken);
        return ["Headphone stand", "Bluetooth adapter"];
    }
}
