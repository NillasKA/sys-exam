using Experiment;

namespace Checkout.Api.Services;

public sealed class RecommendationClient(HttpClient http)
{
    public async Task<string[]> GetAsync(
        ExperimentRequest request, TimeSpan timeout, CancellationToken cancellationToken)
    {
        var path = $"recommend/{request.Run}/{request.Scenario}/{request.Strategy}/{request.Id}";
        using var limit = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        limit.CancelAfter(timeout);

        try
        {
            using var response = await http.GetAsync(path, limit.Token);
            response.EnsureSuccessStatusCode();
            return await response.Content.ReadFromJsonAsync<string[]>(limit.Token)
                ?? throw new InvalidDataException("Expected a recommendation list.");
        }
        catch (OperationCanceledException ex) when (limit.IsCancellationRequested && !cancellationToken.IsCancellationRequested)
        {
            throw new TimeoutException("Recommendation attempt timed out.", ex);
        }
    }
}
