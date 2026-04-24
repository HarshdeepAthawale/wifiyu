# Wifiyu — WiFi Password Cracker (Web UI)

A browser-based WiFi auditing tool built with Flask + SocketIO. Wraps `aircrack-ng` to scan nearby networks, capture WPA/WPA2 handshakes, and run dictionary attacks — all from a clean web interface.

> **Legal notice:** Only use this tool against networks you own or have explicit written permission to test. Unauthorized access to computer networks is illegal.

---

## Requirements

**OS:** Linux (tested on Arch, Ubuntu/Kali)

**System dependencies:**
```bash
# Debian/Ubuntu/Kali
sudo apt install aircrack-ng iw

# Arch Linux
sudo pacman -S aircrack-ng iw
```

**Python:** 3.8+

**Hardware:** A WiFi adapter that supports monitor mode (e.g. Alfa AWUS036ACH, TP-Link TL-WN722N v1)

---

## Installation

```bash
git clone https://github.com/HarshdeepAthawale/wifiyu.git
cd wifiyu
pip3 install -r requirements.txt
```

---

## Running

```bash
# Option 1 — convenience script (auto-checks dependencies)
bash run.sh

# Option 2 — directly
sudo python3 app.py
```

Then open **http://localhost:8080** in your browser.

> Root privileges are required because aircrack-ng needs raw socket access.

---

## How to Use

### Step 1 — Select your adapter

On the main page, the **Adapters** panel lists all detected WiFi interfaces (via `iw dev`). Pick your monitor-capable adapter.

### Step 2 — Enable monitor mode

Click **Enable Monitor** next to your adapter. This runs `airmon-ng start <iface>` and kills conflicting processes (NetworkManager, wpa_supplicant). Your interface will be renamed (e.g. `wlan0` → `wlan0mon`).

### Step 3 — Scan for networks

Click **Start Scan**. The tool runs `airodump-ng` in the background and shows nearby networks in real time, including:
- BSSID (MAC address)
- ESSID (network name)
- Channel
- Encryption (WPA/WPA2)
- Signal strength

Click **Stop Scan** when you've found your target.

### Step 4 — Capture a handshake

Select a network from the scan results and click **Capture**. This starts `airodump-ng` targeting that specific BSSID/channel and saves a `.cap` file to the `captures/` directory.

To speed up handshake capture, click **Deauth** — this sends deauthentication frames to force clients to reconnect, triggering a new handshake. The UI will notify you when a WPA handshake is captured.

Click **Stop Capture** once the handshake is captured.

### Step 5 — Crack the password

Go to the **Crack** tab:
1. Select the `.cap` file from the dropdown
2. Select a wordlist — the tool looks in:
   - `wordlists/` folder in the project directory
   - System paths: `/usr/share/wordlists/rockyou.txt`, `/usr/share/john/password.lst`, etc.
3. Click **Start Crack**

`aircrack-ng` runs in the background and streams progress to the UI. If the password is in the wordlist, it will be displayed.

### Step 6 — Restore managed mode

When done, click **Disable Monitor** to stop monitor mode and restart NetworkManager.

---

## Driver Patches (Kernel 6.14+)

If you're on Linux kernel 6.14+ and using the **RTL8188EU** USB adapter, the out-of-tree driver needs patching due to cfg80211 API changes.

```bash
# Patch RTL8188EU driver
sudo python3 patch_driver.py

# Patch RTL8188EU v2 driver (alternative source)
sudo python3 patch_driver2.py
```

Then rebuild and reinstall the driver:
```bash
cd /usr/src/8188eu-*/
sudo make && sudo make install
sudo modprobe 8188eu
```

---

## Project Structure

```
wifiyu/
├── app.py              # Flask app, REST API + SocketIO
├── run.sh              # Startup script
├── requirements.txt
├── core/
│   ├── adapter.py      # Monitor mode enable/disable via airmon-ng
│   ├── scanner.py      # Network scanning via airodump-ng
│   ├── capture.py      # Handshake capture + deauth
│   ├── crack.py        # Dictionary attack via aircrack-ng
│   └── process_manager.py  # Background process handling
├── static/
│   ├── index.html
│   ├── css/style.css
│   └── js/app.js
├── captures/           # .cap files saved here (gitignored)
└── wordlists/          # Local wordlists (gitignored)
```

---

## Troubleshooting

**`airmon-ng` not found**
```bash
sudo apt install aircrack-ng   # Debian/Ubuntu
sudo pacman -S aircrack-ng     # Arch
```

**Interface not showing up**
Make sure your adapter is plugged in and recognized: `iw dev` or `ip link show`

**Monitor mode fails**
Some adapters or drivers don't support monitor mode. Check: `iw phy phy0 info | grep monitor`

**No handshake captured**
Wait for a client to naturally connect, or use the Deauth button to force reconnection. Ensure you're close enough to the AP.

**Port 8080 already in use**
Edit the last line of `app.py` and change `port=8080` to another port.
