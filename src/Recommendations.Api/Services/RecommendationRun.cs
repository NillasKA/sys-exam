using System.Collections.Concurrent;
using Experiment;

namespace Recommendations.Api.Services;

public sealed class RecommendationRun(long startUnixMs) : ExperimentRun(startUnixMs)
{
    private readonly ConcurrentDictionary<ExperimentRequest, int> _attempts = new();

    public int NextAttempt(ExperimentRequest request) =>
        _attempts.AddOrUpdate(request, 1, (_, previous) => previous + 1);
}
