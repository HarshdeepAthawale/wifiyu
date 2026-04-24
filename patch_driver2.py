#!/usr/bin/env python3
FILE = "/usr/src/8188eu-5.3.9.r199.af3bf00/os_dep/linux/ioctl_cfg80211.c"

with open(FILE, "r") as f:
    src = f.read()

# get_tx_power needs both int link_id AND unsigned int freq in kernel 6.14+
OLD = (
    "static int cfg80211_rtw_get_txpower(struct wiphy *wiphy,\n"
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(3, 8, 0))\n"
    "\tstruct wireless_dev *wdev,\n"
    "#endif\n"
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(6, 14, 0))\n"
    "\tint link_id,\n"
    "#endif\n"
    "\tint *dbm)"
)
NEW = (
    "static int cfg80211_rtw_get_txpower(struct wiphy *wiphy,\n"
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(3, 8, 0))\n"
    "\tstruct wireless_dev *wdev,\n"
    "#endif\n"
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(6, 14, 0))\n"
    "\tint link_id,\n"
    "\tunsigned int freq,\n"
    "#endif\n"
    "\tint *dbm)"
)

if OLD not in src:
    print("[!] Pattern not found — already patched or structure differs")
    # Show surrounding context to debug
    idx = src.find("cfg80211_rtw_get_txpower")
    if idx >= 0:
        print("Current signature:")
        print(src[idx:idx+300])
else:
    src = src.replace(OLD, NEW)
    with open(FILE, "w") as f:
        f.write(src)
    print("[+] Patched get_txpower with link_id + freq params")
