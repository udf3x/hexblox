# HexBlox setup (Windows, everything on one machine)

This is the BubbaBlox v2 codebase, fixed up and rebranded. The game server is the
2016 RCCService in `RCCService/` (the default path in `GameServer.cs`). The 2015/2017/2018/2020
folders are still there and still wired up, but have had less testing.

## What you need installed

| Tool | Version | Used by |
| --- | --- | --- |
| .NET SDK | 6.0 or newer (8.0 works) | `Roblox/Roblox.Website` |
| Node.js | 18 or newer | frontend, renderer, admin |
| PostgreSQL | 17 recommended (16 works; ignore the one `transaction_timeout` error) | database |
| Python | 3.12 | asset validation, the tools below |
| Go | 1.20+ | asset validation |

`redis-server.exe` is already in the repo root.

## 1. One-time setup

```bat
setup.bat
```

This creates the storage folders, copies every `*.example.json` to its real name (existing
files are kept) and builds the renderer and frontend.

## 2. Fill in the secrets

Open `Roblox\Roblox.Website\appsettings.json` and replace every `CHANGE_ME`. Each secret must
be at least 24 characters. The site will **refuse to start** while any of them is missing or
still a placeholder, which is deliberate: an empty key used to let requests that didn't send it
through. Generate values with:

```bat
powershell -c "[guid]::NewGuid().ToString('N')+[guid]::NewGuid().ToString('N')"
```

These values must match between files:

| appsettings.json | renderer\config.json |
| --- | --- |
| `Render:Authorization` | `authorization` |
| `BotAuthorization` | `websiteBotAuth` |

Also set:
- `Postgres`: your database password
- `OwnerUserId`: the user id of **your** account. It gets full admin. Before this change,
  user ids 1 and 12 had hardcoded powers.
- `Webhook` / `SignupWebhook`: optional Discord webhooks. Leave them empty to disable.

## 3. Database

```bat
psql -U postgres -c "CREATE DATABASE hexblox;"
psql -U postgres -d hexblox -f api\sql\schema.sql
```

## 4. Your domain (must be exactly 10 characters, like `bbblox.org`)

The RCC and client `.exe` files have the domain compiled in as fixed-length text, so it can
only be swapped for a domain of the same length.

```bat
python tools\set_domain.py yourdom.xyz            &rem dry run, shows what will change
python tools\set_domain.py yourdom.xyz --apply
```

It patches the binaries (originals are kept as `*.orig`), updates the RCC `AppSettings.xml`
and config files, and prints:
- the `BaseUrl` to put in `appsettings.json` (`http://www.yourdom.xyz`)
- the list of hostnames (`www.`, `api.`, `assetgame.` …) the binaries use.

**Testing on one machine:** add those hostnames to
`C:\Windows\System32\drivers\etc\hosts` as `127.0.0.1 www.yourdom.xyz` etc. (edit as
Administrator). The binaries call those names, so `localhost` on its own isn't enough.

## 5. Script-signing keys (required, or no game will start)

Join scripts are RSA-signed by the website, and the clients and RCC only run scripts signed by
the key compiled into them. The original author's private key is not in this repo, so make
your own and put the public halves into the binaries:

```bat
pip install cryptography
cd Roblox\Roblox.Website\RSA
python Generate.py
cd ..\..\..
python tools\set_rsa_key.py            &rem dry run
python tools\set_rsa_key.py --apply
```

Keep `Roblox\Roblox.Website\RSA\*.pem` private and backed up. Anyone who has them can make
your clients run any Lua. They are gitignored.

Run `set_domain.py` and `set_rsa_key.py` against the **same** copies of the binaries you
hand out to players. Players need the patched client.

## 6. Start everything

```bat
runall.bat
```

Order: Redis, frontend (port 3000), RCCService (SOAP on 6001, used by the renderer), renderer
(3040/3189), asset validation (4300/3030), then the website (port 80). Game servers are started
on demand by the website, each on its own RCC: SOAP on a random 50000–60000 port, game traffic
on the ports in `GameServer:AllowedNetworkPorts`.

Everything except the website listens on 127.0.0.1 only.

## Before you put this on a VPS

1. **Firewall.** Only open 80/443 (website) and the UDP ports in
   `GameServer:AllowedNetworkPorts`. **Never** expose 6001 or 50000–60000: RCCService's SOAP
   port has no authentication, and anyone who can reach it can run code on the server. Also
   keep closed: 3000, 3030, 3040, 3189, 4300, 5432 (Postgres), 6379 (Redis).
2. **HTTPS** in front of the site (for example Caddy or IIS with a certificate). Session
   cookies are marked `Secure`.
3. **Run RCCService as a separate low-privilege Windows user.** User-uploaded places run inside
   it, and old RCC builds have known sandbox escapes.
4. Set a Redis password (`requirepass` in `redis.conf`) and a strong Postgres password.
5. Change `Urls` in `appsettings.json` to `http://0.0.0.0:80` (or keep `localhost` behind a
   reverse proxy), and point `BaseUrl` at your real domain.
6. Create DNS A records for every hostname `set_domain.py` printed (or a wildcard `*.`).

## Known remaining issues (not fixed)

- `login/negotiate.ashx?suggest=` sets the session cookie to whatever value it's given (login
  CSRF / session fixation). The old client depends on this endpoint, so it was left alone.
- Discord login/signup/reset flows send no OAuth `state` parameter.
- `EncryptWithKey` in `Login.cs` uses AES-CBC with a zero IV and no MAC (set a strong
  `DiscordKey`).
- `BypassController` `membership` endpoint lets any logged-in user pick the top membership
  tier. That may be intended.
- The landing page (`api/public/Data/index.html`) now loads its CSS/JS straight from Roblox's
  CDN, not through the original author's proxy. Add your own logo at
  `api/public/img/hexblox-logo.png` (and `discord.png`).
- There is no `/download` page yet. Host the patched client installer and link it in
  `2016-roblox-main/components/navbar/components/navigationLinks.js`.
- The Discord invite links say `https://discord.gg/YOUR_INVITE`. Replace them with yours.
