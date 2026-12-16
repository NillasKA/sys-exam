using Experiment;
using Recommendations.Api.Services;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddControllers();
builder.Services.AddSingleton<RunStore<RecommendationRun>>();
builder.Services.AddScoped<RecommendationService>();

var app = builder.Build();
app.MapControllers();
app.MapExperimentEndpoints(start => new RecommendationRun(start));
app.Run();
