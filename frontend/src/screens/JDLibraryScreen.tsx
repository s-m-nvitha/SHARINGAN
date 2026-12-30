import React, { useRef, useState } from 'react'
import { JDLibraryEntry, ScreenId } from '../types'

interface Props {
  library: JDLibraryEntry[]
  activeJdId: string
  onCreateJD: (payload: {
    title?: string
    department?: string
    raw_text?: string
    file_name?: string
    content_base64?: string
  }) => Promise<void>
  onEditJD: (payload: {
    jd_id: string
    title: string
    department: string
    raw_text: string
  }) => Promise<void>
  onDeleteJD: (jdId: string) => Promise<void>
  onSelectJD: (jdId: string, runId?: string, nextScreen?: ScreenId) => Promise<void>
}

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

export const JDLibraryScreen: React.FC<Props> = ({
  library,
  activeJdId,
  onCreateJD,
  onEditJD,
  onDeleteJD,
  onSelectJD,
}) => {
  const [mode, setMode] = useState<'list' | 'create' | 'edit'>('list')
  const [editingId, setEditingId] = useState<string>('')
  const [title, setTitle] = useState('')
  const [department, setDepartment] = useState('')
  const [rawText, setRawText] = useState('')
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement | null>(null)

  const openCreate = () => {
    setTitle('')
    setDepartment('')
    setRawText('')
    setMode('create')
  }

  const openEdit = (entry: JDLibraryEntry) => {
    setEditingId(entry.id)
    setTitle(entry.title)
    setDepartment(entry.department)
    setRawText(entry.raw_text)
    setMode('edit')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const handleUploadJDFile = async (file: File) => {
    const b64 = await fileToBase64(file)
    await onCreateJD({
      title: title || undefined,
      department: department || 'Uploaded JD',
      file_name: file.name,
      content_base64: b64,
    })
    setMode('list')
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Job description library</h1>
          <p className="page-sub">
            Save, manage, and switch between multiple roles. Each screening run is isolated to its
            selected job description.
          </p>
        </div>
        <div className="header-actions">
          {mode !== 'list' ? (
            <button className="btn" onClick={() => setMode('list')}>
              Back to library
            </button>
          ) : (
            <button className="btn btn-primary" onClick={openCreate}>
              + New job description
            </button>
          )}
        </div>
      </div>

      {mode === 'create' && (
        <div className="card" style={{ marginBottom: 20 }}>
          <div className="card-label">
            <span>Create or Upload Job Description</span>
          </div>
          <div className="grid-2" style={{ marginBottom: 12 }}>
            <div>
              <label className="stat-label" style={{ display: 'block', marginBottom: 6 }}>
                Job Title (optional — auto-detected if blank)
              </label>
              <input
                className="select-dark"
                style={{ width: '100%', borderRadius: 10, padding: '10px 14px' }}
                placeholder="e.g. Backend Engineer"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
            </div>
            <div>
              <label className="stat-label" style={{ display: 'block', marginBottom: 6 }}>
                Department / Role Category
              </label>
              <input
                className="select-dark"
                style={{ width: '100%', borderRadius: 10, padding: '10px 14px' }}
                placeholder="e.g. Platform Engineering"
                value={department}
                onChange={(e) => setDepartment(e.target.value)}
              />
            </div>
          </div>

          <textarea
            className="textarea-dark"
            placeholder="Paste the full job description text here (Required Skills, Preferred Skills, Experience, Education)..."
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
          />

          <div style={{ display: 'flex', gap: 12, marginTop: 14, flexWrap: 'wrap' }}>
            <button
              className="btn btn-primary"
              disabled={!rawText.trim()}
              onClick={async () => {
                await onCreateJD({ title, department: department || 'Custom', raw_text: rawText })
                setMode('list')
              }}
            >
              Save job description
            </button>
            <button className="btn" onClick={() => fileInputRef.current?.click()}>
              Upload JD file (PDF / DOCX / TXT)
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx,.txt"
              style={{ display: 'none' }}
              onChange={(e) => {
                if (e.target.files?.[0]) {
                  handleUploadJDFile(e.target.files[0])
                  e.target.value = ''
                }
              }}
            />
          </div>
        </div>
      )}

      {mode === 'edit' && (
        <div className="card" style={{ marginBottom: 20 }}>
          <div className="card-label">
            <span>Edit Job Description</span>
          </div>
          <div className="grid-2" style={{ marginBottom: 12 }}>
            <div>
              <label className="stat-label" style={{ display: 'block', marginBottom: 6 }}>
                Job Title
              </label>
              <input
                className="select-dark"
                style={{ width: '100%', borderRadius: 10, padding: '10px 14px' }}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
            </div>
            <div>
              <label className="stat-label" style={{ display: 'block', marginBottom: 6 }}>
                Department / Category
              </label>
              <input
                className="select-dark"
                style={{ width: '100%', borderRadius: 10, padding: '10px 14px' }}
                value={department}
                onChange={(e) => setDepartment(e.target.value)}
              />
            </div>
          </div>
          <textarea
            className="textarea-dark"
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
          />
          <div style={{ display: 'flex', gap: 12, marginTop: 14 }}>
            <button
              className="btn btn-primary"
              disabled={!rawText.trim()}
              onClick={async () => {
                await onEditJD({ jd_id: editingId, title, department, raw_text: rawText })
                setMode('list')
              }}
            >
              Save changes
            </button>
          </div>
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(340px, 1fr))', gap: 16 }}>
        {library.map((entry) => {
          const isActive = entry.id === activeJdId
          return (
            <div
              key={entry.id}
              className="card"
              style={{
                borderColor: isActive ? 'rgba(245, 166, 35, 0.55)' : undefined,
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
                gap: 14,
              }}
            >
              <div>
                <div className="card-label">
                  <span>{entry.department}</span>
                  {entry.is_sample ? (
                    <span className="pill-badge">Sample JD</span>
                  ) : (
                    <span style={{ color: 'var(--gold)' }}>Saved</span>
                  )}
                </div>

                <div className="serif" style={{ fontSize: 28, lineHeight: 1.15, marginBottom: 8 }}>
                  {entry.title}
                </div>

                <div style={{ fontSize: 12.5, color: 'var(--text-muted)', marginBottom: 10 }}>
                  {entry.required_count} required · {entry.preferred_count} preferred skills
                </div>

                <div className="mono" style={{ fontSize: 11.5, color: 'var(--text-dim)', lineHeight: 1.6 }}>
                  <div>Created: {entry.created_at || '—'}</div>
                  <div>Screening runs: {entry.run_count}</div>
                  <div>Last activity: {entry.last_run_at || 'Not screened yet'}</div>
                </div>

                {entry.runs.length > 0 && (
                  <div style={{ marginTop: 10, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                    {entry.runs.slice(0, 3).map((r) => (
                      <button
                        key={r.run_id}
                        className="btn btn-sm"
                        style={{ fontSize: 11, padding: '4px 10px' }}
                        onClick={() => onSelectJD(entry.id, r.run_id, 'ranking')}
                      >
                        Run {r.timestamp} ({r.ranked_count}/{r.total_files})
                      </button>
                    ))}
                  </div>
                )}
              </div>

              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', paddingTop: 8, borderTop: '1px solid var(--border-subtle)' }}>
                <button
                  className={`btn btn-sm ${isActive ? '' : 'btn-primary'}`}
                  onClick={() => onSelectJD(entry.id, undefined, 'jd')}
                >
                  {isActive ? 'Active · Analyze' : 'Select & Analyze →'}
                </button>
                <button className="btn btn-sm" onClick={() => openEdit(entry)}>
                  Edit
                </button>
                {confirmDeleteId === entry.id ? (
                  <>
                    <button
                      className="btn btn-sm"
                      style={{ borderColor: 'var(--coral)', color: 'var(--coral)' }}
                      onClick={async () => {
                        await onDeleteJD(entry.id)
                        setConfirmDeleteId(null)
                      }}
                    >
                      Confirm delete
                    </button>
                    <button className="btn btn-sm" onClick={() => setConfirmDeleteId(null)}>
                      Cancel
                    </button>
                  </>
                ) : (
                  <button
                    className="btn btn-sm"
                    disabled={library.length <= 1}
                    onClick={() => setConfirmDeleteId(entry.id)}
                  >
                    Delete
                  </button>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
