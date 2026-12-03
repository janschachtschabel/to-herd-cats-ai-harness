// Review M10 Task 22, R22-1 (run with `node --test tests/calendar-dates.check.mjs`; not
// a Playwright spec): calendar-agent.spec.mjs writes its instants with the fixed offset
// `+01:00` and expects Berlin wall times (09–10, 10–12, 13–14, the free hour 12–13).
// That holds only while its day lies in winter time. From about 14 March to the end of
// October the day is in CEST, every event lands an hour later on the wall, and the
// tool's answer no longer holds „12:00–13:00“ (seen in a run with the day moved to
// 2027-04-14: free slots 09:00–10:00, 13:00–14:00, 15:00–16:00).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { addDays, monday } from "./calendar-helpers.mjs";

const SPEC = new URL("./calendar-agent.spec.mjs", import.meta.url);

/** Berlin's offset from UTC on `day` at noon, as `+HH:MM`. */
function berlinOffset(day) {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "Europe/Berlin",
    timeZoneName: "longOffset",
  }).formatToParts(new Date(`${day}T12:00:00Z`));
  return parts.find((part) => part.type === "timeZoneName").value.replace("GMT", "");
}

for (const today of ["2026-12-03T10:00:00Z", "2027-06-01T10:00:00Z"]) {
  test(`run on ${today.slice(0, 10)}: the spec's offsets are Berlin's on its day`, (t) => {
    t.mock.timers.enable({ apis: ["Date"], now: new Date(today) });
    const day = addDays(monday(9), 2); // the spec's DAY
    const written = new Set(readFileSync(SPEC, "utf8").match(/[+-]\d\d:\d\d(?=[`"])/g));
    assert.deepEqual([...written], [berlinOffset(day)], `DAY ${day}`);
  });
}
