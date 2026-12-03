# Instructions for the Claude session on the PC

Context: this repo (udf3x/hexblox) is BubbaBlox v2 rebranded to HexBlox. A previous Claude
session already fixed and committed a lot (see `git log` and SETUP-HEXBLOX.md): build errors,
game-server SOAP bugs, renderer bugs, and the security holes, including the signed-Lua RCE in
Roblox/Roblox.Website/Controllers/Internal/Other/2014.cs. The website compiles and was
smoke-tested against Postgres. Nothing involving the Windows .exe files was tested:
RCCService, game joins and rendering are all unverified.

Target game server: the 2016 RCCService in `RCCService/` (the default path in
`Roblox/Roblox.Services/Games/GameServer.cs`).

VPS: `root@45.13.239.108`, key `~/.ssh/voxa_vps` (tested, works). It also runs the owner's
other project, Voxa, which has its own custom RCCService that the owner says isn't good.

Do these in order. **Ask the owner before anything that changes the VPS** (installing,
opening ports, stopping or restarting services, editing files).

1. **Look around the VPS read-only first:** OS, what's running, which ports are open (and
   whether a firewall is active), and where Voxa's RCCService lives. Report back before
   changing anything.

2. **Review Voxa's RCCService** against how this repo drives RCC over SOAP
   (`GameServer.cs` StartGameServer and SendSoapRequestToRcc,
   `renderer/src/controllers/index.ts` createSoapRequest). Explain what's wrong with it and
   whether HexBlox's approach should replace it.

3. **Run HexBlox locally on this PC first**, following SETUP-HEXBLOX.md: `setup.bat`,
   secrets, database, then:
   - Domain: the owner hasn't picked one. It must be exactly 10 characters. Ask, then run
     `tools\set_domain.py`.
   - Signing keys: run `Generate.py` in `Roblox\Roblox.Website\RSA`, then
     `tools\set_rsa_key.py --apply`. Without this no game starts.
   - Start with `runall.bat` and get one game join working. If it fails, read the RCC
     console output and the website log before changing code.

4. **Only after it works locally**, plan the VPS deployment using the "Before you put this
   on a VPS" checklist in SETUP-HEXBLOX.md. Never expose RCC ports 6001 or 50000-60000 to
   the internet; only 80/443 and the game UDP ports. Check whether the VPS is Windows or
   Linux first: the RCCService `.exe` files are Windows programs.

Keep the GitHub repo private. Commit fixes as you go.
