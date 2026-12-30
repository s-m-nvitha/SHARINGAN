import React, { useEffect, useState } from 'react'
import { StatusGlyph, statusLabel } from '../components/StatusGlyph'
import { CandidateResult, ScreenId } from '../types'

interface Props {
  candidates: CandidateResult[]
  selectedCandidateId: string
  onSelectCandidateId: (id: string) => void
  onNavigate: (screen: ScreenId) => void
}

export const EvidenceLedgerScreen: React.FC<Props> = ({
  candidates,
  selectedCandidateId,
  onSelectCandidateId,
  onNavigate,
}) => {
  const rankable = candidates.filter((c) => c.extraction_status !== 'failed')
  const candidate =
    rankable.find((c) => c.candidate_id === selectedCandidateId) || rankable[0]

  const [selectedReqId, setSelectedReqId] = useState<string>(
    candidate?.evidence[0]?.req_id || '',
  )

  useEffect(() => {
    if (candidate && !candidate.evidence.some((e) => e.req_id === selectedReqId)) {
      setSelectedReqId(candidate.evidence[0]?.req_id || '')
    }
  }, [candidate, selectedReqId])

  if (!candidate) {
    return <div className="card">No parsed candidates available yet.</div>
  }

  const activeEvidence =
    candidate.evidence.find((e) => e.req_id === selectedReqId) || candidate.evidence[0]

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Evidence ledger</h1>
          <p className="page-sub">
            {candidate.candidate_id} · {candidate.score.total}/100 · pick a requirement to trace it
            to the resume text
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select-dark"
            value={candidate.candidate_id}
            onChange={(e) => onSelectCandidateId(e.target.value)}
          >
            {rankable.map((c) => (
              <option key={c.candidate_id} value={c.candidate_id}>
                {c.candidate_id} ({c.score.total}/100)
              </option>
            ))}
          </select>
          <button className="btn" onClick={() => onNavigate('breakdown')}>
            Score breakdown
          </button>
          <button className="btn" onClick={() => onNavigate('heatmap')}>
            Heatmap
          </button>
        </div>
      </div>

      <div className="legend-row">
        <span className="legend-item">
          <StatusGlyph status="demonstrated" /> Demonstrated
        </span>
        <span className="legend-item">
          <StatusGlyph status="listed" /> Listed
        </span>
        <span className="legend-item">
          <StatusGlyph status="related" /> Related
        </span>
        <span className="legend-item">
          <StatusGlyph status="not_found" /> Not found
        </span>
        <span className="legend-item">
          <StatusGlyph status="unreliable" /> Unreliable
        </span>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '250px 1fr 310px', gap: 16 }}>
        <div>
          {candidate.evidence.map((ev) => (
            <div
              key={ev.req_id}
              className={`req-pill ${ev.req_id === activeEvidence?.req_id ? 'selected' : ''}`}
              onClick={() => setSelectedReqId(ev.req_id)}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <StatusGlyph status={ev.status} />
                <div>
                  <div style={{ fontSize: 13.5, fontWeight: 500 }}>{ev.requirement}</div>
                  <div style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
                    {statusLabel(ev.status)}
                  </div>
                </div>
              </div>
              <span className="mono" style={{ fontSize: 12, color: 'var(--text-muted)' }}>
                {ev.earned_points}/{ev.max_points}
              </span>
            </div>
          ))}
        </div>

        <div className="card">
          <div className="card-label">
            <span>Extracted Text · {candidate.filename.toUpperCase()}</span>
          </div>
          {Object.entries(candidate.sections).map(([secName, lines]) => (
            <div key={secName} style={{ marginBottom: 16 }}>
              <div
                style={{
                  fontSize: 11,
                  letterSpacing: '0.1em',
                  textTransform: 'uppercase',
                  color: 'var(--text-muted)',
                  marginBottom: 6,
                }}
              >
                {secName}
              </div>
              {lines.map((ln, idx) => {
                const isMatch =
                  activeEvidence &&
                  activeEvidence.status !== 'not_found' &&
                  (ln.includes(activeEvidence.evidence) ||
                    activeEvidence.evidence.includes(ln.replace(/^[-•*\s]+/, '')))
                return (
                  <div
                    key={idx}
                    style={{
                      padding: isMatch ? '8px 12px' : '4px 0',
                      borderRadius: 8,
                      border: isMatch ? '1px solid var(--gold)' : '1px solid transparent',
                      background: isMatch ? 'rgba(245, 166, 35, 0.1)' : 'transparent',
                      fontSize: 13,
                      marginBottom: 4,
                    }}
                  >
                    {ln}
                  </div>
                )
              })}
            </div>
          ))}
        </div>

        {activeEvidence && (
          <div className="card" style={{ alignSelf: 'start' }}>
            <div className="card-label">
              <span>
                {activeEvidence.req_id} · {activeEvidence.requirement.toUpperCase()}
              </span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14 }}>
              <StatusGlyph status={activeEvidence.status} />
              <span style={{ fontWeight: 500 }}>{statusLabel(activeEvidence.status)}</span>
            </div>

            <div className="serif" style={{ fontSize: 23, lineHeight: 1.3, marginBottom: 12 }}>
              “{activeEvidence.evidence}”
            </div>

            <p style={{ fontSize: 12.5, color: 'var(--text-muted)', marginBottom: 18 }}>
              {activeEvidence.status === 'not_found'
                ? 'No matching skill or alias found. Missing evidence does not prove the candidate lacks this skill.'
                : `Found in ${activeEvidence.section} section.`}
            </p>

            <div style={{ borderTop: '1px solid var(--border)', paddingTop: 12, fontSize: 12.5 }}>
              {[
                ['Source', activeEvidence.source],
                ['Section', activeEvidence.section],
                ['Match type', activeEvidence.match_type],
                ['Similarity', activeEvidence.semantic_similarity?.toFixed(2) ?? '—'],
                ['Points', `${activeEvidence.max_points} × ${activeEvidence.credit} = ${activeEvidence.earned_points}`],
              ].map(([k, v]) => (
                <div
                  key={k}
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    padding: '5px 0',
                  }}
                >
                  <span style={{ color: 'var(--text-muted)' }}>{k}</span>
                  <span>{v}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
