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
    ok, why = site_reachable()
    if not ok:
        say(f"VOICE SITE UNREACHABLE: {SITE} could not be reached from this network ({why}).")
        return BLOCKED
    repo, rev = get_model_repo(MODEL), get_model_revision(MODEL)
    part = model_dir.parent / f".{model_dir.name}.partial"
    part.mkdir(parents=True, exist_ok=True)       # kept between runs, so Repair resumes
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
