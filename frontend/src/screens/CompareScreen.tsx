import React, { useEffect, useState } from 'react'
import { SharinganBloom } from '../components/SharinganBloom'
import { StatusGlyph, statusLabel } from '../components/StatusGlyph'
import { CandidateResult, ComparePayload, EvidenceStatus, ScreenId } from '../types'

interface Props {
  candidates: CandidateResult[]
  pair: [string, string]
  onChangePair: (pair: [string, string]) => void
  onInspectCandidate: (id: string, screen: ScreenId) => void
}

export const CompareScreen: React.FC<Props> = ({
  candidates,
  pair,
  onChangePair,
  onInspectCandidate,
}) => {
  const rankable = candidates.filter((c) => c.rank !== null)
  const candA = rankable.find((c) => c.candidate_id === pair[0]) || rankable[0]
  const candB = rankable.find((c) => c.candidate_id === pair[1]) || rankable[1] || rankable[0]

  const [data, setData] = useState<ComparePayload | null>(null)

  useEffect(() => {
    if (!candA || !candB) return
    fetch(`/api/compare?a=${encodeURIComponent(candA.candidate_id)}&b=${encodeURIComponent(candB.candidate_id)}`)
      .then((r) => r.json())
      .then(setData)
      .catch(() => {})
  }, [candA?.candidate_id, candB?.candidate_id])

  if (!candA || !candB || !data) {
    return <div className="card">Need at least two ranked candidates to compare.</div>
  }

  const diffSign = (n: number) => (n > 0 ? `+${n}` : `${n}`)
  const isSkillStatus = (s: string): s is EvidenceStatus =>
    ['demonstrated', 'listed', 'related', 'not_found', 'unreliable'].includes(s)

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">
            Why is {candA.candidate_id} {data.total_diff >= 0 ? 'above' : 'below'}{' '}
            {candB.candidate_id}?
          </h1>
          <p className="page-sub">
            {data.a_total} − {data.b_total} = {data.total_diff} points · Required{' '}
            {diffSign(data.component_diffs.required)} · Preferred{' '}
            {diffSign(data.component_diffs.preferred)} · Semantic{' '}
            {diffSign(data.component_diffs.semantic)}
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select-dark"
            value={candA.candidate_id}
            onChange={(e) => onChangePair([e.target.value, candB.candidate_id])}
          >
            {rankable.map((c) => (
              <option key={c.candidate_id} value={c.candidate_id}>
                A: {c.candidate_id} ({c.score.total})
              </option>
            ))}
          </select>
          <select
            className="select-dark"
            value={candB.candidate_id}
            onChange={(e) => onChangePair([candA.candidate_id, e.target.value])}
          >
            {rankable.map((c) => (
              <option key={c.candidate_id} value={c.candidate_id}>
                B: {c.candidate_id} ({c.score.total})
              </option>
            ))}
          </select>
          <button
            className="btn btn-primary"
            onClick={() => onInspectCandidate(candB.candidate_id, 'ledger')}
          >
            Inspect {candB.candidate_id} evidence
          </button>
        </div>
      </div>

      <div className="grid-3" style={{ marginBottom: 18 }}>
        <div className="card" style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
          <SharinganBloom candidate={candA} size={115} />
          <div>
            <div className="card-label" style={{ marginBottom: 4 }}>
              <span>Rank {candA.rank}</span>
            </div>
            <div className="mono" style={{ fontSize: 13.5, marginBottom: 2 }}>
              {candA.candidate_id}
            </div>
            <div className="serif" style={{ fontSize: 42, lineHeight: 1 }}>
              {candA.score.total}
            </div>
          </div>
        </div>

        <div className="card" style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
          <SharinganBloom candidate={candB} size={115} />
          <div>
            <div className="card-label" style={{ marginBottom: 4 }}>
              <span>Rank {candB.rank}</span>
            </div>
            <div className="mono" style={{ fontSize: 13.5, marginBottom: 2 }}>
              {candB.candidate_id}
            </div>
            <div className="serif" style={{ fontSize: 42, lineHeight: 1 }}>
              {candB.score.total}
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-label">
            <span>Ranking Difference Summary</span>
          </div>
          <p style={{ margin: '0 0 8px', fontSize: 13, lineHeight: 1.55 }}>
            {data.headline_reason ||
              `${candA.candidate_id} and ${candB.candidate_id} differ by ${Math.abs(data.total_diff)} pts.`}
          </p>
          {data.positive_drivers && data.positive_drivers.length > 0 && (
            <div style={{ fontSize: 12, color: 'var(--gold)', marginBottom: 4 }}>
              {data.winner_id ? `Helped ${data.winner_id}` : `Component advantages for ${candA.candidate_id}`}:{' '}
              {data.positive_drivers.map((d) => `${d.component} (+${d.delta})`).join(' · ')}
            </div>
          )}
          {data.negative_drivers && data.negative_drivers.length > 0 && (
            <div style={{ fontSize: 12, color: 'var(--coral)' }}>
              {data.loser_id ? `Favoured ${data.loser_id}` : `Component advantages for ${candB.candidate_id}`}:{' '}
              {data.negative_drivers.map((d) => `${d.component} (${d.delta})`).join(' · ')}
            </div>
          )}
        </div>
      </div>

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <table className="table">
          <thead>
            <tr>
              <th>Requirement</th>
              <th>{candA.candidate_id}</th>
              <th>{candB.candidate_id}</th>
              <th>Δ points</th>
              <th>Evidence difference</th>
            </tr>
          </thead>
          <tbody>
            {data.rows.map((r) => (
              <tr key={r.requirement}>
                <td style={{ fontWeight: 500 }}>{r.requirement}</td>
                <td>
                  {isSkillStatus(r.a_status) ? (
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 7 }}>
                      <StatusGlyph status={r.a_status} /> {statusLabel(r.a_status)}
                    </span>
                  ) : (
                    <span className="mono" style={{ fontSize: 12 }}>
                      {r.a_status}
                    </span>
                  )}
                </td>
                <td>
                  {isSkillStatus(r.b_status) ? (
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 7 }}>
                      <StatusGlyph status={r.b_status} /> {statusLabel(r.b_status)}
                    </span>
                  ) : (
                    <span className="mono" style={{ fontSize: 12 }}>
                      {r.b_status}
                    </span>
                  )}
                </td>
                <td
                  className="mono"
                  style={{
                    color: r.delta > 0 ? 'var(--gold)' : r.delta < 0 ? 'var(--coral)' : 'var(--text-muted)',
                  }}
                >
                  {diffSign(r.delta)}
                </td>
                <td style={{ color: 'var(--text-muted)', fontSize: 12.5 }}>{r.note}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
