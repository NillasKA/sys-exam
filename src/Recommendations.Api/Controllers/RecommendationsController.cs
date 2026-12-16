using Experiment;
using Microsoft.AspNetCore.Mvc;
using Recommendations.Api.Services;

namespace Recommendations.Api.Controllers;

[ApiController]
[Route("recommend")]
public sealed class RecommendationsController(
    RunStore<RecommendationRun> runs,
    RecommendationService recommendations) : ControllerBase
{
    [HttpGet("{run:guid}/{scenario}/{strategy}/{id:int}")]
    public async Task<ActionResult<string[]>> Get(
        [FromRoute] ExperimentRequest request, CancellationToken cancellationToken)
    {
        if (!runs.TryGet(request.Run, out var run))
            return NotFound();

        var items = await recommendations.GetAsync(run, request, cancellationToken);
        return items is null ? StatusCode(StatusCodes.Status503ServiceUnavailable) : Ok(items);
    }
}
