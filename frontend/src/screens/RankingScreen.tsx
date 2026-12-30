import React, { useMemo, useState } from 'react'
import { PetalInspector } from '../components/PetalInspector'
import { SegmentedBar } from '../components/SegmentedBar'
import { SharinganBloom } from '../components/SharinganBloom'
import { CandidateResult, JobDescription, ScreenId } from '../types'
import { PetalDatum } from '../utils/petalData'

interface Props {
  candidates: CandidateResult[]
  jd: JobDescription
  stagedSource?: 'samples' | 'uploaded' | 'unknown' | 'none'
  failedCount: number
  onSelectCandidate: (id: string, nextScreen: ScreenId) => void
  onCompareTop2: (a: string, b: string) => void
}

export const RankingScreen: React.FC<Props> = ({
  candidates,
  jd,
  stagedSource,
  failedCount,
  onSelectCandidate,
  onCompareTop2,
}) => {
  const [sortBy, setSortBy] = useState<'total' | 'required' | 'semantic'>('total')
  const [filterBy, setFilterBy] = useState<'all' | 'clean' | 'review'>('all')
  const [inspected, setInspected] = useState<{ candidateId: string; petal: PetalDatum } | null>(
    null,
  )

  const ranked = useMemo(() => {
    const base = candidates.filter((c) => c.rank !== null)
    const filtered = base.filter((c) => {
      if (filterBy === 'clean') return !c.needs_review
      if (filterBy === 'review') return c.needs_review
      return true
    })
    return [...filtered].sort((a, b) => {
      if (sortBy === 'required') return b.score.required_skills - a.score.required_skills
      if (sortBy === 'semantic') return b.score.semantic_relevance - a.score.semantic_relevance
      return b.score.total - a.score.total
    })
  }, [candidates, sortBy, filterBy])

  const topTwo = candidates.filter((c) => c.rank !== null).slice(0, 2)

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Candidate ranking</h1>
          <p className="page-sub">
            {jd.title} ·{' '}
            {stagedSource === 'uploaded'
              ? 'Recruiter-uploaded resumes'
              : stagedSource === 'samples'
              ? 'Synthetic sample data'
              : stagedSource === 'unknown'
              ? 'Mixed or unknown source'
              : 'No active batch'}{' '}
            · {candidates.filter((c) => c.rank !== null).length} ranked · {failedCount} files
            could not be read · click any flower petal to inspect category evidence
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select-dark"
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as 'total' | 'required' | 'semantic')}
          >
            <option value="total">Sorted: total score</option>
            <option value="required">Sorted: required skills</option>
            <option value="semantic">Sorted: semantic relevance</option>
          </select>
          <select
            className="select-dark"
            value={filterBy}
            onChange={(e) => setFilterBy(e.target.value as 'all' | 'clean' | 'review')}
          >
            <option value="all">Showing: all</option>
            <option value="clean">Showing: read cleanly</option>
            <option value="review">Showing: needs review</option>
          </select>
          {topTwo.length === 2 && (
            <button
              className="btn btn-primary"
              onClick={() => onCompareTop2(topTwo[0].candidate_id, topTwo[1].candidate_id)}
            >
              Compare top 2
            </button>
          )}
        </div>
      </div>

      {ranked.length === 0 && (
        <div className="card">
          No screening results for <strong>{jd.title}</strong> yet. Go to <strong>Resumes</strong>{' '}
          and click <strong>Run screening</strong>.
        </div>
      )}

      {ranked.map((c) => {
        const reqEntries = c.evidence.filter((e) => e.category === 'required')
        const shownCount = reqEntries.filter(
          (e) => e.status === 'demonstrated' || e.status === 'listed' || e.status === 'unreliable',
        ).length
        const relatedCount = reqEntries.filter((e) => e.status === 'related').length
        const isInspectedCand = inspected?.candidateId === c.candidate_id

        return (
          <div key={c.candidate_id}>
            <div className={`ranking-card ${c.rank === 1 ? 'top' : ''}`}>
              <div className="serif" style={{ fontSize: 32, color: 'var(--text-muted)', textAlign: 'center' }}>
                {c.rank}
              </div>
              <div style={{ display: 'flex', justifyContent: 'center' }}>
                <SharinganBloom
                  candidate={c}
                  jd={jd}
                  size={74}
                  selectedPetalId={isInspectedCand ? inspected.petal.id : null}
                  onSelectPetal={(petal) => setInspected({ candidateId: c.candidate_id, petal })}
                />
              </div>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                  <strong className="mono" style={{ fontSize: 13.5 }}>
                    {c.candidate_id}
                  </strong>
                  {c.needs_review ? (
                    <span className="pill-badge">Human review</span>
                  ) : (
                    <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>Read cleanly</span>
                  )}
                  <span style={{ fontSize: 12, color: 'var(--text-dim)' }}>
                    {shownCount}/{reqEntries.length} required shown
                    {relatedCount > 0 ? ` + ${relatedCount} related` : ''}
                  </span>
                </div>

                <SegmentedBar candidate={c} />

                <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 4 }}>
                  Required <strong>{c.score.required_skills}</strong>/50 · Preferred{' '}
                  <strong>{c.score.preferred_skills}</strong>/10 · Semantic{' '}
                  <strong>{c.score.semantic_relevance}</strong>/25 · Experience{' '}
                  <strong>{c.score.experience}</strong>/10 · Education{' '}
                  <strong>{c.score.education}</strong>/5
                </div>
                <div style={{ fontSize: 12.5, color: 'var(--text-dim)' }}>{c.explanation_summary}</div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div className="serif" style={{ fontSize: 36, lineHeight: 1 }}>
                  {c.score.total}
                </div>
                <button
                  className="btn btn-sm"
                  style={{
                    border: 'none',
                    background: 'none',
                    color: 'var(--gold)',
                    padding: '4px 0',
                    marginTop: 4,
                  }}
                  onClick={() => onSelectCandidate(c.candidate_id, 'breakdown')}
                >
                  How? →
                </button>
              </div>
            </div>

            {isInspectedCand && (
              <div style={{ marginBottom: 14 }}>
                <PetalInspector
                  candidateId={c.candidate_id}
                  petal={inspected.petal}
                  onClose={() => setInspected(null)}
                />
              </div>
            )}
          </div>
        )
      })}

      <p style={{ fontSize: 12, color: 'var(--text-dim)', marginTop: 14 }}>
        Each flower petal represents one of the 7 evidence categories (Required, Preferred,
        Experience, Education, Projects, Tools & Technologies, Semantic Relevance). Click any petal
        to inspect its resume evidence.
      </p>
    </div>
  )
}
