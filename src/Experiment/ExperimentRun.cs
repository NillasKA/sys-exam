using System.Collections.Concurrent;

namespace Experiment;

// Both services use the same scheduled start time, so their event timestamps can be compared.
public abstract class ExperimentRun(long startUnixMs)
{
    private readonly ConcurrentQueue<object> _events = new();

    public long ElapsedMs => DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() - startUnixMs;

    public void Record(object entry) => _events.Enqueue(entry);

    public object[] Snapshot() => _events.ToArray();
}
