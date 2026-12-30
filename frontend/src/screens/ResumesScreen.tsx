import React, { useRef, useState } from 'react'
import { AppStatePayload, ScreenId } from '../types'

interface Props {
  state: AppStatePayload
  screening: boolean
  onUploadFiles: (files: FileList) => void
  onLoadSamples: () => void
  onRunScreen: () => void
  onNavigate: (screen: ScreenId) => void
}

const STEPS = ['upload', 'parse', 'extract', 'match', 'score', 'rank'] as const

export const ResumesScreen: React.FC<Props> = ({
  state,
  screening,
  onUploadFiles,
  onLoadSamples,
  onRunScreen,
  onNavigate,
}) => {
  const inputRef = useRef<HTMLInputElement | null>(null)
  const [drag, setDrag] = useState(false)
  const { audit, candidates, staged_files, staged_source, job_description } = state

  const screenedNames = new Set(candidates.map((c) => c.filename))
  const stagedNames = new Set(staged_files.map((f) => f.name))
  const results = candidates.filter((c) => stagedNames.has(c.filename))
  const pendingStaged = staged_files.filter((f) => !screenedNames.has(f.name))
  const validFiles = staged_files.filter((f) => f.valid !== false)
  const invalidFiles = staged_files.filter((f) => f.valid === false)
  const canScreen = Boolean(job_description.raw_text?.trim()) && validFiles.length > 0 && !screening

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Resume processing</h1>
          <p className="page-sub">
            {staged_files.length} staged ({staged_source === 'samples' ? 'sample dataset' : 'uploaded'})
            {' · '}
            {validFiles.length} valid
            {invalidFiles.length > 0 ? ` · ${invalidFiles.length} invalid` : ''}
            {' · '}
            {audit.ranked_count} ranked
          </p>
        </div>
        <div className="header-actions">
          <button className="btn" onClick={() => inputRef.current?.click()}>
            Upload Resumes
          </button>
          <button className="btn btn-primary" disabled={!canScreen} onClick={onRunScreen}>
            {screening ? 'Screening…' : 'Start Screening'}
          </button>
          <button className="btn" onClick={onLoadSamples}>
            Load Sample Resumes
          </button>
          <button className="btn" onClick={() => onNavigate('review')}>
            Review center
          </button>
          <button className="btn" onClick={() => onNavigate('ranking')}>
            View ranking →
          </button>
        </div>
      </div>

      <div
        className={`card dropzone ${drag ? 'drag' : ''}`}
        style={{ marginBottom: 20, padding: '32px 20px' }}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault()
          setDrag(true)
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDrag(false)
          if (e.dataTransfer.files.length > 0) onUploadFiles(e.dataTransfer.files)
        }}
      >
        <div className="serif" style={{ fontSize: 26, marginBottom: 4 }}>
          Drop resumes here
        </div>
        <div style={{ fontSize: 12.5, color: 'var(--text-muted)', marginBottom: 14 }}>
          PDF, DOCX or TXT · multiple files
        </div>
        <button className="btn btn-sm" type="button">
          Browse files
        </button>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".pdf,.docx,.txt"
          style={{ display: 'none' }}
          onChange={(e) => {
            if (e.target.files && e.target.files.length > 0) {
              onUploadFiles(e.target.files)
              e.target.value = ''
            }
          }}
        />
      </div>

      {invalidFiles.length > 0 && (
        <div className="info-banner" style={{ borderColor: 'var(--coral)', color: 'var(--coral)' }}>
          {invalidFiles.length} file(s) failed validation:{' '}
          {invalidFiles.map((f) => `${f.name} (${f.error})`).join(', ')}
        </div>
      )}

      {pendingStaged.length > 0 && (
        <div className="info-banner">
          {pendingStaged.length} newly uploaded file(s) staged and ready — click{' '}
          <strong>Start Screening</strong> to parse and score them.
        </div>
      )}

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <table className="table">
          <thead>
            <tr>
              <th>File</th>
              <th>Upload → Parse → Extract → Match → Score → Rank</th>
              <th>Result</th>
              <th>Warning</th>
            </tr>
          </thead>
          <tbody>
            {pendingStaged.map((f) => (
              <tr key={`staged-${f.name}`}>
                <td className="mono" style={{ fontSize: 12.5 }}>
                  {f.name}
                </td>
                <td>
                  <div style={{ display: 'flex', gap: 18, alignItems: 'center' }}>
                    {STEPS.map((st, idx) => (
                      <span
                        key={st}
                        title={idx === 0 ? 'upload: done' : `${st}: pending`}
                        style={{
                          width: 9,
                          height: 9,
                          borderRadius: '50%',
                          background: idx === 0 ? 'var(--gold)' : '#2C2C35',
                          display: 'inline-block',
                        }}
                      />
                    ))}
                  </div>
                </td>
                <td style={{ color: f.valid === false ? 'var(--coral)' : 'var(--blue)', fontWeight: 500 }}>
                  {f.valid === false ? 'Invalid' : `Staged (${f.ext || 'FILE'})`}
                </td>
                <td style={{ color: 'var(--text-muted)', fontSize: 12.5 }}>
                  {f.error || 'Ready — click Start Screening'}
                </td>
              </tr>
            ))}
            {results.map((c) => {
              const resultLabel =
                c.extraction_status === 'failed'
                  ? 'Not scored'
                  : c.needs_review
                  ? 'Needs review'
                  : 'Ranked'
              const resultColor =
                c.extraction_status === 'failed'
                  ? 'var(--coral)'
                  : c.needs_review
                  ? 'var(--blue)'
                  : 'var(--gold)'

              return (
                <tr key={c.candidate_id}>
                  <td className="mono" style={{ fontSize: 12.5 }}>
                    {c.filename}
                  </td>
                  <td>
                    <div style={{ display: 'flex', gap: 18, alignItems: 'center' }}>
                      {STEPS.map((st) => {
                        const val = c.pipeline_steps?.[st] || 'pending'
                        if (val === 'done') {
                          return (
                            <span
                              key={st}
                              title={`${st}: done`}
                              style={{
                                width: 9,
                                height: 9,
                                borderRadius: '50%',
                                background: 'var(--gold)',
                                display: 'inline-block',
                              }}
                            />
                          )
                        }
                        if (val === 'failed') {
                          return (
                            <span
                              key={st}
                              title={`${st}: failed`}
                              style={{
                                width: 9,
                                height: 9,
                                borderRadius: '50%',
                                border: '2px solid var(--coral)',
                                display: 'inline-block',
                              }}
                            />
                          )
                        }
                        return (
                          <span
                            key={st}
                            title={`${st}: pending`}
                            style={{
                              width: 9,
                              height: 9,
                              borderRadius: '50%',
                              background: '#2C2C35',
                              display: 'inline-block',
                            }}
                          />
                        )
                      })}
                    </div>
                  </td>
                  <td style={{ color: resultColor, fontWeight: 500 }}>{resultLabel}</td>
                  <td style={{ color: 'var(--text-muted)', fontSize: 12.5 }}>
                    {c.error || c.warnings[0] || 'No warnings'}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      <p style={{ fontSize: 12, color: 'var(--text-dim)', marginTop: 12 }}>
        A filled dot means that step actually completed. A coral ring marks the step where the file
        stopped. There is no estimated percentage.
      </p>
    </div>
  )
}
