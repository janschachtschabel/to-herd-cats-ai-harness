// Review M10 Task 22, R22-1 (`npm run check`, i.e. `node --test tests/*.check.mjs`; not a
// Playwright spec): calendar-agent.spec.mjs expects Berlin wall times (busy 09–10, 10–12,
// 13–14, the free hour 12–13) on its day. It once wrote its instants with a fixed
// `+01:00`, which holds only while that day lies in winter time: from about 14 March to
// the end of October every event landed an hour later on the wall (seen with the day
// moved to 2027-04-14: free slots 09:00–10:00, 13:00–14:00, 15:00–16:00). It now writes
// them through `inBerlin`, the offset its day has; this check runs the spec's day for a
// run in winter and one in summer and holds the helper to Berlin's wall clock.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { addDays, inBerlin, monday } from "./calendar-helpers.mjs";

const SPEC = new URL("./calendar-agent.spec.mjs", import.meta.url);
const WALL = new Intl.DateTimeFormat("sv-SE", {
  timeZone: "Europe/Berlin",
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
});

/** An instant as Berlin's wall time, `YYYY-MM-DD HH:MM`. */
const wall = (instant) => WALL.format(new Date(instant));

test("the agent spec writes no fixed offset", () => {
  const written = readFileSync(SPEC, "utf8").match(/[+-]\d\d:\d\d(?=[`"])/g);
  assert.equal(written, null);
});

for (const today of ["2026-12-03T10:00:00Z", "2027-03-05T10:00:00Z", "2027-06-01T10:00:00Z"]) {
  test(`run on ${today.slice(0, 10)}: the spec's times are Berlin's on its day`, (t) => {
    t.mock.timers.enable({ apis: ["Date"], now: new Date(today) });
    const day = addDays(monday(9), 2); // the spec's DAY
    for (const clock of ["00:00", "09:00", "10:00", "12:00", "13:00", "14:00"]) {
      assert.equal(wall(inBerlin(day, clock)), `${day} ${clock}`, `DAY ${day}`);
    }
    assert.equal(wall(inBerlin(addDays(day, 1), "00:00")), `${addDays(day, 1)} 00:00`);
  });
}

test("inBerlin keeps the offset of the day across both changes of the clock", () => {
  assert.equal(inBerlin("2027-03-28", "01:00"), "2027-03-28T00:00:00Z"); // still CET
  assert.equal(inBerlin("2027-03-28", "04:00"), "2027-03-28T02:00:00Z"); // CEST
  assert.equal(inBerlin("2027-10-31", "04:00"), "2027-10-31T03:00:00Z"); // CET again
  assert.equal(inBerlin("2027-07-14", "12:00"), "2027-07-14T10:00:00Z");
  assert.equal(inBerlin("2026-12-09", "12:00"), "2026-12-09T11:00:00Z");
});
