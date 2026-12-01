# Reel Lens 🎬

A local Instagram Reels analytics tool — **no paid APIs**. Give it a set of reels from one public account and it transcribes the speech, classifies each reel's hook and structure, and summarizes which patterns actually perform best.

Built as a DIY alternative to closed "AI reel analyzer" demos: everything runs on your own machine with open-source tools.

## How it works

```
fetch ──► reel URLs + caption + likes + comments for a public account
run   ──► yt-dlp downloads the audio ──► faster-whisper (local) transcribes it
agent ──► reads the transcripts and classifies each reel:
          hook text, hook type, structure, CTA, topic  →  analysis.json
stats ──► ranking + median likes per hook type
report──► a written "what actually works" verdict (Markdown / DOCX)
```

### Hook taxonomy

Curiosity · Question · Direct claim · Story · Shock / contrarian · List / number · Before–After · Mistake / warning · Quote · Other

## Requirements

- Python 3.11+
- `pip install -r requirements.txt` (yt-dlp, faster-whisper; `python-docx` only for the DOCX report exporter)
- ffmpeg on PATH
- For the `fetch` step: an Instagram CLI session for your own account (used only to list a public account's posts). The `run` step also works standalone from a plain URL list — no account needed.

## Usage

```bash
# 1) Fetch a public account's recent reels (URL, caption, likes, comments)
python scripts/reel_lens.py fetch --account <handle> --limit 15 --ig-account-id <your_ig_id>

# 2) Download audio + transcribe everything fetched
python scripts/reel_lens.py run --account <handle>

# 2-alt) …or skip fetch and feed it a text file of reel URLs, one per line
python scripts/reel_lens.py run --urls my_urls.txt --account any.name

# 3) After the analysis step has produced analysis.json: rankings and medians
python scripts/reel_lens.py stats --account <handle>

# Optional: render a Markdown report as a right-to-left Persian DOCX
python scripts/build_docx.py report.md report.docx
```

Outputs land in `data/<account>/`: a reels index, one JSON per reel (full transcript + timed segments + metadata), and the analysis file the stats step reads.

## Sample output

[`samples/sample-report-fa.md`](samples/sample-report-fa.md) — a real analysis of 6 reels from a 231k-follower Persian law-of-attraction account. Headline findings: the top reel (11,914 likes) opens with a direct instruction that lands on a specific number ("write down 300 things"); a question hook about relationships took the most comments (223); none of the 6 reels had a follow/like CTA.

## Honest limitations

- **Per-post view counts are not available** through the data routes this tool uses, so rankings are by likes/comments — and every report says so up front. No metrics are ever invented.
- Small samples mislead: 20–30 reels per account is the minimum for firm conclusions.
- Transcription runs a local Whisper `medium` model — about a minute per short reel on a modest CPU, with occasional errors on specialist vocabulary.
- A reel published the same day you fetch it will look like a flop. It isn't; its numbers are still growing.

## Notes

- Nothing is posted to Instagram; the tool only reads public content.
- `data/` (downloaded audio and raw transcripts) is git-ignored — it stays on your machine.
- Persian guide: [README.fa.md](README.fa.md)

## License

MIT
