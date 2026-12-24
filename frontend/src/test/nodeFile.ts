// @ts-expect-error The app's types know no Node; only the tests run there.
import { Blob as NodeBlob, File as NodeFile } from 'node:buffer'

// Node's own files and blobs: jsdom's cannot be a request's body under vitest.

export const makeFile = (name: string, content = 'x'): File => new NodeFile([content], name)

export const makeBlob = (content: string, type: string): Blob => new NodeBlob([content], { type })
