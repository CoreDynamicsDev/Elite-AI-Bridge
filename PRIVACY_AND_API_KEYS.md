# Privacy and API Keys

## Local application data
Elite AI Bridge stores preferences, mappings, logs, and related user data in the current
Windows user's local application-data area. Program files are installed separately so
upgrades do not intentionally erase user configuration.

The public release does not intentionally contain the developer's API keys, account
credentials, personal files, or development-machine paths.

## OpenAI API key
The optional AI Co-Pilot requires the user to provide their own OpenAI API key.

On Windows, the current Bridge setup stores the supplied key as the current user's
`OPENAI_API_KEY` environment value and Bridge reads that value when AI features are used.
This is local to the user's Windows profile, but users should still treat the key like a
password. It is not a credential supplied by Elite AI Bridge.

Do not share a key, publish it, commit it to source control, or include it in support
material. Users are responsible for their own OpenAI account, API usage, billing, limits,
and compliance with OpenAI's applicable terms.

OpenAI recommends keeping keys out of source code/public repositories, using secure
storage, monitoring usage and spending, and rotating/revoking keys if exposure is
suspected.

Official guidance:
https://help.openai.com/en/articles/5112595-best-practices-for-api-key-safety

## Information sent to AI services
When optional AI features are enabled, information required to fulfill an AI request may
be transmitted to the configured AI provider. This includes what you say with push to
talk, relevant live game information, and anything you type in "What the AI knows about
you" on Setup > Voice & AI. Do not enter secrets or information you do
not want transmitted to that provider. Provider handling is governed by that provider's
applicable terms and privacy policies.

## Community data services
To find trades, supplies and bounty hunting sites, the Bridge queries community data
services (EDDN, EDData, Ardent Insight, EDSM and INTRA) with your current location and
search settings. From 2.1.2, when EDData and Ardent don't answer, the same searches go to
Spansh (spansh.co.uk), and the names of the systems in a result may be sent to Spansh to look
up where those stars are. These are independent services with their own terms.

While it runs, the Bridge keeps the market prices it hears on EDDN, and the positions of
populated star systems, in a file in its local application-data folder, so it can still
answer when every online service is down. From 2.1.2 prices older than 30 days are removed
from that file automatically.

## Update check
Each time it starts, and every 6 hours while it is open, the Bridge asks GitHub which
Elite AI Bridge release is the newest (api.github.com, the public
CoreDynamicsDev/Elite-AI-Bridge-Download releases). It sends
no game, account or personal data; GitHub sees an ordinary web request from your computer.
The Bridge never downloads or installs an update by itself. If a newer version exists,
Setup > Status shows what's new and a DOWNLOAD key that opens the release page in your
browser. Turn the check off with CHECK FOR UPDATES on Setup > Status.

## Any Screen (home network)
Any Screen is off until you turn it on in Setup > ANY SCREEN. While it is on, the Bridge runs a
small web server on your PC (port 8642) that only answers devices on your home network. Windows
may ask the first time whether the Bridge (it may say Python) can use private networks.
A device has to be paired once with the 6-digit code or QR code shown in the Bridge; it then
keeps a random pairing cookie. Paired devices see flight, navigation and combat information and
can press flight, navigation and combat keys. They cannot change settings, see your API key or
files, or close the Bridge. Each device's layout and screen effects choice is saved on your PC.
Nothing is sent to the internet and no Core Dynamics Dev or third-party server is involved.
FORGET, FORGET ALL or turning Any Screen off removes paired devices and what they saved.

## Kokoro voice (optional)
Nothing extra is downloaded unless you pick the KOKORO voice engine. When you do, the Bridge
installs three Python packages (kokoro-onnx, espeakng-loader and phonemizer) from PyPI
(pypi.org) into its own runtime, then downloads the Kokoro voice files from the Elite AI Bridge
Voices mirror on GitHub (or, if that fails, from the kokoro-onnx project's release). After that
Kokoro runs on your PC with no internet.

## bHaptics vest (optional)
The vest is off until you turn it on in Setup > DEVICES. While it is on, the Bridge talks to the
bHaptics Player program on your own PC (127.0.0.1, port 15881). With GAME SOUND on, it listens to
your PC's sound output on your PC to time the vibrations, and checks whether your own Elite boost,
FSD and supercruise keys are pressed. Nothing is recorded, saved or sent anywhere.

## Diagnostics
Diagnostic/support exports (Setup > Status > MAKE SUPPORT FILE) may contain technical information such as application state,
settings, logs, hardware/control names, game-state information, or local file paths.
From 2.1 a support file also starts with basic PC specs: Windows version, processor,
memory, graphics card, whether the game and Bridge drives are SSDs or hard drives (with
free space), and screen size and scaling. It contains no serial numbers, user names or
network details. These are read only at the moment the support file is made.
Review a support package before sharing it, including when you attach it to a GitHub bug
report, which is public. Secret API keys should never be intentionally
included in a support package.

## No developer-operated advertising/data-broker system
Elite AI Bridge is an independent companion application and does not include a
developer-operated advertising or data-broker system.
