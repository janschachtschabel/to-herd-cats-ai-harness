import { createContext } from 'react'

/** Whether rendered Markdown stands inside a link: a link in a link is no valid HTML. */
export const InLink = createContext(false)
