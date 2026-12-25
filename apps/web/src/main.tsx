import '@fontsource-variable/source-serif-4'
import '@fontsource/ibm-plex-sans/400.css'
import '@fontsource/ibm-plex-sans/500.css'
import '@fontsource/ibm-plex-sans/600.css'
import './index.css'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, NavLink, Route, Routes, useLocation } from 'react-router'
import { token } from './api'
import { Inspector } from './inspector'
import { Assessments } from './screens/Assessments'
import { Auth } from './screens/Auth'
import { CaseWorkspace } from './screens/Case'
import { Cases } from './screens/Cases'
import { Courtroom, CourtroomList } from './screens/Courtroom'
import { EvidenceAll } from './screens/Evidence'
import { Library } from './screens/Library'
import { Overview } from './screens/Overview'
import { Replay } from './screens/Replay'
import { Review } from './screens/Review'
import { Settings } from './screens/Settings'
import { Empty } from './ui'

const client = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: 5000 } } })
const NAV = [['/', 'Overview'], ['/cases', 'Cases'], ['/courtroom', 'Courtroom'], ['/evidence', 'Evidence'], ['/library', 'Legal Library'],
  ['/replay', 'Historical Replay'], ['/assessments', 'Assessments'], ['/review', 'Review'], ['/settings', 'Settings']]

function Shell() {
  const [signedIn, setSignedIn] = useState(() => !!token.get())
  const { pathname } = useLocation()
  useEffect(() => {
    const out = () => { client.clear(); setSignedIn(false) }
    window.addEventListener('ngj:signed-out', out)
    return () => window.removeEventListener('ngj:signed-out', out)
  }, [])
  useEffect(() => { document.getElementById('main')?.scrollTo(0, 0) }, [pathname])

  return (
    <div className="flex h-dvh flex-col">
      <a href="#main" className="btn sr-only bg-paper focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-20">Skip to content</a>
      <header className="flex flex-wrap items-center gap-x-4 gap-y-1 border-b border-rule px-4 py-2">
        <span className="font-serif text-lg font-semibold">NewGenJudge</span>
        <span className="notice py-0.5 text-xs">AI-assisted and non-binding. Not a court. Not legal advice.</span>
      </header>
      {!signedIn ? (
        <main id="main" className="min-h-0 flex-1 overflow-y-auto p-4"><Auth onDone={() => setSignedIn(true)} /></main>
      ) : (
        <div className="flex min-h-0 flex-1 flex-col md:flex-row">
          <nav aria-label="Main" className="flex shrink-0 flex-wrap border-b border-rule bg-panel md:w-44 md:flex-col md:flex-nowrap md:overflow-y-auto md:border-b-0 md:border-r">
            {NAV.map(([to, label]) => (
              <NavLink key={to} to={to} end={to === '/'}
                className={({ isActive }) => `px-3 py-1.5 text-sm no-underline ${isActive || (to === '/courtroom' && pathname.startsWith('/proceedings')) ? 'bg-navy-tint font-semibold text-navy' : 'text-ink hover:bg-navy-tint'}`}>
                {label}
              </NavLink>
            ))}
          </nav>
          <main id="main" tabIndex={-1} className="min-h-0 min-w-0 flex-1 overflow-y-auto p-4">
            <Routes>
              <Route path="/" element={<Overview />} />
              <Route path="/cases" element={<Cases />} />
              <Route path="/cases/:id" element={<CaseWorkspace />} />
              <Route path="/courtroom" element={<CourtroomList />} />
              <Route path="/proceedings/:id" element={<Courtroom />} />
              <Route path="/evidence" element={<EvidenceAll />} />
              <Route path="/library" element={<Library />} />
              <Route path="/replay" element={<Replay />} />
              <Route path="/assessments" element={<Assessments />} />
              <Route path="/review" element={<Review />} />
              <Route path="/settings" element={<Settings />} />
              <Route path="*" element={<Empty>There is no page at this address. Choose a section from the menu.</Empty>} />
            </Routes>
          </main>
          <Inspector />
        </div>
      )}
    </div>
  )
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={client}>
      <BrowserRouter><Shell /></BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
)
