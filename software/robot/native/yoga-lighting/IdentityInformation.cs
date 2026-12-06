using System;
using System.Collections.Generic;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Text;
using System.Web.Script.Serialization;
using Windows.ApplicationModel;

namespace WoodenRobot.YogaLighting
{
    // Identity-only checks. This file never references LampArray or sensors.
    internal static class IdentityInformation
    {
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
        private static extern int GetCurrentApplicationUserModelId(ref uint length, StringBuilder value);

        internal static bool HasExpectedIdentity()
        {
            try
            {
                var identity = Package.Current.Id;
                if (!LightingPolicy.MatchesIdentity(BuildIdentity.PackageName, BuildIdentity.Publisher,
                    BuildIdentity.PackageFamilyName, identity.Name, identity.Publisher, identity.FamilyName))
                    return false;
                var version = identity.Version;
                string actualVersion = String.Format(CultureInfo.InvariantCulture, "{0}.{1}.{2}.{3}",
                    version.Major, version.Minor, version.Build, version.Revision);
                if (actualVersion != BuildIdentity.Version) return false;
                uint length = 0;
                if (GetCurrentApplicationUserModelId(ref length, null) != 122 || length == 0 || length > 256)
                    return false;
                StringBuilder application = new StringBuilder((int)length);
                return GetCurrentApplicationUserModelId(ref length, application) == 0 &&
                    application.ToString() == BuildIdentity.PackageFamilyName + "!" + BuildIdentity.ApplicationId;
            }
            catch { return false; }
        }

        internal static void Write()
        {
            var values = new Dictionary<string, object> {
                { "version", 1 }, { "type", "identity" },
                { "packageName", BuildIdentity.PackageName }, { "publisher", BuildIdentity.Publisher },
                { "packageFamilyName", BuildIdentity.PackageFamilyName },
                { "applicationId", BuildIdentity.ApplicationId }, { "packageVersion", BuildIdentity.Version },
                { "executable", "RobotYogaLighting.exe" }, { "protocolVersion", 1 },
                { "hasPackageIdentity", HasExpectedIdentity() }
            };
            Console.Out.WriteLine(new JavaScriptSerializer().Serialize(values));
            Console.Out.Flush();
        }
    }
}
