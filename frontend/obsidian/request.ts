import { requestUrl } from 'obsidian'
import { Api, type Send } from './api'

/** Obsidian's own request: no CORS, and any status is an answer. */
const send: Send = async ({ url, method, headers, body }) => {
  const answer = await requestUrl({ url, method, headers, body, throw: false })
  const { status, arrayBuffer } = answer
  return { status, headers: answer.headers, text: answer.text, bytes: arrayBuffer }
}

export const apiFor = (address: string, key: string) => new Api(address, key, send)
