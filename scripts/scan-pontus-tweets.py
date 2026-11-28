#!/usr/bin/env python3
"""Scan @pontusab's latest X posts and one-time-use-prompts since pontus/UPSTREAM.md.

Uses an open Google Chrome window on macOS (opening a temporary background tab to
https://x.com/pontusab if none is already open, and closing that temporary tab when
finished) to scroll down until `Last synced tweet ID` is reached. Also checks the
`tmih06/one-time-use-prompts` catalog on GitHub for new prompts by @pontusab.
"""
import argparse
import json
import re
import subprocess
import time
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
UPSTREAM_MD = REPO_ROOT / "pontus" / "UPSTREAM.md"

JS_EXTRACT = r"""
(() => {
  document.querySelectorAll('button[data-testid="tweet-text-show-more-link"]').forEach(btn => {
    try { btn.click(); } catch (e) {}
  });
  const tweets = [];
  document.querySelectorAll('article[data-testid="tweet"]').forEach(art => {
    const userName = art.querySelector('[data-testid="User-Name"]')?.innerText || '';
    const statusLinks = Array.from(art.querySelectorAll('a[href*="/status/"]'));
    const mainStatus = statusLinks.find(a => a.querySelector('time')) || statusLinks[0];
    const url = mainStatus ? mainStatus.href.split('?')[0] : '';
    const m = url.match(/\/status\/(\d+)/);
    const id = m ? m[1] : '';
    const datetime = art.querySelector('time')?.getAttribute('datetime') || '';
    const textEls = Array.from(art.querySelectorAll('[data-testid="tweetText"]'));
    const text = textEls[0]?.innerText || '';
    const quotedText = textEls.slice(1).map(el => el.innerText).join('\n---\n');
    const cardText = art.querySelector('[data-testid="card.wrapper"]')?.innerText || '';
    const imgs = Array.from(art.querySelectorAll('img[src*="pbs.twimg.com/media/"]')).map(i => i.src);
    const links = Array.from(art.querySelectorAll('a[href]'))
      .map(a => ({ text: (a.innerText || '').trim(), href: a.href }))
      .filter(x => x.href && (x.href.includes('/i/articles/') || x.href.includes('t.co/')));
    tweets.push({
      id,
      url,
      datetime,
      author: userName.replace(/\n+/g, ' '),
      text,
      quotedText,
      cardText,
      imgs,
      links,
      innerText: art.innerText
    });
  });
  return JSON.stringify({ scrollY: window.scrollY, scrollHeight: document.documentElement.scrollHeight, tweets });
})()
"""


def read_watermark():
    txt = UPSTREAM_MD.read_text()
    m_id = re.search(r"Last synced tweet ID\*\*:\s*`(\d+)`", txt)
    m_slugs = re.search(r"Last synced `one-time-use-prompts` slugs\*\*:\s*(.+)", txt)
    last_id = int(m_id.group(1)) if m_id else 0
    slugs = set(re.findall(r"`([^`]+)`", m_slugs.group(1))) if m_slugs else set()
    return last_id, slugs


def osascript(script: str) -> str:
    res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or "osascript failed")
    return res.stdout.strip()


def scan_chrome(last_id: int, max_steps: int = 25):
    running = osascript('application "Google Chrome" is running')
    if running != "true":
        return {"chrome_available": False, "tweets": [], "note": "Google Chrome is not running."}

    open_script = "\n".join([
        'tell application "Google Chrome"',
        '  repeat with w in windows',
        '    set tabIdx to 0',
        '    repeat with t in tabs of w',
        '      set tabIdx to tabIdx + 1',
        '      if URL of t starts with "https://x.com/pontusab" then',
        '        return "EXISTING:" & (id of w as string) & ":" & (tabIdx as string)',
        '      end if',
        '    end repeat',
        '  end repeat',
        '  if (count of windows) = 0 then',
        '    make new window',
        '  end if',
        '  set newTab to make new tab at end of tabs of window 1 with properties {URL:"https://x.com/pontusab"}',
        '  return "CREATED:" & (id of window 1 as string) & ":" & (count of tabs of window 1 as string)',
        'end tell',
    ])
    handle = osascript(open_script)
    mode, win_id, tab_idx = handle.split(":")
    created_temp = mode == "CREATED"

    def exec_js(code: str) -> str:
        esc = code.replace("\\", "\\\\").replace('"', '\\"')
        return osascript(
            f'tell application "Google Chrome" to return execute tab {tab_idx} of window id {win_id} javascript "{esc}"'
        )

    seen = {}
    try:
        if created_temp:
            time.sleep(4.0)
        else:
            osascript(f'tell application "Google Chrome" to reload tab {tab_idx} of window id {win_id}')
            time.sleep(3.5)
        exec_js("window.scrollTo(0, 0); 'ok'")
        time.sleep(1.0)

        reached_old = 0
        for _ in range(max_steps):
            raw = exec_js(JS_EXTRACT)
            data = json.loads(raw)
            for tw in data.get("tweets", []):
                if "@pontusab" not in tw.get("author", ""):
                    continue
                tid = int(tw["id"]) if tw.get("id", "").isdigit() else 0
                if tid <= 0:
                    continue
                if tid <= last_id:
                    if len(seen) > 0 or data.get("scrollY", 0) > 1200:
                        reached_old += 1
                    continue
                if tid not in seen or len(tw["text"]) > len(seen[tid]["text"]):
                    seen[tid] = tw
            if reached_old >= 4:
                break
            exec_js("window.scrollBy(0, 1400); 'ok'")
            time.sleep(1.0)
    finally:
        if created_temp:
            try:
                osascript(f'tell application "Google Chrome" to close tab {tab_idx} of window id {win_id}')
            except Exception:
                pass
        else:
            try:
                exec_js("window.scrollTo(0, 0); 'ok'")
            except Exception:
                pass

    ordered = [seen[k] for k in sorted(seen.keys(), reverse=True)]
    return {"chrome_available": True, "tweets": ordered}


def scan_one_time_use(known_slugs: set):
    new_prompts = []
    try:
        req = urllib.request.Request(
            "https://raw.githubusercontent.com/tmih06/one-time-use-prompts/HEAD/prompts/catalog.json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            cat = json.loads(resp.read().decode("utf-8"))
        items = cat if isinstance(cat, list) else cat.get("prompts", [])
        for it in items:
            author = str(it.get("author", ""))
            slug = it.get("slug") or it.get("id") or ""
            if "pontusab" in author.lower() or "pontus abrahamsson" in author.lower():
                if slug and slug not in known_slugs:
                    new_prompts.append(it)
    except Exception as e:
        return {"error": str(e), "new_prompts": []}
    return {"new_prompts": new_prompts}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/pontus_weekly_delta.json")
    ap.add_argument("--max-steps", type=int, default=25)
    args = ap.parse_args()

    last_id, known_slugs = read_watermark()
    chrome_res = scan_chrome(last_id, max_steps=args.max_steps)
    otu_res = scan_one_time_use(known_slugs)

    tweets = chrome_res.get("tweets", [])
    latest_id = max([int(t["id"]) for t in tweets], default=last_id)
    latest_ts = tweets[0]["datetime"] if tweets else None

    payload = {
        "previous_synced_tweet_id": str(last_id),
        "latest_tweet_id": str(latest_id),
        "latest_tweet_timestamp": latest_ts,
        "chrome_available": chrome_res.get("chrome_available", False),
        "new_tweets_count": len(tweets),
        "new_tweets": tweets,
        "new_one_time_use_prompts": otu_res.get("new_prompts", []),
    }
    Path(args.out).write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    print(json.dumps({
        "out": args.out,
        "previous_synced_tweet_id": str(last_id),
        "latest_tweet_id": str(latest_id),
        "chrome_available": payload["chrome_available"],
        "new_tweets_count": len(tweets),
        "new_prompts_count": len(payload["new_one_time_use_prompts"]),
    }, indent=2))


if __name__ == "__main__":
    main()
