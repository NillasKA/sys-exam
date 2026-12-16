using Checkout.Api.Models;
using Checkout.Api.Services;
using Experiment;
using Microsoft.AspNetCore.Mvc;

namespace Checkout.Api.Controllers;

[ApiController]
[Route("checkout")]
public sealed class CheckoutController(RunStore<CheckoutRun> runs, CheckoutService checkout) : ControllerBase
{
    [HttpGet("{run:guid}/{scenario}/{strategy}/{id:int}")]
    public async Task<ActionResult<CheckoutResponse>> Get(
        [FromRoute] ExperimentRequest request, CancellationToken cancellationToken)
    {
        if (!runs.TryGet(request.Run, out var run))
            return NotFound();

        return await checkout.GetAsync(run, request, cancellationToken);
    }
}
