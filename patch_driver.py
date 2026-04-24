#!/usr/bin/env python3
"""Patch 8188eu driver for Linux kernel 6.14+ cfg80211 API changes."""
import sys

FILE = "/usr/src/8188eu-5.3.9.r199.af3bf00/os_dep/linux/ioctl_cfg80211.c"

with open(FILE, "r") as f:
    src = f.read()

original = src

# Patch 1: set_wiphy_params — added int radio_idx in kernel 6.14
OLD1 = (
    "static int cfg80211_rtw_set_wiphy_params(struct wiphy *wiphy, u32 changed)"
)
NEW1 = (
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(6, 14, 0))\n"
    "static int cfg80211_rtw_set_wiphy_params(struct wiphy *wiphy, int radio_idx, u32 changed)\n"
    "#else\n"
    "static int cfg80211_rtw_set_wiphy_params(struct wiphy *wiphy, u32 changed)\n"
    "#endif"
)
src = src.replace(OLD1, NEW1)

# Patch 2: set_txpower — added unsigned int link_id in kernel 6.14
OLD2 = (
    "static int cfg80211_rtw_set_txpower(struct wiphy *wiphy,\n"
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(3, 8, 0))\n"
    "\tstruct wireless_dev *wdev,\n"
    "#endif\n"
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(2, 6, 36)) || defined(COMPAT_KERNEL_RELEASE)\n"
    "\tenum nl80211_tx_power_setting type, int mbm)\n"
    "#else\n"
    "\tenum tx_power_setting type, int dbm)\n"
    "#endif"
)
NEW2 = (
    "static int cfg80211_rtw_set_txpower(struct wiphy *wiphy,\n"
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(3, 8, 0))\n"
    "\tstruct wireless_dev *wdev,\n"
    "#endif\n"
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(6, 14, 0))\n"
    "\tunsigned int link_id,\n"
    "#endif\n"
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(2, 6, 36)) || defined(COMPAT_KERNEL_RELEASE)\n"
    "\tenum nl80211_tx_power_setting type, int mbm)\n"
    "#else\n"
    "\tenum tx_power_setting type, int dbm)\n"
    "#endif"
)
src = src.replace(OLD2, NEW2)

# Patch 3: get_txpower — added unsigned int link_id in kernel 6.14
OLD3 = (
    "static int cfg80211_rtw_get_txpower(struct wiphy *wiphy,\n"
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(3, 8, 0))\n"
    "\tstruct wireless_dev *wdev,\n"
    "#endif\n"
    "\tint *dbm)"
)
NEW3 = (
    "static int cfg80211_rtw_get_txpower(struct wiphy *wiphy,\n"
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(3, 8, 0))\n"
    "\tstruct wireless_dev *wdev,\n"
    "#endif\n"
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(6, 14, 0))\n"
    "\tunsigned int link_id,\n"
    "#endif\n"
    "\tint *dbm)"
)
src = src.replace(OLD3, NEW3)

# Patch 4: set_monitor_channel — added struct net_device *dev in kernel 6.14
OLD4 = (
    "static int cfg80211_rtw_set_monitor_channel(struct wiphy *wiphy\n"
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(3, 8, 0))\n"
    "\t, struct cfg80211_chan_def *chandef\n"
    "#else\n"
    "\t, struct ieee80211_channel *chan\n"
    "\t, enum nl80211_channel_type channel_type\n"
    "#endif\n"
    ")"
)
NEW4 = (
    "static int cfg80211_rtw_set_monitor_channel(struct wiphy *wiphy\n"
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(6, 14, 0))\n"
    "\t, struct net_device *dev\n"
    "#endif\n"
    "#if (LINUX_VERSION_CODE >= KERNEL_VERSION(3, 8, 0))\n"
    "\t, struct cfg80211_chan_def *chandef\n"
    "#else\n"
    "\t, struct ieee80211_channel *chan\n"
    "\t, enum nl80211_channel_type channel_type\n"
    "#endif\n"
    ")"
)
src = src.replace(OLD4, NEW4)

applied = 0
if OLD1 not in src: applied += 1
if OLD2 not in src: applied += 1
if OLD3 not in src: applied += 1
if OLD4 not in src: applied += 1

if src == original:
    print("[!] No changes made — patterns not found in source file")
    sys.exit(1)

with open(FILE, "w") as f:
    f.write(src)

print(f"[+] Applied {applied}/4 patches successfully")
