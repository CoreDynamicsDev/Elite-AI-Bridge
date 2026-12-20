"""Downloads the ship's voice (Supertonic 3) for first-time setup, gently.

Supertonic's own download fetches the whole model repository (26 files, including sample
pictures and audio) about 8 at a time. On some connections every one of those requests gets
reset (GitHub issue #4, 2026-11-15). This fetches only the files the voice needs, one at a
time, with patient retries, into the folder Supertonic loads from. Supertonic then finds the
model already there and downloads nothing.

Run by Installer_Runtime_Setup.ps1 with the Bridge runtime's python. Exit 0 = voice files
ready; 5 = huggingface.co can't be reached at all from this network (setup says so in plain
words, 2026-11-20, GitHub issue #4: a network blocked the site and a phone hotspot worked);
anything else = setup falls back to Supertonic's own download."""
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

MODEL = "supertonic-3"
FILES = (
    ["onnx/duration_predictor.onnx", "onnx/text_encoder.onnx", "onnx/vector_estimator.onnx",
     "onnx/vocoder.onnx", "onnx/tts.json", "onnx/unicode_indexer.json"]
    + [f"voice_styles/{v}{n}.json" for v in ("F", "M") for n in range(1, 6)]
    + ["config.json", "LICENSE"]
)
WAITS = [2, 5, 10, 20, 30, 45]          # seconds between tries of one file


def say(text):
    print(text, flush=True)


SITE = "https://huggingface.co"
BLOCKED = 5

# v112: our own copy of these exact files, tried first (Supertone archived the project in Sep 2026,
# so huggingface.co may not keep it forever). Every file is checked by size and SHA-256 against
# this table, so only byte-for-byte identical files are ever used; anything else falls back to
# huggingface.co as before. Mirror assets are flat: onnx/vocoder.onnx is "vocoder.onnx" and
# LICENSE is "supertonic-LICENSE.txt".
MIRROR = "https://github.com/CoreDynamicsDev/Elite-AI-Bridge-Voices/releases/download/supertonic-3/"
MIRROR_FILES = {
    "onnx/duration_predictor.onnx": (3700147, "c3eb91414d5ff8a7a239b7fe9e34e7e2bf8a8140d8375ffb14718b1c639325db"),
    "onnx/text_encoder.onnx": (36416150, "c7befd5ea8c3119769e8a6c1486c4edc6a3bc8365c67621c881bbb774b9902ff"),
    "onnx/vector_estimator.onnx": (256534781, "883ac868ea0275ef0e991524dc64f16b3c0376efd7c320af6b53f5b780d7c61c"),
    "onnx/vocoder.onnx": (101424195, "085de76dd8e8d5836d6ca66826601f615939218f90e519f70ee8a36ed2a4c4ba"),
    "onnx/tts.json": (8253, "42078d3aef1cd43ab43021f3c54f47d2d75ceb4e75f627f118890128b06a0d09"),
    "onnx/unicode_indexer.json": (277676, "9bf7346e43883a81f8645c81224f786d43c5b57f3641f6e7671a7d6c493cb24f"),
    "voice_styles/F1.json": (292046, "bbdec6ee00231c2c742ad05483df5334cab3b52fda3ba38e6a07059c4563dbc2"),
    "voice_styles/F2.json": (292423, "7c722c6a72707b1a77f035d67f0d1351ba187738e06f7683e8c72b1df3477fc6"),
    "voice_styles/F3.json": (290794, "12f6ef2573baa2defa1128069cb59f203e3ab67c92af77b42df8a0e3a2f7c6ab"),
    "voice_styles/F4.json": (291808, "c2fa764c1225a76dfc3e2c73e8aa4f70d9ee48793860eb34c295fff01c2e032b"),
    "voice_styles/F5.json": (291479, "45966e73316415626cf41a7d1c6f3b4c70dbc1ba2bee5c1978ef0ce33244fc8d"),
    "voice_styles/M1.json": (291748, "e35604687f5d23694b8e91593a93eec0e4eca6c0b02bb8ed69139ab2ea6b0a5b"),
    "voice_styles/M2.json": (292055, "b76cbf62bac707c710cf0ae5aba5e31eea1a6339a9734bfae33ab98499534a50"),
    "voice_styles/M3.json": (290198, "ea1ac35ccb91b0d7ecad533a2fbd0eec10c91513d8951e3b25fbba99954e159b"),
    "voice_styles/M4.json": (291522, "ca8eefad4fcd989c9379032ff3e50738adc547eeb5e221b82593a6d7b3bac303"),
    "voice_styles/M5.json": (291469, "dd22b92740314321f8ae11c5e87f8dd60d060f15dd3a632b5adf77f471f77af2"),
    "config.json": (174, "4099082b107a9d4029849ac76b89eca65e03732660969c2babe5bf308c7357f2"),
    "LICENSE": (15007, "0d944a9110fed9a9602d60e0423a272903e7bd21ab060490774efc77c2275e9f"),
}


def mirror_asset(name):
    return "supertonic-LICENSE.txt" if name == "LICENSE" else name.split("/")[-1]


def _sha_ok(path, size, sha):
    import hashlib
    try:
        if path.stat().st_size != size:
            return False
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest() == sha
    except Exception:
        return False


def fetch_from_mirror(part, base=None):
    """Download every file from our mirror into the partial folder. Returns how many files are
    there and verified. Never raises: whatever is missing is left for huggingface.co."""
    base = base or os.environ.get("EAB_VOICE_MIRROR", "") or MIRROR
    have = 0
    for i, name in enumerate(FILES, 1):
        size, sha = MIRROR_FILES[name]
        dest = part / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() and _sha_ok(dest, size, sha):
            have += 1
            continue
        tmp = dest.with_name(dest.name + ".dl")
        for attempt in range(2):
            try:
                req = urllib.request.Request(base + mirror_asset(name), headers={"User-Agent": "Elite-AI-Bridge-setup"})
                with urllib.request.urlopen(req, timeout=60) as resp, open(tmp, "wb") as fh:
                    shutil.copyfileobj(resp, fh, 1 << 20)
                if _sha_ok(tmp, size, sha):
                    tmp.replace(dest)
                    have += 1
                    say(f"voice file {i} of {len(FILES)}: {name} (Bridge mirror)")
                    break
                say(f"voice file {i} of {len(FILES)}: {name} from the Bridge mirror didn't match; skipping it")
                break
            except Exception as exc:
                if attempt == 0:
                    time.sleep(2)
                    continue
                say(f"voice file {i} of {len(FILES)}: {name} not on the Bridge mirror ({type(exc).__name__})")
        try:
            tmp.unlink()
        except Exception:
            pass
        if have < i and i == 1:
            break       # the mirror isn't there at all: don't try 17 more files
    return have


def site_reachable(tries=3, wait=3):
    """True when huggingface.co answers at all (any HTTP status counts as an answer).
    False only when every try fails to connect: refused, reset, timed out or no DNS."""
    last = None
    for n in range(tries):
        try:
            urllib.request.urlopen(urllib.request.Request(SITE, method="HEAD",
                                   headers={"User-Agent": "Elite-AI-Bridge-setup"}), timeout=15).close()
            return True, ""
        except urllib.error.HTTPError:
            return True, ""                 # the site answered; a status code is not a block
        except Exception as exc:            # URLError, ConnectionResetError, socket.timeout, ...
            last = exc
            if n + 1 < tries:
                time.sleep(wait)
    return False, f"{type(last).__name__}: {last}"


def _is_connection_error(exc):
    text = f"{type(exc).__name__} {exc}".lower()
    return any(k in text for k in ("connection", "10054", "10060", "10061", "timed out", "timeout",
                                    "getaddrinfo", "name resolution", "unreachable", "reset"))


def main():
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "60")
    os.environ.setdefault("HF_HUB_ETAG_TIMEOUT", "30")
    from huggingface_hub import hf_hub_download
    from supertonic.loader import get_cache_dir, has_all_onnx_modules
    from supertonic.config import get_model_repo, get_model_revision

    model_dir = Path(get_cache_dir(MODEL))
    if has_all_onnx_modules(model_dir) and (model_dir / "onnx" / "tts.json").exists():
        say("Voice files already here.")
        return 0
    part = model_dir.parent / f".{model_dir.name}.partial"
    part.mkdir(parents=True, exist_ok=True)       # kept between runs, so Repair resumes
    if fetch_from_mirror(part) == len(FILES):
        return finish(part, model_dir, has_all_onnx_modules)
    ok, why = site_reachable()
    if not ok:
        say(f"VOICE SITE UNREACHABLE: {SITE} could not be reached from this network ({why}).")
        return BLOCKED
    repo, rev = get_model_repo(MODEL), get_model_revision(MODEL)
    say(f"Getting the ship's voice: {len(FILES)} files from {repo}")
    for i, name in enumerate(FILES, 1):
        if (part / name).exists() and (part / name).stat().st_size > 0:
            say(f"voice file {i} of {len(FILES)}: {name} (already have it)")
            continue
        for attempt in range(len(WAITS) + 1):
            try:
                hf_hub_download(repo_id=repo, filename=name, revision=rev, local_dir=str(part))
                say(f"voice file {i} of {len(FILES)}: {name}")
                break
            except Exception as exc:
                if attempt == len(WAITS):
                    say(f"voice file {i} of {len(FILES)}: {name} FAILED after {attempt + 1} tries: {exc}")
                    if _is_connection_error(exc) and not site_reachable(tries=2)[0]:
                        say(f"VOICE SITE UNREACHABLE: {SITE} stopped answering from this network.")
                        return BLOCKED
                    return 2
                say(f"voice file {i} of {len(FILES)}: {name} try {attempt + 1} failed ({type(exc).__name__}), "
                    f"trying again in {WAITS[attempt]} s")
                time.sleep(WAITS[attempt])
    return finish(part, model_dir, has_all_onnx_modules)


def finish(part, model_dir, has_all_onnx_modules):
    # every file is here: move them into the folder Supertonic loads from
    for name in FILES:
        dest = model_dir / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            dest.unlink()
        shutil.move(str(part / name), str(dest))
    shutil.rmtree(part, ignore_errors=True)
    if not has_all_onnx_modules(model_dir):
        say("Voice files moved, but Supertonic still can't see them.")
        return 3
    say("Voice files ready.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:          # never crash setup from here; the fallback still runs
        say(f"Voice download helper stopped: {exc}")
        sys.exit(4)
