import type { TFunction } from 'i18next'

/** The steps of a load, in order (`DemoLoadOut.step`). */
export const STEPS = [
  'backup',
  'people',
  'pages',
  'messaging',
  'tickets',
  'sprints',
  'boards',
  'calendar',
  'company',
  'agents',
] as const

/** A step in words; an unknown one as it is. */
export function stepLabel(step: string, t: TFunction): string {
  return t(`backup.demo.steps.${step}`, { defaultValue: step })
}
