import React, { useEffect, useState } from 'react'
import { CompareScreen } from './screens/CompareScreen'
import { EvidenceLedgerScreen } from './screens/EvidenceLedgerScreen'
import { HeatmapScreen } from './screens/HeatmapScreen'
import { HistoryExportScreen } from './screens/HistoryExportScreen'
import { JDLibraryScreen } from './screens/JDLibraryScreen'
import { JobDescriptionScreen } from './screens/JobDescriptionScreen'
import { RankingScreen } from './screens/RankingScreen'
import { ResumesScreen } from './screens/ResumesScreen'
import { ReviewCenterScreen } from './screens/ReviewCenterScreen'
import { ScoreBreakdownScreen } from './screens/ScoreBreakdownScreen'
import { WorkspaceScreen } from './screens/WorkspaceScreen'
import { AppStatePayload, JDRequirement, ScreenId } from './types'

const NAV_ITEMS: Array<{ id: ScreenId; label: string }> = [
  { id: 'workspace', label: 'Workspace' },
  { id: 'library', label: 'JD Library' },
  { id: 'jd', label: 'Job description' },
  { id: 'resumes', label: 'Resumes' },
  { id: 'ranking', label: 'Ranking' },
  { id: 'ledger', label: 'Evidence ledger' },
  { id: 'breakdown', label: 'Score breakdown' },
  { id: 'compare', label: 'Compare' },
  { id: 'heatmap', label: 'Heatmap' },
  { id: 'review', label: 'Review center' },
  { id: 'history', label: 'History' },
]

const fileToBase64 = (file: File): Promise<string> =>
  new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => {
      const result = String(reader.result || '')
      const comma = result.indexOf(',')
      resolve(comma >= 0 ? result.slice(comma + 1) : result)
    }
    reader.onerror = reject
    reader.readAsDataURL(file)
  })

export const App: React.FC = () => {
  const [state, setState] = useState<AppStatePayload | null>(null)
  const [screen, setScreen] = useState<ScreenId>('workspace')
  const [selectedCandidateId, setSelectedCandidateId] = useState<string>('')
  const [comparePair, setComparePair] = useState<[string, string]>(['', ''])
  const [screening, setScreening] = useState(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [uploadNotice, setUploadNotice] = useState<string[] | null>(null)

  const syncSelections = (data: AppStatePayload) => {
    const rankable = data.candidates.filter((c) => c.rank !== null)
    if (rankable.length > 0) {
      setSelectedCandidateId((prev) =>
        rankable.some((c) => c.candidate_id === prev) ? prev : rankable[0].candidate_id,
      )
      setComparePair((prev) => {
        const hasA = rankable.some((c) => c.candidate_id === prev[0])
        const hasB = rankable.some((c) => c.candidate_id === prev[1])
        if (hasA && hasB) return prev
        return [
          rankable[0].candidate_id,
          (rankable[1] || rankable[0]).candidate_id,
        ]
      })
    }
  }

  useEffect(() => {
    fetch('/api/state')
      .then((r) => r.json())
      .then((data: AppStatePayload) => {
        setState(data)
        syncSelections(data)
      })
      .catch((err) => setErrorMsg(`Failed to connect to SHARINGAN backend: ${err}`))
  }, [])

  const postJson = async (url: string, body: unknown) => {
    setErrorMsg(null)
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
    const data = await res.json()
    if (!res.ok) {
      setErrorMsg(data.error || 'Request failed')
      return
    }
    setState(data)
    syncSelections(data)
  }

  const handleUploadFiles = async (fileList: FileList) => {
    const files = Array.from(fileList)
    const encoded = await Promise.all(
      files.map(async (f) => ({
        name: f.name,
        content_base64: await fileToBase64(f),
      })),
    )
    await postJson('/api/resumes/upload', { files: encoded, replace: false })
    setUploadNotice(files.map((f) => f.name))
  }

  const handleRunScreen = async () => {
    setScreening(true)
    try {
      setUploadNotice(null)
      await postJson('/api/screen', {})
      setScreen('ranking')
    } finally {
      setScreening(false)
    }
  }

  if (!state) {
    return (
      <div style={{ padding: 48, color: 'var(--text-muted)' }}>
        {errorMsg || 'Loading SHARINGAN…'}
      </div>
    )
  }

  return (
    <div className="layout">
      <aside className="sidebar">
        <div>
          <div className="brand-title">SHARINGAN</div>
          <div className="brand-sub">{state.job_description.title} run</div>

          <nav className="nav-list">
            {NAV_ITEMS.map((item) => (
              <button
                key={item.id}
                className={`nav-item ${screen === item.id ? 'active' : ''}`}
                onClick={() => setScreen(item.id)}
              >
                <span className="nav-dot" />
                <span>{item.label}</span>
              </button>
            ))}
          </nav>
        </div>

        <div className="sidebar-footer">
          {(state.result_source && state.result_source !== 'none'
            ? state.result_source
            : state.staged_source) === 'uploaded'
            ? 'Recruiter-uploaded resumes.'
            : (state.result_source && state.result_source !== 'none'
                ? state.result_source
                : state.staged_source) === 'samples'
            ? 'Synthetic sample data.'
            : state.result_source === 'unknown'
            ? 'Mixed or unknown resume source.'
            : 'No active resume batch.'}
          <br />
          Relevance to this job, not a prediction of performance.
        </div>
      </aside>

      <main className="main">
        {errorMsg && (
          <div className="info-banner" style={{ borderColor: 'var(--coral)', color: 'var(--coral)' }}>
            {errorMsg}
          </div>
        )}

        {uploadNotice && uploadNotice.length > 0 && (screen === 'workspace' || screen === 'resumes') && (
          <div
            className="info-banner"
            style={{
              borderColor: 'rgba(245, 166, 35, 0.55)',
              background: 'rgba(245, 166, 35, 0.08)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              gap: 14,
              flexWrap: 'wrap',
            }}
          >
            <div>
              <strong style={{ color: 'var(--gold)' }}>
                ✓ Successfully uploaded{' '}
                {uploadNotice.length === 1 ? uploadNotice[0] : `${uploadNotice.length} resumes`}
              </strong>{' '}
              <span style={{ color: 'var(--text-muted)' }}>
                — Ready to screen against {state.job_description.title}.
              </span>
            </div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
              <button
                className="btn btn-primary btn-sm"
                disabled={screening}
                onClick={handleRunScreen}
              >
                {screening ? 'Screening…' : 'Next: Screen & View Results →'}
              </button>
              {screen === 'workspace' && (
                <button className="btn btn-sm" onClick={() => setScreen('resumes')}>
                  View in Resumes
                </button>
              )}
              <button
                className="btn btn-sm"
                style={{ padding: '4px 10px' }}
                onClick={() => setUploadNotice(null)}
                aria-label="Dismiss upload notice"
              >
                ×
              </button>
            </div>
          </div>
        )}

        {screen === 'workspace' && (
          <WorkspaceScreen
            state={state}
            screening={screening}
            onRunScreen={handleRunScreen}
            onUploadFiles={handleUploadFiles}
            onSelectJD={async (jdId, runId, nextScreen) => {
              await postJson('/api/jds/select', { jd_id: jdId, run_id: runId })
              if (nextScreen) setScreen(nextScreen)
            }}
            onNavigate={setScreen}
          />
        )}

        {screen === 'library' && (
          <JDLibraryScreen
            library={state.jd_library}
            activeJdId={state.active_jd_id}
            onCreateJD={(payload) => postJson('/api/jds/create', payload)}
            onEditJD={(payload) => postJson('/api/jds/edit', payload)}
            onDeleteJD={(jdId) => postJson('/api/jds/delete', { jd_id: jdId })}
            onSelectJD={async (jdId, runId, nextScreen) => {
              await postJson('/api/jds/select', { jd_id: jdId, run_id: runId })
              if (nextScreen) setScreen(nextScreen)
            }}
          />
        )}

        {screen === 'jd' && (
          <JobDescriptionScreen
            jd={state.job_description}
            onAnalyzeJD={(rawText) => postJson('/api/jd/analyze', { raw_text: rawText })}
            onUpdateRequirements={(reqs: JDRequirement[]) =>
              postJson('/api/jd/update', { requirements: reqs })
            }
            onNavigate={setScreen}
          />
        )}

        {screen === 'resumes' && (
          <ResumesScreen
            state={state}
            screening={screening}
            onUploadFiles={handleUploadFiles}
            onLoadSamples={() => postJson('/api/resumes/load-samples', {})}
            onRunScreen={handleRunScreen}
            onNavigate={setScreen}
          />
        )}

        {screen === 'ranking' && (
          <RankingScreen
            candidates={state.candidates}
            jd={state.job_description}
            stagedSource={
              state.result_source && state.result_source !== 'none'
                ? state.result_source
                : state.staged_source
            }
            failedCount={state.audit.failed_count}
            onSelectCandidate={(id, next) => {
              setSelectedCandidateId(id)
              setScreen(next)
            }}
            onCompareTop2={(a, b) => {
              setComparePair([a, b])
              setScreen('compare')
            }}
          />
        )}

        {screen === 'ledger' && (
          <EvidenceLedgerScreen
            candidates={state.candidates}
            selectedCandidateId={selectedCandidateId}
            onSelectCandidateId={setSelectedCandidateId}
            onNavigate={setScreen}
          />
        )}

        {screen === 'breakdown' && (
          <ScoreBreakdownScreen
            candidates={state.candidates}
            jd={state.job_description}
            selectedCandidateId={selectedCandidateId}
            onSelectCandidateId={setSelectedCandidateId}
            onNavigate={setScreen}
            onCompareWithRank1={(id) => {
              const rank1 = state.candidates.find((c) => c.rank === 1)
              if (rank1) {
                setComparePair([rank1.candidate_id, id])
                setScreen('compare')
              }
            }}
          />
        )}

        {screen === 'compare' && (
          <CompareScreen
            candidates={state.candidates}
            pair={comparePair}
            onChangePair={setComparePair}
            onInspectCandidate={(id, next) => {
              setSelectedCandidateId(id)
              setScreen(next)
            }}
          />
        )}

        {screen === 'heatmap' && (
          <HeatmapScreen
            heatmap={state.heatmap}
            onOpenLedger={(id) => {
              setSelectedCandidateId(id)
              setScreen('ledger')
            }}
            onNavigate={setScreen}
          />
        )}

        {screen === 'review' && (
          <ReviewCenterScreen
            audit={state.audit}
            onMarkReviewed={(id) => postJson('/api/review/mark', { candidate_id: id })}
            onOpenLedger={(id) => {
              setSelectedCandidateId(id)
              setScreen('ledger')
            }}
            onNavigate={setScreen}
          />
        )}

        {screen === 'history' && <HistoryExportScreen state={state} />}
      </main>
    </div>
  )
}
