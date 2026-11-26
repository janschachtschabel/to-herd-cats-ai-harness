// Setting up calendar scenarios (plan M10 task 12b): the organisation's calendar
// switches through the API, and the https server global-setup.mjs runs for
// subscriptions (public port + 8, `fixtures/ics/<name>.ics` by name; the app trusts its
// certificate and may reach `localhost`).
import { call } from "./helpers.mjs";

const port = Number(process.env.HERD_E2E_PORT || 18080);
/** The address a subscription names for `fixtures/ics/<name>`, as a calendar app would
 *  give it (webcal; the app fetches it over https). */
export const icsAddress = (name) => `webcal://localhost:${port + 8}/${name}`;

/** Sets the calendar switches named (`sync_enabled`, `feeds_enabled`) at the current
 *  version. */
export async function calendarSwitches(context, values) {
  const { version } = await call(context, "GET", "/api/admin/calendar-settings");
  return call(context, "PUT", "/api/admin/calendar-settings", { ...values, version });
}

/** A day's `.ics` lines without folding: enough for a small file to import. */
export function icsFile(events) {
  const lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//e2e//Import//DE"];
  for (const event of events) lines.push("BEGIN:VEVENT", ...event, "END:VEVENT");
  lines.push("END:VCALENDAR", "");
  return Buffer.from(lines.join("\r\n"));
}
