import { useState, useEffect, useCallback } from 'react'
import Sidebar from './components/Sidebar'
import Dashboard from './components/Dashboard'
import ProgressView from './components/ProgressView'
import ResultsView from './components/ResultsView'
import HistoryView from './components/HistoryView'
import ScheduleView from './components/ScheduleView'
import { getStatus } from './api'

const POLL_INTERVAL_MS = 2000

export default function App() {
  const [view, setView] = useState('dashboard')
  const [currentRunId, setCurrentRunId] = useState(null)
  const [runData, setRunData] = useState(null)

  const handleRunStarted = useCallback((runId) => {
    setCurrentRunId(runId)
    setView('progress')
  }, [])

  const handleRunComplete = useCallback((statusData) => {
    if (statusData.status === 'done' && statusData.result) {
      setRunData({ ...statusData.result, status: 'done' })
      setView('results')
    }
  }, [])

  async function handleSelectHistoryRun(runId) {
    try {
      const { getHistoryEntry } = await import('./api')
      const result = await getHistoryEntry(runId)
      setRunData({ ...result, status: 'done' })
      setView('results')
    } catch (err) {
      alert(`Failed to load run: ${err.message}`)
    }
  }

  const isNavView = view !== 'progress' && view !== 'results'

  return (
    <div className="flex h-screen overflow-hidden bg-[#F5F5F5]">
      {/* Sidebar — always visible */}
      <Sidebar
        currentView={isNavView ? view : null}
        onNavigate={(v) => setView(v)}
      />

      {/* Main content */}
      <main className="flex-1 ml-64 overflow-y-auto">
        {view === 'dashboard' && (
          <Dashboard onRunStarted={handleRunStarted} onSelectRun={handleSelectHistoryRun} />
        )}

        {view === 'progress' && (
          <ProgressView
            runId={currentRunId}
            onComplete={handleRunComplete}
            onCancel={() => setView('dashboard')}
          />
        )}

        {view === 'results' && runData && (
          <ResultsView
            runData={runData}
            onBack={() => setView('dashboard')}
          />
        )}

        {view === 'history' && (
          <HistoryView onSelectRun={handleSelectHistoryRun} />
        )}

        {view === 'schedule' && (
          <ScheduleView onRunStarted={handleRunStarted} />
        )}
      </main>
    </div>
  )
}
