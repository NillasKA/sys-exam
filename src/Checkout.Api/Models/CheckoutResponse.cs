namespace Checkout.Api.Models;

public sealed record CheckoutResponse(string Product, decimal Price, string[] Recommendations, string Outcome)
{
    public bool FallbackUsed => Recommendations.Length == 0;
}
