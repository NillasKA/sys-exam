using System.Net;
using Checkout.Api.Models;
using Experiment;
using Polly.CircuitBreaker;

namespace Checkout.Api.Services;

public sealed class CheckoutService(RecommendationClient recommendations)
{
    public async Task<CheckoutResponse> GetAsync(
        CheckoutRun run, ExperimentRequest request, CancellationToken cancellationToken)
    {
        var started = run.ElapsedMs;
        var policy = run.PolicyFor(request);
        var counts = new AttemptCounts();
        string[] items = [];
        string outcome;

        try
        {
            items = await policy.Pipeline.ExecuteAsync(
                token => AttemptAsync(request, policy.AttemptTimeout, counts, token),
                cancellationToken);
            outcome = "recommended";
        }
        catch (BrokenCircuitException)
        {
            outcome = "open";
        }
        catch (TimeoutException)
        {
            outcome = "timeout";
        }
        catch (HttpRequestException ex) when (ex.StatusCode == HttpStatusCode.ServiceUnavailable)
        {
            outcome = counts.Timeouts > 0 ? "timeout" : "unavailable";
        }

        run.Record(new
        {
            request.Scenario,
            request.Strategy,
            request.Id,
            t = started,
            end = run.ElapsedMs,
            counts.Attempts,
            counts.Timeouts,
            counts.Failures,
            outcome
        });

        return new CheckoutResponse("Wireless headphones", 799, items, outcome);
    }

    private async Task<string[]> AttemptAsync(
        ExperimentRequest request, TimeSpan timeout, AttemptCounts counts, CancellationToken cancellationToken)
    {
        counts.Attempts++;
        try
        {
            return await recommendations.GetAsync(request, timeout, cancellationToken);
        }
        catch (TimeoutException)
        {
            counts.Timeouts++;
            throw;
        }
        catch (HttpRequestException ex) when (ex.StatusCode == HttpStatusCode.ServiceUnavailable)
        {
            counts.Failures++;
            throw;
        }
    }

    private sealed class AttemptCounts
    {
        public int Attempts { get; set; }
        public int Timeouts { get; set; }
        public int Failures { get; set; }
    }
}
