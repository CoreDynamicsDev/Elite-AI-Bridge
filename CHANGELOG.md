# Changelog

## 2.1.3 - 2026-12-23

Last update of 2026.

### Fixed
- Push to talk on the keyboard only worked with the default Ctrl+Alt+Shift+V. The release
  watcher waited for the V key, so with any other key recording stopped after 40 ms and nothing
  was sent. It now waits for the key actually set on Setup > Controls. Setup > Status and Voice
  show the real key instead of a fixed Ctrl+Alt+Shift+V.
- The Colony page could freeze for 3 to 6 seconds: the journal scan for construction sites held
  its lock across every journal file while the page waited. The lock is now taken one file at a
  time, after the file is read. Same fix for the Commander page's fleet, deliveries and rings.
- Clear + Jump away from a station went to supercruise even with a freshly plotted route, and
  did nothing when already in supercruise. It now jumps when in supercruise, or when the route
  was plotted after the last drop from supercruise; a route left over from before the drop
  still means supercruise.

## 2.1.2 - 2026-12-22

### New
- Backup market data. Ardent and EDData (the two market services the Bridge used) went down on
  2026-12-20. When they don't answer, every market search (Find Routes ANY and named items,
  Colony FIND SUPPLY and NEXT STEP, mining sell prices, the AI's market searches) now asks
  Spansh, with its owner's permission. A 6 second check of Ardent and EDData is remembered for
  5 minutes so searches don't wait on their timeouts.
- Last resort: when every online service is down, searches answer from the markets the Bridge
  has heard on EDDN while running. Star positions of populated systems are kept from EDDN jump
  messages and Spansh answers so distances can be worked out.
- The Trade and Colony status lines say where the prices came from (Spansh, or markets the
  Bridge heard).
- 2027 supporter badge: a code given in 2027 adds the 2027 badge; BRONZE, SILVER, GOLD and
  PLATINUM count the total of all years; every code is kept.
- Trade page: the route card text fills the card (on 1366 x 768 the PER TON, LASTS and LEGAL
  boxes drop out so it fits), THIS MARKET, TRADE LEDGER and EARNINGS fill their boxes, and the
  search hints are bigger and brighter.

### Fixed
- The EDDN market cache kept every market ever heard and was never trimmed (536 MB on one test
  PC). Prices older than 30 days are removed a minute after start and every 6 hours, and the
  file is compacted.
- Setup > Controls: after a key is set the line says SAVED with the key; the note about Windows
  letting one program own a key only shows when a row is KEY BLOCKED.
- Debrief: old style journal names (Journal.YYMMDDHHMMSS) were sorted as text and could be taken
  as the newest session. Sessions are now ordered by the date in the name.
- Named route searches write a line to the command log.

### Lab only (not shown in installed copies)
- eddb2 market key on Setup > Status and a market source picker on the Trade page, for testing.

## 2.1.1 - 2026-12-20

### New
- Easier to read: bigger text on every page with a minimum text size, so a 1080p or smaller
  screen is readable from your seat. Lists fill their panels, Navigation and Missions got tabs,
  Combat keeps own ship, support and session on one plate, the header and identity strip are
  slimmer, and Any Screen text is bigger too.
- Colony NEXT STEP screen: what to buy, how much and where, with NEXT ITEM and NEXT STOP. It
  picks a station your ship can land at with enough stock for one load, and docking at a listed
  station picks it. NEXT ITEM shows the SHOPPING LIST, NEXT STOP shows WHERE TO BUY.
- Colony DELIVER key: hands the whole hold to the construction site and waits for the game to
  confirm it.
- Colony voice: WRONG CARGO once when cargo the site doesn't need comes aboard.
- Any Screen: Colony page (NEXT STEP, shopping list, where to buy, tap a row to pick it), Trade
  setup (FIND BEST, best trades, market here), ready-made setups (Flying, Colony, Trade, Combat,
  Route), scrolling on phones upright and sideways, and a LINK light that reconnects on its own
  and works as a refresh key.
- bHaptics TactSuit vests on the new Setup > DEVICES page (off by default): boost ring, FSD
  charge and jump, supercruise, glide hum, Auto Launch jolt and pad hum, hits, shields,
  interdiction, and GAME SOUND that follows the game's own audio (left and right), with
  STRENGTH and SOUND SENSITIVITY. Other bHaptics gear copies the vest (untested). Shows whether
  bHaptics Player is running.
- AUTO HONK (Setup > Automation, off by default): after a jump, when it's safe, the Bridge
  switches to Analysis mode, picks the fire group and trigger you set, holds the Discovery
  Scanner and puts everything back. NEW only scans systems you haven't visited. If no scan
  happens it says so and pauses until you change the group or trigger.
- Debrief: EARNED PER HOUR first, NET PER HOUR, COLONY DELIVERIES (construction sites pay
  without a journal line; the Bridge works it out from your balance) and HAULED PER HOUR.
- Kokoro voice engine with ten more voices: HEART, BELLA, SARAH, NICOLE, EMMA, MICHAEL, FENRIR,
  PUCK, GEORGE and FABLE (American and British, women and men). Picking KOKORO installs what it needs and
  downloads the voice files once, with a progress bar. Voice models now come from the Elite AI
  Bridge Voices mirror on GitHub first.
- Callouts: a warning before the first automatic boost of a series on Talkative, "jump didn't
  start" when a jump doesn't begin, and Trade BUY / SELL plots name the station.
- Setup > Controls flags a Bridge shortcut key that Elite also uses (ELITE USES IT).

### Fixed
- Checking whether Elite is running no longer holds up the main loop (slow PCs saw gaps in live
  data).
- The AI no longer says hardpoints are out while you're in supercruise.
- A hull-only repair now sets the hull back to 100% (only REPAIR ALL did before).
- Colony ships show and are spoken as "Colonisation Ship <name>" instead of Elite's raw key.
- Jump countdown was one off.
- Push to talk: speech is sent as English, and a silent or accidental press no longer reaches
  the AI.
- Support files show the supporter code status.

### Changed
- The installer clears the old version's program files before copying the new ones, so removed
  files don't linger. Settings, logs, voices and the runtime are kept.
- Unused code removed.

## 2.1.0 - 2026-12-12

### New
- ANY SCREEN (new Setup tab): the command deck on a tablet, phone, laptop or second PC on your
  home network, in its web browser. Pair once with a 6-digit code or QR code (the code changes
  every 5 minutes and after each pairing; 5 wrong codes block a device for 10 minutes). Five
  layouts (SIMPLE, SPLIT, COMMAND, GRID, FULL DECK) in landscape and portrait, EDIT LAYOUT, and
  screen effects FULL, LOW or OFF, saved on the PC for each device. Off until turned on; devices
  can only press flight, navigation and combat keys. Presses show in commands.log as NET REMOTE
  KEY. QR codes are drawn with qrcode-generator 1.4.4 (MIT, in THIRD_PARTY_NOTICES.md).
- Colony NEXT RUN: the kind of place (SURFACE PORT, ORBITAL SITE, FLEET CARRIER and so on), the
  body it's on, latitude and longitude for surface places, and the distance from the star. The
  body comes from the journal, or from EDSM's station list (first 8 systems, once per session).
  WHERE TO BUY marks SURFACE and CARRIER stations.
- Colony last load: when the last load of an item is smaller than the hold, NEXT RUN shows
  LAST LOAD // NOT A FULL HOLD, BUY n T AT the station, n OF m T aboard and any EXTRA, and the
  ship voice says how much to buy when you dock at a WHERE TO BUY station.
- Colony delivery callouts: the item delivered first (loads left, last short load or done),
  then the whole site, using the same count as the LOADS line. On Talkative, a pace line on the
  first delivery with enough data, then every 5th delivery or once an hour.
- Stop and Search (game 4.5): a cargo or crime scan with stolen goods aboard is a warning on
  every voice level; a passed police scan is called out. Both go in the event log.
- Setup > Automation > DOCKING: DOCK KEY BOOSTS IN. Off makes the Dock key only request docking
  (no boost, no throttle change).
- Colony deck: CLEAR + JUMP key next to LAUNCH. Setup > Voice & AI: OPENAI BILLING key.
- Support files start with a PC section: Windows, CPU, RAM, GPU, journal and Bridge drive type
  (SSD or hard drive) with free space, screen size and scaling.

### Fixed
- Route plots could freeze every deck key until the plot ended (the Windows clipboard call ran
  on the main loop). The clipboard step now runs on its own thread; past 3 s the plot stops with
  ROUTE NOT PLOTTED and a clear message.
- "Where are we headed?" was asked with a destination already picked in the Nav panel. It now
  checks Status.json's Destination and waits 20 s after the undock.
- Docking could cancel its own granted request when Elite's files arrived late; the sweep reads
  replies straight from the journal and never presses Select again once Elite has answered.
- Clear + Jump gave up too soon when the FSD charge, supercruise or landing gear showed late; it
  now watches up to 10 s more before failing.
- The deck-key queue always reschedules itself after an unexpected error.

### Changed
- Bigger tabs with readable text on Commander (ODD STATS, FLEET, DELIVERY, DEBRIEF), Flight Deck
  (EVENT LOG, CARGO HOLD, LOADOUT) and Combat > Bounty Hunting.
- Long construction site names wrap onto two lines.
- commands.log: REQUEST lines say where a press came from (deck key, Any Screen, hotkey, HOTAS,
  voice or AI), plus IGNORED, DEPARTURE HOLD, MAIN LOOP SLOW / STALLED and COMMAND QUEUE lines.
- New keyboard sound in the startup animation.

## 2.0.9 - 2026-12-06

### New
- Flight Deck: in space the station services keys become one wide BOOST key (your Elite boost
  key). In supercruise the same key is Supercruise Overcharge. Docked, they stay REFUEL, REPAIR,
  REARM.
- Navigation deck keys in the same order as the Flight Deck: DOCK, LAUNCH, CLEAR + JUMP.

### Fixed
- Auto Launch and Dock back out of the galaxy and system maps, side panels and station services
  first (up to three presses of Back) instead of stopping.
- Auto Launch waits up to 120 s for the game to confirm the undock (slow pad lifts were reported
  as failures although the ship launched).
- Dock waits up to 8 s for the left panel, and closes it again if the dock stops. Clear + Jump
  waits up to 8 s for the hardpoints or cargo scoop to close.
- After-dock automation (refuel, repair, rearm) and everything else that reacts to game events
  keeps working when the PC clock is off by up to 2 minutes.
- ELITE KEY PROFILE: Elite's own BindingLoadingErrors.log decides which devices are missing once
  the running Elite has written it. Before that the Bridge's own controller check only shows a
  WAITING row, with no Master Caution or voice.
- Target Power Plant works with only Cycle Next Subsystem bound.
- Starting the Bridge a second time brings the running one to the front again.
- No new "Elite AI Bridge vX.Y.Z" folder in AppData\Local for every version (one folder,
  AppData\Local\EliteAIBridge\Elite AI Bridge).
- A slow or empty process check no longer counts as Elite closed (three misses in a row), and a
  half-written Status.json keeps the status file connected while it retries.

### Changed
- The FSD charge ring no longer counts 5 to 1 (Elite gives no countdown, so it drifted). It
  sweeps and reads FSD CHARGING until the jump.
- commands.log: a stop because Elite lost focus names the program that was in front (file name
  only), and every ELITE DATA change is logged with what the Bridge saw.

## 2.0.8 - 2026-11-28

### New
- Commander > PATCHES: a board of patches you earn. Supporter patches (SUPPORTER, BRONZE, SILVER,
  GOLD, PLATINUM and TEST PILOT) come from a supporter code; 28 hexagon achievement patches come
  from flying with the Bridge (flight hours, dockings, jumps, missions, mining, trade, colonies,
  scooping, neutron boosts, bounties, exploration and more, two of them secret). Counted on this
  PC from 2.0.8 on, live events only. WELCOME ABOARD is free on the first start. SET ACTIVE puts
  any earned patch on the header; NO PATCH clears it. A PATCH EARNED notice, with a sound and the
  ship voice on Balanced and Talkative (Setup > Automation > PATCH EARNED).
- Supporter codes: paste the code from your thank-you email in Commander > PATCHES >
  SUPPORTER CODE (or Setup > Status). Checked on your PC with a signature; nothing is sent.
- MISSIONS page (Activities): status lights, every active mission soonest first with time
  left, what it needs, where and how far, and the reward; this session's done, failed and
  abandoned missions. Ship voice at 30 minutes left and when you can hand one in where you
  docked (Setup > Automation > MISSION WARNINGS). PLOT: MISSION and SOONEST keys.
- Module column grouped: FLIGHT DECK, NAVIGATION, ACTIVITIES (COMBAT, BOUNTIES, TRADE, MISSIONS,
  MINING, COLONY), COMMANDER (RECORDS, ENGINEERING, PATCHES), SETUP.
- Setup > Status: WHAT'S NEW reading panel for update notes, WEBSITE key, FIND FOLDER when the
  Elite journals can't be found, ELITE KEY PROFILE row when Elite switched to another key
  profile because a controller is off (also Master Caution and one spoken warning).
- Setup > Display: CRISP key (STATIC and SCREEN FX to 0). Setup > Voice & AI: TURN AI OFF
  (press twice).
- Halloween: skulls, jack-o'-lanterns, bats and a ghost fall instead of leaves.

### Fixed
- Elite journals in a moved Saved Games folder (another drive or OneDrive) are found.
- Key check: one check at a time, none within 4 seconds; a held Enter in the wizard no longer
  sends dozens. Plain messages for no credit, a bad key and too many requests.
- Ship's voice download: only the files the voice needs, one at a time with retries; resumes on
  Repair. If huggingface.co is blocked, setup says so and suggests another network.
- Auto Dock: waits up to 3.5 s for the left panel (Elite's status file can arrive late) and no
  longer closes it with a second tap.
- Setup > Controls: CLEAR on a controller row (push to talk too) stays cleared after a restart.
- Header hover labels (the patch, the lamps) draw over the pages instead of under them.

### Changed
- Holidays are OFF by default. Anyone who picked ON or a holiday keeps it.
- Setup wizard: push to talk line explains SET BUTTON and the keyboard key; the controls screen
  points to CRISP.
- Setup > Controls: COPY SUGGESTION replaced by step-by-step how-to using Elite's own names.

## 2.0.7 - 2026-11-15

### Fixed
- First-time setup picks Python 3.12, then 3.13, for the private runtime; never 3.14 or newer
  (pygame 2.6.1 has no 3.14 build, so setup failed). Only 3.14 present: setup installs 3.12.
- Trade > MY RUN EARNINGS counters have 10 drums (up to 9,999,999,999 CR); 8 cut off big trips.
- Colonization WHERE TO BUY now uses the Trade LANDING PAD and STATIONS filters and counts what
  it hid (listed for 2.0.6 but missing from that build).

### Changed
- Setup > Status: EMAIL US key (bugs, ideas, test pilots); setup wizard last screen email line.
- MAKE SUPPORT FILE includes logs/runtime_setup.log.
- Turkey gobble is a real public domain recording ("Turkey Gobble" by bod, SoundBible.com);
  make_decor_sounds.py no longer generates it.
- EMERALD screen colour is a deeper green. Setup > Display STATIC and SCREEN FX sliders side by side.

## 2.0.6 - 2026-11-06

### New
- Trade search filters on the FIND A ROUTE deck: LANDING PAD (MY SHIP, LARGE, MEDIUM, ANY)
  and STATIONS (ALL, SPACE ONLY). Saved, and used by every route search; Colonization's
  WHERE TO BUY list uses them too and says how many stations it hid.
- Holidays: seasonal decorations through the year, on by default and following the date
  (New Year, Valentine's Day, Lunar New Year, St. Patrick's Day, Easter, Halloween, Autumn,
  Christmas). Each brings a screen colour, edge decorations, a falling layer that fades in
  and out at the window edges, and its own click sound. Decoration only: no game reactions,
  not on the in-game overlay, paused while minimized. Setup > Display > HOLIDAYS: ON, OFF or
  one holiday.
- Ten screen colours in Setup > Display > THEME (Green, Old School Amber, Copper, Gold,
  Emerald, Jade, Sky Blue, Ice Blue, Purple, Rose). Picking a colour turns holidays off.
- THEME and HOLIDAYS use a new list picker (arrows, or click for a drop-down list).

## 2.0.5 - 2026-11-01

### New
- MINING page (between COMMANDER and SETUP): a verdict on every prospected rock (MINE, MAYBE,
  SKIP, CORE) with value per ton, spoken callouts and a live asteroid; rocks checked by
  material; a LOOKING FOR list; HAUL, HOLD + KIT and WHERE TO SELL; RINGS NEAR YOU with
  hotspots and plotting; RHINO + RAW for surface mining in the SRV and all 28 raw materials
  with targets; fire group, COLLECTOR, CLEAR + JUMP and NEW RUN keys; a spoken tour.
- ENGINEERING page: engineered modules on your ship and in storage, engineers, and
  manufactured and encoded materials.
- Commander: DELIVERIES (modules and ships on their way) and SESSION DEBRIEF; ODD STATS is
  one scrolling list.
- Fire groups A to H by Bridge shortcut keys and voice.
- Emergency Escape talks through each step and turns the overlay and header red; pirate
  callouts.
- Find Best Target announces the sweep, scans the winner and says if it's wanted.
- Ship voice: varied wording for common lines; on TALKATIVE, arrival lines after each jump
  and cargo scan callouts. What the ship says shows in the overlay chat panel.
- New startup sound.

### Fixes
- Auto dock waits up to 2.5 s for the station's reply on each panel tab and counts a late
  reply, instead of cycling past the right tab and reporting a fail.
- Route plot: when a UI key is also a galaxy map camera key, the Bridge uses the other key
  for that control or says which key is shared. Plotting keeps going if you switch to the
  Bridge window while it confirms.
- Clear + Jump closes the cargo scoop and retracts hardpoints first; away from a station it
  goes to supercruise.
- Window not opening on some PCs: Qt's display DLLs are loaded before the window, and the
  installer no longer builds the runtime on the Microsoft Store Python.
- Launcher: the shortcuts run START_HERE.bat, which checks the runtime and opens a repair
  window if it is missing. New Start menu shortcut: Repair Elite AI Bridge.
- Bridge key presses wait for Ctrl, Alt, Shift and Windows to be released.

## 2.0.4 - 2026-10-24

### New
- OLD SCHOOL AMBER screen theme: Setup > Display > SCREEN EFFECTS > THEME. Green stays the
  default. Only the screens change (text, glass, grain, lists, ship art, shield, route map,
  setup wizard, overlay and the opening animation); keys, lamps and plates stay the same.
  Danger stays red, and heads-up messages turn yellow so they still stand out.
- Startup sound: original sound effects timed to the opening animation, played at the
  SOUND EFFECTS level. Switch it off in Setup > Sound (STARTUP SOUND), or hear it with the
  STARTUP SOUND key.

### Fixes
- The setup wizard no longer starts talking while the opening animation is still playing.

## 2.0.3 - 2026-10-17

### Changed
- Update check runs each time the Bridge starts and every 6 hours while it is open (was at
  most once a day). The Setup > Status switch is now called CHECK FOR UPDATES.

### Fixes
- Voice pitch: DEEP, VERY DEEP and HIGH now work on installed copies (done with numpy, no
  extra download).
- Setup > Status on 1366x768: text no longer runs under the name box or the wizard switch.

## 2.0.2 - 2026-10-17

### New
- Fleet: on the Commander page, switch ODD STATS to FLEET to see where every stored ship
  is, nearest first, with station, system and value; ships in transit show when they
  arrive. Pick one and PLOT: SHIP plots a route to it. Read from the game journal, as of
  your last shipyard visit.

## 2.0.1 - 2026-10-16

### New
- Update notice: once a day the Bridge asks GitHub if a newer version is out. When one is,
  a slow amber lamp and an UPDATE tag appear next to the version under the title (click it to
  open Setup > Status), and Setup > Status shows the release notes with a DOWNLOAD key that
  opens the release page. Nothing is downloaded or installed by itself; CHECK DAILY turns it off.

### Fixes
- ELITE lamp shows amber AT MAIN MENU until you load in, instead of green with empty ship data.
- Colonization, My Sites: sites not visited in 30 days show NOT SEEN instead of BUILDING
  forever, and releasing a system claim clears that system's sites.

## 2.0.0 - 2026-10-10

A complete redesign of Elite AI Bridge.

### New
- Retro command deck interface: Flight Deck, Combat, Trade, Navigation, Colonization,
  Commander and Setup, rebuilt from scratch.
- Setup wizard: Elite, your keys, controls, sound, which screen the Bridge and the overlay
  go on, and an optional AI add-on run with the OpenAI key typed or pasted into a normal box.
- Guided tours: every page has a short spoken tour on its ? key.
- Bounty Hunting: finds Resource Extraction Sites by danger level, with search range and
  site distance controls.
- Commander odd stats, cargo and loadout views in the Flight Deck event log.
- In-game overlay: off until you turn it on, goes on the screen you pick, and steps aside
  while the Bridge window is in front on the same screen.
- Ship voice says plainly when Elite has no keyboard key for something you asked for, and
  where to set one.
- Bug reporting from Setup > Status: a support file, then GitHub or email.

### Install and safety
- The installer shows a checklist with live progress while it prepares the runtime.
- The Bridge opens fullscreen.
- Shortcuts run the runtime's own Python (signed by the Python Software Foundation);
  there is no VBScript or custom launcher.
- Every runtime package is pinned to an exact, tested version.
- Full SIL Open Font License text included with the bundled fonts.

## 1.0.1 - 2026-09-30
Maintenance and startup release: Supertonic voice backend restored, boot sequence added,
cleaner shutdown and documentation updates.

## 1.0.0 - 2026-09-27
First public release.
