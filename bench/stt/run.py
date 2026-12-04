"""Hinglish STT benchmark: Sarvam vs Deepgram vs Whisper on clips of your own voice.

Clips come from normal use: `BUMBLEBEE_CAPTURE=1 uv run bumblebee` saves each thing you say
to bench/stt/audio/session-*/ (gitignored). Then:

    uv run --group bench --env-file .env python bench/stt/run.py transcribe   # all 3 STTs, cached
    uv run --group bench python bench/stt/run.py review                      # write the references
    uv run --group bench python bench/stt/run.py score                       # the results table

Review plays each clip and shows the 3 transcripts **shuffled and unlabelled** (so you don't
favour a provider): pick the right one, edit it, or type your own. References, transcripts and
audio stay in bench/stt/audio/; only the aggregate table goes to bench/stt/results/.

Latency here is the batch request round trip (upload + transcribe a whole clip), not the
streaming time-to-final we see live; live STT time is in logs/turns.jsonl.
"""

import argparse
import json
import os
import random
import statistics
import subprocess
import sys
import time
import tomllib
from datetime import date
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from bumblebee.stt_metrics import Score, normalize, score  # noqa: E402

AUDIO = ROOT / "bench" / "stt" / "audio"
HYPS, REFS = AUDIO / "hyps.jsonl", AUDIO / "refs.jsonl"
RESULTS = ROOT / "bench" / "stt" / "results"
CFG = tomllib.loads((ROOT / "config" / "default.toml").read_text())["stt"]
WHISPER_MODEL = "mlx-community/whisper-large-v3-turbo"
PROVIDERS = ["sarvam", "deepgram", "whisper"]


# --- providers -----------------------------------------------------------------------------


def sarvam(http: httpx.Client, wav: Path) -> str:
    c = CFG["sarvam"]
    r = http.post(
        "https://api.sarvam.ai/speech-to-text",
        headers={"api-subscription-key": os.environ["SARVAM_API_KEY"]},
        files={"file": (wav.name, wav.read_bytes(), "audio/wav")},
        data={"model": c["model"], "language_code": c["language"], "mode": c["mode"]},
        timeout=60,
    )
    r.raise_for_status()
    return r.json().get("transcript", "")


def deepgram(http: httpx.Client, wav: Path) -> str:
    c = CFG["deepgram"]
    r = http.post(
        "https://api.deepgram.com/v1/listen",
        params={"model": c["model"], "language": c["language"], "punctuate": "true"},
        headers={"Authorization": f"Token {os.environ['DEEPGRAM_API_KEY']}"},
        content=wav.read_bytes(),
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["results"]["channels"][0]["alternatives"][0]["transcript"]


def whisper(_http: httpx.Client, wav: Path) -> str:
    import mlx_whisper  # local, on the Apple GPU; first call downloads the model (~1.6 GB)
    import soundfile as sf

    audio, _rate = sf.read(str(wav), dtype="float32")  # numpy input: no ffmpeg needed
    # language="hi": Hindi in Devanagari. Whisper has no code-mix mode, so English words
    # often come back in Devanagari ("स्क्रीन"): exactly what the script-error column shows.
    out = mlx_whisper.transcribe(audio, path_or_hf_repo=WHISPER_MODEL, language="hi")
    return out["text"].strip()


CALL = {"sarvam": sarvam, "deepgram": deepgram, "whisper": whisper}


# --- storage -------------------------------------------------------------------------------


def clips() -> list[str]:
    return sorted(str(p.relative_to(AUDIO)) for p in AUDIO.glob("session-*/*.wav"))


def load(path: Path, key=lambda r: r["clip"]) -> dict:
    if not path.exists():
        return {}
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return {key(r): r for r in rows}


def append(path: Path, row: dict):
    with path.open("a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def live_transcripts() -> dict:
    out = {}
    for m in AUDIO.glob("session-*/manifest.jsonl"):
        for line in m.read_text().splitlines():
            r = json.loads(line)
            out[f"{m.parent.name}/{r['clip']}"] = r.get("live", "")
    return out


# --- commands ------------------------------------------------------------------------------


def cmd_transcribe(a):
    done = load(HYPS, key=lambda r: (r["clip"], r["provider"]))
    todo = [(c, p) for c in clips() for p in a.providers if (c, p) not in done]
    print(f"{len(clips())} clips · {len(todo)} transcriptions to do")
    with httpx.Client() as http:
        if any(p == "whisper" for _, p in todo):  # untimed warm-up: model load is ~4 s
            whisper(http, AUDIO / todo[0][0])
        for i, (clip, prov) in enumerate(todo, 1):
            t0 = time.perf_counter()
            try:
                text = CALL[prov](http, AUDIO / clip)
            except Exception as e:  # keep going; a failed call is retried on the next run
                print(f"  ✗ {prov} {clip}: {e}")
                continue
            ms = (time.perf_counter() - t0) * 1000
            append(HYPS, {"clip": clip, "provider": prov, "text": text, "ms": round(ms)})
            print(f"  [{i}/{len(todo)}] {prov:8s} {ms:5.0f} ms  {clip}  {text}")


def _ask(prompt: str, prefill: str = "") -> str:
    try:
        import readline

        readline.set_startup_hook(lambda: readline.insert_text(prefill))
        try:
            return input(prompt)
        finally:
            readline.set_startup_hook()
    except ImportError:
        return input(prompt) or prefill


def cmd_review(_a):
    hyps = load(HYPS, key=lambda r: (r["clip"], r["provider"]))
    refs, live = load(REFS), live_transcripts()
    todo = [c for c in clips() if c not in refs]
    print(
        f"{len(todo)} clips to review. Keys: A/B/C pick · eA edit A · r replay · "
        "s skip · x exclude (not speech / echo) · q quit · or type the correct text\n"
    )
    for n, clip in enumerate(todo, 1):
        texts = {hyps[(clip, p)]["text"].strip() for p in PROVIDERS if (clip, p) in hyps}
        if live.get(clip):
            texts.add(live[clip].strip())
        options = sorted(t for t in texts if t)
        random.shuffle(options)  # unlabelled + shuffled: no provider bias
        while True:
            player = subprocess.Popen(["afplay", str(AUDIO / clip)])
            print(f"[{n}/{len(todo)}] {clip}")
            for k, t in zip("ABCDE", options, strict=False):
                print(f"   {k}  {t}")
            ans = _ask("> ").strip()
            player.terminate()
            if ans.lower() == "r":
                continue
            break
        if ans.lower() == "q":
            break
        if ans.lower() == "s":
            continue
        if ans.lower() == "x":
            append(REFS, {"clip": clip, "exclude": True})
            continue
        letters = {k: t for k, t in zip("abcde", options, strict=False)}
        if ans.lower() in letters:
            ref = letters[ans.lower()]
        elif len(ans) == 2 and ans[0].lower() == "e" and ans[1].lower() in letters:
            ref = _ask("edit> ", letters[ans[1].lower()]).strip()
        else:
            ref = ans
        if ref:
            append(REFS, {"clip": clip, "ref": ref})


def _pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def cmd_score(a):
    refs = {c: r["ref"] for c, r in load(REFS).items() if not r.get("exclude")}
    hyps = load(HYPS, key=lambda r: (r["clip"], r["provider"]))
    rows, examples = [], {}
    for prov in PROVIDERS:
        pairs = [(refs[c], hyps[(c, prov)]) for c in refs if (c, prov) in hyps]
        if not pairs:
            continue
        total = sum((score(ref, h["text"]) for ref, h in pairs), Score())
        ms = [h["ms"] for _, h in pairs]
        p95 = statistics.quantiles(ms, n=20)[-1] if len(ms) > 1 else ms[0]
        en, hi = total.rate(total.by_lang["en"]), total.rate(total.by_lang["hi"])
        rows.append(
            f"| {prov} | {len(pairs)} | {_pct(total.wer)} | {_pct(total.cer)} | "
            f"{_pct(total.phonetic_wer)} | {total.script} | {_pct(en)} | {_pct(hi)} | "
            f"{_pct(total.rate(total.switch))} | {statistics.median(ms):.0f} / {p95:.0f} |"
        )
        examples[prov] = [
            (ref, h["text"]) for ref, h in pairs if normalize(ref) != normalize(h["text"])
        ][: a.examples]
    n_words = sum(len(normalize(r)) for r in refs.values())
    head = (
        f"**{date.today()}** · {len(refs)} clips · {n_words} reference words · your voice, "
        "Mac mic through VPIO\n\n"
        "| STT | clips | WER | CER | phonetic WER | script errors | EN err | HI err | "
        "switch-point err | batch ms p50 / p95 |\n|---|---|---|---|---|---|---|---|---|---|\n"
    )
    table = head + "\n".join(rows) + "\n"
    print(table)
    print(
        "phonetic WER forgives right-word-wrong-script (screen ↔ स्क्रीन); EN/HI err = error "
        "rate on reference words in that script; switch-point = words next to a language switch."
    )
    for prov, ex in ((p, e) for p, e in examples.items() if e):  # console only: your words
        print(f"\n{prov} errors (first {len(ex)}):")
        for ref, hyp in ex:
            print(f"   ref {ref}\n   hyp {hyp}")
    if a.save:
        RESULTS.mkdir(parents=True, exist_ok=True)
        out = RESULTS / f"{date.today()}.md"
        out.write_text(table)
        print(f"\nsaved {out} (aggregate numbers only)")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("transcribe")
    t.add_argument("--providers", nargs="+", default=PROVIDERS, choices=PROVIDERS)
    sub.add_parser("review")
    s = sub.add_parser("score")
    s.add_argument("--examples", type=int, default=5)
    s.add_argument("--save", action="store_true", help="write the table to bench/stt/results/")
    a = ap.parse_args()
    {"transcribe": cmd_transcribe, "review": cmd_review, "score": cmd_score}[a.cmd](a)


if __name__ == "__main__":
    main()
