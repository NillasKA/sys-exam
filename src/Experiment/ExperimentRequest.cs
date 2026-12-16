using System.ComponentModel.DataAnnotations;

namespace Experiment;

public sealed record ExperimentRequest(
    Guid Run,
    [RegularExpression("healthy|intermittent|slow|outage|recovery")] string Scenario,
    [RegularExpression("baseline|simple|bounded|breaker")] string Strategy,
    int Id);
