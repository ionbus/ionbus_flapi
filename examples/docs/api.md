# Call a Flapi API from Python

Open [the mirror API](../../APIs/mirror?symbol=AAPL) to see the JSON your
browser receives. It echoes the query parameters and reports the username
Flapi sees. An anonymous request can return `null` for `user`. This field
is informational. Use the server's verified identity for authorization.

The runnable notebook is **APIs/client.ipynb** in your example project.
Open it in VS Code or Jupyter with your Flapi Python environment.
Start with `mode = "local"` and run all cells. The notebook stays in your
project, outside the public static directory.

## Which endpoint should I call?

| Path under the server homepage | Method | What to expect |
| --- | --- | --- |
| `APIs/mirror?symbol=AAPL` | GET or POST | Query parameters and the username as JSON. |
| `APIs/error` | GET or POST | An intentional exception for testing client error handling. |
| `Grids/OrderPage` | GET | A page of orders with optional filtering and sorting. |

Start with the mirror. To test an error, change the request path to
`APIs/error` and inspect the response status and content type before
attempting to decode JSON. The server logs the intentional exception.

## Start with Requests

Paste the example server's homepage, including its prefix, at the prompt.
Use the local URL printed by the server for this first example.

```python
import requests

base = input("Flapi homepage: ").strip().rstrip("/") + "/"
with requests.Session() as session:
    reply = session.get(
        base + "APIs/mirror", params={"symbol": "AAPL"},
        timeout=15, allow_redirects=False,
    )
    reply.raise_for_status()
    if reply.is_redirect or "application/json" not in reply.headers.get("Content-Type", ""):
        raise RuntimeError("Check the URL and login. Expected JSON.")
    print(reply.json())
```

A browser login can make the link work while Python still gets a sign-in
page. Python uses its own session. Choose the method your gateway accepts.

## Cloudflare Access

For a protected application, use its HTTPS homepage as `base`. The origin
is just the scheme and host, including any port. The application URL keeps
the path. Install cloudflared on the machine running Python for user logins.

```python
from urllib.parse import urlsplit
from ionbus_utils.cloudflare_auth import CloudflareAuth

origin = "https://" + urlsplit(base).netloc
auth = CloudflareAuth.interactive(origin=origin, app_url=base)
auth.ensure_authenticated()
print(auth.expires_at)
with auth.requests_session() as session:
    reply = session.get(
        base + "APIs/mirror", params={"symbol": "AAPL"},
        timeout=15, allow_redirects=False,
    )
    reply.raise_for_status()
    print(reply.json())
```

After login, restart the notebook kernel and choose `cached` to reuse the
cloudflared login under the same OS account. If it expires, sign in again
with `interactive`. For a scheduled job, choose `service` and supply the name
of an [encrypted service profile](https://github.com/ionbus/ionbus_utils/blob/main/cloudflare_auth.md#scheduled-scripts-and-services).
Both Access and the application must allow the service identity.

## Other gateways

Use a regular Requests session with HTTPS. For the example Caddy setup,
choose `caddy` in the notebook. It uses the local CA certificate and asks
for a username and password. A proxy such as Nginx configured for HTTP
Basic authentication with a publicly trusted certificate can use `basic`.
For a gateway accepting bearer tokens, choose `bearer` and enter an access
token issued for that API. These modes configure the client. They do not
enable authentication on a Flapi server.

## Ask for five rows

The [orders API](../../Grids/OrderPage?Desk=West&sort=Shares&direction=desc&limit=5&offset=0)
powers the [paged grid](../../Grids/PagedOrders). The notebook uses the same
session to request the five largest West desk orders and turns `rows` into
a pandas DataFrame. Expect 25,000 matches. Change `Desk` to `East` for 75,000
matches, or set `offset=5` for the next five orders.

Keep secrets out of query parameters. The mirror logs its inputs. Clear
notebook outputs before sharing results.
