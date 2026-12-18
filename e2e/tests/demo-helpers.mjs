// The demo data (plan Schlusspaket Task 4): the people the load makes and the password
// the spec gives them, and how to find the space as one of them.
import { expect } from "@playwright/test";
import { call } from "./helpers.mjs";

/** Passes the sign-in's password rules; known to this spec alone. */
export const DEMO_PASSWORD = "Kranich-Moewe-Faehre-71";
export const ANNA = { email: "anna.nord@demo.example", password: DEMO_PASSWORD };
export const DEMO_SPACE = "Team Nord";

/** The demo space as the signed-in context sees it. */
export async function demoSpace(context) {
  const spaces = await call(context, "GET", "/api/spaces?limit=100");
  const space = spaces.items.find((s) => s.name === DEMO_SPACE);
  expect(space, `${DEMO_SPACE} is listed`).toBeTruthy();
  return space;
}

/** A sign-in that must fail (a locked person): 401, no session. */
export async function signInRefused(context, { email, password }) {
  const r = await context.request.post("/api/auth/login", {
    data: { email, password },
    headers: { "X-Requested-With": "herd" },
  });
  expect(r.status()).toBe(401);
}
