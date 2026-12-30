import React, { useRef, useState } from 'react'
import { PetalInspector } from '../components/PetalInspector'
import { SharinganBloom } from '../components/SharinganBloom'
import { AppStatePayload, ScreenId } from '../types'
import { PetalDatum } from '../utils/petalData'

interface Props {
  state: AppStatePayload
  screening: boolean
  onRunScreen: () => void
  onUploadFiles: (files: FileList) => void
  onNavigate: (screen: ScreenId) => void
}

export const WorkspaceScreen: React.FC<Props> = ({
  state,
  screening,
  onRunScreen,
  onUploadFiles,
  onNavigate,
}) => {
  const fileInputRef = useRef<HTMLInputElement | null>(null)
  const [dragActive, setDragActive] = useState(false)
  const [selectedPetal, setSelectedPetal] = useState<PetalDatum | null>(null)

  const ranked = state.candidates.filter((c) => c.rank !== null)
  const topCandidate = ranked[0]
  const { audit, job_description: jd } = state

  return (
    <div>
      <div className="hero-grid">
        <div>
          <h1 className="hero-title">
            See beyond
            <br />
            the resume.
          </h1>
          <p className="page-sub" style={{ maxWidth: 460, marginBottom: 24, fontSize: 14.5 }}>
            Every candidate blooms across seven evidence petals: Required Skills, Preferred Skills,
            Experience, Education, Projects, Tools & Technologies, and Semantic Relevance. Click any
            petal to inspect its evidence.
          </p>
          <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
            <button
              className="btn btn-primary"
              disabled={screening || state.staged_files.length === 0}
              onClick={onRunScreen}
            >
              {screening
                ? 'Screening resumes…'
                : `Screen ${state.staged_files.length} resumes →`}
            </button>
            <button className="btn" onClick={() => onNavigate('library')}>
              JD Library ({state.jd_library.length})
            </button>
            <button className="btn" onClick={() => onNavigate('ranking')}>
              Open last results
            </button>
          </div>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
          {topCandidate ? (
            <>
              <SharinganBloom
                candidate={topCandidate}
                jd={jd}
                size={310}
                showLabels
                selectedPetalId={selectedPetal?.id || null}
                onSelectPetal={(p) => setSelectedPetal(p)}
              />
              <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>
                {topCandidate.candidate_id} · {topCandidate.score.total}/100 · click any petal to inspect
              </div>
            </>
          ) : (
            <div className="card" style={{ textAlign: 'center', padding: 40 }}>
              <div className="stat-label">
                No screening run for <strong>{jd.title}</strong> yet. Click Screen resumes to bloom.
              </div>
            </div>
          )}
        </div>
      </div>

      {selectedPetal && topCandidate && (
        <div style={{ marginBottom: 20 }}>
          <PetalInspector
            candidateId={topCandidate.candidate_id}
            petal={selectedPetal}
            onClose={() => setSelectedPetal(null)}
          />
        </div>
      )}

      <div className="grid-3">
        <div className="card">
          <div className="card-label">
            <span>1 · Job Description</span>
          </div>
          <p style={{ margin: '0 0 14px', fontSize: 13.5, color: 'var(--text)' }}>
            <strong>{jd.title}.</strong> Required: {jd.required_skills.slice(0, 5).join(', ')}
            {jd.required_skills.length > 5 ? '…' : ''}
          </p>
          <button
            className="btn btn-sm"
            style={{ padding: 0, border: 'none', background: 'none', color: 'var(--gold)' }}
            onClick={() => onNavigate('jd')}
          >
            Review {jd.requirements.length} extracted requirements →
          </button>
        </div>

        <div className="card">
          <div className="card-label">
            <span>2 · Resumes</span>
          </div>
          <div
            className={`dropzone ${dragActive ? 'drag' : ''}`}
            onClick={() => fileInputRef.current?.click()}
            onDragOver={(e) => {
              e.preventDefault()
              setDragActive(true)
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={(e) => {
              e.preventDefault()
              setDragActive(false)
              if (e.dataTransfer.files.length > 0) onUploadFiles(e.dataTransfer.files)
            }}
          >
            <div style={{ fontSize: 13.5, fontWeight: 500, marginBottom: 4 }}>
              Drop PDF, DOCX or TXT files here
            </div>
            <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>
              {state.staged_files.length} files ready
            </div>
            <input
              ref={fileInputRef}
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
        </div>

        <div className="card">
          <div className="card-label">
            <span>Last Run · Today</span>
          </div>
          <div className="grid-2" style={{ gap: 14 }}>
            <div>
              <div className="big-stat">{audit.total_files}</div>
              <div className="stat-label">files added</div>
            </div>
            <div>
              <div className="big-stat">{audit.ranked_count}</div>
              <div className="stat-label">scored and ranked</div>
            </div>
            <div>
              <div className="big-stat">{audit.needs_review_count}</div>
              <div className="stat-label">need review</div>
            </div>
            <div>
              <div className="big-stat">{audit.failed_count}</div>
              <div className="stat-label">could not be read</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
