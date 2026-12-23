# PleasePrintit API

🇩🇪 [Deutsche Version](API.md)

A small HTTP interface so that other programs can report to PleasePrintit. The typical use is a script next to the printer that
marks an order as printed and hands over the **measured** filament consumption, so friends see the real cost instead of the estimate.

- Base path: `/api/v1/`
- Format: JSON in, JSON out (`Content-Type: application/json`)
- Sign-in: a token in the `Authorization` header. No cookies, no session.
- Not available in demo mode.

## Tokens

The workshop creates tokens under **Settings → Preview & slicer → Interface (API)**.

- Give the token a name (for example `OpenSpoolMan`) and tick the permissions it needs.
- The token (`ppp_…`) is shown **once**. Copy it right away. PleasePrintit stores only a SHA-256 fingerprint of it, so a lost token cannot be read back, only revoked and replaced.
- The list shows when a token was created and last used. **Revoke** switches it off at once.
- Treat a token like a password: use HTTPS (`PUBLIC_URL`), do not put it in a URL or a public repository.

Send it on every request:

```
Authorization: Bearer ppp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

A token never gives access to the web interface, accounts, settings or files. It can only do what its permissions allow.

### Permissions (scopes)

| Scope | Allows |
|---|---|
| `orders:write` | Set an order to `geplant` or `gedruckt` and report measured consumption |

More permissions can be added later without changing existing tokens.

## Report status and consumption

Two addresses do the same thing. They differ in how the order is found.

```
POST /api/v1/orders/{id}/status      order by ID
POST /api/v1/orders/status           order by G-code file name ("file" in the body)
```

Request body:

| Field | Type | Required | Meaning |
|---|---|---|---|
| `status` | string | yes | `geplant` (print started) or `gedruckt` (print finished) |
| `file` | string | only without `{id}` | G-code file name of the order. Matches the one order with status `geplant` that has this file name |
| `used` | list | no | Measured consumption, see below. Replaces anything reported before for this order |

Each entry of `used`:

| Field | Type | Required | Meaning |
|---|---|---|---|
| `filament` | string | yes | Filament type as named in PleasePrintit, e.g. `PLA`. Matching the price is case-insensitive |
| `color` | string | no | Color name, shown to the friend |
| `grams` | number | yes | Grams used, above 0 and up to 100000 |

At most 20 entries.

Example:

```bash
curl -X POST https://print.example.org/api/v1/orders/42/status \
  -H "Authorization: Bearer $PPP_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status": "gedruckt",
       "used": [{"filament": "PLA", "color": "Black", "grams": 31.4},
                {"filament": "PLA", "color": "White", "grams": 12.1}]}'
```

By file name:

```bash
curl -X POST https://print.example.org/api/v1/orders/status \
  -H "Authorization: Bearer $PPP_TOKEN" -H "Content-Type: application/json" \
  -d '{"file": "bracket.gcode", "status": "gedruckt", "used": [{"filament": "PETG", "grams": 55}]}'
```

Python:

```python
import requests

r = requests.post(
    "https://print.example.org/api/v1/orders/42/status",
    headers={"Authorization": f"Bearer {token}"},
    json={"status": "gedruckt", "used": [{"filament": "PLA", "color": "Black", "grams": 31.4}]},
    timeout=10,
)
r.raise_for_status()
print(r.json())
```

Response `200`:

```json
{"id": 42, "status": "gedruckt",
 "used": [{"filament": "PLA", "color": "Black", "grams": 31.4},
          {"filament": "PLA", "color": "White", "grams": 12.1}]}
```

### What happens

- The status change follows the same rules as in the web interface. If the price is not agreed yet, or the order is not paid yet in prepay mode, it is **rejected with `409`** and nothing changes.
- The friend gets the usual status message (mail, ntfy, Apprise or push, as they set it up). If `used` was sent, that message already shows **measured** weight and cost.
- With measured consumption the order shows **Cost (measured)** instead of **Cost (estimate)**. The cost is grams × price per kg of the matching filament (as entered under *Settings → Filaments*). If one of the filaments has no price, no cost is shown.
- A price that was already fixed or paid stays as it is. Measured values only change what is shown as cost.
- Repeating the same call changes nothing: the status stays, and `used` replaces the earlier values instead of adding to them.
- Only `geplant` and `gedruckt` can be set. Rejecting, shipping and delivering stay manual. An order that is rejected, shipped or delivered cannot be changed, and a printed order cannot go back to `geplant`.

## Errors

Errors are JSON: `{"error": "text"}`. The text is English and meant for logs, not for end users.

| Code | Meaning |
|---|---|
| `400` | Body is not a JSON object, `status` or `used` is invalid, or neither `{id}` nor `file` was given |
| `401` | No token, a wrong one, or a revoked one |
| `403` | The token lacks the needed permission, or the demo mode is on |
| `404` | No such order, or no planned order with this `file` |
| `405` | Wrong HTTP method for this address |
| `409` | Several planned orders share the `file` (use the ID), the order is already rejected, shipped or delivered, or the price or payment rules forbid the change |

## Notes for integrators

- Use the ID when you can. `file` is a convenience for programs that only know the G-code name, and it only finds orders with status `geplant`. Mark the order as planned in PleasePrintit before the print starts.
- Calls are processed one after another. Keep the timeout short and do not retry endlessly: a `409` will not fix itself.
- The API does not need the CSRF token of the web forms.
- Changes to this page and to the API are listed in the [changelog](../CHANGELOG.en.md).
