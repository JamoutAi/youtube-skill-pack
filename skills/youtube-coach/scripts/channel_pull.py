#!/usr/bin/env python3
"""Pull public stats for a YouTube channel's latest videos (free, no API key).

Usage: python3 channel_pull.py @handle-or-channel-URL [N=10] [out.json]
Writes JSON with, per video: id, url, title,
upload_date, duration_s, views, likes, comments, thumbnail, description head,
chapters count, and the first ~45 seconds of auto-captions (the hook).
Also prints a table + the channel median and each video's outlier score
(views / median of the pulled set).
"""
import sys, json, re, statistics, urllib.request, warnings
warnings.filterwarnings("ignore")
import yt_dlp

if len(sys.argv) < 2:
    sys.exit("Give me a channel, like: channel_pull.py @yourhandle 30 pull.json")
chan = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 10
out = sys.argv[3] if len(sys.argv) > 3 else "channel_pull.json"
if not chan.startswith("http"):
    chan = f"https://www.youtube.com/{chan}/videos"

with yt_dlp.YoutubeDL({"quiet": True, "extract_flat": True, "playlistend": n}) as y:
    ids = [e["id"] for e in y.extract_info(chan, download=False)["entries"][:n]]

def hook_text(info, secs=45):
    subs = info.get("subtitles") or {}
    auto = info.get("automatic_captions") or {}
    for src in (subs, auto):
        for lang in ("en", "en-US", "en-orig"):
            for f in src.get(lang, []):
                if f.get("ext") == "json3":
                    try:
                        data = json.load(urllib.request.urlopen(f["url"], timeout=20))
                    except Exception:
                        continue
                    words = []
                    for ev in data.get("events", []):
                        if ev.get("tStartMs", 0) > secs * 1000:
                            break
                        for s in ev.get("segs", []) or []:
                            words.append(s.get("utf8", ""))
                    return re.sub(r"\s+", " ", "".join(words)).strip()
    return ""

rows = []
with yt_dlp.YoutubeDL({"quiet": True, "skip_download": True}) as y:
    for vid in ids:
        try:
            i = y.extract_info(f"https://www.youtube.com/watch?v={vid}", download=False)
        except Exception as e:
            print("skip", vid, e, file=sys.stderr); continue
        rows.append({
            "id": vid, "url": f"https://youtu.be/{vid}", "title": i.get("title"),
            "upload_date": i.get("upload_date"), "duration_s": i.get("duration"),
            "views": i.get("view_count"), "likes": i.get("like_count"),
            "comments": i.get("comment_count"), "thumbnail": i.get("thumbnail"),
            "chapters": len(i.get("chapters") or []),
            "description_head": (i.get("description") or "")[:400],
            "hook_first_45s": hook_text(i),
            "subscribers": i.get("channel_follower_count"),
        })

views = [r["views"] for r in rows if r["views"] is not None]
med = statistics.median(views) if views else 0
for r in rows:
    r["outlier_x"] = round(r["views"] / med, 2) if med and r["views"] is not None else None
json.dump({"channel": chan, "median_views": med, "videos": rows}, open(out, "w"), indent=2)
print(f"median views: {med}  subscribers: {rows[0]['subscribers'] if rows else '?'}")
for r in rows:
    mins = f"{(r['duration_s'] or 0)//60}:{(r['duration_s'] or 0)%60:02d}"
    print(f"{r['upload_date']}  {r['views']:>6}  {r['outlier_x']:>5}x  {mins:>6}  {r['title']}")
print("saved", out)
