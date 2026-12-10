# Restauration matérielle et Linux

Synthèse publique des essais des 8–10 décembre 2026. Mesures sur un exemplaire XE700T1C-A01FR, non garanties sur toutes les révisions. Les réglages proposés et non testés sont identifiés.

## Inventaire

| Composant | Identification |
|---|---|
| BIOS | P06AAT.038.130219.dg (19/02/2013) |
| CPU | Intel i5-3317U, Ivy Bridge, 2c/4t, 1,70 GHz nominal, turbo 2,60 GHz |
| GPU | Intel HD Graphics 4000, 8086:0166, i915 |
| RAM / SSD | 4 Go (~3,7 Gio utilisables), mSATA 512 Go |
| Écran | eDP, 1920×1080 équivalents, KDE échelle 125 % lors des mesures |
| Batterie | AA-PLZN4NP, 7,5 V / 49 Wh nominal |
| Wi-Fi | Intel AC 7260, 8086:08b1, iwlwifi |
| Bluetooth | Intel 8087:07dc, btusb |
| Modem | Huawei MU733 12d1:1570, option, GSM/UMTS |
| Audio | Intel HDA, Realtek ALC269VC |
| Écran tactile | Atmel maXTouch 03eb:8411, hid_multitouch |
| Stylet | Wacom ISDv4 056a:00ec, wacom |
| Dock | SMSC hub 0424:2514, ELAN 04f3:0740 |
| Capteurs | STMicro 0483:91d1, ACPI ALS, IIO |
| Série | 2 × Silicon Labs CP210x 10c4:ea60, rôle non établi |

Debian 13 amd64, noyau 6.12.121+deb13-amd64, Plasma 6.3.6 Wayland, Mesa 25.0.7-2+deb13u1 au relevé initial. SSD : EFI ~976 Mio, ext4 ~472 Gio, swap disque 3,9 Gio. SMART PASSED lors du contrôle initial ; pas de test d'endurance.

## Batterie

Ancienne batterie hors service, 0 V mesurés déconnectée. Remplacement compatible installé et démarrage autonome confirmé. Jauge : capacité de conception 49,05 Wh, charge pleine déclarée 48 Wh (~97,86 % de santé déclarée). Pas de mesure indépendante de capacité. Ne pas injecter de tension dans l'ancien pack ni contourner le BMS.

## Correctifs et configuration observés

### Rétroéclairage

Le paramètre noyau acpi_backlight=video a restauré le réglage de luminosité (acpi_video0). Sauvegarder /etc/default/grub avant modification de GRUB_CMDLINE_LINUX_DEFAULT, conserver les autres paramètres, update-grub puis redémarrage. Retirer ce seul paramètre pour retour arrière.

### CP210x et Bluetooth

BRLTTY réclamait une interface CP210x (EBUSY). Après simulation apt, purge de brltty et redémarrage, les deux CP210x étaient liés au pilote. Ne pas supprimer un service d'accessibilité nécessaire ; préférer traiter le conflit de règles si BRLTTY est utilisé.

Bluetooth soft-blocked, corrigé avec rfkill unblock bluetooth puis bluetoothctl power on. Persistance observée après reboot ; appairage réel non validé à cette étape.

### Capteurs et rotation

iio-sensor-proxy, udev IIO et monitor-sensor : après rechargement et déclenchement ciblé des règles IIO, les propriétés iio-poll-als, iio-poll-accel, iio-buffer-accel et iio-buffer-compass sont apparues. Rotation automatique Plasma confirmée. Ne pas modifier Polkit pour contourner un refus D-Bus depuis SSH. Alignement stylet/tactile dans toutes les orientations à tester. Clavier virtuel Maliit installé, dessin au stylet testé ; précision boussole/gyro non validée.

### ZRAM

Configuration appliquée avec zram-tools dans /etc/default/zramswap :

```ini
ALGO=zstd
PERCENT=50
PRIORITY=100
```

Environ 1,9 Gio de ZRAM logique, priorité 100, swap SSD 3,9 Gio priorité -2 conservé. Sauvegarder l'ancienne configuration, vérifier zramctl et swapon --show après restart zramswap. Ne pas désactiver le swap sous pression mémoire ; ZRAM ne remplace pas un support d'hibernation persistant.

### Graphique et vidéo

glxinfo -B : direct rendering, accélération Ivy Bridge GT2, OpenGL 4.2, GLES 3.0, pas de llvmpipe dans ce relevé. LIBVA_DRIVER_NAME=i965 vainfo : i965 2.4.1, VA-API 1.22 ; décodage H.264, MPEG2, VC1 et JPEG annoncé, encodage H.264/MPEG2 annoncé. HEVC/VP9/AV1 non annoncés. L'annonce de capacités ne prouve pas l'usage effectif dans chaque application. Chrome a annoncé H.264 matériel, lecture à mesurer. Voir [CPU/Mesa](cpu-mesa.md).

## Veille et dock

Premier S3 : xHCI 0000:00:14.0 EBUSY (-16), repli s2idle. Désactiver temporairement le wakeup PCI de ce contrôleur (power/wakeup=disabled) a permis plusieurs essais S3. Cette intervention peut supprimer le réveil via ses périphériques ; bouton power disponible. Retour par power/wakeup=enabled. Vérifier identité du contrôleur avant toute action, sauvegarder les travaux, observer /sys/power/suspend_stats et journalctl -k -b. La règle udev persistante n'est pas confirmée installée.

Le dock ELAN est sur EHCI 00:1a.0, chemin observé 1-1.3.1, distinct du xHCI. Un second hub SMSC 0424:2514 existe sur xHCI ; ne pas créer une règle générale visant ce VID/PID seul. Parfois le hub dock revient sans son enfant ELAN après veille ou reboot. Si incident : relever lsusb -t, /proc/bus/input/devices, power/control/runtime_status/wakeup, journal noyau avant de débrancher. Cause non isolée. Ne pas confondre disparition USB et perte de mode natif du SmartPad. Voir [ELAN](elan-0740.md).

## Reste à valider

Autonomie réelle sur batterie, fiabilité des reprises, persistance du mode ELAN, mesures vidéo applicatives, Krita/Wine, Waydroid et ergonomie de verrouillage. Aucun déploiement automatique de correctif noyau ou de service turbo. Les données réseau locales, noms de compte, journaux privés et archives de conversation ont été exclus de cette synthèse.
