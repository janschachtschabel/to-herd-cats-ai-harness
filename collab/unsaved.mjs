// Whose edits of an open live document are not stored yet, and asking the API about
// them (`documents.mjs`). `state.dirty` maps each such grant to its login session.
//
// Every connection has a grant of its own, also a reconnection of the same browser, and
// while a state cannot be stored each one that typed stays unsaved: a long session can
// name more grants than the API takes in one request. So of the grants whose connection
// left, one per login session is kept (the API judges a grant by its login session and
// person), and the API is asked in batches: every grant is judged, none is left out.

export const MAX_GRANTS = 200; // a request's (`MAX_EDITORS`, the API's `collab_schemas.py`)

/** The grants with unsaved edits, `[grant, session]`, after leaving out those of
 * connections that left whose login session another unsaved grant stands for. */
export function unsavedGrants(document, state) {
  const connected = new Set(document.getConnections().map((c) => c.context.grant));
  const standing = new Set();
  for (const [grant, session] of state.dirty) if (connected.has(grant)) standing.add(session);
  for (const [grant, session] of [...state.dirty].reverse()) {
    if (connected.has(grant)) continue;
    if (standing.has(session)) state.dirty.delete(grant);
    standing.add(session); // the newest one that left stands for the others
  }
  return [...state.dirty];
}

/** What the API says about these grants, however many: `{status, body}` as of one check,
 * the first answer that drops the document at once. Throws `ApiUnavailable`. */
export async function judge(api, state, grants, unsaved) {
  const whole = {
    status: 200,
    body: { generation_ok: true, revoked_grants: [], ended_grants: [] },
  };
  for (let at = 0; at < Math.max(grants.length, unsaved.length); at += MAX_GRANTS) {
    const batch = [grants, unsaved].map((list) => list.slice(at, at + MAX_GRANTS));
    const answer = await api.check(state.pageId, batch[0], state.generation, batch[1], state.epoch);
    if (answer.status !== 200 || answer.body.maintenance) return answer;
    whole.body.revoked_grants.push(...(answer.body.revoked_grants ?? []));
    whole.body.ended_grants.push(...(answer.body.ended_grants ?? []));
    whole.body.generation_ok = answer.body.generation_ok;
    if (!answer.body.generation_ok) break; // the document goes, whatever the others say
  }
  return whole;
}
