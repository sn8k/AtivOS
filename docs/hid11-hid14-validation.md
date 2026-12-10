# First Contact — SmartPad v0.3.0 (HID-10 to HID-14)

Hardware: Samsung XE700T1C, ELAN USB 04f3:0740 rev 0178. Debian 13, KDE Plasma Wayland, libinput 1.28.1. Validated 2026-12-10.

## Protocol additions

HID-10 supports the hypothesis that report 81 byte 2 is a contact mask (00/01/02/03); report 82 byte 4 distinguishes contacts (31/51), including an absolute anchor on arrival of the second finger. Report 83 supplies signed displacement pairs in the same approximate units as absolute coordinates. Reconstruct each contact separately; no invented anchor when one is missing. Physical surface measured 86 x 50 mm. Observed bounds 0..2659 / 0..1399, provisional resolution 31 / 28 units/mm.

## Validated reference

hid11-smartpad-v03.py (original file, not yet integrated into a service):
SHA-256: 6aa8c3b27a394bb2ddac6cdb43dce73cc5a87acd82ad0cc56c34c42543457ff7
Git blob: 234b5f4e137a9faf941d6983563d8aad19dae50b

Offline replay rerun: HID-06bis 8325 reports, 8230 emitted frames, 1 clipped contact frame; HID-10 4910 reports, 4890 frames, 2 large reanchors (187,-9 and 203,-16). Invariants passed, not a proof of gesture accuracy.

HID-11 real hardware: 11/11 passed (KDE recognition, pointer, physical left/right click, single-finger and thumb/index drag, vertical/horizontal scroll, pinch, tap, double-tap drag). Linux MT type B, two slots, tracking IDs, BTN_TOUCH, BTN_TOOL_FINGER/DOUBLETAP, BTN_LEFT, INPUT_PROP_POINTER and BUTTONPAD. Virtual device 04f3:0740, 86x50 mm, pointer gesture.

HID-12: after reported scroll failure, process and virtual event device remained present; evtest showed both slots updating and releasing. Some coordinates reached zero; clipping and edge behavior remain to investigate.

HID-13: independent libinput debug-events context (forced twofinger, DWT/DWTP disabled) recognized vertical and horizontal scroll and native pinch (scale 0.75 to 1.36), two explicit edge palm detections. Ctrl+C device removed refers to teardown of the debug context, not removal from the system.

HID-14: KWin DBus GetAll returned enabled=true, touchpad=true, gestureSupport=true, scrollEdge=true, scrollTwoFinger=false, tapToClick=true. User confirmed they had selected edge scrolling expecting both methods to coexist. Restoring two-finger scroll in KDE restored scrolling without restarting the bridge. Root cause of this incident was mutually exclusive scroll settings, not a demonstrated bridge failure.

## Remaining work

Keep exact v0.3 as reference; duration, simultaneous contact placement, edge clipping, palm rejection, keyboard association and suspend/hotplug still require testing. Next: separate guarded USB activation utility, then lifecycle supervisor and service only after hardware validation. No upstream submission or production-ready claim. No personal logs published.
