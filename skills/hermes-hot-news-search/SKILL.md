---
name: hermes-hot-news-search
description: Search Zhiwei Data for hot news topics, ranked events, related tags, recent hotspots, and article/video/propagation links. Use when Hermes needs keyword-based hot topic retrieval from ef.zhiweidata.com, such as "search AI hot topics", "find OpenClaw trending events", "return the top news links for a topic", or "get recent hot events with media sources".
---

# Hermes Hot News Search

## Purpose

Use this skill to retrieve hot topics from Zhiwei Data for Hermes. Prefer the bundled script for deterministic API calls and JSON output.

Core source:

```text
https://ef.zhiweidata.com
```

## Authentication

Authenticated keyword search requires the site's `localStorage.token`, sent as an HTTP header named `token`.

Do not bypass login. Ask the user to log in normally with WeChat or another supported method, then provide an authorized token or allow reading it from their local browser context.

Use one of:

```powershell
$env:ZHIWEI_TOKEN = "<localStorage token>"
python .\scripts\zhiwei_hot_news.py --mode keyword-links --keyword OpenClaw --limit 10 --links-per-topic 10 --insecure
```

or:

```powershell
python .\scripts\zhiwei_hot_news.py --mode keyword-links --keyword OpenClaw --token "<localStorage token>" --limit 10 --links-per-topic 10 --insecure
```

If no token is available:

- `near-top` usually works.
- `tag` may work with public preview via `generalView=view`.
- `keyword` and `keyword-links` usually return `state:false`.

## Common Tasks

### Keyword To Hot Topics And Links

Use this for the main Hermes workflow: keyword -> hot events/topics -> article/video/propagation links.

```powershell
python .\scripts\zhiwei_hot_news.py --mode keyword-links --keyword "OpenClaw" --limit 10 --links-per-topic 10 --insecure
```

Expected output shape:

```json
{
  "keyword_links": {
    "state": true,
    "keyword": "OpenClaw",
    "count": 2,
    "topics": [
      {
        "title": "OpenClaw hot event",
        "score": 90.5,
        "url": "https://ef.zhiweidata.com/event/.../profileV2",
        "links": [
          {
            "platform": "media",
            "source": "36Kr",
            "title_or_text": "...",
            "url": "https://..."
          }
        ]
      }
    ]
  }
}
```

If the requested "top 10 topics" has fewer than 10 results, report the actual `count` and return all available topics.

### Keyword Search Only

Use when the user wants tags/events but not source links:

```powershell
python .\scripts\zhiwei_hot_news.py --mode keyword --keyword "AI" --limit 10 --insecure
```

### Tag Search

Use for events under a known tag:

```powershell
python .\scripts\zhiwei_hot_news.py --mode tag --tag "AI" --limit 10 --insecure
```

By default, tag search adds the public preview parameter `generalView=view`. Add `--no-public-preview` when using a valid token and needing the authenticated form.

### Recent Hot Events

Use when the user asks for current sitewide hot events:

```powershell
python .\scripts\zhiwei_hot_news.py --mode near-top --limit 10 --insecure
```

### Event Source Links

Use when an event ID is already known:

```powershell
python .\scripts\zhiwei_hot_news.py --mode event-imports --event-id 7399a4d01dd2e7ea10177912 --limit 10 --insecure
```

## Output Guidance

When presenting results to the user:

- Lead with whether authentication was used and whether results are complete or public-preview only.
- Show the actual number of topics returned by the API.
- For each topic, include title, heat score, category, important media, event URL, and the top links.
- Label link platform values such as `media`, `wechat`, and `weibo`.
- Keep raw API payloads hidden unless debugging; use `--raw` only when investigating schema changes.

## API Reference

Read `references/zhiwei-api-notes.md` when modifying the script, debugging a failed endpoint, or needing field-level details.
