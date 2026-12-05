#! /usr/bin/env python
# -*- coding: utf-8 -*-
# Philips Android TV Plugin for Indigo
# Author: Durosity
# Based on: https://github.com/suborb/philips_android_tv

import indigo
import requests
from requests.auth import HTTPDigestAuth
import json
import string
import random
import urllib3
from datetime import datetime, timedelta
from base64 import b64encode, b64decode
from hashlib import sha1
import hmac

# Disable SSL warnings for self-signed certs
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# HMAC secret key for pairing (hardcoded as per pylips)
SECRET_KEY = "JCqdN5AcnAHgJYseUn7ER5k3qgtemfUvMRghQpTfTZq7Cvv8EPQPqfz6dDxPQPSu4gKFPWkJGw32zyASgJkHwCjU"


################################################################################
# CONFIGURATION
################################################################################

DEFAULT_UPDATE_INTERVAL = 30    # seconds


################################################################################
# LOGGING FUNCTION
################################################################################

def log(message, level="INFO"):
    indigo.server.log(f"[{datetime.now().strftime('%H:%M:%S')}] {message}", level=level)


################################################################################
class Plugin(indigo.PluginBase):
    
    ########################################
    def __init__(self, pluginId, pluginDisplayName, pluginVersion, pluginPrefs):
        super(Plugin, self).__init__(pluginId, pluginDisplayName, pluginVersion, pluginPrefs)
        self.debug = pluginPrefs.get("showDebugInfo", False)
        self.deviceDict = {}
        
    ########################################
    def startup(self):
        log("Philips Android TV plugin started")
        
        # Only show setup instructions if no devices are configured
        has_devices = False
        for dev in indigo.devices.iter("self"):
            has_devices = True
            break
        
        if not has_devices:
            log("═══════════════════════════════════════")
            log("FIRST TIME SETUP:")
            log("Go to: Devices → New Device → Philips Android TV")
            log("Then enter IP address and click 'Start Pairing (TV will show PIN)'")
            log("═══════════════════════════════════════")
        
    ########################################
    def shutdown(self):
        log("Philips Android TV plugin stopped")
    
    ########################################
    # DEVICE START/STOP
    ########################################
    
    def deviceStartComm(self, dev):
        log(f"Starting device: {dev.name}")
        
        # Check if credentials are configured
        username = dev.pluginProps.get("username", "")
        password = dev.pluginProps.get("password", "")
        
        if not username or not password:
            log(f"WARNING: Device '{dev.name}' has no credentials!", "WARNING")
            log("You must pair with your TV first to get username/password", "WARNING")
            log("Go to: Plugins → Philips Android TV → ⚡ Pair with TV", "WARNING")
            return
        
        self.deviceDict[dev.id] = {
            "address":        dev.pluginProps.get("address", ""),
            "port":           dev.pluginProps.get("port", "1926"),
            "username":       username,
            "password":       password,
            "api_version":    dev.pluginProps.get("apiVersion", "6"),
            "update_interval": int(dev.pluginProps.get("updateInterval", DEFAULT_UPDATE_INTERVAL)),
            "next_update":    datetime.now()
        }
        
        # Initial status update
        self.updateDeviceStatus(dev)
        
    ########################################
    def deviceStopComm(self, dev):
        log(f"Stopping device: {dev.name}")
        if dev.id in self.deviceDict:
            del self.deviceDict[dev.id]
    
    ########################################
    # RUN CONCURRENT THREAD
    ########################################
    
    def runConcurrentThread(self):
        try:
            while True:
                for devId in list(self.deviceDict.keys()):
                    if devId in indigo.devices:
                        dev = indigo.devices[devId]
                        devData = self.deviceDict[devId]
                        
                        # Skip if this is just pairing data (no next_update key)
                        if "next_update" not in devData:
                            continue
                        
                        if datetime.now() >= devData["next_update"]:
                            self.updateDeviceStatus(dev)
                            devData["next_update"] = datetime.now() + timedelta(seconds=devData["update_interval"])
                
                self.sleep(1)
        except self.StopThread:
            pass
    
    ########################################
    # UPDATE DEVICE STATUS
    ########################################
    
    def updateDeviceStatus(self, dev):
        """Update device states from TV"""
        try:
            devData = self.deviceDict[dev.id]
            
            updates = []
            
            # Get power state
            try:
                power_data = self._apiGet(dev, "powerstate")
                if power_data:
                    power_state = power_data.get("powerstate", "Unknown")
                    updates.append({"key": "powerState", "value": power_state})
                    # Update built-in onOffState separately
                    dev.updateStateOnServer("onOffState", power_state == "On")
            except Exception:
                pass
            
            # Get volume
            try:
                audio_data = self._apiGet(dev, "audio/volume")
                if audio_data:
                    volume = audio_data.get("current", 0)
                    muted = audio_data.get("muted", False)
                    updates.append({"key": "volume", "value": volume})
                    updates.append({"key": "muted", "value": muted})
            except Exception:
                pass
            
            # Get current app/activity
            try:
                activity_data = self._apiGet(dev, "activities/current")
                if activity_data:
                    component = activity_data.get("component", {})
                    app_name = component.get("packageName", "Unknown")
                    updates.append({"key": "currentApp", "value": app_name})
            except Exception:
                pass
            
            # Get current source
            try:
                sources_data = self._apiGet(dev, "sources/current")
                if sources_data:
                    source_id = sources_data.get("id", "Unknown")
                    updates.append({"key": "currentSource", "value": source_id})
            except Exception:
                pass
            
            # Get current channel (if watching TV)
            try:
                channel_data = self._apiGet(dev, "activities/tv")
                if channel_data:
                    channel = channel_data.get("channel", {})
                    channel_name = channel.get("name", "")
                    if not channel_name:
                        channel_name = str(channel.get("preset", "Unknown"))
                    updates.append({"key": "currentChannel", "value": channel_name})
            except Exception:
                pass
            
            # Get ambilight status
            try:
                ambi_power = self._apiGet(dev, "ambilight/power")
                if ambi_power:
                    ambi_on = ambi_power.get("power", "Off") == "On"
                    updates.append({"key": "ambilightPower", "value": ambi_on})
            except Exception:
                pass
            
            try:
                ambi_mode = self._apiGet(dev, "ambilight/mode")
                if ambi_mode:
                    mode = ambi_mode.get("current", "Unknown")
                    updates.append({"key": "ambilightMode", "value": mode})
            except Exception:
                pass
            
            # Update all states
            if updates:
                dev.updateStatesOnServer(updates)
                
        except Exception as e:
            if self.debug:
                log(f"Error updating device {dev.name}: {str(e)}", "DEBUG")
    
    ########################################
    # API HELPER METHODS
    ########################################
    
    def _getBaseUrl(self, dev):
        """Get base URL for API calls"""
        devData = self.deviceDict[dev.id]
        return f"https://{devData['address']}:{devData['port']}/{devData['api_version']}"
    
    ########################################
    def _getAuth(self, dev):
        """Get authentication for API calls"""
        devData = self.deviceDict[dev.id]
        username = devData["username"]
        password = devData["password"]
        
        if username and password:
            return HTTPDigestAuth(username, password)
        return None
    
    ########################################
    def _apiGet(self, dev, endpoint):
        """Send GET request to TV API"""
        try:
            url = f"{self._getBaseUrl(dev)}/{endpoint}"
            auth = self._getAuth(dev)
            
            response = requests.get(url, auth=auth, verify=False, timeout=5)
            
            if response.status_code == 200:
                return response.json()
            else:
                if self.debug:
                    log(f"API GET failed: {endpoint} - Status {response.status_code}", "DEBUG")
                return None
                
        except Exception as e:
            if self.debug:
                log(f"Error in API GET {endpoint}: {str(e)}", "DEBUG")
            return None
    
    ########################################
    def _apiPost(self, dev, endpoint, data=None):
        """Send POST request to TV API"""
        try:
            url = f"{self._getBaseUrl(dev)}/{endpoint}"
            auth = self._getAuth(dev)
            
            response = requests.post(url, json=data, auth=auth, verify=False, timeout=5)
            
            if response.status_code in [200, 204]:
                try:
                    return response.json()
                except Exception:
                    return True
            else:
                log(f"API POST failed: {endpoint} - Status {response.status_code}", "WARNING")
                return None
                
        except Exception as e:
            log(f"Error in API POST {endpoint}: {str(e)}", "ERROR")
            return None
    
    ########################################
    # DEVICE CONFIG CALLBACKS
    ########################################
    
    def startPairing(self, valuesDict, typeId, devId):
        """Device config button callback to start pairing"""
        tv_address = valuesDict.get("address", "").strip()
        tv_port = valuesDict.get("port", "1926").strip()
        
        if not tv_address:
            errorDict = indigo.Dict()
            errorDict["address"] = "Please enter your TV's IP address"
            errorDict["showAlertText"] = "Please enter your TV's IP address first."
            return (False, valuesDict, errorDict)
        
        log("═══════════════════════════════════════")
        log("Starting pairing process...")
        log(f"TV Address: {tv_address}:{tv_port}")
        
        try:
            # Generate device ID
            device_id = self._createDeviceId()
            application_id = "app.id"
            
            # Create device spec
            device_spec = {
                "device_name": "Indigo",
                "device_os": "macOS",
                "app_name": "Indigo Domotics",
                "app_id": application_id,
                "id": device_id,
                "type": "native"
            }
            
            # Create pairing request data
            data = {
                "scope": ["read", "write", "control"],
                "device": device_spec
            }
            
            # Send pairing request
            url = f"https://{tv_address}:{tv_port}/6/pair/request"
            response = requests.post(url, json=data, verify=False, timeout=10)
            
            if response.status_code == 200:
                response_data = response.json()
                
                # Store pairing data with device ID as key
                if devId not in self.deviceDict:
                    self.deviceDict[devId] = {}
                    
                self.deviceDict[devId]["pairing_auth_timestamp"] = str(response_data.get("timestamp", ""))
                self.deviceDict[devId]["pairing_auth_key"] = str(response_data.get("auth_key", ""))
                self.deviceDict[devId]["pairing_device_id"] = device_id
                self.deviceDict[devId]["pairing_tv_address"] = tv_address
                self.deviceDict[devId]["pairing_tv_port"] = tv_port
                
                log("✓ Pairing request sent successfully!", "SUCCESS")
                log("═══════════════════════════════════════")
                log("⚠️  LOOK AT YOUR TV NOW!", "INFO")
                log("⚠️  A 4-DIGIT PIN CODE SHOULD BE DISPLAYED", "INFO")
                log("═══════════════════════════════════════")
                
                return valuesDict
            else:
                log(f"ERROR: Pairing request failed with status {response.status_code}", "ERROR")
                errorDict = indigo.Dict()
                errorDict["showAlertText"] = f"Pairing request failed. Status: {response.status_code}\nCheck TV is on and IP is correct."
                return (False, valuesDict, errorDict)
                
        except Exception as e:
            log(f"ERROR starting pairing: {str(e)}", "ERROR")
            errorDict = indigo.Dict()
            errorDict["showAlertText"] = f"Error: {str(e)}\nMake sure TV is on and connected."
            return (False, valuesDict, errorDict)
    
    ########################################
    def completePairing(self, valuesDict, typeId, devId):
        """Device config button callback to complete pairing with PIN"""
        pin_code = valuesDict.get("pinCode", "").strip()
        
        if not pin_code:
            errorDict = indigo.Dict()
            errorDict["pinCode"] = "Please enter the PIN code"
            errorDict["showAlertText"] = "Please enter the 4-digit PIN code from your TV."
            return (False, valuesDict, errorDict)
        
        # Check if pairing was started
        if devId not in self.deviceDict or "pairing_device_id" not in self.deviceDict[devId]:
            errorDict = indigo.Dict()
            errorDict["showAlertText"] = "Please click 'Start Pairing' first to begin the pairing process."
            return (False, valuesDict, errorDict)
        
        log("Completing pairing with PIN code...")
        
        try:
            pairing_data = self.deviceDict[devId]
            
            # Create signature - THIS IS THE FIX
            secret_key_decoded = b64decode(SECRET_KEY)
            # The timestamp and PIN must be concatenated as strings first, then encoded
            to_sign_str = str(pairing_data["pairing_auth_timestamp"]) + str(pin_code)
            to_sign = to_sign_str.encode('utf-8')
            
            sign = hmac.new(secret_key_decoded, to_sign, sha1)
            signature = b64encode(sign.hexdigest().encode()).decode('utf-8')
            
            # Create grant request
            auth_data = {
                "auth_AppId": "1",
                "pin": pin_code,
                "auth_timestamp": pairing_data["pairing_auth_timestamp"],
                "auth_signature": signature
            }
            
            device_spec = {
                "device_name": "Indigo",
                "device_os": "macOS",
                "app_name": "Indigo Domotics",
                "app_id": "app.id",
                "id": pairing_data["pairing_device_id"],
                "type": "native"
            }
            
            grant_request = {
                "auth": auth_data,
                "device": device_spec
            }
            
            # Send grant request
            url = f"https://{pairing_data['pairing_tv_address']}:{pairing_data['pairing_tv_port']}/6/pair/grant"
            auth = HTTPDigestAuth(pairing_data["pairing_device_id"], pairing_data["pairing_auth_key"])
            response = requests.post(url, json=grant_request, auth=auth, verify=False, timeout=10)
            
            if response.status_code == 200:
                log("═══════════════════════════════════════")
                log("✓✓✓ PAIRING SUCCESSFUL! ✓✓✓", "SUCCESS")
                log("═══════════════════════════════════════")
                log(f"Username: {pairing_data['pairing_device_id']}", "SUCCESS")
                log(f"Password: {pairing_data['pairing_auth_key']}", "SUCCESS")
                log("═══════════════════════════════════════")
                
                # Auto-fill credentials
                valuesDict["username"] = pairing_data["pairing_device_id"]
                valuesDict["password"] = pairing_data["pairing_auth_key"]
                
                # Clear pairing data
                if devId in self.deviceDict:
                    self.deviceDict[devId].pop("pairing_auth_timestamp", None)
                    self.deviceDict[devId].pop("pairing_auth_key", None)
                    self.deviceDict[devId].pop("pairing_device_id", None)
                    self.deviceDict[devId].pop("pairing_tv_address", None)
                    self.deviceDict[devId].pop("pairing_tv_port", None)
                
                return valuesDict
                
            else:
                log(f"ERROR: Pairing failed with status {response.status_code}", "ERROR")
                log("The PIN code may be incorrect or expired", "ERROR")
                errorDict = indigo.Dict()
                errorDict["pinCode"] = "Invalid PIN"
                errorDict["showAlertText"] = f"Pairing failed (Status: {response.status_code}).\nThe PIN may be incorrect or expired.\nTry starting the pairing process again."
                return (False, valuesDict, errorDict)
                
        except Exception as e:
            log(f"ERROR completing pairing: {str(e)}", "ERROR")
            errorDict = indigo.Dict()
            errorDict["showAlertText"] = f"Error: {str(e)}"
            return (False, valuesDict, errorDict)
    
    ########################################
    # HELPER METHODS
    ########################################
    
    def _createDeviceId(self):
        """Generate random device ID for pairing"""
        return "".join(random.SystemRandom().choice(string.ascii_uppercase + string.digits + string.ascii_lowercase) for _ in range(16))
    
    ########################################
    def checkForUpdates(self):
        """Check for plugin updates"""
        log("Checking for updates...")
        log(f"Plugin version: {self.pluginVersion}")
        log("Check https://github.com/durosity/PhilipsAndroidTV-Indigo for the latest version")
    
    ########################################
    # ACTION CALLBACKS
    ########################################
    
    def actionControlDevice(self, action, dev):
        """Handle device action requests"""
        
        # Handle built-in device actions (Turn On/Off, Status Request, etc.)
        if hasattr(action, 'deviceAction'):
            if action.deviceAction == indigo.kDeviceAction.TurnOn:
                self.powerOn(dev)
            
            elif action.deviceAction == indigo.kDeviceAction.TurnOff:
                self.powerOff(dev)
            
            elif action.deviceAction == indigo.kDeviceAction.Toggle:
                power_state = dev.states.get("powerState", "Unknown")
                if power_state == "On":
                    self.powerOff(dev)
                else:
                    self.powerOn(dev)
            
            elif action.deviceAction == indigo.kDeviceAction.RequestStatus:
                self.updateDeviceStatus(dev)
            
            return
        
        # Handle custom plugin actions
        if not hasattr(action, 'pluginTypeId'):
            log(f"Unknown action type for {dev.name}", "WARNING")
            return
            
        action_id = action.pluginTypeId
        
        if action_id == "powerOn":
            self.powerOn(dev)
            
        elif action_id == "powerOff":
            self.powerOff(dev)
            
        elif action_id == "setVolume":
            volume = int(action.props.get("volume", 10))
            self.setVolume(dev, volume)
            
        elif action_id == "volumeUp":
            self.sendKey(dev, "VolumeUp")
            
        elif action_id == "volumeDown":
            self.sendKey(dev, "VolumeDown")
            
        elif action_id == "mute":
            self.setMute(dev, True)
            
        elif action_id == "unmute":
            self.setMute(dev, False)
            
        elif action_id == "sendKey":
            key = action.props.get("key", "Home")
            self.sendKey(dev, key)
            
        elif action_id == "ambilightOn":
            self.setAmbilightPower(dev, True)
            
        elif action_id == "ambilightOff":
            self.setAmbilightPower(dev, False)
            
        elif action_id == "setAmbilightMode":
            mode = action.props.get("mode", "internal")
            self.setAmbilightMode(dev, mode)
            
        elif action_id == "setAmbilightColor":
            red = int(action.props.get("red", 255))
            green = int(action.props.get("green", 255))
            blue = int(action.props.get("blue", 255))
            self.setAmbilightColor(dev, red, green, blue)
            
        elif action_id == "launchApp":
            app_id = action.props.get("appId", "")
            app_intent = action.props.get("appIntent", "")
            self.launchApp(dev, app_id, app_intent)
    
    ########################################
    # DEVICE CONTROL METHODS
    ########################################
    
    def powerOn(self, dev):
        """Turn TV on"""
        data = {"key": "Standby"}
        result = self._apiPost(dev, "input/key", data)
        if result:
            log(f"Sent power on to {dev.name}")
            dev.updateStatesOnServer([
                {"key": "powerState", "value": "On"}
            ])
            dev.updateStateOnServer("onOffState", True)
    
    ########################################
    def powerOff(self, dev):
        """Turn TV off (standby)"""
        data = {"key": "Standby"}
        result = self._apiPost(dev, "input/key", data)
        if result:
            log(f"Sent standby to {dev.name}")
            dev.updateStatesOnServer([
                {"key": "powerState", "value": "Standby"}
            ])
            dev.updateStateOnServer("onOffState", False)
    
    ########################################
    def setVolume(self, dev, volume):
        """Set volume level"""
        data = {"current": volume, "muted": False}
        result = self._apiPost(dev, "audio/volume", data)
        if result:
            log(f"Set volume to {volume} on {dev.name}")
            dev.updateStateOnServer("volume", volume)
    
    ########################################
    def setMute(self, dev, muted):
        """Set mute state"""
        current_volume = dev.states.get("volume", 10)
        data = {"current": current_volume, "muted": muted}
        result = self._apiPost(dev, "audio/volume", data)
        if result:
            log(f"Set mute to {muted} on {dev.name}")
            dev.updateStateOnServer("muted", muted)
    
    ########################################
    def sendKey(self, dev, key):
        """Send remote control key"""
        data = {"key": key}
        result = self._apiPost(dev, "input/key", data)
        if result:
            log(f"Sent key {key} to {dev.name}")
    
    ########################################
    def setAmbilightPower(self, dev, power_on):
        """Turn ambilight on or off"""
        data = {"power": "On" if power_on else "Off"}
        result = self._apiPost(dev, "ambilight/power", data)
        if result:
            log(f"Set ambilight power to {power_on} on {dev.name}")
            dev.updateStateOnServer("ambilightPower", power_on)
    
    ########################################
    def setAmbilightMode(self, dev, mode):
        """Set ambilight mode"""
        data = {"current": mode}
        result = self._apiPost(dev, "ambilight/mode", data)
        if result:
            log(f"Set ambilight mode to {mode} on {dev.name}")
            dev.updateStateOnServer("ambilightMode", mode)
    
    ########################################
    def setAmbilightColor(self, dev, red, green, blue):
        """Set ambilight to specific color"""
        # First set to manual mode
        self.setAmbilightMode(dev, "manual")
        
        # Then set the color
        color_data = {
            "r": red,
            "g": green,
            "b": blue
        }
        
        # Color needs to be set for all layers
        data = {
            "layer1": {
                "left": color_data,
                "top": color_data,
                "right": color_data,
                "bottom": color_data
            }
        }
        
        result = self._apiPost(dev, "ambilight/cached", data)
        if result:
            log(f"Set ambilight color to RGB({red},{green},{blue}) on {dev.name}")
    
    ########################################
    def launchApp(self, dev, app_id, app_intent=""):
        """Launch an application"""
        data = {
            "intent": {
                "component": {
                    "packageName": app_id,
                    "className": app_intent if app_intent else app_id
                },
                "action": "android.intent.action.MAIN"
            }
        }
        
        result = self._apiPost(dev, "activities/launch", data)
        if result:
            log(f"Launched app {app_id} on {dev.name}")
            dev.updateStateOnServer("currentApp", app_id)
