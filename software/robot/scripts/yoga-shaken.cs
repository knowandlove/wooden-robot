using System;
using System.Threading;
using Windows.Devices.Sensors;
using Windows.Foundation;

// A managed callback avoids PowerShell runspace/event-adapter limitations.
// It only counts Windows Shaken events; it does not infer Lenovo case taps.
public sealed class YogaShakeBridge : IDisposable
{
    private Accelerometer sensor;
    private readonly TypedEventHandler<Accelerometer, AccelerometerShakenEventArgs> handler;
    private long count;

    public YogaShakeBridge(Accelerometer source)
    {
        if (source == null) throw new ArgumentNullException("source");
        sensor = source;
        handler = OnShaken;
        sensor.Shaken += handler;
    }

    public long Count { get { return Interlocked.Read(ref count); } }

    private void OnShaken(Accelerometer sender, AccelerometerShakenEventArgs args)
    {
        Interlocked.Increment(ref count);
    }

    public void Dispose()
    {
        Accelerometer current = Interlocked.Exchange(ref sensor, null);
        if (current != null) current.Shaken -= handler;
    }
}
