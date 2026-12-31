# Sign-in: password, second factor and OIDC (Google and others)

**English** · [Deutsch](de/ANMELDUNG.md)

As of M9a (Tasks 4, 5, 5b and 9) and M9b (Task 16: second factor with TOTP; Task 18:
idle timeout, one's own sessions, signing in again before linking; with the
corrections of the reviews, completed 19.11.2026). Besides signing in with email and password,
a person can sign in through an OpenID Connect provider (OIDC): Google as a ready
template, any other provider with discovery (Keycloak, Entra ID, Authentik …) as
"generic". Optionally, people from allowed domains create an account for themselves on the way;
it waits until an admin approves it.

![The setup wizard's first step: the language and the setup code from the container's log](images/tour/en/01-setup-code.webp)

![The profile: language, time zone, password, two-factor sign-in and the signed-in devices](images/tour/en/29-profile.webp)

## The first person

The first account is the organisation's owner (all rights). It comes into being only
as long as there is **nobody yet** in the installation, in one of three ways:

1. **In the browser, through the setup** (the way of the Docker server stack, since 1.1.0): whoever
   opens a fresh installation sees the setup at `/setup` instead of the sign-in,
   in German or English. It asks for the **setup code** and then
   creates the organisation (name), the owner (name, email address, password by the rules
   below, with organisation, name and address as context), her language and time zone,
   her personal space, "Allgemein" and `#allgemein`, and signs her in; after that
   the page "First steps" (`/welcome`) leads to the next settings. Every API process
   writes the code at every start, as long as the setup is open, to
   its standard output, that is into the container's log (Docker server stack: container `app`
   → Logs; Compose: `docker compose logs app`; Kubernetes: `kubectl logs` of an
   API pod):

   ```
   setup: Einrichtung offen / setup is open: https://wiki.example.org/setup
   setup: Einrichtungscode / setup code: XXXXX-XXXXX-XXXXX-XXXXX
   ```

   The code is the same on all nodes and after every restart (it is derived from
   `HERD_SECRET_KEY` and a random value in the database, not
   stored). Upper and lower case, spaces and dashes do not count.
   Wrong codes count per sender address, at most
   `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE` (30) a minute (429 `setup.limited`); behind
   a proxy the address is right only with `HERD_FORWARDED_ALLOW_IPS`
   ([OPERATIONS.md](OPERATIONS.md#operating-notes)). If two browsers complete at the same time,
   one wins, the other hears "already completed" (409 `setup.completed`).
2. **At start, from the environment:** `HERD_BOOTSTRAP_ADMIN_EMAIL` and
   `HERD_BOOTSTRAP_ADMIN_PASSWORD` (Docker server stack: `ADMIN_EMAIL`, `ADMIN_PASSWORD`; the
   organisation is named after `HERD_BOOTSTRAP_ORG_NAME`). The password must meet the rules below,
   with the organisation's name and the address as context; otherwise
   the start aborts with `bootstrap refused` and exit status 4, without creating anything. The
   Compose reference requires the password; there this is the way.
3. **From a backup:** whoever restores an archive into an empty installation brings
   the people along ([BACKUP.md](BACKUP.md)).

**When the setup is open:** exactly when there is no person (active or
not), the installation was never set up, `HERD_SECRET_KEY` is set and
`HERD_SETUP_ENABLED` is on (default). Without the key or with the switch off it stays
closed (log `setup.unavailable`), and only the way from the environment remains.

**Closed for good:** the first owner, whichever way, closes the
setup in the same transaction; the installation remembers this in the table
`installation_setup`. After that the writing setup routes answer 404
`setup.not_found`, also after a restart and also if every person were later
deleted; `HERD_BOOTSTRAP_ADMIN_*` then create nobody any more (log
`setup.closed_without_people` if they are set). No start writes a
code any more. An installation that already had people before 1.1.0 is closed with the update (the
migration sets the mark).

**Both set:** if `HERD_BOOTSTRAP_ADMIN_*` are set at start and there is nobody,
the owner is created from them; an open setup is thereby closed. Whoever sets up
through the environment and wants the time until the first start without an open setup
sets `HERD_SETUP_ENABLED=false` (Compose, chart `setup.enabled`; the Docker server stack
does not have the switch).

**Start before the migration:** if an API process starts before the database is migrated
(Helm with the bundled PostgreSQL), it reports `setup.not_migrated` and stays
not ready until the migration is done. If there are people already, nothing changes. If only
the new table is still missing (an update), there is nobody and
`HERD_BOOTSTRAP_ADMIN_*` are set, it creates the owner at once, as 1.0.0 did. Otherwise (an
empty database) it catches up after the migration, without a restart, on what a later start
would do: at the first call of a setup route (the sign-in page asks at every
visit), a sign-in with a password (also through the API alone, such as a script)
or the start of a sign-in through a provider it creates the owner from the
environment or opens the setup and writes the code once into the log
(`setup.caught_up`). Other requests never trigger this, and once the process no longer
waits, these three check nothing either. If `HERD_BOOTSTRAP_ADMIN_PASSWORD` is then easy to
guess, it creates nobody, writes the error `bootstrap.refused` once with the
reason (`auth.password_common` or `auth.password_context`, never the password) and
keeps waiting; the sign-in stays 401 until a new password is set and the process is
restarted (a start after the migration then aborts with exit status 4, as
above).

API: `GET /api/setup/status` (always 200 `{"open": true|false}`, nothing else),
`POST /api/setup/code` (`{code}`: 204, 403 `setup.code_invalid`, 429 `setup.limited`)
and `POST /api/setup` (code, organisation, name, address, password, language, time zone:
201 with the account and the session cookie, audit `setup.completed`). Once the setup is
closed, both POSTs answer 404 `setup.not_found` before the content is checked. The
security weighing (the code in the log) is in
[SECURITY.md](SECURITY.md#setup).

## Signing in with a password

The first owner comes into being as described [above](#the-first-person); further accounts
are created by admins under **Administration → People**. There is no self-service reset: an admin
sets a new password, then all of the person's sessions end. Every person changes her
own password in the profile (with the old one).

- **Rules:** 10 to 200 characters, no rules on composition. A password is refused
  if it is on the list of common and breached passwords (`auth.password_common`), and
  one that contains a word from the context: product name, the organisation's name,
  parts of the email address or of the name, each of 4 characters or more (`auth.password_context`).
  Details in [`SECURITY.md`](SECURITY.md#sign-in).
- **Slowing down guessing:** per client address at most `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE`
  (30) attempts a minute, per address and email `HERD_LOGIN_RATE_LIMIT_PER_MINUTE` (5)
  failed attempts; counted in PostgreSQL across all API nodes. No account lock.
- **Session:** a cookie, valid for `HERD_SESSION_TTL_HOURS` (168, that is 7 days) from the
  sign-in, not extended by use. Without use it already ends after
  `HERD_SESSION_IDLE_HOURS` hours (default 24, `0` switches the limit off; ASVS
  V7.3.1, [`SECURITY.md`](SECURITY.md#sessions)): the session notes its last
  use, written at most once a minute; after that the API answers 401
  `auth.session_invalid` and the app shows the sign-in. This end is recorded on the
  session like a sign-out (at the next request, otherwise by the worker); a limit
  made longer or switched off later does not revive it. Use is what
  the person does: an open tab without input does not keep the session alive. The
  live connection (`/api/stream`) never counts; the requests the app makes on its own
  (after a live event, at an interval, on focus) do not count if the tab
  saw no input for more than 60 seconds (pointer, key, mouse wheel, touch, focus, tab
  visible again): the app then sends them with `X-Herd-Unattended: 1`. Conversely,
  a tab in which someone works without the app asking the API (such as only
  typing in the live editor) reports a use at most every 5 minutes
  (`POST /api/auth/me/touch`, 204, no write for the write limit). The
  mark is a hint from an honest browser, no protection against a program
  that keeps the session alive on purpose. Compose sets the value in
  both files, Helm as `api.sessionIdleHours`. Signing out ends it; a
  password change, a deactivation and **Administration → People → "Sign out everywhere"** (audit)
  end all of a person's sessions. A sign-in under way at that moment (password, second
  factor or provider) leaves no session that outlives it: it waits for the change and is judged by it.
- **Several tabs:** the tabs of a browser share one session. If you sign out in one, the others
  show the sign-in at once; if somebody else signs in there, they become that person's. What
  was typed in them and not yet saved is then gone: nothing of yours is stored in the next
  person's name.
- **One's own sessions:** in the profile under "Signed-in devices" every person sees her
  running sessions (browser and system without version, such as "Firefox · Linux",
  sign-in time, last use; "This device" marks her own) and signs out a
  single one or all others ("Sign out all others", ASVS V7.5.2). That ends the session at once, its
  live connections too; audit `user.session_ended` with the session's identifier or
  the number of sessions that were still running, never the device. The description above it
  names the configured limits (`GET /api/auth/me` → `session_limits`:
  `idle_hours`, `null` without an idle timeout, and `ttl_hours`). API: `GET /api/auth/me/sessions` (paginated),
  `DELETE /api/auth/me/sessions/{id}` (another person's or an ended session answers like
  an unknown one: 404 `auth.session_not_found`),
  `POST /api/auth/me/sessions/sign-out-others`. The app does not store a device's
  address.
- **Cookie name:** `HERD_SESSION_COOKIE_NAME` (default `herd_session`); over https
  (or with `HERD_COOKIE_SECURE=true`) it gets the prefix `__Host-`, that is
  `__Host-herd_session` (Secure, HttpOnly, SameSite=Lax, path `/`), over plain http
  it stays `herd_session`. A name that already starts with `__Host-` or `__Secure-`
  stays as it is. Behind
  a reverse proxy the app must recognise https (`HERD_FORWARDED_ALLOW_IPS`), otherwise
  the prefix is missing. **After the update to M9 every person signed in over https is
  signed out once**, because the old cookie without a prefix no longer counts there
  ([OPERATIONS.md](OPERATIONS.md#releases-and-updates)).
- **Second factor:** voluntary with TOTP, also for owners and admins (Jan's answer J3),
  see [below](#second-factor-totp). Nobody has to set it up; whoever needs MFA for everyone
  lets people sign in only through a provider with mandatory MFA.

## Second factor (TOTP)

Every person with a password can switch on a second factor in **Profile → Two-factor sign-in**:
a six-digit code from an authenticator app (TOTP per RFC 6238,
SHA-1, 30 seconds; such as Aegis, FreeOTP, Google Authenticator, 1Password, Bitwarden).
It is voluntary, also for owners and admins (Jan's answer J3).

- **Setting up:** confirm with the current password; the app shows a
  key (160 random bits) once, as a QR code and as text. The QR code is made in the browser
  (no request to a third party). The second factor is switched on only when a
  code from the app is confirmed; then the profile shows **ten
  recovery codes once** (120 random bits each, `ABCDEF-GHIJKL-…`), and all other
  sessions of the person end (they were opened without a second factor). The key
  is stored encrypted (`enc:` under `HERD_SECRET_KEY`) in `user_totp` and is never
  shown, logged or recorded again; the recovery codes only as
  SHA-256.
- **Signing in:** after the right password the app does not open a session yet. It
  answers `202` and remembers a pending sign-in (`sign_in_challenge`, only the
  hash of the random value from the HttpOnly cookie `herd_sign_in`, over https
  `__Host-herd_sign_in`), valid for 5 minutes and usable once. The sign-in page
  then asks for the code or a recovery code
  (`POST /api/auth/login/second-factor`); only then does the session come into being. The same holds
  after a sign-in through an OIDC provider if the person has switched TOTP on:
  the callback leads to `/login?second_factor=totp`.
- **Validity of a code:** the code of the current 30-second step and one
  step before and after it (clock drift, typing time), so at most 90 seconds. Every
  step counts only once: a code is refused after it has been used (also by another
  way), and so is every older one. A recovery code counts exactly once.
- **Slowing down guessing:** wrong codes count per person (`HERD_LOGIN_RATE_LIMIT_PER_MINUTE`,
  5 a minute, whatever for: sign-in, switching off, new codes, access tokens), every
  request of the second step also per client address like the password sign-in
  (`HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE`); after 5 wrong codes a pending
  sign-in is ended (back to the password). The answer is then 429 `auth.too_many_attempts`.
- **Lock:** 10 wrong codes within 24 hours lock the person's second factor
  for an hour (429 `auth.second_factor_locked`, also for a right
  code; signing in, switching off, new codes and access tokens wait that long). The lock
  is in the audit (`user.totp_locked`, as `system`), and the person finds a notice in her
  activity (someone might know her password). A right code
  resets the count; an admin reset of the second factor also lifts the lock.
  Only someone who knows the password or is signed in can trigger it.
- **Switching off:** in the profile with a current code or a
  recovery code. **New recovery codes** (the old ones become invalid)
  with a current code from the app.
- **Device lost:** sign in with a recovery code and set up TOTP
  again. Without a code, an admin resets it under **Administration → People → "Reset
  two-factor"** (`POST /api/admin/users/{id}/totp/reset`, `user.manage`; an owner's
  second factor only an owner; audit `user.totp_reset`). Beforehand the admin
  makes sure who is asking, in the same way as when the account was created
  (in person, through a known callback channel; ASVS V6.4.4). After that the
  person signs in with the password only, until she sets up TOTP again; running sessions
  stay, pending sign-ins end.
- **Access tokens:** whoever has switched TOTP on gives a current code when creating an access token
  (her own or that of an external agent) (403
  `auth.second_factor_required` without, 422 `auth.second_factor_invalid` for a
  wrong one); a token is another way in and should not be easier to get
  than a sign-in.
- **Without a password, without a key:** accounts without a password (only through a provider)
  set up no TOTP; there the provider's second factor applies. Without
  `HERD_SECRET_KEY` the profile does not offer TOTP (409 `totp.no_secret_key`). If
  the key is changed, `scripts/rotate_secrets.py` re-encrypts the TOTP keys
  too ([`AI.md`](AI.md)); if it is lost (or a backup is restored with
  `--without-secrets`), only recovery codes or the
  reset by an admin help.
- **Log:** `auth.sign_in` with `outcome=second_factor` after the first step,
  then `method=password+totp` (or `oidc+recovery_code` …) and `outcome=ok`, or
  `method=second_factor` with the refusal code; never a code, key or cookie.
  Audit: `user.totp_enabled`, `user.totp_disabled`, `user.totp_recovery_codes_renewed`,
  `user.totp_reset`, without content.
- **After an update:** an older version does not know the TOTP tables and would
  sign people with TOTP in with the password only; do not go back to an older version
  once someone has switched TOTP on.

## Requirements (operations)

| Setting | Default | Meaning |
|---|---|---|
| `HERD_PUBLIC_URL` | empty | Required for OIDC: the callback address is `HERD_PUBLIC_URL` + `/api/auth/oidc/<key>/callback`. Without it (or with `http` other than `localhost`) no provider can be switched on (`oidc.public_url_missing`). |
| `HERD_OIDC_ALLOWED_HOSTS` | empty | Private hosts or networks (CIDR, comma-separated) on which a provider may run (a Keycloak in the company network). Empty: only public addresses. Google needs nothing here. |
| `HERD_OIDC_RATE_PER_MINUTE` | 30 | Starts and callbacks per client address and minute, counted in PostgreSQL across all API nodes. |
| `HERD_OIDC_<NAME>` | – | Client secrets that a provider names as `env:HERD_OIDC_<NAME>`. Alternatively the administration stores the secret encrypted (`enc:`, needs `HERD_SECRET_KEY`). |

Compose: both settings are in `compose.yml` and `compose.nodes.yml`; the secrets
`HERD_OIDC_<NAME>` belong in `ai.env` (see `ai.env.example`). Helm: `oidc.allowedHosts`,
`oidc.ratePerMinute`, `oidc.existingSecret` (a Secret with `HERD_OIDC_<NAME>` for the
API pods); with `networkPolicy.enabled`, `oidc.egress` must allow the API pods the way
to the provider (Google: `accounts.google.com`, `oauth2.googleapis.com`,
`www.googleapis.com`, port 443; NetworkPolicy knows no host names, so their
address ranges or public addresses on 443, see `ci/production-values.yaml`).
The rules hold only for the API pods; `networkPolicy.aiEgress` does not cover OIDC,
because OIDC never goes through `HERD_AI_EGRESS_PROXY`. Without `oidc.egress`, "Check"
reports `provider_unreachable`.

All calls to the provider (discovery, token endpoint, JWKS) go through the
egress guard (`core/egress.py`): only https, no redirects, no proxy from the
environment, private addresses only from `HERD_OIDC_ALLOWED_HOSTS`, link-local and
metadata addresses never. `HERD_AI_EGRESS_PROXY` does not apply to OIDC.

## Setting up Google

![Administration → Sign-in: no provider yet, with the buttons to add Google or another provider](images/tour/en/49-sign-in-providers.webp)

The same Google project also serves the calendar, Drive and Gmail; the whole way,
consent screen included, is in [Setting up Google](GOOGLE.md).

1. In the Google Cloud Console choose a project, set up the OAuth consent screen
   (for a Workspace organisation "Internal") and under "Credentials" create an
   **OAuth client ID** of the type **Web application**.
2. In To Herd Cats, under **Administration → Sign-in → Add Google**, enter the client ID
   and client secret from Google (or name the secret as an environment variable
   `HERD_OIDC_…`), optionally set self-registration and domains, and save without
   "On".
3. Copy the **callback address** on the provider's card (also in the **Edit** dialog)
   and enter it at Google for the client as an "Authorized redirect URI".
4. **Check** (discovery and keys are fetched), then **Switch on**: the button
   "Sign in with Google" appears on the sign-in page.

The steps in the Google Cloud Console are not verified here (no access from
the build environment); the labels may differ.

The template fixes (not changeable):

- Issuer `https://accounts.google.com`; `accounts.google.com` also counts as `iss` in the ID token
  (older integrations).
- Scopes `openid email profile`.
- Request with `prompt=select_account`; if exactly one domain (not `gmail.com`)
  is allowed, also `hd=<domain>` – this is only a preselection, the decision
  is made by the `hd` claim in the ID token.
- Google is authoritative for an address if it ends in `@gmail.com` or the
  `hd` claim equals its domain.

**Checked on 15.11.2026** against Google's OpenID Connect reference
(<https://developers.google.com/identity/openid-connect/reference>) and the
discovery document (<https://accounts.google.com/.well-known/openid-configuration>):
both issuer forms, `hd` (Workspace/Cloud organisation, "must be checked" when
access is restricted to domains), `email_verified`, the scopes, `prompt=select_account`,
the `hd` parameter as a simplification of the choice, RS256 as the signing algorithm,
`sub` as the account's key instead of the email. **Not checked:** a real
sign-in against Google (the tests run against the stub `tests/support/oidc_stub.py`).

## Generic provider

Key (in the URL, `a-z0-9-`), name (on the button), issuer (https; the
discovery document at `<Issuer>/.well-known/openid-configuration` must name exactly
this issuer), client ID, optionally client secret (without: public client,
PKCE only), scopes (with `openid`). The client authenticates at the token endpoint with HTTP
Basic. **"Trust this provider's email addresses"** (`trust_email`, default off): only switch it on if
the provider is authoritative for every verified address it reports (your own
company directory, in which nobody can change their own address); then the
first sign-in links an existing account with the same address. **Self-registration**
through a generic provider works only together with this switch (otherwise 422
`oidc.signup_needs_trust`): a provider that does not vouch for the addresses may
not create new accounts under them either. Otherwise, whoever reaches `email_verified`
for `chefin@firma.example` there (a directory in which people maintain their profile
themselves, a directory with several tenants) would get a waiting account under this
address, which an admin might take for that of the boss.

## How a sign-in is decided

1. If the account at the provider (`sub`) is already linked, it signs its person in
   (still awaiting approval: `oidc.account_pending`; deactivated:
   `oidc.account_inactive`; a rejected account no longer exists).
2. Otherwise the email must be present and verified (`email_verified`), otherwise
   `oidc.email_unverified`.
3. If there is an active account with this email, it is linked only if the
   provider is authoritative for the address (Google as above, a generic one only with
   "Trust this provider's email addresses"). Otherwise `oidc.link_refused`: first sign in with the password and link in the
   profile under **Linked accounts**. An account that is awaiting approval
   or deactivated is not linked (codes as in 1).
4. Without an account: self-registration, if the provider allows it **and** names
   domains and, for a generic provider, "Trust this provider's email addresses" is on
   (`oidc.signup_closed` otherwise). The domain of the verified email must be listed
   exactly (lower case, without subdomains, without a trailing dot); with Google
   `hd` must also equal this domain (for `gmail.com` only if
   explicitly listed). Otherwise `oidc.domain_not_allowed`.

## Self-registration and approval

![Administration → People with the tabs "All people" and "Awaiting approval"](images/tour/en/41-people.webp)

Nobody gets into the system without approval (decision J2, plan M9 Task 5b). A self-registered
account is `member`, without a password, language German, has its
personal space and an AI assignment of its own **"no AI"** (costs and
data outflow only after an admin's decision; to be changed in one place,
`SIGNUP_GETS_NO_AI` in `backend/app/modules/oidc/admission.py`). But it comes into being
**deactivated and awaiting approval** (`awaiting_approval_since`): no
session is opened, the person lands on the page "Your account is waiting for approval"
(`/login?error=oidc.account_pending`), and every further sign-in ends there until
a decision is made. Like every deactivated account it does not appear in the directory, in
mentions or pick lists. Audit: `user.self_registered` (by the new person).

- **Notification:** every active person with `user.manage` (owner, admin) gets an
  entry in **Activity** "… registered and is awaiting approval", which leads to the
  list. In the navigation, **Administration → People** shows the number of
  waiting accounts. Events carry only IDs (`user.signup_pending`), never address
  or name.
- **Administration → People → Awaiting approval** (`/admin/users?filter=pending`,
  API `GET /api/admin/users?pending=true`, count `GET /api/admin/users/pending/count`):
  - **Approve** (`POST /api/admin/users/{id}/approve`, body `{"version": n}`): the
    account becomes active, as `member`, still without AI; the person signs in again
    through the provider. She sees open spaces without membership. Audit
    `user.signup_approved`.
  - **Reject** (`POST /api/admin/users/{id}/reject`, same body, answer 204):
    the account is **deleted**, because it was never active, with everything that the
    registration created (link at the provider, personal space,
    its own AI assignment, the admins' notifications) and the memberships
    an admin gave it while it waited. The address is free again afterwards: an
    admin can create the person, or she registers again (then she waits
    again). Audit `user.signup_rejected` only with the account's ID, never address or
    name. Whoever was active once is never deleted, only deactivated.
  - Both name the version read; if someone else has decided or changed it meanwhile,
    the API answers 409 (`users.version_conflict`, `users.not_pending`).
  - If an owner has meanwhile made a waiting account an owner, only an
    owner decides about it (403 `users.owner_only`), as with reactivating.
  - A waiting account is approved, not reactivated
    (`…/reactivate` answers 409 `users.awaiting_approval`), so that every way in
    has an approval entry in the log.
- The role does not change through approval; an admin enables AI in the AI administration
  (remove or set the person's assignment).
- Other ways to an account are already actions of admins or operations and need
  no approval: **Add person** (admin), the first owner from `HERD_BOOTSTRAP_*`
  (only as long as there is nobody), a restore. Linking (profile or
  "Trust this provider's email addresses") creates no account but attaches it to an existing one.

## Linking and unlinking

- **Profile → Linked accounts**: see one's own links, create a new one
  (redirect to the provider, then back to the profile) and unlink. The email at the
  provider need not match for this; an account that is already linked with another person
  is refused (`oidc.identity_taken`).
- **Signing in again before linking** (ASVS V7.5.1): a new account is another
  way into the account, so the app first asks for the current password (dialog
  "Sign in again"; `POST /api/auth/me/identities/{key}/link` with `{"password": …}`).
  Whoever has no password signs in anew in the dialog through "Sign in again through …" at an
  already linked provider (`GET /api/auth/oidc/{key}/start?reauth=true`). The
  app asks the provider for a fresh sign-in (`prompt=login`,
  `max_age=600`); if the ID token names `auth_time`, only a sign-in of the last
  10 minutes counts, otherwise the person comes back to the profile with `link_error=oidc.reauth_stale`.
  The session opened this way (also with TOTP afterwards) links for 10 minutes without
  a password (`user_session.reauth_at`); after that it goes back to the profile. An ordinary
  sign-in through a provider does not count: with a running session at the provider
  it can succeed without any input. Whether the provider really answers `prompt=login` with
  input is its own decision. **Limit:** an ID token without `auth_time`
  counts as fresh. A provider that ignores `prompt=login` and `max_age` and
  does not send `auth_time` thus also lets a silent sign-in count as proof.
  Google, the template, documents neither `prompt=login` nor `max_age` and probably never sends
  `auth_time`: there the proof depends on Google's own prompt. Otherwise 403 `auth.reauth_required`; a wrong password 422 `auth.wrong_password`,
  counted as for the password change (`HERD_LOGIN_RATE_LIMIT_PER_MINUTE` per person).
- **Administration → People → Edit**: with `user.manage` see and unlink every
  person's links (an owner's only as an owner).
- An account without a password keeps its last link (409 `oidc.last_identity`).
- Unlinking ends all other sessions of the person (also one that
  began through this provider); whoever unlinks her own stays signed in in the running session,
  if an admin unlinks it, every session of the person ends.
- Audit: `user.identity_linked` (provider, `via` `email` or `profile`),
  `user.identity_unlinked`; providers: `oidc_provider.created|updated|deleted`. Never
  the subject, the email or a secret.
- Deleting a provider removes all its links and, like unlinking, ends
  every session of the people who were linked with it (such as when the provider
  is considered compromised); only the deleting admin's session stays. Audit
  `oidc_provider.deleted` with the key and the number of people. Switching off ends
  no session: whoever is signed in stays so until the session expires; new
  sign-ins through the provider no longer work.

## Security of the flow

Authorization code with PKCE (S256), `state` and `nonce` (256 bits each; only the
SHA-256 of `state` is stored), valid for 10 minutes, usable once. The flow is bound to the
browser: the cookie `__Host-herd_oidc` (over https: Secure, HttpOnly,
SameSite=Lax, path `/`, without domain; over http for trying out `herd_oidc` with path
`/api/auth/oidc`) carries a value whose hash is on the flow; a callback from another
browser finds no flow (`oidc.flow_invalid`, against login CSRF). The
ID token is checked with PyJWT: only RS256/ES256 (never `none` or HMAC), keys from
the provider's JWKS (stored; an unknown `kid` fetches it anew at most once a
minute; while a new provider's first fetch is under way, a second sign-in waits for it),
`iss` exact, `aud` contains the client ID, `azp` with several audiences,
`exp`/`iat`/`nbf` with 60 s leeway, `nonce`. No userinfo call. After a
restore all open flows are deleted.

Logs name only the provider's key and fixed reasons, never email, name,
subject, code, `state` or tokens; the callback has no trace span (its query carries
one-time values).

## Error codes

On the sign-in page (`/login?error=<code>`) or in the profile (`/profile?link_error=<code>`):

| Code | Meaning |
|---|---|
| `oidc.link_refused` | There is an account with this email, the provider is not authoritative for it. Sign in with the password, link in the profile. |
| `oidc.signup_closed` | No account, self-registration off (or a generic provider without "Trust this provider's email addresses"). |
| `oidc.domain_not_allowed` | The domain is not allowed (with Google: or `hd` does not match). |
| `oidc.email_unverified` | The provider reports no verified email. |
| `oidc.account_pending` | The account (self-registered) is awaiting approval by an admin. |
| `oidc.account_inactive` | The account is deactivated. |
| `oidc.identity_taken` | The account at the provider already belongs to another person. |
| `oidc.flow_invalid` | Expired, already used, from another browser or for another provider. |
| `oidc.denied` | Cancelled at the provider. |
| `oidc.not_found` / `oidc.unavailable` | Provider unknown or switched off. |
| `oidc.rate_limited` | Too many attempts from this address. |
| `oidc.provider_unreachable` | Provider not reachable (egress guard, network, timeout). |
| `oidc.provider_error`, `oidc.issuer_mismatch`, `oidc.id_token_invalid` | The provider's answer is unusable or the ID token is invalid. |
| `oidc.public_url_missing` | `HERD_PUBLIC_URL` is missing (administration). |
| `oidc.reauth_stale` | The new sign-in at the provider before linking is older than 10 minutes (`auth_time`); sign in once more. |

Sessions and linking (answers of the API):

| Code | Meaning |
|---|---|
| `auth.session_invalid` | The session has expired, was ended or was unused for longer than `HERD_SESSION_IDLE_HOURS`: sign in anew. |
| `auth.session_not_found` | Ending a session that is not one's own or has already ended. |
| `auth.reauth_required` | Linking without a password and without a sign-in at the provider in the last 10 minutes. |
| `auth.wrong_password` | The password for confirmation (linking, setting up TOTP, changing the password) is wrong. |

Second factor (answers of the API):

| Code | Meaning |
|---|---|
| `auth.second_factor_invalid` | Code wrong, outside the time window or already used; recovery code unknown or used up. |
| `auth.second_factor_expired` | No pending sign-in (expired, already used, ended after 5 wrong codes, cookie missing, TOTP reset meanwhile, person deactivated): once more with the password. |
| `auth.second_factor_required` | An access token needs a current code. |
| `auth.too_many_attempts` | Too many wrong codes of the person (or requests of the address) in the last minute. |
| `auth.second_factor_locked` | 10 wrong codes in 24 hours: the second factor is locked for an hour. |
| `totp.already_enabled`, `totp.no_setup`, `totp.not_enabled` | Setting up although switched on; confirming without a setup begun; switching off although off. |
| `totp.no_password`, `totp.no_secret_key` | Account without a password; no `HERD_SECRET_KEY` set. |

## Monitoring

Metric `herd_oidc_logins_total{outcome}` (API): per callback and per failed start a fixed outcome (`login`,
`link`, `signup` (new account, awaiting approval), `profile_link` or the code
without `oidc.`, such as `account_pending`). Alert `HerdOidcFailing`:
more than half of the callbacks in 15 minutes failed at the provider
(`provider_unreachable`, `provider_error`, `issuer_mismatch`, `id_token_invalid`),
at least three, for 5 minutes. Signing in with a password keeps working.
