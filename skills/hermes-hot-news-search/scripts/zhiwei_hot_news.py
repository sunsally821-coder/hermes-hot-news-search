#!/usr/bin/env python
"""Search Zhiwei Data hot topics and source links for Hermes."""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

import requests
from urllib3.exceptions import InsecureRequestWarning


BASE_URL = "https://ef.zhiweidata.com"


def build_session(cookie: str | None, token: str | None, insecure: bool) -> requests.Session:
    session = requests.Session()
    session.trust_env = False
    session.verify = not insecure
    session.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
            ),
            "Referer": f"{BASE_URL}/search/searchTag?tagName=AI",
            "X-Requested-With": "XMLHttpRequest",
        }
    )
    if cookie:
        session.headers["Cookie"] = cookie
    if token:
        session.headers["token"] = token
    if insecure:
        requests.packages.urllib3.disable_warnings(category=InsecureRequestWarning)
    return session


def post_json(session: requests.Session, path: str, data: dict[str, Any]) -> Any:
    response = session.post(f"{BASE_URL}/{path}", data=data, timeout=30)
    response.raise_for_status()
    return response.json()


def get_json(session: requests.Session, path: str, params: dict[str, Any]) -> Any:
    response = session.get(f"{BASE_URL}/{path}", params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def event_url(event_id: str) -> str:
    return f"{BASE_URL}/event/{event_id}/profileV2"


def image_url(name: str | None) -> str | None:
    if not name:
        return None
    return f"{BASE_URL}/img/event.do?name={name}"


def normalize_event(raw: dict[str, Any], include_raw: bool = False) -> dict[str, Any]:
    event_id = raw.get("eventId") or raw.get("id") or raw.get("eventid")
    score = raw.get("infExponent")
    if score is None:
        score = raw.get("inf") or raw.get("infoIndex")
    image_name = raw.get("imgUrl") or raw.get("img") or raw.get("eventImgUrl")
    event = {
        "id": event_id,
        "title": raw.get("name"),
        "category": raw.get("fristType") or raw.get("type"),
        "score": score,
        "date": raw.get("day") or raw.get("startTime"),
        "description": raw.get("descript"),
        "tags": raw.get("tags"),
        "important_media": raw.get("importMedias"),
        "has_permission": raw.get("hasPermission"),
        "url": event_url(event_id) if event_id else None,
        "image_url": image_url(image_name),
    }
    if include_raw:
        event["raw"] = raw
    return event


def check_login(session: requests.Session) -> Any:
    return post_json(session, "getUser.do", {})


def maybe_raw(raw: Any, include_raw: bool) -> dict[str, Any]:
    return {"raw": raw} if include_raw else {}


def keyword_search(
    session: requests.Session, keyword: str, page: int, limit: int | None, include_raw: bool
) -> dict[str, Any]:
    data = post_json(session, "index/search.do", {"name": keyword, "page": page})
    if not data.get("state"):
        return {"state": False, **maybe_raw(data, include_raw)}
    tags = sorted(data.get("tags") or [], key=lambda item: item.get("count", 0), reverse=True)
    events = [normalize_event(event, include_raw) for event in data.get("events") or []]
    if limit is not None:
        tags = tags[:limit]
        events = events[:limit]
    return {
        "state": True,
        "keyword": keyword,
        "page": page,
        "pages": data.get("pages"),
        "count": data.get("count"),
        "tags": tags,
        "events": events,
        **maybe_raw(data, include_raw),
    }


def tag_search(
    session: requests.Session,
    tag: str,
    page: int,
    public_preview: bool,
    limit: int | None,
    include_raw: bool,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"tag": tag, "page": page}
    if public_preview:
        payload["generalView"] = "view"
    data = post_json(session, "index/searchEventByTags.do", payload)
    if not data.get("state"):
        return {"state": False, **maybe_raw(data, include_raw)}
    body = data.get("data") or {}
    events = [normalize_event(event, include_raw) for event in body.get("events") or []]
    if limit is not None:
        events = events[:limit]
    return {
        "state": True,
        "tag": tag,
        "page": page,
        "pages": body.get("pages"),
        "count": body.get("count"),
        "have_next": body.get("haveNext"),
        "events": events,
        **maybe_raw(data, include_raw),
    }


def near_top(session: requests.Session, limit: int | None, include_raw: bool) -> dict[str, Any]:
    data = post_json(session, "index/nearTop.do", {})
    events = [normalize_event(event, include_raw) for event in data]
    if limit is not None:
        events = events[:limit]
    return {"state": True, "events": events, **maybe_raw(data, include_raw)}


def event_detail(session: requests.Session, event_id: str, include_raw: bool) -> dict[str, Any]:
    data = post_json(session, "analyGuoziwei/eventAnaly.do", {"eventId": event_id})
    return {
        "state": bool(data.get("state")),
        "event": normalize_event(data, include_raw),
        **maybe_raw(data, include_raw),
    }


def event_context(session: requests.Session, event_id: str, include_raw: bool) -> dict[str, Any]:
    data = get_json(session, "analy/findEventContextById.do", {"id": event_id})
    return {"state": bool(data.get("state")), **maybe_raw(data, include_raw)}


def normalize_import(raw: dict[str, Any], include_raw: bool = False) -> dict[str, Any]:
    item = {
        "id": raw.get("id"),
        "event_id": raw.get("eventId"),
        "platform": raw.get("pt"),
        "source": raw.get("source"),
        "title_or_text": raw.get("text"),
        "time": raw.get("time"),
        "url": raw.get("url"),
        "image_url": raw.get("imgUrl"),
        "heat": raw.get("h"),
    }
    if include_raw:
        item["raw"] = raw
    return item


def event_imports(
    session: requests.Session, event_id: str, limit: int | None, include_raw: bool
) -> dict[str, Any]:
    data = get_json(session, "analyGuoziwei/importLine.do", {"eventId": event_id, "page": 1})
    imports = data.get("imports") or []
    normalized = [normalize_import(item, include_raw) for item in imports]
    if limit is not None:
        normalized = normalized[:limit]
    return {
        "state": bool(imports),
        "event_id": event_id,
        "total_imports_returned_by_api": len(imports),
        "imports": normalized,
        **maybe_raw(data, include_raw),
    }


def keyword_links(
    session: requests.Session,
    keyword: str,
    page: int,
    topic_limit: int | None,
    links_per_topic: int,
    include_raw: bool,
) -> dict[str, Any]:
    data = post_json(session, "index/search.do", {"name": keyword, "page": page})
    if not data.get("state"):
        return {
            "state": False,
            "keyword": keyword,
            "message": "Authenticated token is missing, expired, or rejected.",
            **maybe_raw(data, include_raw),
        }

    raw_events = data.get("events") or []
    if topic_limit is not None:
        raw_events = raw_events[:topic_limit]

    topics = []
    for raw_event in raw_events:
        topic = normalize_event(raw_event, include_raw)
        if topic["id"]:
            imports_data = event_imports(
                session,
                topic["id"],
                limit=links_per_topic,
                include_raw=include_raw,
            )
            topic["link_count_returned_by_api"] = imports_data.get("total_imports_returned_by_api")
            topic["links"] = imports_data.get("imports", [])
        else:
            topic["link_count_returned_by_api"] = 0
            topic["links"] = []
        topics.append(topic)

    tags = sorted(data.get("tags") or [], key=lambda item: item.get("count", 0), reverse=True)
    if topic_limit is not None:
        tags = tags[:topic_limit]

    return {
        "state": True,
        "keyword": keyword,
        "page": page,
        "pages": data.get("pages"),
        "count": data.get("count"),
        "tags": tags,
        "topics": topics,
        **maybe_raw(data, include_raw),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Search ef.zhiweidata.com hot topics and links.")
    parser.add_argument("--keyword", default="AI", help="Keyword for index/search.do.")
    parser.add_argument("--tag", default="AI", help="Tag for index/searchEventByTags.do.")
    parser.add_argument("--event-id", help="Event id for detail/context endpoints.")
    parser.add_argument("--page", type=int, default=1)
    parser.add_argument("--limit", type=int, default=10, help="Limit normalized tags/events/imports.")
    parser.add_argument(
        "--links-per-topic",
        type=int,
        default=10,
        help="Article/video/propagation links to return per topic in keyword-links mode.",
    )
    parser.add_argument("--cookie", default=os.getenv("ZHIWEI_COOKIE"))
    parser.add_argument("--token", default=os.getenv("ZHIWEI_TOKEN"))
    parser.add_argument("--insecure", action="store_true", help="Disable TLS certificate verification.")
    parser.add_argument("--raw", action="store_true", help="Include raw API responses.")
    parser.add_argument(
        "--mode",
        choices=[
            "all",
            "login",
            "keyword",
            "tag",
            "near-top",
            "event-detail",
            "event-context",
            "event-imports",
            "keyword-links",
        ],
        default="all",
    )
    parser.add_argument(
        "--no-public-preview",
        action="store_true",
        help="Do not add generalView=view to tag search.",
    )
    args = parser.parse_args()

    session = build_session(args.cookie, args.token, args.insecure)
    result: dict[str, Any] = {}

    if args.mode in {"all", "login"}:
        result["login"] = check_login(session)
    if args.mode in {"all", "keyword"}:
        result["keyword_search"] = keyword_search(
            session, args.keyword, args.page, args.limit, args.raw
        )
    if args.mode == "keyword-links":
        result["keyword_links"] = keyword_links(
            session,
            args.keyword,
            args.page,
            args.limit,
            args.links_per_topic,
            args.raw,
        )
    if args.mode in {"all", "tag"}:
        result["tag_search"] = tag_search(
            session,
            args.tag,
            args.page,
            public_preview=not args.no_public_preview,
            limit=args.limit,
            include_raw=args.raw,
        )
    if args.mode in {"all", "near-top"}:
        result["near_top"] = near_top(session, args.limit, args.raw)
    if args.event_id and args.mode in {"all", "event-detail"}:
        result["event_detail"] = event_detail(session, args.event_id, args.raw)
    if args.event_id and args.mode in {"all", "event-context"}:
        result["event_context"] = event_context(session, args.event_id, args.raw)
    if args.event_id and args.mode in {"all", "event-imports"}:
        result["event_imports"] = event_imports(session, args.event_id, args.limit, args.raw)

    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
