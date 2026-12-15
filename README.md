# Recovering an Amazon Fire TV Stick HD (AFTSS / sheldon) with temporary root and stock Recovery

**Case study — December 14–15, 2026.** A device with widespread Fire OS software failures — including account deregistration deadlock, repeated Android framework crashes, audio HAL aborts, unstable networking and system partition integrity errors — was successfully updated from **Fire OS 7.7.0.8 (PS7708.5501N)** to **Fire OS 7.7.1.8 (PS7718.5828N)** using an unmodified official full OTA, temporary GhostLock root and the stock recovery environment. The bootloader remained locked. Userdata was preserved during the update. This is a report on one owned physical device, not a universal unlocking or flashing guide.

## 1. Before recovery

![Fire TV Stick HD stuck on deregistration — illustration based on the original photograph](images/before-recovery.png)

The device initially displayed **“Anulando el registro del Fire TV Stick HD”** (Deregistering the Fire TV Stick HD) and did not finish the operation or return to its normal interface. The original remote was unavailable, but USB ADB had previously been enabled and was accessible from a Windows PC. The device was partially bootable, not a hard brick.

| Item | Observed value |
|---|---|
| Retail name displayed on screen | Fire TV Stick HD |
| Hardware model | AFTSS |
| Platform | sheldon (not sheldonp) |
| SoC | MediaTek MT8695 |
| ABI / OS base | 32-bit ARM / Android 9 |
| Kernel | Linux 4.4.162+ |
| RAM / eMMC | 1 GB / 8 GB nominal |
| Starting Fire OS | 7.7.0.8 |
| Starting build | PS7708.5501N |
| Starting incremental | 0034394701056 (from the actual device crash log) |
| Bootloader | Locked |
| Verified boot state | green |
| Recovery | Original Amazon Recovery |

Full starting fingerprint from the crash log:

```text
Amazon/sheldon/sheldon:9/PS7708.5501N/0034394701056:user/amz-p,release-keys
```

The independent [FTVDB firmware history](https://ftvdb.com/firetv/firmware/com.amazon.sheldon.android.os/) lists both the Lite and HD retail variants under AFTSS. Its historical catalog code for PS7708/5501 is `34394701188`; the device itself reported `0034394701056`. These are different recorded fields/values and should not be silently substituted for one another.

### Extensive software failures before recovery

The original problem was considerably more serious than a stuck deregistration screen. Fire OS was booting, but multiple software layers were malfunctioning at the same time. The objective was to restore a usable stock operating system, not simply upgrade its version number.

| Subsystem | Observed failure on PS7708.5501N |
|---|---|
| Amazon account management / UI | Deregistration never completed; the normal Fire TV interface was effectively inaccessible. |
| Android framework | Repeated system_server crashes and watchdog-triggered restarts, including a native SIGSEGV at address 0x0. |
| Package manager and service discovery | Main-thread hang during APK resource loading and XML service metadata parsing via AmazonPackageManagerImpl and RegisteredServicesCache. An APK installation attempt did not finish and was interrupted, even though the package service could be found. |
| ART / Java runtime | Crash backtrace reached java.lang.ref.Reference.get in /system/framework/arm/boot.oat; background dexopt of Amazon system APKs was also observed. The latter is activity, not an error by itself. |
| Audio HAL | Repeated SIGABRT; FORTIFY reported pthread_mutex_destroy called on a destroyed mutex. |
| Amazon service infrastructure | Earlier diagnostic discussion reported a Neo Service Coordinator SIGABRT and recurring Alexa Media Player ClassNotFoundException. |
| System initialization / XML | Earlier diagnostic discussion reported an Unexpected start tag error involving amazon_signal_catcher_fosinit.xml. |
| Wi-Fi / connectivity | Earlier troubleshooting recorded authentication followed by disconnection (reason=3); usable connectivity could not be maintained reliably. |
| System date and time | Device reported December 31, 2025, while the actual recovery session was on December 14, 2026. |
| Recovery watchdog / RescueParty | Repeated system failures triggered RescueParty; earlier property checks reported sys.rescue_boot_count=2 and sys.rescue_max_zone=2. |
| System partition integrity | dm-verity/FEC failures, including an uncorrectable block on mmcblk0p11. |
| Performance / responsiveness | Load averages around 7–8 on a four-core device; several kernel and graphics threads were in uninterruptible sleep (D state). |

The watchdog, ART backtrace, audio HAL aborts, incomplete installation attempt, incorrect clock and load samples are supported by the retained terminal output. The Neo Service Coordinator, Alexa, XML, Wi-Fi reason code and RescueParty property details are from the recovered earlier diagnostic discussion; complete original log lines for those particular observations have not been independently retrieved for this report.

These symptoms indicate widespread software instability across the Android framework and Amazon-specific services. The integrity errors make damaged system contents a plausible explanation, but do not establish that every software error had the same cause. Neither the hardware nor a specific APK can be conclusively identified as the original cause from these observations alone.

### Symptoms and logs

- The deregistration screen was stuck; the device could not be used normally.
- `system_server` repeatedly died or was restarted, affecting Android package and connectivity services.
- Wi-Fi was unreliable, the interface was very slow and the system clock was wrong.
- The watchdog killed the system process while the main handler was blocked in APK resource loading.
- Native crashes were recorded in `system_server` and the audio HAL.
- RescueParty reacted to the recurring failures.
- dm-verity/FEC integrity errors were reported during earlier diagnostics, including an uncorrectable block. The recovered earlier discussion attributes the FEC errors to device `179:11` (`mmcblk0p11`, system) and records `2056192: failed to correct (0 erasures)`. It also records corrected-error samples `1945600: 2014`, `1949696: 1461`, and `1953792: 1682`. These fragments are retrieved historical conversation details, not a complete raw kernel log. They support an integrity problem on the system partition, but not a proven physical cause or confirmed corruption of vendor.

Selected genuine log lines, with device timestamps preserved even though its clock was incorrect:

```text
load average: 7.62, 8.53, 4.95
Fatal signal 11 (SIGSEGV), code 1 (SEGV_MAPERR), fault addr 0x0
Cause: null pointer dereference
WATCHDOG KILLING SYSTEM PROCESS: Blocked in handler on main thread
at android.content.res.ApkAssets.nativeLoad(Native Method)
RescueParty: Noticed 2 events for UID 0 in last 220 sec
```

The retained crash excerpt shows `system_server` PID 5643 and a later instance PID 8936. The full relevant selection is in [evidence/before.txt](evidence/before.txt). The changing PIDs and watchdog logs establish repeated process failures, not just a slow launcher.

### Why the pre-recovery boot indicators were misleading

The original pre-recovery terminal transcript already showed `sys.boot_completed=1` and, on one check, `Service package: found`. These did **not** mean the device was healthy: `system_server` could restart and re-register the package service while the device continued to crash. The decisive comparison after the update is the installed firmware build, successful operation of applications and connectivity, and absence of the recurring crash cycle during subsequent checks.

The crash transcript shows the following sequence in the device's incorrect clock (December 31, 2025):

| Device time | Evidence |
|---|---|
| 14:34:34 | Watchdog kills system_server PID 527 while loading APK resources. The audio HAL also aborts with a destroyed-mutex FORTIFY error. |
| 14:36:29 | New system_server PID 5643 starts FireOS RescueParty service. |
| 14:38:11 | PID 5643 crashes with SIGSEGV at address 0x0; the backtrace includes `java.lang.ref.Reference.get` in `/system/framework/arm/boot.oat`. |
| 14:38:14 | Audio HAL PID 5590 aborts. |
| 14:40:04 | `pidof system_server` reports 8936; load averages are 7.62, 8.53, 4.95. |

A separate pre-recovery memory sample reported MemTotal 922160 kB, MemFree 44820 kB and MemAvailable 398016 kB. High load alone does not establish a CPU or RAM shortage. Several kernel/graphics threads were in D state, but this alone does not prove a storage failure. Ordinary-shell `dmesg` returned `klogctl: Operation not permitted`, so that particular check cannot establish the absence of storage errors.

### Storage diagnosis

The eMMC health information recorded during the session was `life_time=0x01 0x00` and `pre_eol_info=0x01`. These indicators did not suggest an exhausted device; the inspected logs did not establish a physical MMC I/O failure. Corrupted system contents were the working hypothesis, not a proven root cause. A healthy lifetime estimate does not exclude defective blocks or other hardware faults.

Relevant partitions reported by the device: recovery `mmcblk0p5`, vendor `mmcblk0p10`, system `mmcblk0p11`, userdata `mmcblk0p13`. These are observations only, **not** instructions to flash raw partitions. A roughly 59 MB collection of selected partition backups was recorded earlier; this was not a complete userdata or eMMC backup.

## 2. Temporary root and recovery preparation

The host was Windows with ADB over USB, and WSL was used for local Linux/Python tools. GhostLock temporary root was already working on the starting build. The reference consulted during research was [accessmodifier364's sheldonp write-up](https://github.com/accessmodifier364/cve-2026-43499-firetv-sheldonp-writeup), which identifies GhostLock 1.1.0 and credits [R0rt1z2/GhostLock](https://github.com/R0rt1z2/GhostLock). The write-up concerns a related model; this case is specifically AFTSS/sheldon. The original conversation also identifies the sheldon-specific source repository as [seb5594/GhostLock-sheldon](https://github.com/seb5594/GhostLock-sheldon). This is distinct from the related sheldonp write-up. The historical discussion referenced its `4.4` branch, Android NDK r29, `build/ghostlock_root` and Windows `root.bat`. These are recovered references from the original discussion, not a newly tested build or a complete terminal transcript. This repository does not redistribute GhostLock binaries.

Confirmed results during the root stage:

- A privileged shell reported `uid=0(root)`.
- SELinux reported `Permissive` during the temporary-root session.
- The original bootloader and stock Recovery remained in place.
- The production ADB daemon remained non-root; `adb root` returned `adbd cannot run as root in production builds`.
- A recorded backup command used the temporary `su` path `/data/local/tmp/gl/su`.

The distinction is important: an elevated child shell is not the same as a rooted ADB daemon. Ordinary ADB commands still ran as UID 2000 unless explicitly elevated. Standard recovery/sideload attempts did not produce a usable installation path. Fastboot direct flashing and bootloader unlock were not performed successfully. No downgrade or custom Recovery was part of the successful recovery.

The following diagnostic commands can be run on an already authorized ADB connection (replace the serial with your own):

```sh
adb devices -l
adb -s YOUR_SERIAL shell getprop ro.product.device
adb -s YOUR_SERIAL shell getprop ro.build.fingerprint
adb -s YOUR_SERIAL shell getprop ro.boot.verifiedbootstate
adb -s YOUR_SERIAL shell getprop ro.boot.flash.locked
adb -s YOUR_SERIAL shell df -h /data /cache
adb -s YOUR_SERIAL shell pidof system_server
adb -s YOUR_SERIAL shell getprop ro.crypto.state
adb -s YOUR_SERIAL shell /data/local/tmp/gl/su -c id
```

A read-only diagnostic helper is included in `scripts/diagnostics.sh`. Its output may contain private identifiers; sanitize before publishing.

## 3. Obtaining the stock firmware

The full OTA was located through the independent FTVDB catalog, which indexes public Amazon firmware source URLs rather than hosting firmware itself.

- [Exact FTVDB record for PS7718/5828](https://ftvdb.com/firetv/firmware/com.amazon.sheldon.android.os/3552309b55c6532ee42b1e527d7b9986-36609377412-fire-os-7-7-1-8-ps7718-5828-2026-11-17/)
- [Original Amazon CloudFront source](https://d1s31zyz7dcc2d.cloudfront.net/2026/11/17/b10f32b3-a3b5-4b4e-8b78-1495d7f2ff8b/update-kindle-sheldon-PS7718_user_5828_0036609377412.bin)

| OTA attribute | Value |
|---|---|
| Firmware package ID | com.amazon.sheldon.android.os |
| Type | Full block-based OTA |
| Catalog date | 2026-11-17 |
| Original filename | update-kindle-sheldon-PS7718_user_5828_0036609377412.bin |
| Local name used | sheldon-stock.bin |
| Size | 715307362 bytes (~682.17 MiB) |
| MD5 | 3552309b55c6532ee42b1e527d7b9986 |
| Target build | PS7718.5828N |
| Target incremental | 0036609377412 |

Equivalent download and integrity verification on WSL/Linux:

```sh
python3 scripts/download_stock.py sheldon-stock.bin
```

Or use curl and md5sum:

```sh
curl -fL 'https://d1s31zyz7dcc2d.cloudfront.net/2026/11/17/b10f32b3-a3b5-4b4e-8b78-1495d7f2ff8b/update-kindle-sheldon-PS7718_user_5828_0036609377412.bin' -o sheldon-stock.bin
md5sum sheldon-stock.bin
wc -c < sheldon-stock.bin
```

The source URL and checksum were rechecked against the catalog when writing this report. The OTA itself was not redownloaded for this report. MD5 identifies the historical file and detects accidental transfer corruption; it is not an authenticity guarantee. The original stock Recovery's signature and device checks must remain intact. Never modify/repack the update used for installation.

## 4. Unpacking and investigating the OTA on the PC

Before installing it, the archive was inspected to distinguish a complete system update from a differential update requiring intact original system blocks. The `.bin` file was treated as a ZIP-format OTA.

Recorded package inspection:

| Entry | Observation |
|---|---|
| META-INF/com/android/metadata | pre-device=sheldon; post-build contains PS7718.5828N/0036609377280 |
| Target post-build-incremental / installed build | 0036609377412 |
| system.new.dat.br | 661283445 bytes |
| vendor.new.dat.br | 42172706 bytes |
| system.transfer.list / vendor.transfer.list | Block destination lists |
| system.patch.dat / vendor.patch.dat | Empty patch files reported |
| boot.img | Boot image |
| updater-script | System/vendor block updates and writes of firmware components including boot, logo, lk, tee and preloader |

The different incremental suffix in the metadata fingerprint was recorded during inspection; it is not a reason to rename the package or override its checks. The filename, catalog and installed system's incremental agreed on `0036609377412`.

The original session used Windows PowerShell for the download (`curl.exe -L -C -` with the original OTA URL and `-o sheldon-stock.bin`), and installed the Python dependency using `py -m pip install brotli`. The original Python approach used `zipfile` to read the archive, Brotli decompression to expand `.new.dat.br` and 4096-byte block ranges from the transfer lists to reconstruct raw image files. This is an offline analysis operation. The original script has not been retrieved verbatim during this review; `scripts/unpack_stock.py` implements the same workflow with checksum validation and rejects unsupported differential transfer operations.

```sh
python3 -m pip install -r requirements.txt
python3 -m zipfile -l sheldon-stock.bin
python3 scripts/unpack_stock.py sheldon-stock.bin --out stock_images
```

The actual session reported successful reconstruction of:

```text
system.img   1572864000 bytes
vendor.img    157286400 bytes
boot.img        6719488 bytes
```

The raw images were examined, **not flashed**. Offline unpacking was useful to establish that the package carried full replacement system/vendor data. It was not required for the actual stock Recovery installation. The entire original signed OTA was used for that installation instead.

## 5. Successful recovery: stock OTA via uncrypt and block.map

The standard Android OTA path normally prepares a block map for an update package stored on `/data`, so Recovery can retrieve the file's contents from the mapped disk extents without relying on the normal Android filesystem mount. The implementation is described in the [AOSP uncrypt source](https://android.googlesource.com/platform/bootable/recovery/+/54a2747ef305c10d07d8db393125dbcbb461c428/uncrypt/uncrypt.cpp). Fire OS is a vendor variant; its exact binary behavior must be checked on the actual device.

In the original session, the normal update mechanism was unusable, and `/cache` was too small for the entire 715 MB OTA. `/data` had approximately 1.3 GB free during the recovery preparation. `ro.crypto.state` returned `unencrypted`, and `/system/bin/uncrypt` existed. Ordinary shell access to protected Recovery paths was denied; temporary root made the preparation possible.

### Observed successful sequence

1. Transfer the unchanged, verified `sheldon-stock.bin` to `/data/local/tmp/` using USB ADB.
2. Verify the MD5 on the device after the transfer.
3. Use the existing privileged shell and the stock `uncrypt` mechanism to generate a Recovery block map for the package on userdata.
4. Check the map and prepare the Recovery update request pointing to it.
5. Reboot into the original Recovery, which installed the signed OTA.
6. Boot into Fire OS and confirm the new build and functioning Android services.

The map values recorded in the historical recovery summary were:

| Value | Recorded result |
|---|---:|
| OTA byte size | 715307362 |
| Block size | 4096 |
| Extent/range count | 572 |
| Total mapped blocks | 174636 |

The recovered original output included `uncrypt_time: 0`, a block map of approximately 8.7K, and the following verification output:

```text
Ranges: 572
Blocks: 174636
```

`ceil(715307362 / 4096) = 174636`, so the mapped block total is consistent with the package size. The count of physical extents is specific to the file placement on this particular device; it need not be 572 on another device. The complete original `block.map` is not present in the retained attachments. Do not reuse someone else's block map, or modify/move/delete a staged file after creating its map.

### Recovery commands: recovered transcript and reconstructed preparation

The original recovery discussion identifies the exact direct `uncrypt` invocation: `/system/bin/uncrypt /data/local/tmp/sheldon-stock.bin /cache/recovery/block.map`. It also records the Windows ADB transfer command (`adb push .\sheldon-stock.bin /data/local/tmp/sheldon-stock.bin`), the Recovery scheduling command and the reboot command. These recovered command references are distinct from the newly assembled diagnostic and preparation helpers below. The entire original terminal transcript has not been retrieved for this review; the helpers have not been retested on hardware. **Stop if any precondition fails.** A different `uncrypt` build may require the init-service/socket interface rather than a direct CLI call.

```sh
adb -s YOUR_SERIAL push sheldon-stock.bin /data/local/tmp/sheldon-stock.bin
adb -s YOUR_SERIAL shell /data/local/tmp/gl/su -c 'id'
adb -s YOUR_SERIAL shell /data/local/tmp/gl/su -c 'md5sum /data/local/tmp/sheldon-stock.bin'
```

The direct file/map invocation recorded in the original discussion is shown below, in its privileged-shell preparation context:

```sh
mkdir -p /cache/recovery
sync
/system/bin/uncrypt /data/local/tmp/sheldon-stock.bin /cache/recovery/block.map
cat /cache/recovery/block.map
```

The standard Recovery update argument for a mapped file is:

```text
--update_package=@/cache/recovery/block.map
```

On recovery implementations that read `/cache/recovery/command`, that argument is placed on its own line in the command file; other implementations use the bootloader control block (BCB) via the platform's RecoverySystem flow. The recovered command transcript confirms that this Fire TV used `/cache/recovery/command`. The following lines were issued during the original session (the first in the privileged device shell, the second on the Windows host):

```sh
echo --update_package=@/cache/recovery/block.map > /cache/recovery/command
```

The user's subsequent output confirmed:

```text
--update_package=@/cache/recovery/block.map
```

The host reboot command was:

```cmd
.\adb.exe reboot recovery
```
 Do not overwrite an existing Recovery request or write raw BCB/bootloader blocks based solely on this reconstruction. Once a correct Recovery request has been prepared, the stock Recovery reboot mechanism performs the update. Maintain stable power and do not interrupt it. Do not issue a factory reset or add `--wipe_data` as part of this recovery procedure.

The included `scripts/recovery-notes.sh` is a guarded, reconstructed **preparation-only** helper for the exact model/build, not an unattended flasher. It checks the source package, temporary root, encryption state and the generated block map, then stops. `scripts/check_block_map.py` verifies map arithmetic and shape; it does not prove that the mapped payload is authentic or unchanged. The final Recovery scheduling step deliberately remains manual; its historical command is documented above.

**What actually happened:** Recovery successfully installed the original stock package. No raw image flashing, custom Recovery, modified boot image, permanent root installation, bootloader unlock or userdata wipe was necessary. The device rebooted with the target firmware installed.

## 6. After recovery: verifying the result

| Check | Result recorded in the session |
|---|---|
| Fire OS | 7.7.1.8 |
| Build | PS7718.5828N |
| Incremental | 0036609377412 |
| Android base | Android 9 |
| Boot completed | sys.boot_completed=1 |
| Bootloader / verified boot | Locked / green |
| Recovery | Original Amazon Recovery |
| Temporary root | No longer available after update/reboot |
| USB ADB | Available before the later factory reset |
| system_server | Running; PID 536 at one recorded check, PID 522 at a later check |
| Package manager | Working; application installs and launches succeeded |
| Wi-Fi | Connected on 5 GHz, channel 36; RSSI about -49 dBm, reported link rate 866 Mbit/s |
| Internet / DNS | Working; ping to 1.1.1.1 approximately 13.8 ms in one test |
| Bluetooth | Operational |
| HDMI-CEC | Working after being reenabled; projector remote could control the device |
| Userdata | Preserved during the OTA |

The recovered post-recovery output reported the following values in sequence:

```text
PS7718.5828N
0036609377412
1
536
Service package: found
```

These are observations during the test session, not a long-term reliability or performance benchmark. The continuous system-server crash cycle was no longer observed during the subsequent checks; this does not prove all original defects or possible storage issues were permanently eliminated. The hardware remained low-end and the UI could still be slow.

Useful verification commands (read-only except for CEC setting):

```sh
adb -s YOUR_SERIAL shell getprop ro.build.display.id
adb -s YOUR_SERIAL shell getprop ro.build.version.incremental
adb -s YOUR_SERIAL shell getprop sys.boot_completed
adb -s YOUR_SERIAL shell getprop ro.boot.verifiedbootstate
adb -s YOUR_SERIAL shell getprop ro.boot.flash.locked
adb -s YOUR_SERIAL shell pidof system_server
adb -s YOUR_SERIAL shell pm list packages
adb -s YOUR_SERIAL shell ping -c 4 1.1.1.1
adb -s YOUR_SERIAL shell dumpsys wifi
adb -s YOUR_SERIAL shell dumpsys bluetooth_manager
```

CEC was explicitly restored with the following command during the session:

```sh
adb -s YOUR_SERIAL shell settings put global hdmi_control_enabled 1
```

### Software condition before and after the stock OTA

| Function | Before — PS7708.5501N | After — PS7718.5828N (before the later factory reset) |
|---|---|---|
| User interface | Stuck on account deregistration | Normal application operation and navigation became possible |
| system_server | Watchdog kill, SIGSEGV and repeated process restarts | Stable during subsequent checks; previous crash cycle not observed |
| Android package management | APK resource-loading hang and incomplete installation attempt | Package manager available; application installation and launch demonstrated |
| Wi-Fi | Unstable authentication/connection | Connected on 5 GHz; successful Internet and DNS tests |
| Bluetooth / HDMI-CEC | Not established as reliable in the initial condition | Bluetooth operational; HDMI-CEC worked after reenable |
| System time | Incorrect year/date | Post-recovery logs showed the actual session date |
| Audio HAL / individual Amazon services | Native audio crashes and reported Amazon service errors | Not individually regression-tested; no blanket claim that every service was repaired |
| dm-verity / FEC | System partition integrity errors | Original signed full OTA installed; no equivalent privileged post-update FEC log was obtained |
| Normal OTA service | Not usable as a reliable recovery path | Still failed to bind to OtaService; not restored |

The original operating system became usable again, but the result was not an unconditional clean bill of health. The update preserved userdata and package states, and some Amazon-specific services still had problems. The device was also still slow at times. The later factory reset and loss of ADB were a separate event.

## 7. Remaining problem: normal OTA service

Successful manual installation did not restore the normal update-check mechanism. The earlier disabled package states survived because the update did not wipe userdata. The two main packages were present on the system partition, but disabled:

| Package | Recorded state |
|---|---|
| com.amazon.device.software.ota | enabled=3 (disabled-user) |
| com.amazon.device.software.ota.override | enabled=2 (disabled) |

The system logs explicitly showed the attempted update check and failure to bind to the OTA service:

```text
checkForUpdates: reason=Unscheduled
Unable to start service ... com.amazon.device.software.ota/.OtaService ... not found
OTAUnavailableException: Failed to bind to the OTA service
```

The same post-recovery Settings log also contained a ClassNotFoundException for `com.amazon.identity.mobi.lwasso.api.LWASSODependency`. This is a separate observed software error; the log does not establish that it caused the OTA binding failure or that account registration was broken after recovery.

See [evidence/after-ota-service.txt](evidence/after-ota-service.txt). Attempts to restore the protected package states through non-root `pm enable` and `pm default-state --user 0` were rejected. No successful normal server-side update check was demonstrated before the later reset. This is separate from the successful stock Recovery install.

## 8. Later factory reset — important warning

After the recovery, the device could be operated and software could be installed. A separate factory reset was later initiated from the normal Amazon interface. The device booted into its initial setup wizard, demonstrating that it was not hard-bricked, but previous USB ADB authorization and debugging access were no longer available. Wi-Fi settings were erased, and HDMI-CEC did not provide control at that screen. The wizard required pairing a compatible Fire TV remote; the original remote was missing.

At the last confirmed state, initial setup without a remote had not been completed. Do not factory-reset a device when ADB is your only working control method and you do not have a compatible remote. The later setup obstacle is not evidence that the earlier firmware installation failed. There is no verified post-reset test of the normal OTA service in this report.

## 9. Recovery timeline (conversation timestamps)

These times are the timestamps of the recovered chat messages, in UTC, not the unreliable device clock or necessarily the exact start/end times of the operations.

| December 14, 2026 (UTC) | Event |
|---|---|
| 18:40 | Starting build PS7708.5501N and RescueParty state documented. |
| 18:41–18:44 | GhostLock-sheldon build discussed; user reports missing `ghostlock_root` when launching root.bat. |
| 19:38–19:39 | System partition dm-verity/FEC failures and eMMC health values documented. |
| 20:29 | Selected partition backups (about 59 MB) and checksum verification reported in the earlier conversation. |
| 21:52 | User reports the reconstructed system, vendor and boot images; `=== ALL IMAGES READY ===`. |
| 22:15 | User reports the generated 8.7K block map, `uncrypt_time: 0`, 715307362-byte package, 4096-byte blocks and 572 ranges. |
| 22:16 | User reports the Recovery update argument and the target build after reboot. |

The earlier session also mentioned an old `/cache/update-sheldon-diff-PS7702...to-PS7708...bin` installation record. That filename identifies an earlier update, not the PS7718 full OTA. Its reported byte counters must not be used as evidence of the new installation. The installed build PS7718.5828N / 0036609377412 is the direct confirmation of the new update.

## 10. Outcome and evidence limits

| Stage | Result |
|---|---|
| Initial condition | Stuck on account deregistration; unstable system services |
| Temporary root on PS7708.5501N | Successful |
| Root ADB daemon | Unavailable |
| Standard sideload route | Unsuccessful |
| Firmware download / transfer checksum | Matched |
| Offline system/vendor/boot reconstruction | Successful |
| Stock OTA block map and Recovery installation | Successful |
| Firmware upgrade without wiping userdata | Successful |
| Bootloader unlock / custom Recovery | Not required; not performed successfully |
| System services, Wi-Fi, Bluetooth, HDMI-CEC after OTA | Working during subsequent tests |
| Normal update service | Still unavailable before factory reset |
| Later reset / remote pairing | Reset completed; initial setup not completed |

The key result is the transition **PS7708.5501N → PS7718.5828N** on a locked AFTSS/sheldon. Temporary root provided access to prepare an official update using the existing recovery mechanism; stock Recovery, rather than a direct partition flasher, installed it. The original corruption's exact cause remains unconfirmed.

### Repository files

- `scripts/download_stock.py` — reconstructed exact-package downloader and size/hash checker.
- `scripts/unpack_stock.py` — reconstructed ZIP/Brotli/full transfer-list extractor.
- `scripts/diagnostics.sh` — read-only ADB diagnostics and post-recovery checks.
- `scripts/check_block_map.py` — read-only block-map shape/arithmetic validator.
- `scripts/recovery-notes.sh` — guarded preparation-only reconstruction; does not schedule an update or reboot.
- `images/before-recovery.png` — recreated illustration of the original stuck-screen photograph.
- `evidence/` — selected genuine diagnostic and OTA error log lines, not complete logs.

No Amazon firmware, proprietary partition images, exploit binaries, device serial, home network credentials, Amazon account data, or full device backups are included. The package source and MD5 were independently rechecked; The core OTA transfer, direct uncrypt invocation and Recovery scheduling commands are recorded from the earlier discussion. The downloadable helper scripts are newly assembled utilities, not a byte-for-byte export of the original interactive session or Python unpacking script, and have not been retested on the physical device. No claim is made for other models or builds.