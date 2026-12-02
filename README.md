# HexBlox

Self-hosted legacy game preservation project, based on the BubbaBlox v2 source.

**Start with [SETUP-HEXBLOX.md](SETUP-HEXBLOX.md).** It covers setup, the domain and signing-key
tools in `tools/`, and what to lock down before putting this on a VPS.

The original author's notes are kept below for reference. The specific issues they mention
(the signed-script injection RCE, static/missing API keys, debug-only auth checks, hardcoded
admin ids, leaked webhooks, etc.) have been fixed on this branch. See the git log for details.

---

### Original README

# Known RCE discovered, don’t use or especially selfhost unless you wanna get nuked


No longer maintained. Please do not use this source.\
It's terrible, unoptimized and riddled with issues and vulnerabilities

such as: 
* sysstats being patched
* version compatibility being patched
* clients being insecure
* insecure apis
* site crashing under heavy load
* controller issues
* a lot more, just generally a terrible codebase and the site not being able to handle load. <br> not good if you want a lot of players\
<br>If you want to make a revival, consider using PHP + laravel or the sorts.

