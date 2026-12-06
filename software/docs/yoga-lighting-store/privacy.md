# Robot Yoga Lighting privacy policy

Proposed effective date: 6 December 2026. This is the policy prepared for the first
private Store release; that release has not been submitted or published.

This policy covers the Robot Yoga Lighting Windows lighting companion only.

## What the companion processes

The companion does not collect personal information, use analytics or advertising,
or send information over a network. It does not access microphones, cameras,
presence or motion sensors, conversations, memories, API keys or browser history.

To operate the light, it reads Windows lighting-device identifiers and properties
locally, including the device count, supported ring type, lamp count and availability.
It processes requested colours, command numbers, connection heartbeats and the local
parent process identifier. This information is used in memory to select the supported
ring, report status and stop control when the test ends. The companion creates no
history, database or application telemetry log and sends no hardware identifiers to
the publisher.

The separate local robot app exchanges bounded colour commands and status with the
companion through private process pipes on this PC. The companion does not operate
a web server or make network requests. The browser used for the local robot page
and the robot app are separate software with their own behaviour.

## Your controls

Start and stop light tests from the paired local robot page. A test ends after at
most five minutes and also stops when its connection lease expires. Windows Dynamic
Lighting determines which controller can use the ring. You can uninstall the
companion through Windows. There is no companion account or saved personal-data
record to export or delete.

## Other software and services

Microsoft Store and Windows may process account, installation, update and diagnostic
information under their own settings and the [Microsoft Privacy Statement](https://privacy.microsoft.com/en-us/privacystatement).
Those services are separate from this companion's data processing.

The Wooden Robot app's voice, AI services and memory features are separate from this
package. This policy does not describe or change those features' privacy practices.

For support or privacy questions, use the public [Wooden Robot issue tracker](https://github.com/knowandlove/wooden-robot/issues).
Do not include private account details, credentials or household information in a
public issue. The publisher will update this policy if the companion's data handling changes.
