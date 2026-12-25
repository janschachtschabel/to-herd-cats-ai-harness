/** How long the editor says only "Verbindet …" before it names a way on (Jan, 25 Dec
 *  2026: the visual editor is the default, so a server that cannot offer it, a proxy
 *  that lets no WebSocket through say, must not leave people waiting for ever). */
export const UNREACHABLE_AFTER_MS = 8_000
