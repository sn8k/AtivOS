# First Contact — Autonomy

Third experimental ATIV SmartPad milestone, validated December 11, 2026 on the reference Samsung XE700T1C, ELAN USB 04f3:0740 rev 0178 interface 1, Debian 13 / KDE Plasma Wayland. The First Contact v0.3.0 decoder and HID-15 activation sequence remain unchanged.

## Archived artifacts

The scripts are byte-identical to the distributed laboratory files (local Git blob hashes checked against the published repository). HID-20ter is the current supervisor; HID-20 and HID-20bis are historical experiments.

| File under tools/elan/ | SHA-256 |
|---|---|
| hid20-idle-activation.py | a494fe87fc600478861469bc138b10fc088384f6db75ad91ed131c65aa8d0eb4 |
| hid20bis-supervisor.py | 5b7dd79366b6e89ed45e88871020a72b84c26875545fd5afcbca61b3fc8e079d |
| hid20ter-supervisor.py | d9e41ab8ae5de03b7364b12cc5006f5baea306e49baae4eb4831e4b7d01ad9b1 |

The drop-in 20-autonomy.conf reproduces the systemd override used in HID-20quater; its actual installed bytes were not independently retrieved from the tablet.

## HID-20: activation without prior contact

After three seconds with no HID reports, the known four-request USB sequence was sent once, even though the initial protocol was unknown by passive observation. Test A after reconnect and test B without reconnect both returned all expected responses. Neither emitted any HID reports during the following 45 seconds. Three native reports confirmed the mode upon first contact in both trials. Repeating the sequence on an already native controller caused no observed failure in test B. This is limited evidence, not proof of unconditional idempotence.

## HID-20bis: lazy native confirmation

After successful USB acknowledgments the uinput device is created without waiting for touch reports. Native mode is not assumed to be confirmed until three concordant native reports arrive; they are then passed to the unchanged decoder. No timeout awaiting first contact. The two test sessions created the device in approximately five seconds after detection; initial idle interval before first-contact confirmation was 88 seconds. Physical reconnect worked without prior contact. Logs: 669 and 784 emitted frames, 320 and 310 two-contact frames; one waiting_for_anchor event per session. Checklist: seven passed, two not tested (KWin recognition specifically before initial and post-reconnect first contact).

## HID-20ter: proactive resume

Compare CLOCK_BOOTTIME (includes suspension) to CLOCK_MONOTONIC (excludes it). A rise of at least 0.5 s in their offset triggers cleanup and a fresh guarded activation on the same USB generation, without waiting for a mouse report. The offset is sampled around the HID polling loop, during quiet detection and around the activation sequence. No forced USB reset or system-sleep hook. Existing in-place recovery budget: three recoveries per 300 seconds, at least 15 seconds apart, CLOCK_BOOTTIME. The quiet window is three seconds without reports, with a 30-second timeout; silence is not proof of no physical contact. All four expected USB responses are required. No forwarding before three native reports.

Two S3 cycles confirmed by the tester, one before first contact and another after use. Offset increments 25.919 s and 33.200 s; USB address 001/013 remained unchanged. Virtual touchpad recreated approximately 6 s and 23 s after wake detection. The second quiet-window wait lasted about 22 s; its cause is unknown. Subsequent gestures worked. libinput listed the virtual touchpad before contact, 86 x 50 mm, pointer and gesture capabilities. The physical geometry is still provisional and the libinput output reflects the configured virtual geometry, not an independent hardware measurement.

HID-20ter: 10/10 checks passed, including physical reconnect and clean shutdown (tester report; the supplied excerpt shows the two resume cycles, not a separate hotplug trace).

## HID-20quater: service deployment

7/7 checks passed on the reference hardware: start using HID-20ter, touchpad available without intervention, physical reconnect, S3 resume, complete reboot, boot availability before first contact, gestures and clicks.

Total: 61 successful checks across seven functional checklists (11+8+10+8+7+10+7); two not tested in HID-20bis are excluded. HID-15, HID-19 and HID-20 A/B are additional validations. All physical tests are tester-reported; no claim of independent reproduction or production readiness.

## Upgrade from Awakening

Follow [Awakening installation](awakening.md) first if not already installed. Use a trusted checkout, matching hardware and alternate input/recovery access. Stop manual prototypes first. From tools/elan/ as root:

```sh
systemctl stop ativ-smartpad.service
install -o root -g root -m 0644 hid20ter-supervisor.py /opt/ativ-smartpad/
install -d -o root -g root -m 0755 /etc/systemd/system/ativ-smartpad.service.d
install -o root -g root -m 0644 20-autonomy.conf /etc/systemd/system/ativ-smartpad.service.d/
systemctl daemon-reload
systemd-analyze verify ativ-smartpad.service
systemctl start ativ-smartpad.service
systemctl cat ativ-smartpad.service
journalctl -fu ativ-smartpad.service
```

The override clears ExecStart before supplying the new command. Other protections and the original HID-17 installation remain intact. If desired and not already enabled, use systemctl enable ativ-smartpad.service after validation.

Rollback to Awakening (as root):

```sh
systemctl stop ativ-smartpad.service
rm /etc/systemd/system/ativ-smartpad.service.d/20-autonomy.conf
systemctl daemon-reload
systemctl start ativ-smartpad.service
```

The old supervisor is preserved. For complete uninstallation, remove this drop-in and the installed hid20ter-supervisor.py before following the Awakening removal procedure. Avoid removing unrelated drop-ins.

## Remaining limits

Long-duration stability, suspend during USB transactions, same-generation HID stream failure and short/missed suspend events remain unverified. A quiet-window timeout or fatal protocol failure may stop the service; Restart=no is retained. The second resume's longer quiet wait is unresolved. The service being active is not equivalent to confirmed native input. Root execution remains necessary for this prototype. No new USB requests, firmware writes, kernel changes or broader hardware support were introduced.

Next: exact sensor geometry (HID-21), additional contacts, decoder accuracy, power and CPU cost, kernel port. See the [control center proposal](control-center.md) for a future separate GUI.
