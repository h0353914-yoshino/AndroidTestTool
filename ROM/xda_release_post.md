[ROM][17][UNOFFICIAL] LineageOS 24.0 for Sony Xperia XZ1 – G8342 G8341 701SO SOV36 SO-01K – 2026-11-26

# LineageOS 24.0 (Android 17) for Sony Xperia XZ1 – msm8998, Linux 4.19 kernel

Unofficial LineageOS 24.0 builds with a stock Sony camera app that keeps working.

## Supported devices
Xperia XZ1. Models:
- G8342 (XZ1 Dual)
- G8341 (XZ1)
- 701SO (XZ1, SoftBank)
- SOV36 (XZ1, au)
- SO-01K (XZ1, docomo)

## Highlights
- **Automatic NFC variant detection** – Japan (FeliCa) and international models are detected at boot.
- Linux kernel **4.19.325** .

## Tested and working
- Camera: stock Sony camera, everything except sound and ArtFilte photo, including **960 fps super slow motion**
- Fingerprint
- Charging
- Wi-Fi
- 4G (mobile data)
- Sound

Tested on: **701SO**. The other models share the same device tree, but I have not tested them myself. Reports from owners are welcome.

## Not working / not tested
- Everything not listed under "Tested and working" is untested.

## Known issues
- VoLTE / VoWiFi: only works if it already works on the stock ROM with your SIM and carrier.
- SIM profile switcher app: unstable.

## Google apps (GApps)
This build does not include GApps. I recommend **NikGapps**: https://nikgapps.com/downloads
- Pick the **Android 17** package.
- Flash the ROM first, then flash NikGapps **before the first boot**.

## Installation
1. Unlock the bootloader.
2. Flash a compatible recovery (OrangeFox; if it gives you trouble, use the recovery included in the ROM zip for now).
3. Wipe data (required when coming from stock or another ROM).
4. Flash the ROM zip.
5. Flash GApps (optional) and reboot.

## Downloads
- ROM: https://sourceforge.net/projects/sony-xperia-xz1-evolution-x/files/LineageOS/poplar/
- Recovery (OrangeFox): https://sourceforge.net/projects/sony-xperia-xz1-evolution-x/files/OrangeFox/poplar/

## Source code
- Kernel: https://github.com/h0353914-yoshino/android_kernel_sony_msm8998/tree/lineage-24.0
- Device tree (poplar): https://github.com/h0353914-yoshino/android_device_sony_poplar/tree/lineage-24.0
- Device tree (common): https://github.com/h0353914-yoshino/android_device_sony_yoshino-common/tree/lineage-24.0
- Vendor (poplar): https://github.com/h0353914-yoshino/proprietary_vendor_sony_poplar/tree/lineage-24.0
- Vendor (common): https://github.com/h0353914-yoshino/proprietary_vendor_sony_yoshino-common/tree/lineage-24.0
- Camera: https://github.com/h0353914-yoshino/android_vendor_sony_camera/tree/lineage-24.0

## Upstream
- Device tree (common): https://github.com/sony-msm89xx-development/android_device_sony_yoshino-common
- Device tree (poplar): https://github.com/sony-msm89xx-development/android_device_sony_poplar
- Kernel: https://github.com/ederevx/android_kernel_qcom_msm8998-4-19/tree/msm8998

## Changelog
- **2026-11-26** – current build.

## Credits
h0353914, log1cs, ederekun.

## Bugs
Please post your device model, the build date and a logcat (`adb logcat -b all`) and dmesg. Please do not report issues with GApps unless they also happen without GApps.
