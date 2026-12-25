// Work done in turns, so that much of it (a page full of formulas) never holds up the
// browser: at once while the turn's time lasts, the rest in turns of its own.
const TURN = 50 // milliseconds

const waiting: (() => void)[] = []
let spent = 0
let announced = false

function work(job: () => void) {
  const begun = performance.now()
  job()
  spent += performance.now() - begun
}

function next() {
  announced = false
  spent = 0
  while (waiting.length > 0 && spent < TURN) work(waiting.shift()!)
  if (waiting.length > 0) announce()
}

function announce() {
  if (announced) return
  announced = true
  setTimeout(next)
}

/** Does the job now (true) or, when this turn has worked enough, soon (`later`). */
export function inTurn(job: () => void, later = job): boolean {
  announce() // the next turn begins with new time
  if (waiting.length === 0 && spent < TURN) {
    work(job)
    return true
  }
  waiting.push(later)
  return false
}
