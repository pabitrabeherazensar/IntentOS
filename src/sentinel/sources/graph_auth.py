"""Delegated Microsoft sign-in by device code (DAT-5). No client secret, no application permissions.

`sentinel-graph-login` signs in once in a terminal. The MCP server only ever calls `token()`, which is silent:
if the user is not signed in it raises AuthRequired with a plain message, and never prompts.
The token cache is a git-ignored local file (proposed exception EXC-9: DAT-7 says vault).
"""
import os
from pathlib import Path

# Read-only delegated scopes. MSAL adds offline_access (refresh token) itself and rejects it if listed.
SCOPES = ["User.Read", "Team.ReadBasic.All", "Channel.ReadBasic.All", "ChannelMessage.Read.All", "Mail.Read.Shared"]
NOT_SIGNED_IN = "You are not signed in to Microsoft 365. Run `sentinel-graph-login` in a terminal first."


class AuthRequired(Exception):
    pass


class GraphAuth:
    def __init__(self, tenant_id, client_id, cache_path, app=None):
        self.tenant_id, self.client_id, self.cache_path = tenant_id, client_id, Path(cache_path)
        self._app_obj, self._cache = app, None

    def _app(self):
        if self._app_obj is None:
            if not self.tenant_id or not self.client_id:
                raise AuthRequired("Set sources.tenant_id and sources.client_id in "
                                   ".sentinel/config/project.yaml before signing in.")
            import msal  # imported only when really signing in; tests inject a fake app

            self._cache = msal.SerializableTokenCache()
            if self.cache_path.exists():
                self._cache.deserialize(self.cache_path.read_text(encoding="utf-8"))
            self._app_obj = msal.PublicClientApplication(
                self.client_id, authority=f"https://login.microsoftonline.com/{self.tenant_id}",
                token_cache=self._cache)
        return self._app_obj

    def _save(self):
        if self._cache is not None and self._cache.has_state_changed:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(self._cache.serialize(), encoding="utf-8")
            try:
                os.chmod(self.cache_path, 0o600)
            except OSError:
                pass

    def login(self, say=print) -> str:
        """Device-code sign-in. Run from a terminal only."""
        import sentinel.net  # noqa: F401  (OS certificate store for corporate TLS)

        app = self._app()
        flow = app.initiate_device_flow(scopes=SCOPES)
        if "user_code" not in flow:
            raise AuthRequired("Could not start sign-in. Check tenant_id and client_id, and that public client "
                               "flows are allowed for the app registration.")
        say(flow["message"])
        result = app.acquire_token_by_device_flow(flow)
        if "access_token" not in result:
            raise AuthRequired(f"Sign-in failed ({result.get('error', 'unknown')}).")
        self._save()
        return (result.get("id_token_claims") or {}).get("preferred_username", "signed in")

    def token(self) -> str:
        app = self._app()
        accounts = app.get_accounts()
        if not accounts:
            raise AuthRequired(NOT_SIGNED_IN)
        result = app.acquire_token_silent(SCOPES, account=accounts[0])
        if not result or "access_token" not in result:
            raise AuthRequired(NOT_SIGNED_IN)
        self._save()
        return result["access_token"]
