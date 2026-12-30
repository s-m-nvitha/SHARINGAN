import React from 'react'
import { PetalDatum } from '../utils/petalData'
import { StatusGlyph, statusLabel } from './StatusGlyph'

interface Props {
  candidateId: string
  petal: PetalDatum
  onClose?: () => void
}

export const PetalInspector: React.FC<Props> = ({ candidateId, petal, onClose }) => {
  const tierColor =
    petal.tier === 'strong'
      ? 'var(--gold)'
      : petal.tier === 'partial'
      ? 'var(--coral)'
      : petal.tier === 'weak'
      ? 'var(--blue)'
      : 'var(--text-muted)'

  const tierText =
    petal.tier === 'strong'
      ? 'Strong evidence'
      : petal.tier === 'partial'
      ? 'Partial evidence'
      : petal.tier === 'weak'
      ? 'Weak / insufficient evidence'
      : 'Not found in resume'

  return (
    <div className="card" style={{ borderColor: 'rgba(245, 166, 35, 0.4)' }}>
      <div className="card-label">
        <span>
          {candidateId} · {petal.title}
        </span>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <span style={{ color: tierColor, fontWeight: 600 }}>{tierText}</span>
          {onClose && (
            <button
              type="button"
              className="btn btn-sm"
              style={{ padding: '2px 10px' }}
              onClick={onClose}
            >
              Close
            </button>
          )}
        </div>
      </div>

      <p style={{ margin: '0 0 12px', fontSize: 13, color: 'var(--text-muted)' }}>
        {petal.description} <span className="mono">({petal.scoreText})</span>
      </p>

      {petal.evidenceItems.length > 0 ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginBottom: 12 }}>
          {petal.evidenceItems.map((item, idx) => (
            <div
              key={idx}
              style={{
                background: '#0E0E12',
                border: '1px solid var(--border-subtle)',
                borderRadius: 10,
                padding: '10px 12px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 7, fontWeight: 500 }}>
                  <StatusGlyph status={item.status} />
                  {item.label}
                </span>
                <span className="mono" style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
                  {item.status === 'not_found' ? 'Not found in resume' : statusLabel(item.status)} · {item.section}
                </span>
              </div>
              <div style={{ fontSize: 12.5, color: 'var(--text-muted)' }}>“{item.excerpt}”</div>
            </div>
          ))}
        </div>
      ) : (
        <div
          style={{
            background: '#0E0E12',
            border: '1px solid var(--border-subtle)',
            borderRadius: 10,
            padding: '12px',
            fontSize: 13,
            color: 'var(--text-muted)',
            marginBottom: 12,
          }}
        >
          Not found in resume.
        </div>
      )}

      <div style={{ fontSize: 12, color: 'var(--text-dim)' }}>{petal.missingNote}</div>
    </div>
  )
}
