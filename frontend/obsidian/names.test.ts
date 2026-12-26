/** The app names files the same way (`backend/tests/test_vault_names.py` reads the samples
 *  too), or a link by file name leads nowhere. */

import { expect, test } from 'vitest'
import { stemOf } from '../src/features/wiki/obsidian/stem'
import samples from './names.samples.json'
import { fitting } from './paths'

test.each(samples.stems)('the note of a page titled %j', (title, stem) => {
  expect(stemOf(title!)).toBe(stem)
})

test.each(samples.files)('the file %j as every system can write it', (path, fits) => {
  expect(fitting(path!)).toBe(fits)
})
