using System;
using System.Globalization;

namespace WoodenRobot.YogaLighting
{
    // Pure policy: shared by the native worker and hardware-free tests.
    public static class LightingPolicy
    {
        public const double Brightness = 0.20;
        public const int LifetimeMs = 300000;
        public const int LeaseMs = 5000;
        public const int MaximumLineLength = 80;

        public static bool MatchesIdentity(string expectedName, string expectedPublisher,
            string expectedFamily, string actualName, string actualPublisher, string actualFamily)
        {
            return !String.IsNullOrEmpty(expectedName) && !String.IsNullOrEmpty(expectedPublisher) &&
                !String.IsNullOrEmpty(expectedFamily) &&
                String.Equals(expectedName, actualName, StringComparison.Ordinal) &&
                String.Equals(expectedPublisher, actualPublisher, StringComparison.Ordinal) &&
                String.Equals(expectedFamily, actualFamily, StringComparison.Ordinal);
        }

        public static bool LeaseActive(long elapsed, long lastPing)
        {
            return elapsed >= 0 && lastPing >= 0 && lastPing <= elapsed &&
                elapsed < LifetimeMs && elapsed - lastPing < LeaseMs;
        }

        public static bool MatchesRing(uint vendor, uint product, int count, string kind)
        {
            return vendor == 6127 && product == 25305 && count == 24 && kind == "Scene";
        }

        public static bool TryColourCommand(string line, out int id, out string colour)
        {
            id = 0;
            colour = null;
            if (line == null || line.Length > MaximumLineLength) return false;
            string[] parts = line.Split(' ');
            if (parts.Length != 3 || parts[0] != "colour" ||
                !Int32.TryParse(parts[1], NumberStyles.None, CultureInfo.InvariantCulture, out id) ||
                id <= 0 || parts[1] != id.ToString(CultureInfo.InvariantCulture)) return false;
            colour = parts[2];
            return colour == "blue" || colour == "amber" || colour == "green" || colour == "off";
        }

        public static double UpdateInterval(double deviceMs)
        {
            if (Double.IsNaN(deviceMs) || Double.IsInfinity(deviceMs) || deviceMs < 0 || deviceMs > 60000)
                throw new ArgumentOutOfRangeException("deviceMs");
            return Math.Max(200, deviceMs);
        }
    }
}
