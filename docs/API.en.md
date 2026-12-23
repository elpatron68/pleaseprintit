# PleasePrintit API

🇩🇪 [Deutsche Version](API.md)

A small HTTP interface so that other programs can talk to PleasePrintit. Typical uses:

- A script next to the printer reports "printing", "failed" or "printed" and hands over the **measured** filament consumption, so friends see the real cost instead of the estimate.
- A program that keeps track of your filament reads all consumption, including failed prints.
- A bot (chat, website) creates orders.
- Home Assistant, n8n and similar tools get notified by **webhook** as soon as something happens.

- Base path: `/api/v1/`
- Format: JSON in, JSON out (`Content-Type: application/json`)
- Sign-in: a token in the `Authorization` header. No cookies, no session.
- Times: ISO 8601 in the server's local time without a time zone, e.g. `2026-12-23T14:18`.
- Not available in demo mode.

## Tokens

The workshop creates tokens under **Settings → Preview & slicer → Interface (API)**.

- Give the token a name (e.g. `OpenSpoolMan`) and tick the permissions it needs.
- The token (`ppp_…`) is shown **once**. Copy it right away. PleasePrintit stores only a SHA-256 fingerprint of it, so a lost token cannot be read back, only revoked and replaced.
- The list shows when a token was created and last used. **Revoke** switches it off immediately.
- Treat it like a password: use HTTPS (`PUBLIC_URL`), never put it in an address or a public repository.

Send it with every request:

```
Authorization: Bearer ppp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

A token never gives access to the web interface, accounts, settings or files. It can only do what its permissions allow.

### Permissions (scopes)

| Scope | Allows |
|---|---|
| `orders:read` | Read orders and all consumption (`GET`) |
| `orders:write` | Report the state of an order (`geplant`, `druckt`, `fehlgeschlagen`, `gedruckt`) and hand over measured consumption |
| `orders:create` | Create orders, for a friend or for the workshop. It is **not** ticked by default when you create a token |

Give a program exactly the scopes it needs. A webhook needs no token (see below).

## The order

Every address that returns an order returns this object:

```json
{"id": 42, "title": "Holder", "url": "https://example.org/holder", "status": "geplant",
 "user": "ben", "filament": "PLA", "color": "Red", "qty": 2, "print_file": "holder.gcode",
 "note": "Please not before next week", "created": "2026-12-23T14:18",
 "print_state": "fehlgeschlagen", "print_state_at": "2026-12-23T15:02", "print_note": "Spaghetti",
 "used": [{"filament": "PLA", "color": "Red", "grams": 30.0}],
 "wasted": [{"filament": "PLA", "color": "Red", "grams": 20.0}]}
```

| Field | Meaning |
|---|---|
| `status` | `neu`, `geplant`, `gedruckt`, `abholung`, `abgeholt`, `unterwegs`, `zugestellt` or `abgelehnt` (new, planned, printed, pickup, picked up, shipping, delivered, rejected) |
| `user` | The friend's user name, `null` for workshop orders |
| `url` | The order's link, `null` for placeholders and uploaded files |
| `note` | The note the friend left for the workshop |
| `print_state` | `druckt` (printing), `fehlgeschlagen` (failed) or `null`. It applies to the current status only and disappears with the next status change |
| `used` | Measured consumption of the good print. This is what the friend is charged for |
| `wasted` | Consumption of failed prints. The friend is **never** charged for it, but it counts in the statistics |

Deliberately never included: email addresses, the workshop's internal note, payments and prices.

## Reading

```
GET /api/v1/orders              list, oldest first
GET /api/v1/orders/{id}         one order
GET /api/v1/usage               all measured consumption
```

All three need `orders:read`.

`GET /orders` accepts these query parameters:

| Parameter | Meaning |
|---|---|
| `status` | Only orders with this status, e.g. `?status=geplant` |
| `limit` | 1 to 200, default 50 |
| `after` | Only orders with a larger ID. For the next page use the last ID of the previous one |

Response: `{"orders": [ … ]}`

`GET /usage` is for programs that keep track of filament. Each row is one consumption:

```json
{"usage": [{"id": 7, "order_id": 42, "filament": "PLA", "color": "Red", "grams": 20.0, "failed": true, "at": "2026-12-23T15:02"}]}
```

`limit` (1 to 500, default 100) and `after` (larger row `id`) work as above. If an order's consumption is reported again later, new rows appear. For each order the state from `GET /orders/{id}` is authoritative.

## Report status and consumption

Two addresses do the same thing. They differ in how the order is found.

```
POST /api/v1/orders/{id}/status      order by ID
POST /api/v1/orders/status           order by G-code file name ("file" in the body)
```

Both need `orders:write`. Request body:

| Field | Type | Required | Meaning |
|---|---|---|---|
| `status` | text | yes | `geplant`, `druckt` (printing), `fehlgeschlagen` (print failed) or `gedruckt` (done) |
| `file` | text | only without `{id}` | G-code file name of the order. Matches the one order in status `geplant` with this file name |
| `used` | list | no | Measured consumption, see below. Not with `druckt` |
| `reason` | text | no | Only with `fehlgeschlagen`: what went wrong, at most 300 characters |

Each entry in `used`:

| Field | Type | Required | Meaning |
|---|---|---|---|
| `filament` | text | yes | Filament type as named in PleasePrintit, e.g. `PLA`. The price is matched ignoring case |
| `color` | text | no | Color name shown to the friend |
| `grams` | number | yes | Grams used, above 0 and at most 100000 |

At most 20 entries.

Example:

```bash
curl -X POST https://print.example.com/api/v1/orders/42/status \
  -H "Authorization: Bearer $PPP_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status": "gedruckt",
       "used": [{"filament": "PLA", "color": "Black", "grams": 31.4},
                {"filament": "PLA", "color": "White", "grams": 12.1}]}'
```

By file name:

```bash
curl -X POST https://print.example.com/api/v1/orders/status \
  -H "Authorization: Bearer $PPP_TOKEN" -H "Content-Type: application/json" \
  -d '{"file": "holder.gcode", "status": "gedruckt", "used": [{"filament": "PETG", "grams": 55}]}'
```

Python:

```python
import requests

r = requests.post(
    "https://print.example.com/api/v1/orders/42/status",
    headers={"Authorization": f"Bearer {token}"},
    json={"status": "gedruckt", "used": [{"filament": "PLA", "color": "Black", "grams": 31.4}]},
    timeout=10,
)
r.raise_for_status()
print(r.json())
```

Response `200`: the [order](#the-order) after the change.

### What happens

- **`geplant` and `gedruckt`** change the order's status. The same rules apply as in the web interface: if the price is not agreed yet, or not paid yet in pay-in-advance mode, the change is **rejected with `409`** and nothing changes. The friend gets the usual status message (email, ntfy, Apprise or push, whatever they set up). If `used` was sent, even this message shows **measured** weight and cost.
- **`druckt` and `fehlgeschlagen`** do not change the status, the order stays `geplant`. They only set the print state (`print_state`), which friend and workshop see in the order. If the order is still `neu`, it is set to `geplant` first. With `fehlgeschlagen` the workshop gets a notification with the `reason`. `gedruckt` or any other status change clears the print state again.
- **Consumption with `geplant` and `gedruckt`:** `used` replaces what was reported before for the good print, and the friend is charged for it. With measured consumption the order shows **Cost (measured)** instead of **Cost (estimate)**. The cost is grams times price per kg of the matching filament (as entered under *Settings → Filaments*). If one of the filaments has no price, no cost is shown.
- **Consumption with `fehlgeschlagen`:** `used` is **appended**, each failed attempt uses material on its own. It never enters the friend's cost, but it appears under `wasted`, in the workshop's statistics and in `GET /usage`.
- A price that is already set or paid stays as it is. The measurements only change what is shown as cost.
- The same call with `gedruckt` twice changes nothing. If you repeat `fehlgeschlagen` with `used`, the consumption is counted a second time.
- Rejecting, pickup, shipping and delivering stay manual. An order that is rejected, offered for pickup, picked up, shipped or delivered cannot be changed, and a printed one cannot be set back to `geplant`, `druckt` or `fehlgeschlagen`.

## Create orders

```
POST /api/v1/orders
```

Needs `orders:create`. The same rules as in the form apply: the filament and color must exist and be in stock, the friend's limit of open orders counts, and the workshop gets its notification for new requests. By link only, files are still uploaded in the browser.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `url` | text | no | Link to the model (`http://` or `https://`). PleasePrintit fetches title and image as in the form |
| `title` | text | yes without `url` | Title, at most 200 characters. With `url` it replaces the page's title |
| `filament` | text | yes, once filaments exist | Name of the type, e.g. `PLA` |
| `color` | text | no | Color name. Without a color (or `Random`) the workshop chooses |
| `qty` | number | no | Quantity, 1 to 50, default 1 |
| `requestor_note` | text | no | Note for the workshop, at most 2000 characters |
| `user` | text | no | The friend's user name. Without `user` the order belongs to the workshop |

Without `url` you get a **placeholder**: an order with neither link nor file. The workshop attaches the file later.

```bash
curl -X POST https://print.example.com/api/v1/orders \
  -H "Authorization: Bearer $PPP_TOKEN" -H "Content-Type: application/json" \
  -d '{"url": "https://www.printables.com/model/123", "filament": "PLA", "color": "Red", "qty": 2, "user": "ben"}'
```

Response `201`: the [order](#the-order). A blocked or unknown friend gives `404`, a full limit gives `409`. There is no protection against duplicates: if a bot sends the same request twice, two orders are created.

## Webhooks

The app can also get in touch by itself. The workshop enters an address under **Settings → Preview & slicer → Webhook** (e.g. the webhook of Home Assistant or n8n) and ticks the events. A **secret** is shown once, which you use to verify that messages are genuine. Addresses on the home network are allowed, redirects are not followed.

| Event | When |
|---|---|
| `order.created` | A new order has arrived (form or API) |
| `order.status` | The status changed (web interface or API) |
| `order.print_state` | The API reported `druckt` or `fehlgeschlagen` |
| `order.comment` | Someone wrote a question or an answer |

The message is a `POST` with JSON:

```json
{"event": "order.status", "at": "2026-12-23T14:30", "order": { … the order … }}
```

`order.comment` adds `"comment": {"by": "ben", "text": "…"}` (`by` is `null` if the workshop wrote it). The **Send test message** button sends a `ping`: `{"event": "ping", "at": "…"}`.

Headers:

| Header | Content |
|---|---|
| `X-PPP-Event` | Name of the event |
| `X-PPP-Delivery` | Number of the message |
| `X-PPP-Timestamp` | Seconds since 1970 when sent |
| `X-PPP-Signature` | `sha256=` and the hex value of HMAC-SHA256 over `<Timestamp>.<body>` with the secret as key |

Verify (Python):

```python
import hashlib, hmac

def genuine(secret: str, headers, body: bytes) -> bool:
    mac = hmac.new(secret.encode(), headers["X-PPP-Timestamp"].encode() + b"." + body, hashlib.sha256).hexdigest()
    return hmac.compare_digest("sha256=" + mac, headers["X-PPP-Signature"])
```

If you want to guard against replay, also check that the timestamp is not too old (e.g. at most a day, because of retries).

Delivery: any `2xx` answer counts as received. Otherwise PleasePrintit tries again after 30 seconds, 5 minutes, 30 minutes, 2, 6 and 12 hours (about 22 hours in total), also after a restart. After that the message is lost. The settings show the latest deliveries. **The order is not guaranteed when messages are retried**, use `at` for that. Answer quickly (within 10 seconds) and do your work afterwards.

## Errors

Errors come as JSON: `{"error": "Text"}`. The text is in English and meant for logs, not for end users.

| Code | Meaning |
|---|---|
| `400` | Body is not a JSON object, a field is missing or invalid (status, `used`, filament, quantity, address …), or neither `{id}` nor `file` was given |
| `401` | No token, a wrong one or a revoked one |
| `403` | The token lacks the permission, or demo mode is on |
| `404` | No such order or friend, or no planned order with this `file` |
| `405` | Wrong HTTP method for this address |
| `409` | Several planned orders have the same `file` (use the ID then), the order is already rejected, in pickup, picked up, shipped or delivered, the price and payment rules forbid the change, or the friend's limit is full |

## Notes for developers

- Use the ID when you have it. `file` is a convenience for programs that only know the G-code name, and it only finds orders in status `geplant`. So set the order to "Planned" in PleasePrintit before the print starts.
- Write requests are processed one after another. Keep the wait short and do not retry endlessly: a `409` does not resolve itself.
- For polling, `GET /orders?status=geplant` is enough. Do not ask more often than needed, a minute is plenty for almost everything. Webhooks exist for fast reactions.
- The API does not need the CSRF token of the forms.
- Changes to this page and to the API are listed in the [changelog](../CHANGELOG.en.md).
