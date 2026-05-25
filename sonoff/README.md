# Sonoff DIY Module - Tazmania

[← back](../README.md) 

[português](./docs/readme-pt.md)

This module is dedicated to the manipulation of **Sonoff** devices that support Itead's **DIY Mode** protocol. The main goal is to facilitate the transition from the original firmware (eWeLink) to **Tasmota** in a completely wireless (OTA) way.

---

## Installing dependencies


```bash
pip install -r requirements.txt
```

---

## Step by Step: The Flashing Process

### 1. Prepare the Hardware (DIY Mode)
For the scripts to work, the Sonoff must be "open" to receive commands:
1.  Hold the device button for ~5 seconds until the LED flashes in a double pattern.
2.  The device will create a Wi-Fi network named `ITEAD-XXXXXXXX` (password: `12345678`).
3.  Connect your phone or PC to this network and access `http://10.10.7.1`.
4.  Configure the SSID and Password of **your local Wi-Fi network** (2.4GHz).
5.  The device will restart and connect to your network.

### 2. Searching/identifying the Device
With your computer on the same network as the Sonoff, run:
```bash
python3 tazmania-sonoff.py list
```
Take note of the **Device ID** (e.g., `10024edbcb`) and the **IP**.

### 3. Run the Flash
Choose the desired image in the `images/` folder and run the command:
```bash
# Example:
python3 tazmania-sonoff.py flash <DEVICE_ID> images/13.3.0/tasmota-lite.bin
```
**What happens now?**
- The script calculates the file's Checksum (SHA256).
- The server starts on port `8000`.
- The unlock and flash command is sent.
- You will see a progress bar as the Sonoff downloads the blocks.

### 4. Tasmota Configuration
As soon as the progress reaches 100%, the device will restart as a **Tasmota-XXXX** access point.
- Connect to it and apply the correct **Template**.

r2-mini: 

``` 
{"NAME":"Sonoff MINIR2","GPIO":[17,0,0,0,9,0,0,0,21,157,0,0,0],"FLAG":0,"BASE":1} 
```
---

## Tips and Troubleshooting

*   **Flash Timeout:** If the download starts but stops, check if the Wi-Fi signal is strong. The Sonoff is sensitive to packet loss during flashing.
*   **Device doesn't appear in `list`:** mDNS can be blocked by firewalls or routers. Use `diagnostico.py` by manually entering the IP in the script to validate communication.



## Module Details/Architecture

### 1. `tazmania-sonoff.py` (The Orchestrator)
The main script that manages the entire flash lifecycle.
*   **Discovery:** Uses the `zeroconf` library to locate devices announcing `_ewelink._tcp.local` on the network.
*   **Integrated Server:** Automatically starts an instance of `server/ota_server.py` in a separate thread to serve the `.bin` file.
*   **DIY Protocol:** Implements the REST calls (`info`, `ota_unlock`, `ota_flash`) required by the device.

### 2. `server/ota_server.py` (Precision Server)
A custom HTTP server that solves the biggest problem of OTA flashing on Sonoff devices: the requirement for **Range Requests**.
*   The Sonoff doesn't download the entire file at once; it requests specific blocks (HTTP 206 Partial Content).
*   This server monitors and displays the real-time download progress made by the hardware.

### 3. `diagnostico.py` (Network Probe)
A simple utility for when automatic discovery (mDNS) fails. It tries to perform a "handshake" with specific IPs to confirm if the device is in DIY mode and listening on port `8081`.

---

*Manual generated for the Tazmania ecosystem.*
