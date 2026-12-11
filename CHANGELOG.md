# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project follows
[Semantic Versioning](https://semver.org/).

## [1.0.0-beta.3] - 2026-12-11

A prerelease with the fixes of an independent review of 1.0.0-beta.2: two defects in how commands and waits behave, a few places where what a device (or a computer that
pretends to be one) sends was taken as it came, and one option to name the lights that a client takes. Everything in 1.0.0-beta.2 (below) is in this version too.

### Added

- **`YeelightClientOptions.AllowedDeviceIds`**: the ids of the only lights that the client takes. The protocol has no authentication, so anyone on the network can announce a
  light; a client that knows its lights can name them, and the announcements of every other light are then ignored: they are not added, no connection is made to them and a
  probe of one finds nothing. It is `null` (every light) by default, and the ids are copied when the client is made.

### Fixed

- **A command that is cancelled before it is written no longer costs the next command its turn.** A command takes a token of the limit of 60 commands a minute before it is
  written. One that was cancelled while it waited for the connection to be free (or failed before the write) kept its token, so that the light, which never counted the
  command, was protected from more commands than it had got, and the next valid command could be refused with `YeelightFailureKind.RateLimited`. The token is given back.
- **`WaitForDeviceAsync` no longer returns a light that was forgotten.** A light was added to `Devices` before the waiters were told, so a `RemoveDeviceAsync` in between
  made the wait return a light that the client no longer had. A light is only handed out while the client still has it; otherwise the wait goes on for the next light with
  that id.
- **`GetSleepTimerAsync` ignores a delay that cannot be a timer.** A negative delay (or one longer than the 1,073,741,823 minutes that the `delayoff` property already took)
  in the answer of `cron_get` was returned as a negative `TimeSpan`. It is no timer now, as it is for the property. `SetSleepTimerAsync` takes the same longest timer, so what
  can be set can be read back.
- **What a device decides the size of is bounded.** The debug log of a message of the wire is cut at 4096 characters (a line can be 64 KiB, and a device that is not a light can
  send one again and again to an application that keeps its log); `flow_params` that are longer than 4096 characters are not a flow of a light and are ignored; and the
  model, the firmware version and the list of methods in an announcement are cut to 256 characters and to 128 methods of at most 64 characters.

### Changed (the test app)

- **The log and the events are bounded in bytes, not only in number.** The log kept 20,000 entries of any size, so a hostile device sending lines of 64 KiB could make the app hold
  gigabytes. A message is now kept up to 16,384 characters (longer is cut, and the entry says how much was left out), the log holds at most about 32 MiB of text, and the events at
  most about 16 MiB; the oldest entries are let go of first. A message that the client cut in its own log (more than 4096 characters) still says which request it answers, and
  whether it is an error.
- **A settings file that was edited by hand can no longer stop the app from starting.** A value that the settings accepted but the client refused (a timeout of more than 49
  days, or one so short that it is no time at all) failed when the first client was made. The settings now allow exactly what the Settings page allows (timeouts from 0.1 to 600
  seconds, a keep-alive of up to a day, up to 100,000 commands a minute, a search burst of up to 20), and replace anything else by its default when the file is read.
- **The test app builds without warnings.** The 61 `CsWinRT1032` warnings (a collection expression that targets a read-only interface has no type that CsWinRT can marshal when an
  app is trimmed or compiled ahead of time) are gone, and the editor settings (`.editorconfig`) match the code, so that `dotnet format --verify-no-changes` is clean.

### Changed (how it is built)

- **The .NET SDK that builds a release is pinned.** `global.json` names the exact SDK (10.0.405), every job of every workflow installs it and uses no other, and Dependabot proposes
  a newer one through a pull request, a week after its release. Before, the workflows asked for the newest 10.0.x that a runner had, so the SDK of a release was not the one that
  the tests had run with. Tests of the tooling keep it that way.
- **The check of the package is stricter.** It also refuses a package whose one dependency, `Microsoft.Extensions.Logging.Abstractions`, is asked for at another version than 10.0.0
  (it checked the name only): a higher one would make every application that uses the library update it too.

## [1.0.0-beta.2] - 2026-11-09

A prerelease for trying out, like 1.0.0-beta.1, with one change: the library now targets .NET 10 only. Everything in 1.0.0-beta.1 (below) is in this version too. Its
public API can still change before 1.0.0, so report what you find in an [issue](https://github.com/tinodo/yeelightclient/issues). A prerelease is not installed by a plain
`dotnet add package YeelightClient`: use `dotnet add package YeelightClient --version 1.0.0-beta.2` (or `--prerelease` for the newest prerelease).

### Changed

- **The library targets `net10.0` only**, the current LTS release of .NET (supported until November 2028). `net8.0` is gone: .NET 8 reaches the end of its support on
  10 November 2026, and a new library has no reason to carry it. An application that targets .NET 8 or .NET 9 cannot use this version; it can stay on 1.0.0-beta.1
  (`net8.0` and `net10.0`). An application on .NET 11 or a later version uses it as it is.
- **The package asks for `Microsoft.Extensions.Logging.Abstractions` 10.0.0**, and no longer for 8.0.0. NuGet restores the lowest version that is asked for, so an application
  that asks for nothing else now gets the logging abstractions that match its runtime, and not the 8.x line, which is out of support from November 2026.
- **The connection to a light uses an IPv4 socket** when the light is given by its address. A light is an IPv4 device (the client already only believed, searched and
  listened on IPv4), and the socket that .NET makes by default takes both IPv4 and IPv6 and connects to an IPv4 address through its IPv6 side: on a computer with software that
  watches IPv6 that takes about ten times as long (25 ms against 2 ms for a connection to the same computer on one, and more with several at once).

## [1.0.0-beta.1] - 2026-11-06

The first release of Yeelight Client, a prerelease for trying out: a complete .NET client for Yeelight smart lights, with the whole of the
[Yeelight WiFi Light Inter-Operation Specification](https://www.yeelight.com/download/Yeelight_Inter-Operation_Spec.pdf) behind typed, async C#. Its public API
can still change before 1.0.0, so report what you find in an [issue](https://github.com/tinodo/yeelightclient/issues). A prerelease is not installed by a plain
`dotnet add package YeelightClient`: use `dotnet add package YeelightClient --version 1.0.0-beta.1` (or `--prerelease` for the newest prerelease). The GitHub release of
this version has the package, the test app and the attestation of where the files come from as downloads.

### Added

- **Finding lights**, which works on networks where one method alone does not: a search is sent to the multicast group of the lights and as a broadcast, three
  times, from every network that the computer is on (some lights never hear the multicast group, and answer the broadcast), the announcements that the lights send by
  themselves are listened to, and one address can be asked directly (also across a VPN or on another subnet). `YeelightClient` has `StartDiscovery`, `StopDiscovery`,
  `SearchNow`, `StartListening`, `StopListening`, `DiscoverAsync`, `ProbeAsync`, `FindDevice`, `WaitForDeviceAsync` and `RemoveDeviceAsync`. When the network addresses
  of the computer change (Wi-Fi comes and goes, a VPN connects) the sockets are made again. A message is only believed when the address in it is the address that it
  came from and it is on a local network, a light that is connected is not moved to another address by an announcement, and a client keeps at most
  `YeelightClientOptions.MaxDevices` lights (the protocol has no authentication: use it on a network that you trust).
- **Every method of the specification** as a typed command that takes a `CancellationToken`: power (with a transition and a mode), toggle, brightness, colour
  temperature, RGB (as three numbers or a `Color`), HSV, saving the state as the default, colour flows (`ColorFlow`, `ColorFlowStep`), scenes (`YeelightScene`), adjusting
  without knowing the current value (`AdjustAsync` and the three percentage commands), the name, a sleep timer, `get_prop`, and the background light of a device that has one
  (`device.Background`, the same commands). `SendCommandAsync` sends anything else, as it is. An argument that a light would refuse is refused before anything is sent, a
  method that a light does not list is refused with a `NotSupportedException`, and a command that did not succeed throws a `YeelightException` that says whether the light
  refused it or the way to it failed (`YeelightFailureKind`).
- **A state that follows the light.** A light reports every change to the connections that it has, and the client reads all its properties when a connection is made, so the
  properties of a `YeelightDevice` (and of its background light) are what the light says, whoever changes it. `INotifyPropertyChanged`, `YeelightClient.DeviceStateChanged` and
  `YeelightClient.DeviceDiscovered` tell about changes, raised by a dispatcher of the client: one at a time, in order, never on the thread that reads from a light (a change
  of a property that is still waiting when the same property changes again is raised once, so a slow handler cannot make the queue grow).
- **Music mode** (`StartMusicModeAsync`, `YeelightMusicSession`): the client listens, tells the light where, accepts only the connection of the light itself, and sends commands
  over it without the limit of 60 a minute.
- **A connection that holds up**: one connection per light that is made again with a wait that grows, commands that fail at once when the connection is lost, a keep-alive that
  finds a half open connection, a limit of 60 commands a minute that makes a command wait for its turn, and a connection that follows a light to its new address.
- **Logging** to an `ILogger<YeelightClient>`: every message that is sent and received at the debug level, connections and searches at the information level.
- **`YeelightClient.TestApp`**, a WinUI 3 application to try every command by hand against real lights or against lights that it simulates, to watch the events and the
  wire, and to explore the protocol. It is a download of the release.
- **A package** that is one assembly (`net8.0` and `net10.0`) with its XML documentation, the README, the license and an icon, a symbol package with Source Link, and a build
  provenance attestation that is also a file of the release. The library is compatible with trimming and native AOT.
- **A documentation site**, [tinodo.github.io/yeelightclient](https://tinodo.github.io/yeelightclient/), with guides and an API reference.
- **Tests** against a simulated light on the loopback (no test sends a packet to the real network), of the exact messages of every command, of what a hostile network
  neighbour can send, property-based and fuzz tests, a chaos test that cuts the connection at random, and the project's own tooling.
