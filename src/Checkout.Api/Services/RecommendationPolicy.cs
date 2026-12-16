using System.Net;
using Polly;

namespace Checkout.Api.Services;

public sealed record RecommendationPolicy(IAsyncPolicy Pipeline, TimeSpan AttemptTimeout)
{
    private static PolicyBuilder RetryableFailures() => Policy
        .Handle<HttpRequestException>(ex => ex.StatusCode == HttpStatusCode.ServiceUnavailable)
        .Or<TimeoutException>();

    public static RecommendationPolicy Create(string strategy, Action<string> onStateChange)
    {
        var longTimeout = TimeSpan.FromSeconds(3);
        var shortTimeout = TimeSpan.FromMilliseconds(300);

        return strategy switch
        {
            "baseline" => new(Policy.NoOpAsync(), longTimeout),
            "simple" => new(RetryableFailures().RetryAsync(2), longTimeout),
            "bounded" => new(Backoff(), shortTimeout),
            "breaker" => new(WithCircuitBreaker(onStateChange), shortTimeout),
            _ => throw new ArgumentOutOfRangeException(nameof(strategy))
        };
    }

    private static IAsyncPolicy Backoff() => RetryableFailures().WaitAndRetryAsync(
        [TimeSpan.FromMilliseconds(100), TimeSpan.FromMilliseconds(200)]);

    private static IAsyncPolicy WithCircuitBreaker(Action<string> onStateChange)
    {
        var breaker = RetryableFailures().CircuitBreakerAsync(
            3, TimeSpan.FromSeconds(5),
            (_, _) => onStateChange("open"),
            () => onStateChange("closed"),
            () => onStateChange("half-open"));

        // The outer breaker counts failed lookups only after their retries are exhausted.
        return Policy.WrapAsync(breaker, Backoff());
    }
}
