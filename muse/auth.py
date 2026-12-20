"""OAuth provider for one private video feed. Uses the MCP SDK for PKCE, DCR and bearer validation."""
from dataclasses import dataclass
import hashlib
import html
import re
import secrets
import time

from mcp.server.auth.provider import (
    AccessToken, AuthorizationCode, AuthorizeError, RefreshToken,
    RegistrationError, TokenError, construct_redirect_uri,
)
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from starlette.responses import HTMLResponse, PlainTextResponse, RedirectResponse

SCOPE = "video.read"
SLOTS = ("one", "two")
MUSE_ORIGINS = ("https://agent.meta.ai", "https://muse.ai")
CALLBACKS = tuple(origin + "/api/hatch/oauth/callback" for origin in MUSE_ORIGINS)


@dataclass
class Pending:
    until: int
    pin: str
    params: object
    client_id: str


def valid_redirect(uri):
    return str(uri) in CALLBACKS


class Link:
    def __init__(self, base, directory, grants):
        self.base = base
        self.resource = base + "/mcp"
        self.directory = directory
        self.grants = grants
        # Some Muse app versions ask for a pre-registered public client ID.
        # The ID confers no access: the same PKCE and Telegram flow applies.
        self.muse = OAuthClientInformationFull(
            client_id="muse", client_name="Muse", redirect_uris=list(CALLBACKS),
            scope=SCOPE, token_endpoint_auth_method="none")
        self.clients = {}
        self.pending = {}
        self.codes = {}
        self.bearers = {}
        self.refresh = {}
        self.owners = {}
        self.manual = {}

    def prune(self):
        now = time.time()
        for sid, (until, pin) in list(self.manual.items()):
            if until < now:
                self.manual.pop(sid)
                (self.directory / pin).unlink(missing_ok=True)
        for sid, row in list(self.pending.items()):
            if row.until < now:
                self.pending.pop(sid)
                (self.directory / row.pin).unlink(missing_ok=True)
        for table in (self.codes, self.bearers, self.refresh):
            for key, row in list(table.items()):
                if row.expires_at < now or not self.active(row.subject):
                    table.pop(key)
        for key, row in list(self.clients.items()):
            if now - row.client_id_issued_at > 86400 * 31:
                self.clients.pop(key)

    def active(self, subject):
        slot = self.owners.get(subject)
        if slot not in SLOTS:
            return False
        try:
            grant = self.grants / slot
            return (0 <= time.time() - grant.stat().st_mtime < 30 * 86400 and
                    secrets.compare_digest(grant.read_text().strip(), subject))
        except OSError:
            return False

    async def get_client(self, client_id):
        return self.muse if client_id == "muse" else self.clients.get(client_id)

    async def pair(self, request):
        """User-initiated API key flow for Muse's secure bearer credential prompt."""
        self.prune()
        def page(body):
            return HTMLResponse("""<!doctype html><html lang="en"><meta charset="utf-8">
                <meta name="viewport" content="width=device-width, initial-scale=1">
                <title>Muse · Video Updates</title>
                <style>body{font:17px/1.55 system-ui;max-width:32rem;margin:7vh auto;padding:0 1.3rem;color:#172544}
                code,textarea{display:block;padding:12px;background:#eff2ff;overflow-wrap:anywhere;width:100%;box-sizing:border-box;font-size:16px}
                button{background:#135e51;color:white;padding:12px 18px;border:none;border-radius:9px;font:inherit}</style>
                <h1>Video Updates</h1>""" + body + "</html>")
        if request.method == "GET":
            return page("""<p>Muse ko 30 din tak isi chat ka video status, chuni hui history aur video memory
                padhne ka access milega. Naya approval tumhara purana connection hata dega.</p>
                <p>Pehle Muse mein secure Bearer token form kholo. Sirf apni request approve karo.</p>
                <form method="post"><button name="action" value="start">Telegram se verify karo</button></form>""")
        if request.headers.get("origin") != self.base:
            return PlainTextResponse("Invalid origin", 403)
        action = (await request.form()).get("action")
        cookie = "__Host-musepair"
        if action == "start":
            if len(self.manual) >= 48:
                return PlainTextResponse("Try later", 429)
            sid, pin, until = secrets.token_urlsafe(32), secrets.token_hex(6).upper(), int(time.time())+300
            with (self.directory / pin).open("x") as f:
                f.write(str(until))
            self.manual[sid] = (until, pin)
            response = page(f"""<p>5 minute mein apni private @Antigemrobot chat mein ye command bhejo:</p>
                <code>/muse approve {pin}</code><p>Confirmation aane par yahin wapas aao.</p>
                <form method="post"><button name="action" value="finish">Key dikhao</button></form>""")
            response.set_cookie(cookie, sid, max_age=300, secure=True, httponly=True, samesite="strict")
            return response
        sid = request.cookies.get(cookie, "")
        if action != "finish" or sid not in self.manual:
            return PlainTextResponse("Expired. Open /pair again.", 410)
        until, pin = self.manual[sid]
        for slot in SLOTS:
            grant = self.grants / slot
            try:
                issued = grant.stat().st_mtime
                if issued < until-300 or not secrets.compare_digest(grant.read_text().strip(), pin):
                    continue
            except OSError:
                continue
            self.manual.pop(sid)
            (self.directory / pin).unlink(missing_ok=True)
            self.owners = {k:v for k,v in self.owners.items() if v != slot}
            self.owners[pin] = slot
            key = "mv_" + secrets.token_urlsafe(40)
            digest = hashlib.sha256(key.encode()).hexdigest()
            self.bearers[digest] = AccessToken(token=digest, client_id="manual", scopes=[SCOPE],
                resource=self.resource, subject=pin, expires_at=int(issued)+30*86400)
            (self.directory / ("issued-" + slot)).touch(mode=0o600)
            response = page(f"""<p>Sirf Muse ke <strong>Secure Credentials → Bearer token</strong> field mein
                ye key paste karo. Chat, screenshot ya Telegram mein share mat karo.</p>
                <textarea readonly rows="3" spellcheck="false" autocomplete="off">{key}</textarea>
                <p>Key ek baar dikhegi. Save karke page band karo. Muse se video_status chalao.
                Telegram mein /muse check se verify karo. Access hatane ke liye /muse revoke.</p>""")
            response.delete_cookie(cookie, secure=True, httponly=True, samesite="strict")
            return response
        return page("""<p>Approval pending hai. Telegram se approve karo.</p>
            <form method="post"><button name="action" value="finish">Dobara check karo</button></form>""")

    async def register_client(self, client_info):
        self.prune()
        if len(self.clients) >= 512:
            raise RegistrationError("invalid_client_metadata", "Registration capacity reached")
        if (not 1 <= len(client_info.redirect_uris) <= 5 or
                not all(valid_redirect(u) for u in client_info.redirect_uris)):
            raise RegistrationError("invalid_redirect_uri", "Use an HTTPS Meta Muse callback.")
        if client_info.token_endpoint_auth_method not in ("none", "client_secret_basic", "client_secret_post"):
            raise RegistrationError("invalid_client_metadata", "Unsupported client authentication")
        self.clients[client_info.client_id] = client_info

    async def authorize(self, client, params):
        self.prune()
        if (params.resource and params.resource not in (self.resource, self.resource + "/") or
                params.scopes and params.scopes != [SCOPE] or
                not re.fullmatch(r"[a-zA-Z0-9_-]{43}", params.code_challenge) or
                not 1 <= len(params.state or "") <= 3500 or not valid_redirect(params.redirect_uri)):
            raise AuthorizeError("invalid_request", "Check resource, callback and S256 PKCE.")
        if len(self.pending) >= 64:
            raise AuthorizeError("temporarily_unavailable", "Try later.")
        sid = secrets.token_urlsafe(32)
        pin = secrets.token_hex(6).upper()
        row = Pending(int(time.time()) + 300, pin, params, client.client_id)
        with (self.directory / pin).open("x") as f:
            f.write(str(row.until))
        self.pending[sid] = row
        return self.base + "/connect/" + sid

    async def connect(self, request):
        self.prune()
        sid = request.path_params["sid"]
        row = self.pending.get(sid)
        if not row:
            return PlainTextResponse("Expired. Reconnect from Muse.", status_code=410)
        if request.method == "POST":
            if request.headers.get("origin") != self.base:
                return PlainTextResponse("Wrong origin", status_code=403)
            for slot in SLOTS:
                file = self.grants / slot
                try:
                    if (file.stat().st_mtime < row.until - 300 or
                            not secrets.compare_digest(file.read_text().strip(), row.pin)):
                        continue
                except OSError:
                    continue
                self.pending.pop(sid)
                (self.directory / row.pin).unlink(missing_ok=True)
                self.owners = {k: v for k, v in self.owners.items() if v != slot}
                self.owners[row.pin] = slot
                params = row.params
                value = secrets.token_urlsafe(36)
                self.codes[value] = AuthorizationCode(
                    code=value, scopes=[SCOPE], client_id=row.client_id, expires_at=time.time()+90,
                    code_challenge=params.code_challenge, redirect_uri=params.redirect_uri,
                    redirect_uri_provided_explicitly=params.redirect_uri_provided_explicitly,
                    resource=self.resource, subject=row.pin)
                return RedirectResponse(construct_redirect_uri(str(params.redirect_uri),
                                        code=value, state=params.state), status_code=303)
        note = "<p>Approval pending. Telegram se approve karke dobara Continue dabao.</p>" if request.method == "POST" else ""
        host = html.escape(row.params.redirect_uri.host)
        return HTMLResponse(f"""<!doctype html><html lang="en"><meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Connect video updates</title>
        <style>body{{font:17px/1.5 system-ui;max-width:30rem;margin:8vh auto;padding:0 1.4rem;color:#152345}}
        h1{{line-height:1.1}}code{{display:block;padding:.8rem;background:#eef3ff;font-size:16px;overflow-wrap:anywhere}}
        button{{border:0;background:#136351;color:white;border-radius:10px;padding:.8rem 2rem;font:inherit}}
        small{{font-size:.88rem;color:#465265}}</style>
        <h1>Video updates</h1><p><strong>{host}</strong> ko 30 din tak ek chat ka video status, chuni hui history,
        video preferences aur Shorts analytics padhne ki permission milegi. Muse files badal ya render approve nahi kar sakta.</p>
        <p>Sirf tab approve karo jab tumne khud Muse mein Connect dabaya ho. Kisi ke bheje link se yahan aaye ho to page band karo.</p>
        <p>Apni private <strong>@Antigemrobot</strong> chat mein ye command bhejo:</p>
        <code>/muse approve {row.pin}</code>
        <p>5 minute ke andar bot se confirmation milne par yahan wapas aao.</p>
        {note}<form method="post"><button type="submit">Continue to Muse</button></form>
        <p><small>Cancel: page band karo. Access hatane ke liye bot mein /muse revoke bhejo.
        Kabhi bhi apna password ya API key yahan mat daalo.</small></p></html>""")

    async def load_authorization_code(self, client, authorization_code):
        row = self.codes.get(authorization_code)
        if row and row.client_id == client.client_id and self.active(row.subject):
            return row

    def issue(self, subject, client_id):
        if not self.active(subject):
            raise TokenError("invalid_grant")
        for table in (self.bearers, self.refresh):
            for key, item in list(table.items()):
                if item.subject == subject:
                    table.pop(key)
        common = dict(client_id=client_id, scopes=[SCOPE], resource=self.resource, subject=subject)
        now = int(time.time())
        at, rt = secrets.token_urlsafe(40), secrets.token_urlsafe(48)
        slot = self.owners[subject]
        until = int((self.grants / slot).stat().st_mtime) + 30*86400
        ttl = min(3600, until-now)
        if ttl < 1:
            raise TokenError("invalid_grant")
        self.bearers[at] = AccessToken(token=at, expires_at=now+ttl, **common)
        self.refresh[rt] = RefreshToken(token=rt, expires_at=until, **common)
        (self.directory / ("connected-" + slot)).touch(mode=0o600)
        return OAuthToken(access_token=at, refresh_token=rt, expires_in=ttl, scope=SCOPE)

    def record_read(self, subject):
        if not self.active(subject):
            raise PermissionError("Connection expired")
        (self.directory / ("read-" + self.owners[subject])).touch(mode=0o600)

    async def exchange_authorization_code(self, client, authorization_code):
        if self.codes.pop(authorization_code.code, None) is not authorization_code:
            raise TokenError("invalid_grant")
        return self.issue(authorization_code.subject, client.client_id)

    async def load_refresh_token(self, client, refresh_token):
        row = self.refresh.get(refresh_token)
        if row and row.client_id == client.client_id and self.active(row.subject):
            return row

    async def exchange_refresh_token(self, client, refresh_token, scopes):
        if self.refresh.pop(refresh_token.token, None) is not refresh_token or scopes != [SCOPE]:
            raise TokenError("invalid_grant")
        return self.issue(refresh_token.subject, client.client_id)

    async def load_access_token(self, token):
        manual = token.startswith("mv_")
        row = self.bearers.get(hashlib.sha256(token.encode()).hexdigest() if manual else token)
        if row and (row.client_id == "manual") == manual and row.expires_at > time.time() and self.active(row.subject):
            if manual:
                (self.directory / ("connected-" + self.owners[row.subject])).touch(mode=0o600)
            return row

    async def revoke_token(self, token):
        slot = self.owners.pop(token.subject, None)
        if slot:
            for prefix in ("connected-", "read-"):
                (self.directory / (prefix + slot)).unlink(missing_ok=True)
        self.prune()
