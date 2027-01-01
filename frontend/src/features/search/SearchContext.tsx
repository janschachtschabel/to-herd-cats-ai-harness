import { createContext, useContext } from 'react'

/** Opens the search palette (button in the header, Ctrl+K). */
export const SearchContext = createContext<() => void>(() => {})

export function useOpenSearch(): () => void {
  return useContext(SearchContext)
}
