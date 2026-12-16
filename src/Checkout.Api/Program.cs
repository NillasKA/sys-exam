using Checkout.Api.Services;
using Experiment;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddControllers();
builder.Services.AddSingleton<RunStore<CheckoutRun>>();
builder.Services.AddScoped<CheckoutService>();
builder.Services.AddHttpClient<RecommendationClient>(client =>
{
    client.BaseAddress = new Uri(builder.Configuration["RecommendationsUrl"] ?? "http://localhost:5081/");
    client.Timeout = Timeout.InfiniteTimeSpan; // Each strategy sets its own per-attempt limit.
});

var app = builder.Build();
app.MapControllers();
app.MapExperimentEndpoints(start => new CheckoutRun(start));
app.Run();
