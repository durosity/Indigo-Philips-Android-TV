# Philips Android TV Plugin for Indigo

An [Indigo Domotics](https://www.indigodomo.com/) plugin for controlling Philips Android TVs (2015 and later) using the JointSpace API v6. Provides power control, volume, remote keys, Ambilight, app launching and live status monitoring, with full HomeKit-bridge compatibility via Indigo's relay device type.

## Features

- **Power control** – on/off (standby) via HomeKit-compatible relay state
- **Volume control** – set absolute volume (0–60), volume up/down, mute and unmute
- **Remote keys** – full set of remote control keypresses (navigation, numeric pad, colour buttons, playback transport, Teletext, Source, etc.)
- **Ambilight** – power, mode (internal / manual / expert) and direct RGB colour control
- **App launching** – launch any Android TV application by package name
- **Live status monitoring** – polled updates of power state, volume, mute, current app, current source, channel and Ambilight state
- **In-config pairing wizard** – pair directly from the device configuration dialog; credentials auto-fill on success

## Requirements

- Indigo 2024.1 or later (uses Indigo API 3.2.0)
- macOS host running Indigo Server
- A Philips Android TV (2015 or later) on the same network as your Indigo Server
- Network access from your Indigo host to the TV on port 1926 (HTTPS)

The plugin bundles its Python dependencies (`requests`, `urllib3`, `certifi`, `charset_normalizer`, `idna`) so no manual `pip install` is required.

## Installation

1. Download the latest `Philips_Android_TV_vX_Y_Z_indigoplugin.zip` from the [Releases](../../releases) page
2. Unzip it
3. Double-click the resulting `.indigoplugin` file – Indigo will offer to install and enable it

## Setup

### 1. Create a TV device

In Indigo: **Devices → New… → Philips Android TV → Philips Android TV**.

### 2. Pair with the TV

Pairing happens directly inside the device configuration dialog:

1. Enter the TV's **IP address** (port defaults to 1926 and rarely needs changing)
2. Click **Start Pairing (TV will show PIN)**
3. A four-digit PIN appears on the TV screen
4. Enter the PIN in the **PIN Code** field
5. Click **Complete Pairing with PIN**
6. The **Username** and **Password** fields auto-fill on success
7. Click **Save**

The TV must be on (not in standby) for the initial pairing handshake. Once paired the credentials are stored against the device and the TV can be controlled in any power state.

### 3. API version

The **API Version** selector defaults to `6`, which is correct for 2016+ Philips Android TVs. Older models may need `1` or `5` — try `6` first and drop down if pairing fails.

### 4. Update interval

The plugin polls the TV every 30 seconds by default. Adjust the **Update Interval** field to taste; lower values give snappier state changes in Control Pages and triggers, at the cost of more network traffic.

## Device States

| State | Type | Description |
|---|---|---|
| `powerState` | String | `On`, `Standby` or `Unknown` |
| `onOffState` | Boolean | Built-in Indigo on/off state (mirrors `powerState == "On"`) |
| `volume` | Integer | Current volume (0–60) |
| `muted` | Boolean | Mute state |
| `currentApp` | String | Package name of the foreground app |
| `currentSource` | String | Current input source ID |
| `currentChannel` | String | Channel name (or preset number) when watching TV |
| `ambilightPower` | Boolean | Ambilight on/off |
| `ambilightMode` | String | `internal`, `manual` or `expert` |

The state-image displayed in the Indigo UI follows `powerState`.

## Actions

### Power
- Power On
- Power Off (Standby)

### Volume
- Set Volume (0–60)
- Volume Up
- Volume Down
- Mute
- Unmute

### Remote Key
Send Remote Key — picks from a menu including:

- Navigation: Cursor Up/Down/Left/Right, Confirm (OK), Back, Home, Options
- Numeric pad: 0–9, Dot
- Colour buttons: Red, Green, Yellow, Blue
- Playback: Play/Pause, Pause, Stop, Fast Forward, Rewind, Record
- Channel: Channel Up, Channel Down
- Source, Find, Watch TV, View Mode, Teletext, Subtitle, Info, Online, Adjust, Next, Previous, Mute, Volume Up/Down, Ambilight On/Off, Standby

### Ambilight
- Ambilight On
- Ambilight Off
- Set Ambilight Mode (internal / manual / expert)
- Set Ambilight Color (RGB 0–255 each, switches to manual mode automatically)

### Apps
- Launch App — by Android package name, with optional intent class

## HomeKit Bridge

The TV device is registered as a `relay` device type, so it appears in the HomeKit Bridge plugin as a switch with on/off control. This is the standard pattern across my Indigo plugins and works well for "TV on/off" automations in the Home app.

## Triggers

All device states above are usable as Indigo triggers — for example:

- *When `powerState` becomes `On`* → dim the lounge lights
- *When `currentApp` becomes `com.netflix.ninja`* → set Ambilight to manual mode
- *When `ambilightPower` becomes false* → turn the room lights back up

## Troubleshooting

**Pairing returns a non-200 status**  
The TV must be on (not in standby) when you click **Start Pairing**. If you still get a failure, drop the API Version to `5` or `1` and try again — some older Android TV firmware reports v6 capability but rejects v6 pairing.

**Device starts with `WARNING: ... has no credentials!`**  
You saved the device before completing pairing. Open the device, re-run **Start Pairing**, enter the new PIN, and save again.

**State updates lag or show `Unknown`**  
The JointSpace API quietly drops some endpoints when the TV is in standby — this is expected and the states recover once the TV is powered on. If states never update with the TV on, enable **Show debug information in log** in the plugin config and check the Indigo log for HTTP errors.

**The TV's IP address has changed**  
Edit the device, update the IP address and save. Pairing credentials are tied to the username/password, not the IP, so you don't need to re-pair.

## Credits

This plugin is built on top of the reverse-engineered Philips JointSpace API. Thanks to:

- [@suborb](https://github.com/suborb/philips_android_tv) — `philips_android_tv`
- [@eslavnov](https://github.com/eslavnov/pylips) — `pylips`

Without their work this plugin wouldn't exist.

## License

Released under the MIT License — see [LICENSE](LICENSE) for details.

## Author

Mike — [@durosity](https://github.com/durosity)
