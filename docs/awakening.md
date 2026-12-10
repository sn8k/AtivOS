# First Contact — Awakening

Second experimental milestone of ATIV SmartPad, validated on the reference Samsung XE700T1C, ELAN USB 04f3:0740 rev 0178 interface 1, Debian 13 / KDE Plasma Wayland, December 10, 2026.

The multitouch decoder remains the original **ATIV SmartPad v0.3.0 — First Contact**. Awakening adds the activation and lifecycle layers; it is not a new decoder version or a kernel driver.

## Validated components

All files below are preserved byte-for-byte from the distributed test artifacts; SHA-256 values were computed on those artifacts and Git blob identifiers verified against the repository. The hardware results are reported by the tester, not independently reproduced on another machine.

| File (in tools/elan/) | SHA-256 |
|---|---|
| hid11-smartpad-v03.py | 6aa8c3b27a394bb2ddac6cdb43dce73cc5a87acd82ad0cc56c34c42543457ff7 |
| hid15-activate.py | 88c7f33871d9ae09969001d4311c4b076358d8b1882258c3309ee320a2e21267 |
| hid16-supervisor.py | d95bd985bed8ad652be287977629b8dd491728c267c5a76451cc51be134a12db |
| hid17-supervisor.py | d8e930cb2d5fb50aee14c33460eb4dd0f2691a05f02eae42552b4c3d51804401 |
| ativ-smartpad.service | 7bcebac9dd6eb7cfea58e3d721574680e18e35600f0d6949329c926cb1a312ef |

HID-16 is an archived intermediate baseline, superseded for normal use by HID-17. Do not run both supervisors.

## HID-15: guarded USB activation

Two tests with native mode already active skipped all USB control transfers. After physical reconnect, the USB device number changed from 009 to 011; three mouse reports confirmed compatibility mode.

Successful activation (hexadecimal numeric request fields and response bytes):

| bmRequestType | bRequest | wValue | wIndex | Response |
|---|---|---|---|---|
| C1 | 06 | 0000 | 0000 | 3c 03 00 |
| C1 | 08 | 0000 | 0000 | 01 |
| C1 | 04 | 0700 | 0100 | 01 |
| C1 | 07 | 0000 | 0000 | 01 |

Three native reports then confirmed the transition. No virtual input device is created by HID-15. It verifies exact device identity, character device numbers and responses. No firmware flash, driver detach or forced USB reset.

## HID-16: hotplug

8/8 functional checks passed. Three sessions: initial native mode, two physical disconnect/reconnect cycles returning to mouse mode. USB device numbers 011, 013, 015. Two successful activations. Supervisor continued running and recreated the virtual touchpad. Clean Ctrl+C shutdown.

Emitted frames: 616, 922, 350 (total 1888); two-contact frames: 215, 426, 247 (total 888). Observed absolute reanchor residuals (-4,-2) and (0,1) units. One waiting_for_anchor event in second session; no functional failure reported.

## HID-17 / HID-17bis: S3

HID-16 initially stopped safely after a deep suspend/resume because report 01 appeared without physical reconnect. Kernel journal confirmed S3 and reset of the same low-speed ELAN USB device number 15, with no change in its enumerated address. This is distinct from hotplug.

HID-17 closes the bridge and hidraw fd on mode loss, releases contacts, reopens and rechecks the exact hardware, requires three concordant reports and reactivates only on confirmed mouse mode with --activate. Recovery budget: at most three in-place recoveries per 300 seconds, at least 15 seconds apart, using CLOCK_BOOTTIME. Exceeding the limits stops the process. Incorrect acknowledgments or failed confirmation stop the attempt; no forced resets. Physical reconnect remains supported.

HID-17bis: 10/10 checks passed, including two S3 cycles, retained supervisor, mode detection and reactivation without undocking, restored KDE touchpad, pointer, scroll, pinch, clicks and tap.

## HID-18 / HID-19: systemd

HID-18: 8/8 checks passed: start, KDE recognition, gestures, SSH independence, hotplug, S3, stop, restart.

HID-19: initially disabled service did not start at boot; the tester diagnosed the inactive state and enabled it. Automatic startup subsequently confirmed by the tester. Startup of the process is distinct from readiness of the virtual touchpad.

## Experimental installation

Only on matching hardware, with an alternate input method and a recovery shell available. Python 3, Linux hidraw/usbfs/uinput and systemd required. No third-party Python packages. Review code before root execution; do not overwrite an existing installation without backing it up. Stop existing prototypes first. From tools/elan/ in a trusted checkout, as root:

```sh
install -d -o root -g root -m 0755 /opt/ativ-smartpad
install -o root -g root -m 0644 hid11-smartpad-v03.py hid15-activate.py hid17-supervisor.py /opt/ativ-smartpad/
install -o root -g root -m 0644 ativ-smartpad.service /etc/systemd/system/
systemctl daemon-reload
systemd-analyze verify ativ-smartpad.service
systemctl start ativ-smartpad.service
journalctl -fu ativ-smartpad.service
```

Move a finger when needed for mode detection, then remove fingers during activation and synchronization; confirm native reports with another movement within 30 seconds. Once working, enable automatic startup:

```sh
systemctl enable ativ-smartpad.service
systemctl is-enabled ativ-smartpad.service
systemctl is-active ativ-smartpad.service
journalctl -u ativ-smartpad.service -b --no-pager
```

Ctrl+C in journalctl stops the log viewer, not the service. Stop the service before manual HID-15 or foreground supervisor tests; the activation lock is shared.

To disable and remove only the installed files (as root):

```sh
systemctl disable --now ativ-smartpad.service
rm /etc/systemd/system/ativ-smartpad.service
systemctl daemon-reload
rm /opt/ativ-smartpad/hid11-smartpad-v03.py /opt/ativ-smartpad/hid15-activate.py /opt/ativ-smartpad/hid17-supervisor.py
rmdir /opt/ativ-smartpad
```

Stopping the bridge removes the virtual touchpad; it does not explicitly restore mouse mode on the physical controller. Physical reconnection has been observed to restore mouse mode. The service has Restart=no, ProtectSystem=strict, ProtectHome=yes, NoNewPrivileges=yes, PrivateTmp=yes and a writable /run/lock. It still runs as root with access to device nodes; this is not a complete security audit.

## Status and limits

37/37 checks passed across the HID-11, HID-16, HID-17bis and HID-18 checklists, plus HID-15 activation and HID-19 boot validation. See [First Contact validation](hid11-hid14-validation.md) for prior multitouch and KWin diagnosis.

The prototype is limited to tested hardware and two contacts. The service still needs a first movement to observe the mode; after issuing activation it stops if native confirmation does not arrive within 30 seconds. Idle alone does not establish mode. HID read failure without reenumeration can leave the supervisor waiting for a changed device. Long-duration reliability, exact sensor geometry, edge handling, keyboard association and three-finger support remain unverified. No automatic retries after fatal errors. No new USB requests tested in this milestone.

Next: HID-20, investigate activation without user movement via static analysis of the existing Windows driver; HID-21, exact sensor geometry; later multitouch refinement and kernel integration. The historical protocol document is not a substitute for checking the original captures. No Windows binaries or personal logs included. No license chosen yet.
