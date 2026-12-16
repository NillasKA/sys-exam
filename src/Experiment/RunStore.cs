using System.Collections.Concurrent;
using System.Diagnostics.CodeAnalysis;

namespace Experiment;

public sealed class RunStore<TRun> where TRun : ExperimentRun
{
    private readonly ConcurrentDictionary<Guid, TRun> _runs = new();

    public bool TryGet(Guid id, [NotNullWhen(true)] out TRun? run) => _runs.TryGetValue(id, out run);

    internal bool Start(Guid id, TRun run) => _runs.TryAdd(id, run);

    internal bool Remove(Guid id) => _runs.TryRemove(id, out _);
}
