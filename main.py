"""
wifi_scanner.py
----------------
Atrofdagi Wi-Fi tarmoqlarini skanerlaydi va SSID, signal kuchi (dBm/%),
kanal kabi ma'lumotlarni qaytaradi.

MUHIM: Bu skript haqiqiy Wi-Fi adapter talab qiladi.
GitHub Codespaces / cloud VM'da ishlamaydi — faqat real
noutbuk yoki kompyuterda (Wi-Fi kartasi bilan) ishga tushiring.

Qo'llab-quvvatlanadigan platformalar:
- Linux  -> nmcli (NetworkManager) orqali
- Windows -> netsh wlan orqali
- macOS  -> airport yordamchi dasturi orqali (yoki system_profiler)
"""

import subprocess
import platform
import re
from dataclasses import dataclass
from typing import List


@dataclass
class WifiNetwork:
    ssid: str
    signal: int          # foizda (0-100) yoki dBm, platformaga qarab
    channel: str
    security: str

    def __str__(self):
        return f"{self.ssid:<25} | signal: {self.signal:>3}% | kanal: {self.channel:<5} | {self.security}"


def scan_linux() -> List[WifiNetwork]:
    """nmcli yordamida Linux'da skanerlash."""
    cmd = [
        "nmcli", "-t", "-f",
        "SSID,SIGNAL,CHAN,SECURITY", "dev", "wifi", "list"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)

    networks = []
    for line in result.stdout.strip().split("\n"):
        if not line:
            continue
        parts = line.split(":")
        if len(parts) < 4:
            continue
        ssid, signal, chan, security = parts[0], parts[1], parts[2], parts[3] or "Open"
        if not ssid:
            continue
        networks.append(WifiNetwork(ssid, int(signal or 0), chan, security))
    return networks


def scan_windows() -> List[WifiNetwork]:
    """netsh yordamida Windows'da skanerlash."""
    cmd = ["netsh", "wlan", "show", "networks", "mode=bssid"]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    output = result.stdout

    networks = []
    blocks = output.split("SSID ")[1:]
    for block in blocks:
        ssid_match = re.search(r"\d+ : (.+)", block)
        signal_match = re.search(r"Signal\s*:\s*(\d+)%", block)
        chan_match = re.search(r"Channel\s*:\s*(\d+)", block)
        auth_match = re.search(r"Authentication\s*:\s*(.+)", block)

        if ssid_match:
            networks.append(WifiNetwork(
                ssid=ssid_match.group(1).strip(),
                signal=int(signal_match.group(1)) if signal_match else 0,
                channel=chan_match.group(1) if chan_match else "?",
                security=auth_match.group(1).strip() if auth_match else "Unknown",
            ))
    return networks


def scan_macos() -> List[WifiNetwork]:
    """macOS uchun airport utility orqali skanerlash."""
    airport_path = (
        "/System/Library/PrivateFrameworks/Apple80211.framework/"
        "Versions/Current/Resources/airport"
    )
    cmd = [airport_path, "-s"]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)

    networks = []
    lines = result.stdout.strip().split("\n")[1:]  # header'ni tashlab yuboramiz
    for line in lines:
        parts = line.split()
        if len(parts) < 4:
            continue
        ssid = parts[0]
        signal = parts[2]  # RSSI (dBm)
        channel = parts[3]
        networks.append(WifiNetwork(ssid, int(signal), channel, "?"))
    return networks


def scan() -> List[WifiNetwork]:
    """Joriy platformaga mos skanerlash funksiyasini tanlaydi."""
    system = platform.system()
    if system == "Linux":
        return scan_linux()
    elif system == "Windows":
        return scan_windows()
    elif system == "Darwin":
        return scan_macos()
    else:
        raise RuntimeError(f"Qo'llab-quvvatlanmaydigan platforma: {system}")


if __name__ == "__main__":
    try:
        results = scan()
        if not results:
            print("Hech qanday tarmoq topilmadi. Wi-Fi yoqilganini tekshiring.")
        else:
            results.sort(key=lambda n: n.signal, reverse=True)
            print(f"\nTopilgan tarmoqlar ({len(results)} ta):\n")
            for net in results:
                print(net)
    except FileNotFoundError:
        print("Xato: kerakli tarmoq buyrug'i topilmadi (nmcli/netsh/airport).")
        print("Bu skript Codespaces kabi cloud muhitda emas, real kompyuterda ishlashi kerak.")
    except subprocess.CalledProcessError as e:
        print(f"Skanerlashda xato: {e}")