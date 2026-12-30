import React, { useState } from 'react'
import { PetalInspector } from '../components/PetalInspector'
import { SharinganBloom } from '../components/SharinganBloom'
import { CandidateResult, JobDescription, ScreenId } from '../types'
import { PetalDatum } from '../utils/petalData'

interface Props {
  candidates: CandidateResult[]
  jd: JobDescription
  selectedCandidateId: string
  onSelectCandidateId: (id: string) => void
  onNavigate: (screen: ScreenId) => void
  onCompareWithRank1: (id: string) => void
}

export const ScoreBreakdownScreen: React.FC<Props> = ({
  candidates,
  jd,
  selectedCandidateId,
  onSelectCandidateId,
  onNavigate,
  onCompareWithRank1,
}) => {
  const [selectedPetal, setSelectedPetal] = useState<PetalDatum | null>(null)
  const rankable = candidates.filter((c) => c.rank !== null)
  const candidate =
    rankable.find((c) => c.candidate_id === selectedCandidateId) || rankable[0]

  if (!candidate) {
    return <div className="card">No scored candidates available yet.</div>
  }

  const { score } = candidate
  const missing = candidate.evidence.filter((e) => e.status === 'not_found')

  const components = [
    {
      label: 'Required skills',
      weight: score.weights.required_skills,
      val: score.required_skills,
      color: 'var(--gold)',
      formula: candidate.evidence
        .filter((e) => e.category === 'required')
        .map((e) => `${e.requirement} ${e.earned_points}`)
        .join(' + '),
    },
    {
      label: 'Preferred skills',
      weight: score.weights.preferred_skills,
      val: score.preferred_skills,
      color: 'var(--gold)',
      formula:
        candidate.evidence
          .filter((e) => e.category === 'preferred')
          .map((e) => `${e.requirement} ${e.earned_points}`)
          .join(' + ') || 'No preferred skills in JD',
    },
    {
      label: 'Semantic relevance',
      weight: score.weights.semantic_relevance,
      val: score.semantic_relevance,
      color: 'var(--coral)',
      formula: `mean cosine ${score.details.avg_raw_cosine_similarity} → normalized ${score.details.avg_normalized_similarity} × 25`,
    },
    {
      label: 'Experience',
      weight: score.weights.experience,
      val: score.experience,
      color: 'var(--gold)',
      formula:
        score.details.required_experience_years && score.details.documented_experience_years !== null
          ? `min(1, ${score.details.documented_experience_years} ÷ ${score.details.required_experience_years} yrs) × 10`
          : 'Documented dates missing or not specified',
    },
    {
      label: 'Education',
      weight: score.weights.education,
      val: score.education,
      color: 'var(--gold)',
      formula: score.details.education_met
        ? `${candidate.education_found[0] || 'Degree'} meets requirement`
        : 'Stated degree requirement not found',
    },
  ]

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Score breakdown</h1>
          <p className="page-sub">
            {candidate.candidate_id} · rank {candidate.rank} of {rankable.length} · relevance to this
            job, not a probability of success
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
                #{c.rank} {c.candidate_id} ({c.score.total})
              </option>
            ))}
          </select>
          <button className="btn" onClick={() => onNavigate('ledger')}>
            Inspect evidence
          </button>
          {rankable[0] && rankable[0].candidate_id !== candidate.candidate_id && (
            <button
              className="btn btn-primary"
              onClick={() => onCompareWithRank1(candidate.candidate_id)}
            >
              Compare with rank 1
            </button>
          )}
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '280px 1fr 290px', gap: 18 }}>
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
          <SharinganBloom
            candidate={candidate}
            jd={jd}
            size={270}
            showLabels
            selectedPetalId={selectedPetal?.id || null}
            onSelectPetal={(p) => setSelectedPetal(p)}
          />
          <div style={{ marginTop: 8, textAlign: 'center' }}>
            <span className="serif" style={{ fontSize: 52, lineHeight: 1 }}>
              {score.total}
            </span>
            <span style={{ fontSize: 16, color: 'var(--text-muted)' }}> /100</span>
          </div>
          <div className="mono" style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 6 }}>
            {score.required_skills} + {score.preferred_skills} + {score.semantic_relevance} +{' '}
            {score.experience} + {score.education} = {score.total}
          </div>
          {missing.length > 0 && (
            <div style={{ fontSize: 12, color: 'var(--text-dim)', marginTop: 8, textAlign: 'center' }}>
              Missing: {missing.map((m) => `${m.requirement} (${m.max_points} pts)`).join(' · ')}
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-label">
            <span>Contribution by Component · Bar Length = Weight</span>
          </div>
          {components.map((comp) => {
            const pct = comp.weight > 0 ? Math.min(100, (comp.val / comp.weight) * 100) : 0
            return (
              <div
                key={comp.label}
                style={{
                  paddingBottom: 14,
                  marginBottom: 14,
                  borderBottom: '1px solid var(--border-subtle)',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                  <span>
                    <strong>{comp.label}</strong>{' '}
                    <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>
                      weight {comp.weight}
                    </span>
                  </span>
                  <span className="mono" style={{ fontWeight: 500 }}>
                    {comp.val}/{comp.weight}
                  </span>
                </div>
                <div
                  style={{
                    width: `${(comp.weight / 50) * 100}%`,
                    minWidth: 64,
                    height: 6,
                    borderRadius: 999,
                    background: '#25252D',
                    overflow: 'hidden',
                    marginBottom: 6,
                  }}
                >
                  <div
                    style={{
                      width: `${pct}%`,
                      height: '100%',
                      background: comp.color,
                      borderRadius: 999,
                    }}
                  />
                </div>
                <div className="mono" style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
                  {comp.formula}
                </div>
              </div>
            )
          })}
        </div>

        <div className="card">
          <div className="card-label">
            <span>Screening Trace</span>
          </div>
          {candidate.screening_trace.map((step) => (
            <div
              key={step.step}
              style={{
                display: 'grid',
                gridTemplateColumns: '18px 1fr',
                gap: 8,
                marginBottom: 10,
                fontSize: 12.5,
              }}
            >
              <span className="mono" style={{ color: 'var(--text-dim)' }}>
                {step.step}
              </span>
              <div>
                <div style={{ fontWeight: 500 }}>{step.title}</div>
                <div style={{ color: 'var(--text-muted)', fontSize: 12 }}>{step.detail}</div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {selectedPetal && (
        <div style={{ marginTop: 18 }}>
          <PetalInspector
            candidateId={candidate.candidate_id}
            petal={selectedPetal}
            onClose={() => setSelectedPetal(null)}
          />
        </div>
      )}

      <p style={{ fontSize: 12, color: 'var(--text-dim)', marginTop: 14 }}>
        Engine credit rules: demonstrated 1.0 · listed 0.7 · related 0.0 · not found 0.0 ·
        unreliable 0.7 (flagged for human review).
      </p>
    </div>
  )
}
