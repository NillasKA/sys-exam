using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Routing;

namespace Experiment;

// The test driver uses the same control endpoints on both APIs.
public static class ExperimentEndpoints
{
    public static void MapExperimentEndpoints<TRun>(this IEndpointRouteBuilder app, Func<long, TRun> create)
        where TRun : ExperimentRun
    {
        app.MapGet("/health", () => "ok");

        app.MapPost("/start/{run:guid}/{start:long}", (Guid run, long start, RunStore<TRun> runs) =>
            runs.Start(run, create(start)) ? Results.Ok() : Results.Conflict());

        app.MapGet("/events/{run:guid}", (Guid run, RunStore<TRun> runs) =>
            runs.TryGet(run, out var trial) ? Results.Ok(trial.Snapshot()) : Results.NotFound());

        app.MapDelete("/runs/{run:guid}", (Guid run, RunStore<TRun> runs) => runs.Remove(run));
    }
}
