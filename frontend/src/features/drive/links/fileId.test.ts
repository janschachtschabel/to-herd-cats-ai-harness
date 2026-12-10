import { describe, expect, test } from 'vitest'
import { fileIdOf } from './fileId'

describe('a pasted Drive address', () => {
  test.each([
    ['1AbC_d-9', '1AbC_d-9'],
    ['https://drive.google.com/file/d/1AbC_d-9/view?usp=sharing', '1AbC_d-9'],
    ['https://drive.google.com/drive/folders/0Bxyz', '0Bxyz'],
    ['https://docs.google.com/document/d/1Doc/edit', '1Doc'],
    ['https://drive.google.com/open?id=1Open', '1Open'],
    ['  1Spaced  ', '1Spaced'],
  ])('%s names %s', (text, id) => {
    expect(fileIdOf(text)).toBe(id)
  })

  test.each([
    '',
    'not an id!',
    'http://drive.google.com/file/d/1AbC/view',
    'https://evil.example/file/d/1AbC/view',
    'https://drive.google.com.evil.example/file/d/1AbC',
    'https://drive.google.com/drive/my-drive',
  ])('%s names nothing', (text) => {
    expect(fileIdOf(text)).toBeNull()
  })
})
