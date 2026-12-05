# Philips Android TV Plugin for Indigo

Control Philips Android TVs (2015+) through Indigo using the JointSpace API v6.

## Features

- Power control (On/Standby)
- Volume control and muting
- Remote control key sending
- Ambilight control (power, mode, color)
- Application launching
- Current status monitoring

## Installation

1. Download the plugin
2. Double-click the .indigoplugin file to install
3. Enable the plugin in Indigo

## Initial Setup - Pairing

Before you can control your TV, you must pair Indigo with your TV:

1. Go to Plugins → Philips Android TV → Pair with TV...
2. Enter your TV's IP address and port (default: 1926)
3. Leave PIN code blank initially and execute
4. A 4-digit PIN will appear on your TV screen
5. Run the pairing action again with the PIN code filled in
6. The plugin will display your username and password
7. Save these credentials for your device configuration

## Device Configuration

1. Create a new Philips Android TV device
2. Enter the TV's IP address
3. Enter the username and password from pairing
4. Set the update interval (default: 30 seconds)

## Supported Actions

### Power Control
- Power On
- Power Off (Standby)

### Volume Control
- Set Volume (0-60)
- Volume Up
- Volume Down
- Mute
- Unmute

### Remote Keys
Send any standard remote control key including:
- Navigation (Up, Down, Left, Right, OK)
- Numbers (0-9)
- Colored buttons (Red, Green, Yellow, Blue)
- Playback controls
- And many more...

### Ambilight
- Ambilight On/Off
- Set Ambilight Mode (internal, manual, expert)
- Set Ambilight Color (RGB values)

### Applications
- Launch App (requires app package name)

## Device States

The plugin tracks the following states:
- powerState (On/Standby/Unknown)
- volume (0-60)
- muted (True/False)
- currentApp (package name)
- ambilightPower (On/Off)
- ambilightMode (internal/manual/expert)

## API Information

Based on:
- https://github.com/suborb/philips_android_tv
- https://github.com/eslavnov/pylips

## Version History

### 1.0.0
- Initial release
- Basic TV control
- Pairing functionality
- Ambilight control
- Status monitoring

## Credits

Based on the reverse-engineered Philips JointSpace API:
- @suborb - philips_android_tv
- @eslavnov - pylips
