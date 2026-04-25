# Zhiwei Data API Notes

Source site: `https://ef.zhiweidata.com`

These notes summarize the endpoints confirmed while planning a Hermes skill for hot news/topic retrieval.

## Session

Use a normal browser login for WeChat authentication. The site stores the usable auth credential in `localStorage.token` and sends it on API requests as a request header named `token`. Cookie storage may contain only analytics cookies.

The probe script accepts the token through either:

```powershell
$env:ZHIWEI_TOKEN = "..."
python tools\zhiwei_probe.py --mode all --keyword AI --tag AI --insecure
```

or:

```powershell
python tools\zhiwei_probe.py --token "..." --mode all --keyword AI --tag AI --insecure
```

`--insecure` is currently useful on this Windows environment because Python can fetch the site while PowerShell/curl had TLS/proxy issues.

## Common Headers

Use:

```text
User-Agent: Mozilla/5.0 ...
Referer: https://ef.zhiweidata.com/search/searchTag?tagName=AI
X-Requested-With: XMLHttpRequest
Cookie: <user authorized login cookie, when needed>
token: <localStorage token, when authenticated endpoints are needed>
```

The local shell has proxy variables pointing at `127.0.0.1:9`; scripts should use `requests.Session().trust_env = False`.

## Login Check

```text
POST /getUser.do
```

Unauthenticated or missing-token response:

```json
{"state": false, "message": "登录失败"}
```

## Keyword Search

```text
POST /index/search.do
```

Parameters:

```json
{"name": "AI", "page": 1}
```

This endpoint powers the full keyword search page, including tag results and event results.

Expected successful shape:

```json
{
  "pages": 1,
  "count": 1,
  "tags": [{"name": "AI", "count": 36}],
  "events": []
}
```

Unauthenticated response:

```json
{"state": false}
```

## Tag Event Search

```text
POST /index/searchEventByTags.do
```

Authenticated/full parameters:

```json
{"tag": "AI", "page": 1}
```

Public preview parameters:

```json
{"tag": "AI", "page": 1, "generalView": "view"}
```

Confirmed public-preview response includes:

```json
{
  "code": "200",
  "state": true,
  "data": {
    "pages": 8,
    "count": 36,
    "haveNext": 1,
    "events": [
      {
        "id": "c7865a819323038e10178329",
        "name": "曝爱奇艺与深度合作艺人签约AI授权",
        "fristType": "企业",
        "type": "企业",
        "infExponent": 78.6,
        "descript": "...",
        "day": "2026-04-15",
        "tags": "企业/政务机构,爱奇艺;事物,AI剧集;行业/产业,AI;行为,签约;",
        "img": "ScreenShot_2026-04-15_155828_419.png",
        "hasPermission": true
      }
    ]
  }
}
```

Event page URL:

```text
https://ef.zhiweidata.com/event/{eventId}/profileV2
```

Event image URL:

```text
https://ef.zhiweidata.com/img/event.do?name={img}
```

## Near Top Events

```text
POST /index/nearTop.do
```

No parameters required. This endpoint worked without login.

Response shape:

```json
[
  {
    "eventId": "072614186812b63e10178227",
    "name": "《乘风2026》开播",
    "type": "娱乐",
    "infExponent": 93.4,
    "startTime": "2026-03-28 00:00:00",
    "importMedias": ["新华网", "环球网"],
    "imgUrl": "ScreenShot_2026-04-08_141001_149.png"
  }
]
```

## Event Detail

```text
POST /analyGuoziwei/eventAnaly.do
```

Parameters:

```json
{"eventId": "c7865a819323038e10178329"}
```

`eventId` is required. `eventid` returns `事件不存在`.

Response shape:

```json
{
  "state": true,
  "eventId": "c7865a819323038e10178329",
  "name": "曝爱奇艺与深度合作艺人签约AI授权",
  "type": "企业",
  "inf": 78.6,
  "imgUrl": "ScreenShot_2026-04-15_155828_419.png",
  "descript": "..."
}
```

## Event Propagation / News Links

```text
GET /analyGuoziwei/importLine.do
```

Parameters:

```json
{"eventId": "c7865a819323038e10178329", "page": 1}
```

Confirmed response includes `imports`, often hundreds of items. Each item can be a media article, Weibo post, or other propagation item:

```json
{
  "eventId": "c7865a819323038e10178329",
  "pt": "media",
  "source": "IT之家",
  "text": "广告人物脖子扭到后背：网易云音乐称合作平台未经许可进行 AI 二创，爱奇艺称已做下线处理",
  "time": "2026-04-15 09:37:31",
  "url": "https://finance.sina.cn/tech/2026-04-15/detail-inhupvff8509061.d.html",
  "imgUrl": "IT之家.jpg"
}
```

This is the best endpoint found for "news links" under a hot event.

## Probe Script

Current helper:

```text
scripts/zhiwei_hot_news.py
```

Useful commands:

```powershell
python scripts\zhiwei_hot_news.py --mode keyword-links --keyword OpenClaw --limit 10 --links-per-topic 10 --token "$env:ZHIWEI_TOKEN" --insecure
python scripts\zhiwei_hot_news.py --mode all --keyword AI --tag AI --limit 5 --insecure
python scripts\zhiwei_hot_news.py --mode event-imports --event-id c7865a819323038e10178329 --limit 5 --insecure
python scripts\zhiwei_hot_news.py --mode keyword --keyword AI --token "$env:ZHIWEI_TOKEN" --insecure
```

Default output omits raw API payloads. Add `--raw` for debugging.
