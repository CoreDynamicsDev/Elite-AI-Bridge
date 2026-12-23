ELITE AI BRIDGE 2.1.3 - INSTALLER SOURCE

This source package contains the 2.1.3 build: the 2.0 retro redesign, setup wizard,
guided tours, in-game overlay and the Supertonic local voice, the 2.0.1 fixes
(ELITE lamp at the main menu, old colony sites) and update notice, the 2.0.2 FLEET view
on the Commander page, the 2.0.3 changes (update check on every start, working voice
pitch, small-screen fixes on Setup > Status), the 2.0.4 changes (OLD SCHOOL AMBER
screen theme, startup sound, setup wizard waits for the opening animation) and the 2.0.5
changes (Mining and Engineering pages, docking and route plot fixes, launcher with a runtime
check) and the 2.0.6 changes (Trade landing pad and space station filters, holiday
decorations, ten screen colours) and the 2.0.7 changes (setup picks Python 3.12 or 3.13,
real turkey sound, earnings counter to 10 digits, contact and test pilot lines, setup log in the
support file) and the 2.0.8 changes (Patches page with supporter codes and 28 achievement
patches, journal folder finder, CRISP screen key, TURN AI OFF, holiday decorations off by
default, docking panel wait fix, controller CLEAR fix) and the 2.0.9 changes (Auto Launch and Dock
back out of maps and panels first and wait longer, Flight Deck BOOST key, key profile check
follows Elite's own log, game events still count when the PC clock is off, FSD charge ring
without a countdown, one AppData folder for every version) and the 2.1.0 changes (ANY SCREEN:
the command deck on a tablet, phone or second PC on the home network; colony place, body and
last-load amounts; trips left and pace by voice; Stop and Search callouts; DOCK KEY BOOSTS IN
switch; bigger tabs; route plot freeze fix; docking and Clear + Jump fixes for slow PCs; PC
specs in the support file) and the 2.1.1 changes (bigger, easier to read text on every page;
Colony NEXT STEP screen, DELIVER key and wrong-cargo warning; Any Screen colony and trade setups;
bHaptics TactSuit vest on the new Setup > DEVICES page; AUTO HONK; Debrief earnings per hour;
Kokoro voice engine with ten more voices and one-click install; Elite hotkey clash warning; the installer clears
the old version's program files before copying the new ones) and the 2.1.2 changes (backup market
data from Spansh, then from markets the Bridge has heard, when EDData and Ardent are down; the market
cache trims old prices; 2027 supporter badges; bigger text on the Trade page; Setup > Controls save
message; Debrief picks the right newest session) and the 2.1.3 changes (push to talk waits
for the key you set; the Colony page no longer freezes during the journal check; Clear + Jump
jumps in supercruise or with a freshly plotted route).
Python bytecode caches are not part of the release source.

COMPILE ON WINDOWS
1. Install Inno Setup 6 if it is not already installed.
2. Double-click BUILD_INSTALLER.bat.
3. Finished installer: Output\Elite_AI_Bridge_Setup_2.1.3.exe

TEST BEFORE UPLOAD
Install the generated EXE on a Windows user account that has never run the Bridge
and check:
- The setup wizard runs from the first screen to READY.
- The ship voice speaks (Setup > Status shows the voice as ready).
- The taskbar and shortcuts show the Elite AI Bridge icon.
- With an OpenAI key: paste it in the wizard, push to talk and get an answer.
- Upgrade (the installer clears old program files): with 2.1.1 installed, put any small file in
  %LOCALAPPDATA%\Programs\Elite AI Bridge\backend, run the new installer, and check the file is
  gone while your settings (Setup pages, colony sites, voice choice) are still there.

Do not replace the public release until the generated installer has passed that test.

SOURCE RUN
RUN_CURRENT_SOURCE.bat launches the same source the installer packages, using the
Bridge's own runtime. RUN_SPLASH_PREVIEW.bat plays the boot splash on its own.

SHORTCUTS
The Start menu and desktop shortcuts run START_HERE.bat, minimized. It checks that the
Bridge's runtime is there and starts frontend\main.py with the runtime's own pythonw.exe
(signed by the Python Software Foundation), or opens the repair window if the runtime is
missing. "Repair Elite AI Bridge" in the Start menu runs the full check and rebuild.
There is no launcher program of our own.
