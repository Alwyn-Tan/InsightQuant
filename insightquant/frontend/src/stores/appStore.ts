import { create } from 'zustand'
import { devtools, persist } from 'zustand/middleware'

interface AppState {
  // Theme
  theme: 'light' | 'dark'
  toggleTheme: () => void

  // User
  user: { name: string; email: string } | null
  setUser: (user: { name: string; email: string } | null) => void

  // Navigation
  collapsed: boolean
  toggleCollapsed: () => void

  // API Key
  apiKey: string | null
  setApiKey: (apiKey: string | null) => void

  // Notifications
  notifications: Array<{ id: string; message: string; type: 'success' | 'error' | 'info' }>
  addNotification: (notification: Omit<AppState['notifications'][0], 'id'>) => void
  removeNotification: (id: string) => void
}

export const useAppStore = create<AppState>()(
  devtools(
    persist(
      (set) => ({
        theme: 'light',
        toggleTheme: () =>
          set((state) => ({ theme: state.theme === 'light' ? 'dark' : 'light' })),

        user: null,
        setUser: (user) => set({ user }),

        collapsed: false,
        toggleCollapsed: () => set((state) => ({ collapsed: !state.collapsed })),

        apiKey: null,
        setApiKey: (apiKey) => {
          set({ apiKey })
          if (apiKey) {
            localStorage.setItem('api_key', apiKey)
          } else {
            localStorage.removeItem('api_key')
          }
        },

        notifications: [],
        addNotification: (notification) =>
          set((state) => ({
            notifications: [
              ...state.notifications,
              { ...notification, id: Date.now().toString() },
            ],
          })),
        removeNotification: (id) =>
          set((state) => ({
            notifications: state.notifications.filter((n) => n.id !== id),
          })),
      }),
      {
        name: 'insightquant-storage',
        partialize: (state) => ({ theme: state.theme, apiKey: state.apiKey }),
      }
    ),
    { name: 'appStore' }
  )
)
