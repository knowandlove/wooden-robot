using System;
using System.Collections.Concurrent;
using System.Diagnostics;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using Windows.Devices.Enumeration;
using Windows.Devices.Lights;
using Windows.Foundation;
using Windows.UI;

namespace WoodenRobot.YogaLighting
{
    // No network, recording, sensors, UI, startup registration or settings writes.
    // Only the parent owns the redirected anonymous pipes. Package registration
    // and trusted signing are prerequisites, never attempted by this executable.
    internal sealed class Program
    {
        private readonly Stopwatch clock = Stopwatch.StartNew();
        private readonly ConcurrentQueue<string> commands = new ConcurrentQueue<string>();
        private readonly AutoResetEvent wake = new AutoResetEvent(false);
        private Process parent;
        private LampArray ring;
        private DeviceWatcher watcher;
        private int queued, stopped, topology, selectedTopology = -1;
        private int deviceCount, lastCommandId;
        private long lastPing, lastStatus, lastWrite = -300001;
        private string selectionState = "no-device";

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
        private static extern int GetCurrentPackageFamilyName(ref uint length, StringBuilder name);

        private static bool HasIdentity()
        {
            uint length = 0;
            if (GetCurrentPackageFamilyName(ref length, null) != 122 || length == 0 || length > 256)
                return false;
            StringBuilder name = new StringBuilder((int)length);
            return GetCurrentPackageFamilyName(ref length, name) == 0 &&
                name.ToString().StartsWith(LightingPolicy.PackageName + "_", StringComparison.Ordinal);
        }

        [MTAThread]
        private static int Main(string[] args)
        {
            // Direct interactive execution does not acquire or write any device.
            if (!Console.IsInputRedirected || !Console.IsOutputRedirected) return 2;
            int parentId;
            if (args.Length != 2 || args[0] != "--parent-pid" ||
                !Int32.TryParse(args[1], NumberStyles.None, CultureInfo.InvariantCulture, out parentId) ||
                parentId <= 0 || parentId == Process.GetCurrentProcess().Id) return 2;
            Program worker = new Program();
            try
            {
                if (!HasIdentity())
                {
                    worker.WriteStatus("identity-required");
                    return 3;
                }
                worker.parent = Process.GetProcessById(parentId);
                // Open and retain the original process handle before watching it;
                // a reused numeric PID must never extend this worker's lease.
                IntPtr parentHandle = worker.parent.Handle;
                if (worker.parent.HasExited) return 0;
                worker.Run();
                return 0;
            }
            catch
            {
                try { worker.WriteStatus("error"); } catch { }
                return 1;
            }
            finally { worker.Cleanup(); }
        }

        private bool Alive()
        {
            // Read the earlier value first: a concurrent ping must not look
            // future-dated relative to a previously captured stopwatch value.
            long ping = Interlocked.Read(ref lastPing);
            long now = clock.ElapsedMilliseconds;
            return Volatile.Read(ref stopped) == 0 &&
                LightingPolicy.LeaseActive(now, ping) &&
                parent != null && !parent.HasExited;
        }

        private void Stop()
        {
            Interlocked.Exchange(ref stopped, 1);
            wake.Set();
        }

        private void Run()
        {
            lastPing = clock.ElapsedMilliseconds;
            new Thread(ReadCommands) { IsBackground = true, Name = "lighting-input" }.Start();
            new Thread(delegate()
            {
                // This independent lifetime guard also bounds a hung WinRT call
                // or a blocked stdout pipe. Process exit releases native ownership.
                try
                {
                    while (Alive()) Thread.Sleep(100);
                }
                catch { }
                Environment.Exit(0);
            }) { IsBackground = true, Name = "lighting-lease" }.Start();

            watcher = DeviceInformation.CreateWatcher(LampArray.GetDeviceSelector());
            watcher.Added += OnAdded;
            watcher.Removed += OnRemoved;
            watcher.Start();

            while (Alive())
            {
                if (selectedTopology != Volatile.Read(ref topology)) RefreshRing();
                if (!Alive()) break;
                string line;
                while (Alive() && commands.TryDequeue(out line))
                {
                    Interlocked.Decrement(ref queued);
                    ApplyCommand(line);
                }
                if (clock.ElapsedMilliseconds - lastStatus >= 1000)
                {
                    WriteStatus(CurrentState());
                    lastStatus = clock.ElapsedMilliseconds;
                }
                wake.WaitOne(50);
            }
        }

        private void ReadCommands()
        {
            try
            {
                StringBuilder line = new StringBuilder();
                long window = clock.ElapsedMilliseconds;
                int lines = 0;
                while (Volatile.Read(ref stopped) == 0)
                {
                    int next = Console.In.Read();
                    if (next < 0) { Stop(); return; }
                    if (next == '\n')
                    {
                        long received = clock.ElapsedMilliseconds;
                        if (!LightingPolicy.LeaseActive(received, Interlocked.Read(ref lastPing)) || !Alive())
                        { Stop(); return; }
                        if (clock.ElapsedMilliseconds - window >= 1000)
                        {
                            window = clock.ElapsedMilliseconds;
                            lines = 0;
                        }
                        if (++lines > 20) { Stop(); return; }
                        string command = line.ToString();
                        line.Length = 0;
                        if (command == "stop") { Stop(); return; }
                        if (command == "ping")
                            Interlocked.Exchange(ref lastPing, received);
                        else
                        {
                            int id; string colour;
                            if (!LightingPolicy.TryColourCommand(command, out id, out colour) ||
                                Interlocked.Increment(ref queued) > 8) { Stop(); return; }
                            commands.Enqueue(command);
                        }
                        wake.Set();
                    }
                    else
                    {
                        // Deliberately ASCII-only, canonical LF protocol. No
                        // shell, JSON values, paths, device IDs or arbitrary RGB.
                        if (next < 32 || next > 126 || line.Length >= LightingPolicy.MaximumLineLength)
                        { Stop(); return; }
                        line.Append((char)next);
                    }
                }
            }
            catch { Stop(); }
        }

        private T Await<T>(IAsyncOperation<T> operation)
        {
            try
            {
                // The installed OS supplies split WinMD metadata rather than
                // the SDK's union Windows.winmd. Use IAsyncInfo directly so
                // compiling needs no SDK or AsTask reference to the union file.
                long started = clock.ElapsedMilliseconds;
                while (operation.Status == AsyncStatus.Started)
                {
                    if (!Alive() || clock.ElapsedMilliseconds - started >= 2000)
                        throw new TimeoutException();
                    Thread.Sleep(20);
                }
                return operation.GetResults();
            }
            finally
            {
                if (operation.Status == AsyncStatus.Started) operation.Cancel();
                operation.Close();
            }
        }

        private void RefreshRing()
        {
            int version = Volatile.Read(ref topology);
            ReleaseRing();
            selectionState = "no-device";
            var devices = Await(DeviceInformation.FindAllAsync(LampArray.GetDeviceSelector()));
            if (devices.Count > 100) throw new InvalidOperationException();
            deviceCount = devices.Count;
            selectedTopology = version;
            // This Yoga does not expose vendor/product/device-instance metadata
            // on its LampArray DeviceInformation. Never parse its opaque ID or
            // open every array to find a match. This demo conservatively requires
            // exactly one total lighting interface before opening anything.
            if (deviceCount > 1)
            {
                WriteStatus("ambiguous");
                Stop();
                return;
            }
            if (deviceCount == 0 || !Alive()) return;
            LampArray opened = Await(LampArray.FromIdAsync(devices[0].Id));
            if (opened == null || !LightingPolicy.MatchesRing(opened.HardwareVendorId,
                opened.HardwareProductId, opened.LampCount, opened.LampArrayKind.ToString()))
            {
                // A sole non-Yoga device is inspected but never written. Exit
                // promptly rather than retaining its possible native ownership.
                WriteStatus("error");
                Stop();
                return;
            }
            ring = opened;
            LightingPolicy.UpdateInterval(ring.MinUpdateInterval.TotalMilliseconds);
            ring.AvailabilityChanged += OnAvailability;
            selectionState = "waiting";
        }

        private string CurrentState()
        {
            if (selectedTopology != Volatile.Read(ref topology)) return "waiting";
            if (ring == null) return selectionState;
            if (!ring.IsConnected) return "no-device";
            return ring.IsAvailable && ring.IsEnabled ? "ready" : "waiting";
        }

        private void ApplyCommand(string line)
        {
            int id; string colour;
            if (!LightingPolicy.TryColourCommand(line, out id, out colour)) { Stop(); return; }
            if (id <= lastCommandId) { WriteAck(id, colour, "invalid-command"); return; }
            lastCommandId = id;
            if (selectedTopology != Volatile.Read(ref topology))
            { WriteAck(id, colour, "device-changed"); return; }
            if (CurrentState() != "ready") { WriteAck(id, colour, "unavailable"); return; }
            double delay = LightingPolicy.UpdateInterval(ring.MinUpdateInterval.TotalMilliseconds);
            if (clock.ElapsedMilliseconds - lastWrite < delay)
            { WriteAck(id, colour, "rate-limited"); return; }
            Color value = Color.FromArgb(255, 0, 0, 0);
            if (colour == "blue") value = Color.FromArgb(255, 0, 90, 255);
            if (colour == "amber") value = Color.FromArgb(255, 255, 110, 0);
            if (colour == "green") value = Color.FromArgb(255, 0, 220, 80);
            // No writes occur during discovery/start, on availability changes,
            // or after the lease is lost. Never try to take control from Windows.
            if (!Alive() || !ring.IsConnected || !ring.IsAvailable || !ring.IsEnabled ||
                selectedTopology != Volatile.Read(ref topology))
            { WriteAck(id, colour, "unavailable"); return; }
            try
            {
                ring.BrightnessLevel = LightingPolicy.Brightness;
                ring.SetColor(value);
                lastWrite = clock.ElapsedMilliseconds;
                WriteAck(id, colour, null);
            }
            catch
            {
                WriteAck(id, colour, "unavailable");
                Interlocked.Increment(ref topology);
            }
        }

        private void WriteStatus(string state)
        {
            int count = ring == null ? 0 : ring.LampCount;
            double interval = ring == null ? 0 : ring.MinUpdateInterval.TotalMilliseconds;
            if (Double.IsNaN(interval) || Double.IsInfinity(interval) || interval < 0 || interval > 60000)
                interval = 0;
            Console.Out.WriteLine("{\"version\":1,\"type\":\"status\",\"state\":\"" + state +
                "\",\"deviceCount\":" + deviceCount.ToString(CultureInfo.InvariantCulture) +
                ",\"lampCount\":" + count.ToString(CultureInfo.InvariantCulture) +
                ",\"minimumUpdateIntervalMs\":" + interval.ToString(CultureInfo.InvariantCulture) + "}");
            Console.Out.Flush();
        }

        private void WriteAck(int id, string colour, string reason)
        {
            // id/colour/reason are only validated integers and fixed constants.
            Console.Out.WriteLine("{\"version\":1,\"type\":\"ack\",\"id\":" +
                id.ToString(CultureInfo.InvariantCulture) + ",\"ok\":" + (reason == null ? "true" : "false") +
                ",\"colour\":\"" + colour + "\"" +
                (reason == null ? "" : ",\"reason\":\"" + reason + "\"") + "}");
            Console.Out.Flush();
        }

        private void OnAdded(DeviceWatcher sender, DeviceInformation args) { Changed(); }
        private void OnRemoved(DeviceWatcher sender, DeviceInformationUpdate args) { Changed(); }
        private void OnAvailability(LampArray sender, object args) { wake.Set(); }
        private void Changed() { Interlocked.Increment(ref topology); wake.Set(); }

        private void ReleaseRing()
        {
            if (ring != null) ring.AvailabilityChanged -= OnAvailability;
            ring = null;
        }

        private void Cleanup()
        {
            Stop();
            try
            {
                if (watcher != null)
                {
                    watcher.Added -= OnAdded;
                    watcher.Removed -= OnRemoved;
                    if (watcher.Status == DeviceWatcherStatus.Started ||
                        watcher.Status == DeviceWatcherStatus.EnumerationCompleted) watcher.Stop();
                }
                ReleaseRing();
            }
            catch { }
            if (parent != null) parent.Dispose();
            // Windows resumes its selected controller/default effect on process
            // exit. LampArray cannot tell us the prior colour; never invent one.
        }
    }
}
