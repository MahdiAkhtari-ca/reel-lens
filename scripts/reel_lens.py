#!/usr/bin/env python3
"""
Reel Lens — local Instagram Reels analytics pipeline (no paid APIs).

Routes:
  fetch : instagram-cli (user's linked account) -> list a public account's reels
          with caption + likes + comments. NOTE: instagram-cli never returns
          per-post VIEWS, so views stay null and ranking uses likes/comments.
  run   : yt-dlp downloads reel audio -> faster-whisper transcribes locally.
          Input is a URL list file, or an account name whose index was fetched.

Usage (run with the mediatools venv python):
  python scripts/reel_lens.py fetch --account ensane.ghodratmand --limit 15 \
      --ig-account-id 17841462392012846
  python scripts/reel_lens.py run --account ensane.ghodratmand
  python scripts/reel_lens.py run --urls my_urls.txt --account some.name
  python scripts/reel_lens.py stats --account ensane.ghodratmand
"""
import argparse, json, os, re, statistics, subprocess, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
IG_CLI = "/opt/hatch/bin/instagram-cli"
YTDLP = os.path.join(os.path.dirname(sys.executable), "yt-dlp")


def shortcode(url):
    m = re.search(r"/(?:reel|p)/([^/?#]+)", url or "")
    return m.group(1) if m else re.sub(r"\W+", "_", url or "unknown")[:40]


def acct_dir(account):
    d = os.path.join(DATA, account)
    os.makedirs(d, exist_ok=True)
    return d


# ---------------------------------------------------------------- fetch ----
def cmd_fetch(args):
    out = subprocess.run(
        [IG_CLI, "posts", "--account-id", args.ig_account_id,
         "--username", args.account, "--limit", str(args.limit)],
        capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f"instagram-cli failed: {out.stderr[:400]}")
    d = json.loads(out.stdout)
    reels = []
    for p in d.get("posts", []):
        url = p.get("url") or ""
        if "/reel/" not in url:
            continue  # reels only
        reels.append({
            "url": url,
            "shortcode": shortcode(url),
            "caption": p.get("post_caption") or "",
            "likes": p.get("likes"),
            "comments": p.get("comments"),
            # instagram-cli post rows NEVER include per-post views.
            "views": None,
            "views_note": "unavailable via instagram-cli",
            "created_at": p.get("created_at"),
            "post_id": p.get("post_id"),
        })
    ddir = acct_dir(args.account)
    with open(os.path.join(ddir, "reels_index.json"), "w", encoding="utf-8") as f:
        json.dump({"account": args.account, "followers": (
            d["posts"][0].get("follower_count") if d.get("posts") else None),
            "reels": reels}, f, ensure_ascii=False, indent=1)
    with open(os.path.join(ddir, "urls.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(r["url"] for r in reels) + "\n")
    print(f"fetched {len(reels)} reels for @{args.account} -> {ddir}")


# ------------------------------------------------------------------ run ----
def load_index(account):
    path = os.path.join(DATA, account, "reels_index.json")
    if os.path.exists(path):
        idx = json.load(open(path, encoding="utf-8"))
        return {r["url"]: r for r in idx.get("reels", [])}
    return {}


def download_audio(url, dest_noext):
    mp3 = dest_noext + ".mp3"
    if os.path.exists(mp3):
        return mp3
    r = subprocess.run(
        [YTDLP, "--no-check-certificate", "--no-update", "-x",
         "--audio-format", "mp3", "-o", dest_noext + ".%(ext)s", url],
        capture_output=True, text=True, timeout=300)
    if not os.path.exists(mp3):
        raise RuntimeError("yt-dlp failed: " + (r.stderr or r.stdout)[-300:])
    return mp3


def cmd_run(args):
    if args.urls:
        urls = [l.strip() for l in open(args.urls, encoding="utf-8")
                if l.strip() and not l.startswith("#")]
        account = args.account or "custom"
    else:
        account = args.account
        urls = [l.strip() for l in open(
            os.path.join(DATA, account, "urls.txt"), encoding="utf-8")
            if l.strip()]
    if args.limit:
        urls = urls[: args.limit]
    index = load_index(account)
    ddir = acct_dir(account)
    audio_dir = os.path.join(ddir, "audio")
    os.makedirs(audio_dir, exist_ok=True)

    from faster_whisper import WhisperModel
    model = WhisperModel(args.model, device="cpu", compute_type="int8")

    for url in urls:
        code = shortcode(url)
        out_path = os.path.join(ddir, code + ".json")
        if os.path.exists(out_path) and not args.force:
            print(f"skip (done): {code}")
            continue
        rec = dict(index.get(url, {}))
        rec.update({"url": url, "shortcode": code, "account": account})
        try:
            mp3 = download_audio(url, os.path.join(audio_dir, code))
            segs, info = model.transcribe(mp3, beam_size=1, vad_filter=True)
            seg_list = [{"start": round(s.start, 2), "end": round(s.end, 2),
                         "text": s.text.strip()} for s in segs]
            rec.update({
                "status": "ok",
                "duration_s": round(info.duration, 1),
                "language": info.language,
                "language_probability": round(info.language_probability, 2),
                "transcript": " ".join(s["text"] for s in seg_list),
                "segments": seg_list,
                "audio_file": os.path.relpath(mp3, BASE),
            })
        except Exception as e:  # keep going; record the failure honestly
            rec.update({"status": "error", "error": str(e)[:400]})
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=1)
        print(f"{rec['status']}: {code}")


# ---------------------------------------------------------------- stats ----
def cmd_stats(args):
    """Median likes/comments per hook type from analysis.json + reel JSONs."""
    ddir = os.path.join(DATA, args.account)
    analysis = json.load(open(os.path.join(ddir, "analysis.json"),
                              encoding="utf-8"))
    by_hook = {}
    rows = []
    for a in analysis["reels"]:
        rec = json.load(open(os.path.join(ddir, a["shortcode"] + ".json"),
                             encoding="utf-8"))
        rows.append((a, rec))
        if rec.get("likes") is not None:
            by_hook.setdefault(a["hook_type"], []).append(rec["likes"])
    rows.sort(key=lambda t: -(t[1].get("likes") or 0))
    print(f"# @{args.account} — ranked by likes (views unavailable)\n")
    for a, r in rows:
        print(f"- {r.get('likes')} likes / {r.get('comments')} comments — "
              f"[{a['hook_type']}] {a['hook_text'][:60]}… {r['url']}")
    print("\nMedian likes by hook type:")
    for hook, vals in sorted(by_hook.items(),
                             key=lambda kv: -statistics.median(kv[1])):
        print(f"- {hook}: median {statistics.median(vals)} (n={len(vals)})")


def main():
    ap = argparse.ArgumentParser(description="Reel Lens pipeline")
    sub = ap.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("fetch")
    f.add_argument("--account", required=True)
    f.add_argument("--ig-account-id", required=True,
                   help="user's own instagram-cli account id (from `instagram-cli accounts`)")
    f.add_argument("--limit", type=int, default=15)
    f.set_defaults(fn=cmd_fetch)

    r = sub.add_parser("run")
    r.add_argument("--account")
    r.add_argument("--urls", help="text file, one reel URL per line")
    r.add_argument("--limit", type=int)
    r.add_argument("--model", default="medium")
    r.add_argument("--force", action="store_true")
    r.set_defaults(fn=cmd_run)

    s = sub.add_parser("stats")
    s.add_argument("--account", required=True)
    s.set_defaults(fn=cmd_stats)

    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
