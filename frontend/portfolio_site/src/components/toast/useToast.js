import { createContext, useContext } from 'react'

export const ToastContext = createContext(() => {})

/** toast(message, tone?) where tone is 'info' | 'success' | 'error'. */
export function useToast() {
  return useContext(ToastContext)
}
