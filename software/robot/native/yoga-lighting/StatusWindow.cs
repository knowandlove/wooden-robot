using System;
using System.Drawing;
using System.Windows.Forms;

namespace WoodenRobot.YogaLighting
{
    // The public launch surface performs no device discovery or light writes.
    // It has no network client, data store, telemetry, or auto-start behavior.
    internal static class StatusWindow
    {
        internal static void Run()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            using (Form window = new Form())
            using (Font regular = new Font("Segoe UI", 11))
            using (Font heading = new Font("Segoe UI", 18, FontStyle.Bold))
            {
                window.Text = BuildIdentity.DisplayName;
                window.ClientSize = new Size(640, 390);
                window.MinimumSize = new Size(580, 410);
                window.StartPosition = FormStartPosition.CenterScreen;
                window.Font = regular;
                window.AutoScaleMode = AutoScaleMode.Dpi;
                window.BackColor = SystemColors.Window;

                var layout = new TableLayoutPanel { Dock = DockStyle.Fill, Padding = new Padding(24),
                    ColumnCount = 1, RowCount = 5 };
                layout.RowStyles.Add(new RowStyle(SizeType.AutoSize));
                layout.RowStyles.Add(new RowStyle(SizeType.AutoSize));
                layout.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
                layout.RowStyles.Add(new RowStyle(SizeType.AutoSize));
                layout.RowStyles.Add(new RowStyle(SizeType.AutoSize));
                layout.Controls.Add(new Label { Text = "Robot Yoga Lighting", Font = heading,
                    AutoSize = true, Margin = new Padding(0, 0, 0, 14) });
                bool installed = IdentityInformation.HasExpectedIdentity();
                layout.Controls.Add(new Label { Text = installed ? "Installed identity verified. This window does not control the lights."
                    : "This copy has no matching installed identity. Lighting is unavailable.",
                    AutoSize = true, MaximumSize = new Size(565, 0), Margin = new Padding(0, 0, 0, 14) });
                var help = new TextBox { Multiline = true, ReadOnly = true, BorderStyle = BorderStyle.None,
                    BackColor = SystemColors.Window, Dock = DockStyle.Fill, ScrollBars = ScrollBars.Vertical,
                    Text = "Requires a Lenovo Yoga Mini i Gen 11 (01IPH11), Windows 11 x64, " +
                    "Windows Dynamic Lighting, and the robot's paired local test page.\r\n\r\n" +
                    "Open the robot app on this PC, pair it, then start the light test there. " +
                    "Only the page's colour buttons change the ring. The test ends after five minutes, " +
                    "when you press Stop, or when the page loses its connection.\r\n\r\n" +
                    "This window does not start a test, read sensors, or access a microphone. " +
                    "Closing it does not stop a separate test already running from the paired page." };
                layout.Controls.Add(help);
                layout.Controls.Add(new Label { AutoSize = true, Text = "Version " + BuildIdentity.Version +
                    "  ·  Lenovo Yoga Mini ring companion", Margin = new Padding(0, 14, 0, 14) });
                var close = new Button { Text = "Close status", AutoSize = true, Anchor = AnchorStyles.Right,
                    Padding = new Padding(12, 4, 12, 4), DialogResult = DialogResult.Cancel };
                close.Click += delegate { window.Close(); };
                layout.Controls.Add(close);
                window.CancelButton = close;
                window.Controls.Add(layout);
                Application.Run(window);
            }
        }
    }
}
