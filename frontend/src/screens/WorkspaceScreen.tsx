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
  onSelectJD: (jdId: string, runId?: string, nextScreen?: ScreenId) => Promise<void>
  onNavigate: (screen: ScreenId) => void
}

export const WorkspaceScreen: React.FC<Props> = ({
  state,
  screening,
  onRunScreen,
  onUploadFiles,
  onSelectJD,
  onNavigate,
}) => {
  const fileInputRef = useRef<HTMLInputElement | null>(null)
  const [dragActive, setDragActive] = useState(false)
  const [selectedPetal, setSelectedPetal] = useState<PetalDatum | null>(null)
  const [showPetalGuide, setShowPetalGuide] = useState(false)

  const ranked = state.candidates.filter((c) => c.rank !== null)
  const topCandidate = ranked[0]
  const { audit, job_description: jd, staged_files, staged_source, jd_library } = state

  const dormantCandidate = {
    candidate_id: 'PENDING',
    filename: '',
    rank: null,
    score: {
      required_skills: 0,
      preferred_skills: 0,
      semantic_relevance: 0,
      experience: 0,
      education: 0,
      total: 0,
      weights: {
        required_skills: 50,
        preferred_skills: 10,
        semantic_relevance: 25,
        experience: 10,
        education: 5,
      },
      details: {
        avg_raw_cosine_similarity: 0,
        avg_normalized_similarity: 0,
        documented_experience_years: null,
        required_experience_years: jd.required_experience_years,
        education_met: false,
        top_semantic_matches: [],
      },
    },
    evidence: [],
    extraction_status: 'success' as const,
    char_count: 0,
    warnings: [],
    pipeline_steps: {},
    documented_experience_years: null,
    education_found: [],
    extracted_skills: [],
    sections: {},
    explanation_summary: '',
    screening_trace: [],
    needs_review: false,
    reviewed: false,
    review_reasons: [],
  }
  const flowerCandidate = topCandidate || dormantCandidate

  const validFiles = staged_files.filter((f) => f.valid !== false)
  const screenedNames = new Set(state.candidates.map((c) => c.filename))
  const hasUnscreenedUploads = staged_files.some((f) => !screenedNames.has(f.name))
  const hasUnfinishedScreening =
    (staged_source === 'uploaded' && validFiles.length > 0 && hasUnscreenedUploads) ||
    (validFiles.length > 0 && ranked.length === 0)

  const activeEntry = jd_library.find((e) => e.id === state.active_jd_id)
  const recentScreenings = jd_library.filter((e) => e.runs && e.runs.length > 0).slice(0, 4)

  const isSampleMode = staged_source === 'samples' || Boolean(activeEntry?.is_sample && staged_source !== 'uploaded')

  return (
    <div>
      {/* 1. BRAND HERO + 2. SIGNATURE VISUAL */}
      <div className="hero-grid" style={{ marginBottom: 24 }}>
        <div>
          <div
            style={{
              fontSize: 11,
              letterSpacing: '0.2em',
              textTransform: 'uppercase',
              color: 'var(--gold)',
              marginBottom: 10,
              fontWeight: 600,
            }}
          >
            SHARINGAN · Explainable AI Recruitment
          </div>
          <h1 className="hero-title" style={{ marginBottom: 12 }}>
            See beyond
            <br />
            the resume.
          </h1>
          <p className="page-sub" style={{ maxWidth: 460, marginBottom: 20, fontSize: 14.5 }}>
            Evidence-based candidate screening with transparent scoring, semantic passage matching,
            and inspectable resume proof.
          </p>

          {/* 3. PRIMARY ACTION */}
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 14 }}>
            <button
              className="btn btn-primary"
              onClick={() => onNavigate('library')}
            >
              Start a new screening →
            </button>

            {hasUnfinishedScreening && (
              <button
                className="btn"
                style={{ borderColor: 'var(--gold)', color: 'var(--gold)' }}
                disabled={screening || validFiles.length === 0}
                onClick={onRunScreen}
              >
                {screening
                  ? 'Screening resumes…'
                  : `Continue screening (${validFiles.length})`}
              </button>
            )}

            {ranked.length > 0 && !hasUnfinishedScreening && (
              <button className="btn" onClick={() => onNavigate('ranking')}>
                Open ranking ({ranked.length})
              </button>
            )}
          </div>

          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 10,
              flexWrap: 'wrap',
              fontSize: 12.5,
              color: 'var(--text-muted)',
            }}
          >
            <span>
              Role: <strong style={{ color: 'var(--text)' }}>{jd.title}</strong>
            </span>
            <span>·</span>
            <span>{validFiles.length} valid resumes ready</span>
            <span
              className="pill-badge"
              style={
                staged_source === 'uploaded'
                  ? {
                      background: 'var(--gold-soft)',
                      color: 'var(--gold)',
                      borderColor: 'rgba(245, 166, 35, 0.35)',
                    }
                  : undefined
              }
            >
              {staged_source === 'uploaded' ? 'Recruiter uploaded' : 'Sample / Demo data'}
            </span>
          </div>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
          <SharinganBloom
            candidate={flowerCandidate}
            jd={jd}
            size={300}
            showLabels
            fullGlow
            selectedPetalId={selectedPetal?.id || null}
            onSelectPetal={(p) => topCandidate && setSelectedPetal(p)}
          />
          <div
            style={{
              fontSize: 12,
              color: 'var(--text-muted)',
              marginTop: 4,
              textAlign: 'center',
            }}
          >
            {topCandidate ? (
              <>
                {isSampleMode ? 'Sample top match: ' : 'Top match: '}
                <strong>{topCandidate.candidate_id}</strong> · {topCandidate.score.total}/100 · click
                any petal
              </>
            ) : (
              <>
                Ready to bloom for <strong>{jd.title}</strong> · click{' '}
                <strong>Next: Screen &amp; View Results</strong>
              </>
            )}
          </div>
          <button
            type="button"
            className="btn btn-sm"
            style={{
              marginTop: 6,
              padding: '2px 10px',
              fontSize: 11.5,
              borderColor: 'transparent',
              background: 'transparent',
              color: 'var(--gold)',
            }}
            onClick={() => setShowPetalGuide((v) => !v)}
          >
            {showPetalGuide ? 'Hide 7-petal guide ▴' : 'How the 7 petals work ▾'}
          </button>
          {showPetalGuide && (
            <div
              className="card"
              style={{
                marginTop: 8,
                padding: '10px 14px',
                fontSize: 12,
                color: 'var(--text-muted)',
                maxWidth: 360,
                lineHeight: 1.5,
              }}
            >
              Each petal illuminates based on actual resume evidence across{' '}
              <strong style={{ color: 'var(--text)' }}>
                Required Skills, Preferred Skills, Experience, Education, Projects, Tools &amp;
                Technologies, and Semantic Relevance
              </strong>
              . Dark petals indicate evidence not found in the resume.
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

      {/* 4. CURRENT WORKSPACE + 6. COMPACT OVERVIEW */}
      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="card-label">
            <span>Current Workspace</span>
            <span style={{ color: 'var(--gold)' }}>
              {hasUnfinishedScreening
                ? 'Ready to screen'
                : ranked.length > 0
                ? 'Screened'
                : 'Awaiting resumes'}
            </span>
          </div>

          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'baseline',
              gap: 12,
              marginBottom: 12,
            }}
          >
            <div>
              <div className="serif" style={{ fontSize: 26, lineHeight: 1.15 }}>
                {jd.title}
              </div>
              <div style={{ fontSize: 12.5, color: 'var(--text-muted)', marginTop: 3 }}>
                {jd.required_skills.length} required · {jd.preferred_skills.length} preferred ·{' '}
                {validFiles.length} valid resumes ready
              </div>
            </div>
            <button className="btn btn-sm" onClick={() => onNavigate('jd')}>
              Review JD
            </button>
          </div>

          <div
            className={`dropzone ${dragActive ? 'drag' : ''}`}
            style={{ padding: '18px 14px', marginBottom: 12 }}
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
            <div style={{ fontSize: 13, fontWeight: 500 }}>
              Drop PDF, DOCX, or TXT resumes here to upload
            </div>
            <div style={{ fontSize: 11.5, color: 'var(--text-muted)', marginTop: 2 }}>
              Or click to browse · replaces sample data automatically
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

          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
            <button
              className="btn btn-primary btn-sm"
              disabled={screening || validFiles.length === 0}
              onClick={onRunScreen}
            >
              {screening ? 'Screening…' : `Run screening (${validFiles.length})`}
            </button>
            <button className="btn btn-sm" onClick={() => onNavigate('resumes')}>
              Manage resumes →
            </button>
          </div>

          {staged_source === 'uploaded' && staged_files.length > 0 && (
            <div style={{ marginTop: 12, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {staged_files.slice(0, 5).map((f) => (
                <span key={f.name} className="pill-badge mono" style={{ fontSize: 11 }}>
                  {f.name}
                </span>
              ))}
              {staged_files.length > 5 && (
                <span className="stat-label">+{staged_files.length - 5} more</span>
              )}
            </div>
          )}
        </div>

        <div className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
          <div>
            <div className="card-label">
              <span>Compact Overview</span>
              <span>{isSampleMode ? 'Sample run' : 'Active run'}</span>
            </div>

            <div className="grid-3" style={{ gap: 14, marginTop: 14, marginBottom: 18 }}>
              <div>
                <div className="big-stat">{audit.total_files}</div>
                <div className="stat-label">Resumes processed</div>
              </div>
              <div>
                <div className="big-stat">{audit.ranked_count}</div>
                <div className="stat-label">Candidates ranked</div>
              </div>
              <div>
                <div
                  className="big-stat"
                  style={{ color: audit.needs_review_count > 0 ? 'var(--blue)' : undefined }}
                >
                  {audit.needs_review_count}
                </div>
                <div className="stat-label">Need attention</div>
              </div>
            </div>
          </div>

          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              paddingTop: 12,
              borderTop: '1px solid var(--border-subtle)',
              fontSize: 12.5,
            }}
          >
            <span style={{ color: 'var(--text-muted)' }}>
              {audit.needs_review_count > 0
                ? 'Incomplete or failed parses require human review.'
                : 'All processed documents parsed cleanly.'}
            </span>
            <button
              className="btn btn-sm"
              onClick={() => onNavigate(audit.needs_review_count > 0 ? 'review' : 'ranking')}
            >
              {audit.needs_review_count > 0 ? 'Review center →' : 'View ranking →'}
            </button>
          </div>
        </div>
      </div>

      {/* 5. RECENT SCREENINGS */}
      <div className="card">
        <div className="card-label">
          <span>Recent Screenings</span>
          <button
            className="btn btn-sm"
            style={{ padding: '2px 10px', fontSize: 11.5 }}
            onClick={() => onNavigate('library')}
          >
            Open JD Library →
          </button>
        </div>

        {recentScreenings.length === 0 ? (
          <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>
            No saved screening runs yet. Select a job description and run screening to record your
            first session.
          </div>
        ) : (
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))',
              gap: 12,
            }}
          >
            {recentScreenings.map((entry) => {
              const latest = entry.runs[0]
              const isActive = entry.id === state.active_jd_id
              return (
                <div
                  key={entry.id}
                  style={{
                    background: '#0E0E12',
                    border: `1px solid ${isActive ? 'rgba(245, 166, 35, 0.45)' : 'var(--border-subtle)'}`,
                    borderRadius: 10,
                    padding: '12px 14px',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between',
                    gap: 10,
                  }}
                >
                  <div>
                    <div
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        gap: 8,
                        marginBottom: 6,
                      }}
                    >
                      <span style={{ fontWeight: 600, fontSize: 13.5 }}>{entry.title}</span>
                      {entry.is_sample && <span className="pill-badge">Sample</span>}
                    </div>
                    <div className="mono" style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
                      {latest.timestamp} · {latest.ranked_count}/{latest.total_files} ranked
                    </div>
                    <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginTop: 2 }}>
                      Status: {isActive ? 'Active session' : 'Completed'}
                    </div>
                  </div>
                  <button
                    className="btn btn-sm"
                    onClick={() => onSelectJD(entry.id, latest.run_id, 'ranking')}
                  >
                    Reopen results →
                  </button>
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}
