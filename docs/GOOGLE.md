# Setting up Google

**English** · [Deutsch](de/GOOGLE.md)

The app can use Google in five places: **signing in** with a Google account, **connected
calendars**, **Google Drive**, **Gmail** mailboxes and **copies of the backups**. Each of them needs an OAuth client
at Google that the administration enters in the app. This guide sets up all five in one
Google Cloud project, step by step. You can stop after any part you need: each part works
on its own.

The details of each part stay in its document: [signing in](SIGN-IN.md#setting-up-google),
[calendars](CALENDAR.md#for-administration-setting-up-a-google-app),
[Drive](DRIVE.md#for-the-administration), [mail](MAIL.md#for-the-administration) and
[copies of the backups](BACKUP.md#copies-in-google-drive).

**Note on testing:** the app's side of these connections is tested against simulated
Google services. The steps in the Google Cloud Console follow Google's documentation
(December 2026); Google renames its menus now and then, so a label may differ slightly.

- [Before you begin](#before-you-begin)
- [1. A project and its APIs](#1-a-project-and-its-apis)
- [2. The consent screen](#2-the-consent-screen)
- [3. The client](#3-the-client)
- [4. Entering the app here and its callback address at Google](#4-entering-the-app-here-and-its-callback-address-at-google)
- [5. Trying it](#5-trying-it)
- [Restricted access: Drive and Gmail](#restricted-access-drive-and-gmail)
- [When something does not work](#when-something-does-not-work)

![Administration → Integrations: the switches for Drive and mail, the Google apps and the overview of connections](images/tour/en/35-integrations.webp)

## Before you begin

- The installation has its **public address** (`HERD_PUBLIC_URL`, in the Docker server stack the
  `DOMAIN`): Google sends people back to it, so it must be the address people use, with
  `https://`.
- The installation has its **key** (`HERD_SECRET_KEY`; in the Docker server stack and with Compose the
  start generates it). Without it the app refuses a client secret and cannot keep the
  tokens Google hands out.
- You are an owner or administrator of the app.
- You have a Google account that may create projects in the Google Cloud Console. If your
  organisation uses Google Workspace, use an account of it: then you can choose the
  audience **Internal** (see below), which spares you Google's review.
- For calendars, Drive and mail the matching switch is on: **Administration → Calendar
  settings** "Connect one's own calendars", **Administration → Integrations** "Google
  Drive" and "Email". Sign-in and the copies of the backups need no switch; the copies are
  set up by an owner.

## 1. A project and its APIs

1. Open the [Google Cloud Console](https://console.cloud.google.com/) and create a project
   (or choose one), for example "To Herd Cats".
2. Under **APIs & Services → Library** enable the APIs of the parts you use:

   | Part | API to enable |
   |---|---|
   | Signing in | none |
   | Calendars | **Google Calendar API** |
   | Drive | **Google Drive API** |
   | Gmail | **Gmail API** |
   | Copies of the backups | **Google Drive API** |

## 2. The consent screen

Google shows people a consent screen before they give the app access. It is set up under
**Google Auth Platform** (formerly "OAuth consent screen"):

1. **Branding**: the app's name as people see it (for example your organisation's name and
   "Workspace"), a support address, and under "Authorised domains" the domain of your
   installation (`herd.example.com` → `example.com`).
2. **Audience**:
   - **Internal** if everyone who signs in or connects is in your own Google Workspace
     organisation. Others are refused by Google. Internal apps need no review by Google.
   - **External** otherwise. The app starts in **Testing**: only the test users you list
     there can give consent, and Google ends their access after **seven days** (the
     connection here then shows "Needs to be connected again"). For lasting use set the
     app **In production**; for Drive and Gmail Google then asks for a review first (see
     [Restricted access](#restricted-access-drive-and-gmail)).
3. **Data Access**: add the scopes of the parts you use. The app asks for exactly these:

   | Part | Scopes |
   |---|---|
   | Signing in | `openid`, `email`, `profile` |
   | Calendars | `…/auth/calendar.events`, `…/auth/calendar.calendarlist.readonly` |
   | Drive | `…/auth/drive.readonly` (read only) |
   | Gmail | `…/auth/gmail.readonly`, `…/auth/gmail.send` |
   | Copies of the backups | `…/auth/drive.file` (only files the app made itself) |

   `…` stands for `https://www.googleapis.com`. The app never asks for more: it changes no
   files in Drive but the backup copies it made, and does not change, label or delete mail.

## 3. The client

1. Under **Google Auth Platform → Clients** choose **Create client**.
2. Application type **Web application**, any name (for example "To Herd Cats").
3. Leave "Authorised redirect URIs" empty for now: the app shows the addresses only once
   you have entered the client there (next step).
4. Create. Google shows the **client ID** and the **client secret**. Copy both now (or
   download the JSON): Google may not show the secret again.

One client can serve all five parts: you enter the same client ID and secret in each of
them and register each part's callback address at this one client. You can also make one
client per part, for example to revoke Drive without touching the sign-in. For the backup
copies a client of their own is best: disconnecting one part makes Google revoke the account's
access for the whole client, so with a shared one the copies would stop when somebody
disconnects a calendar with the same account, and the other way round. Keep that client for
good: only the client that made a copy can see it again.

## 4. Entering the app here and its callback address at Google

For each part you use: enter client ID and secret in the app, copy the callback address it
then shows, and add it at Google under the client's **Authorised redirect URIs**. Every
part has an address of its own, and Google refuses a consent whose address is missing.

| Part | Where in the app | Button | The callback address |
|---|---|---|---|
| Signing in | **Administration → Sign-in** | "Add Google" | on the provider's card and in "Edit" |
| Calendars | **Administration → Calendar settings**, "Google apps" | "Add Google app …" | "Copy redirect URI" on the app |
| Drive | **Administration → Integrations**, "Google apps for Drive" | "Create Google app …" | "Copy the callback address" on the app |
| Gmail | **Administration → Integrations**, "Google apps for Gmail" | "Create Google app …" | shown on the app as "Callback address for Google" |
| Copies of the backups | **Administration → Backup**, "Copies in Google Drive" | "Enter the Google app …" | "Copy redirect address" there |

The name you give an app here is how people see it when they connect; with only one app
they never have to choose. The client secret is stored encrypted and never shown again.

For signing in, also decide in the provider's dialog whether people without an account may
register themselves (only with the domains you name; every such account waits for an
administrator's approval) and switch the provider **on** once Google has the address.
Details: [Signing in](SIGN-IN.md#setting-up-google).

![Administration → Sign-in: the providers, with "Add Google" for signing in with a Google account](images/tour/en/49-sign-in-providers.webp)

## 5. Trying it

- **Signing in**: sign out; the sign-in page now shows "Sign in with Google".
- **Calendars**: in the calendar, the menu "Manage calendars" → "Connected calendars …"
  → connect a Google account, agree at Google, then link a calendar
  ([Calendars](CALENDAR.md#connecting-google-calendar-for-people)).
- **Drive**: in your profile under "Google Drive" connect the account; a team space's
  moderators connect the space on its page ([Drive](DRIVE.md#for-people)).
- **Gmail**: in your profile under "E-mail" add a Gmail mailbox; a team space's
  moderators add one on its page ([Mail](MAIL.md#for-people)).
- **Copies of the backups**: under Administration → Backup press "Connect Google"; the
  newest backup is copied right away ([Copies in Google Drive](BACKUP.md#copies-in-google-drive)).

The administration's overviews (calendar settings, integrations) then list the
connection with its state. Contents are never shown there.

## Restricted access: Drive and Gmail

Google counts `drive.readonly` and `gmail.readonly` as **restricted** scopes. What follows
from that:

- With the audience **Internal** (only your own Workspace organisation) there is no review.
  This is the simplest way for a company on Google Workspace.
- With **External** and **Testing**, the listed test users can connect, but must connect
  again every seven days.
- With **External** and **In production**, Google requires its verification and, for
  restricted scopes, a security assessment by an assessor Google names, before people
  outside the test users can give consent. That takes time and may cost money; plan for
  it before you promise Drive or Gmail to people outside your organisation.

Calendars, signing in and the copies of the backups use no restricted scopes. Google may still review an external app
with calendar access when you set it in production.

Mail without Google (IMAP and SMTP with an app password) needs none of this: see
[Mail](MAIL.md#for-people).

## When something does not work

| What you see | Likely cause |
|---|---|
| Google says `redirect_uri_mismatch` | the part's callback address is missing at the client, or the installation's public address differs from the one people use |
| Google says the app is blocked or "access denied" for a person | audience Internal and the person is outside the organisation, or audience External in Testing and the person is no test user |
| A connection shows "Needs to be connected again" after a week | audience External in Testing: Google ends test users' access after seven days |
| The app refuses to store the client secret and names the missing key | operations has not set `HERD_SECRET_KEY` |
| The profile, the space or the calendar says connecting is switched off | the switch for that part is off (calendar settings, integrations) |
| Google says an API is not enabled | step 1: the part's API is not enabled in this project |

The states of single connections and what a person does about them are in each part's
document: [Calendars](CALENDAR.md), [Drive](DRIVE.md), [Mail](MAIL.md), [Backup](BACKUP.md#copies-in-google-drive).
