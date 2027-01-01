import { OnboardingTour, WelcomeModal } from './features/onboarding/OnboardingTour'
import { CommandPalette } from './features/chrome/CommandPalette'
import { TitleBar } from './features/chrome/TitleBar'
import { Provider } from '@radix-ui/react-tooltip'
import { ImportDialog } from './features/home/ImportDialog'
import './styles/tokens.css'
import { createRoot } from 'react-dom/client'
import { useEffect, useLayoutEffect, useRef } from 'react'
import { useApp, update } from './stores/useAppStore'
import { SettingsModal } from './features/settings/SettingsModal'
import { HomeView } from './features/home/HomeView'
import { lazy, Suspense } from 'react'
const WorkspaceShell = lazy(() => import('./features/workspace/WorkspaceShell')
  .then(module => ({ default: module.WorkspaceShell })))
function App() {
  const { settings, project, revision, config, notice, loading } = useApp()
  const previousTheme = useRef(config.theme)
  useLayoutEffect(() => {
    const root = document.documentElement
    const switching = previousTheme.current !== config.theme
    previousTheme.current = config.theme
    if (switching) root.classList.add('theme-switching')
    root.classList.toggle('dark', config.theme === 'dark')
    if (!switching) return
    void root.offsetWidth
    const frame = requestAnimationFrame(() => root.classList.remove('theme-switching'))
    return () => {
      cancelAnimationFrame(frame)
      root.classList.remove('theme-switching')
    }
  }, [config.theme])
  useEffect(() => {
    if (notice) {
      const t = setTimeout(() => update({ notice: '' }), 4500)
      return () => clearTimeout(t)
    }
  }, [notice])
  return (
    <Provider delayDuration={320}>
      <div className="flex flex-col h-dvh overflow-hidden">
        <TitleBar />
        <div className="flex-1 min-h-0 overflow-hidden">
          <ImportDialog />
          <Suspense fallback={<div className="p-6 text-muted">正在加载工作台…</div>}>
            <OnboardingTour />
            {project ? <WorkspaceShell key={project.key + revision} /> : <HomeView />}
          </Suspense>
        </div>
      </div>
      <CommandPalette />
      <WelcomeModal />
      {settings && <SettingsModal />}
      {loading && <div role="status" className="fixed top-0 w-full h-1 bg-brand animate-pulse" />}
      {notice && (
        <button
          role="status"
          onClick={() => update({ notice: '' })}
          className="fixed bottom-6 left-1/2 -translate-x-1/2 rounded-xl bg-ink text-canvas px-5 py-3 shadow-lift z-50 text-xs font-medium"
        >
          {notice}
        </button>
      )}
    </Provider>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
void useApp.getState().init()
