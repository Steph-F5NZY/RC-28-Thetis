# RC-28 for Thetis

Control [Thetis](https://github.com/ramdor/Thetis) with the Icom RC-28 USB remote encoder, on Windows.
By **F5NZY**. · [Français plus bas](#rc-28-pour-thetis)

## Features
- VFO tuning, adjustable sensitivity and tuning steps (1 Hz to 10 kHz)
- F-1 / F-2 keys with a choice of functions (short and long press)
- TRANSMIT from the RC-28 or from the screen, limited to 3 minutes
- English and French

## Requirements
64-bit Windows, an Icom RC-28, and Thetis with its TCP/IP CAT server running.

## Installing
1. Download `RC-28_Thetis_..._Setup.exe` from **Releases**.
2. The installer is not signed: Windows may show a warning ("More info", then "Run anyway").
3. In Thetis: **Setup > Serial/Network/Midi CAT > Network**, tick **TCP/IP CAT Server Running**. Enter the address and port shown there in the application's Options (defaults: 127.0.0.1 and 13013). Dashes instead of the frequency mean Thetis is not reached: check them.
4. Close RS-BA1, plug in the RC-28, start Thetis, then RC-28 for Thetis.

Details: [README-EN.txt](README-EN.txt).

## Warning
This program can put your transmitter on air. Test it first at minimum power into a dummy load.
If the computer or the program freezes while transmitting, return to receive from Thetis.

## Building from source
See [build.sh](build.sh) (built on Linux with Cython, MinGW-w64 and NSIS).

## Licence
Copyright (C) 2026 Steph Collas (F5NZY). GNU GPL version 3 only, see [LICENSE.txt](LICENSE.txt),
with additional terms in [NOTICE.txt](NOTICE.txt). No warranty.

Independent project, not affiliated with or endorsed by Icom Inc. "Icom" and "RC-28" are names of Icom Inc.

---

# RC-28 pour Thetis

Pilotez [Thetis](https://github.com/ramdor/Thetis) avec le boîtier USB RC-28 d'Icom, sous Windows.
Par **F5NZY**.

## Fonctions
- Accord du VFO, sensibilité et pas réglables (1 Hz à 10 kHz)
- Touches F-1 / F-2 au choix (appui court et long)
- TRANSMIT au RC-28 ou à l'écran, limité à 3 minutes
- Français et anglais

## Il vous faut
Windows 64 bits, un RC-28 d'Icom et Thetis avec son serveur CAT TCP/IP en marche.

## Installation
1. Téléchargez `RC-28_Thetis_..._Setup.exe` dans **Releases**.
2. L'installeur n'est pas signé : Windows peut afficher un avertissement (« Informations complémentaires », puis « Exécuter quand même »).
3. Dans Thetis : **Setup > Serial/Network/Midi CAT > Network**, cochez **TCP/IP CAT Server Running**. Reportez dans les Options de l'application l'adresse et le port affichés à cet endroit (valeurs d'origine : 127.0.0.1 et 13013). Des tirets à la place de la fréquence signifient que Thetis n'est pas joint : vérifiez-les.
4. Fermez RS-BA1, branchez le RC-28, lancez Thetis, puis RC-28 pour Thetis.

Détails : [LISEZMOI.txt](LISEZMOI.txt).

## Attention
Ce programme peut faire passer votre émetteur en émission. Essayez-le d'abord à puissance minimale sur charge fictive.
Si l'ordinateur ou le programme se bloque pendant une émission, repassez en réception depuis Thetis.

## Licence
Copyright (C) 2026 Steph Collas (F5NZY). GNU GPL version 3, voir [LICENSE.txt](LICENSE.txt),
avec les conditions supplémentaires de [NOTICE.txt](NOTICE.txt). Aucune garantie.

Projet indépendant, ni affilié à Icom Inc. ni approuvé par elle.
