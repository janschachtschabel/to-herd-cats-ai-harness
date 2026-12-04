import { describe, expect, it } from 'vitest'

// The image build leaves test files out (`.dockerignore`: `*.test.ts(x)`,
// `*.test-helper.ts(x)`, `src/test/`), so the app's own sources must never
// import them: `tsc` in the image would not find them. A test-only module
// that does not follow those names breaks the image, never the local build.
const sources = import.meta.glob<string>('/src/**/*.{ts,tsx}', {
  query: '?raw',
  import: 'default',
  eager: true,
})

const testOnly = (path: string): boolean =>
  /\.test\.tsx?$/.test(path) || /\.test-helper\.tsx?$/.test(path) || path.startsWith('/src/test/')

const IMPORT = /from\s+['"]([^'"]+)['"]/g

describe('app sources and test-only modules', () => {
  it('no app source imports a test-only module', () => {
    const offending: string[] = []
    for (const [path, text] of Object.entries(sources)) {
      if (testOnly(path)) continue
      for (const match of text.matchAll(IMPORT)) {
        const target = match[1] ?? ''
        if (target.startsWith('@/test/') || /\.test(-helper)?$/.test(target)) {
          offending.push(`${path} → ${target}`)
        }
      }
    }
    expect(offending).toEqual([])
  })
})
