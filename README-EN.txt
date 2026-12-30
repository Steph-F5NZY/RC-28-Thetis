RC-28 for Thetis v0.15
======================

The Icom RC-28 controls Thetis on this PC.

Setting up Thetis (once)
  1. Open Thetis, then Setup.
  2. Choose the "Serial/Network/Midi CAT" tab, then the "Network" sub-tab.
  3. Find the "TCP/IP CAT Server" box.
  4. Note the address and port shown (often 127.0.0.1:13013).
  5. Tick "TCP/IP CAT Server Running".
  6. Click Apply, then OK.

Setting up RC-28 for Thetis
  Options (wheel, top right), Thetis box: "Address" and "TCP CAT port".
  Enter exactly those shown by Thetis (step 4).
  The application's default values are 127.0.0.1 and 13013.

  Dashes instead of the frequency? The application cannot reach Thetis: check
  that "TCP/IP CAT Server Running" is ticked, then that the address and port
  are the same on both sides.

Before starting
  1. Close RS-BA1 (otherwise both programs respond to the RC-28).
  2. Plug in the RC-28.
  3. Start Thetis, then "RC-28 for Thetis" from the desktop.

Checking
  The RC-28 LINK lamp should light. Turn the VFO: the frequency should change
  in Thetis.

If LINK stays off
  - Check that "TCP/IP CAT Server Running" is still ticked.
  - Check that both ports are the same.
  - Close and restart RC-28 for Thetis.

Language
  Chosen during installation; can be changed later in Options (Language).

Controls (default)
  VFO       tunes the selected VFO
  F1        short press: TS Function (10 Hz or the chosen step); long press: SPLIT
  F2        short press: VFO A / B; long press (0.6 s): APF
  TRANSMIT  transmits while held down (or "Push to toggle"), 3 minutes at most;
            same limit for TUNE
  Lamps     F1 / F2: a function with "LED" ticked is active; LINK: Thetis reached

On-screen TRANSMIT button: same setting and same limit as the RC-28 key; its
lamp turns red on transmit.

Window: the drawn VFO follows the RC-28 one; F-1 / F-2 light up orange when
their first function (short press) is active.

Options, laid out as Icom does
  Dial Sensitivity: from 500 Hz (Low) to 5 kHz (High) per turn at the 10 Hz step.
  Auto TS: speeds up when you turn fast (Low x2; High x5, but x2 from a 5 kHz step).
  F-1 / F-2: function on short (Push) and long (Hold down) press.
  TS Function step: 1 Hz to 10 kHz; TS Up / Down skip the steps unticked under
  "Steps to use". At 1 Hz, Auto TS does not speed up.
  NOTCH (NOTCH1) controls the Thetis automatic notch (ANF).
  0 Beat: in Thetis, AVG must be on for the panadapter.

Warning: if the computer or the program freezes while transmitting, return to
receive from Thetis.

Uninstalling: Windows Settings, Apps, RC-28 for Thetis.

Licence
  GNU GPL version 3, (C) 2026 Steph Collas (F5NZY): see NOTICE.txt and
  LICENSE.txt. The source code is in source\source.zip.
  Independent application, not affiliated with Icom.
