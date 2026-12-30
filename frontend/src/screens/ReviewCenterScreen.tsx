import React from 'react'
import { AuditReport, ScreenId } from '../types'

interface Props {
  audit: AuditReport
  onMarkReviewed: (candidateId: string) => void
  onOpenLedger: (candidateId: string) => void
  onNavigate: (screen: ScreenId) => void
}

export const ReviewCenterScreen: React.FC<Props> = ({
  audit,
  onMarkReviewed,
  onOpenLedger,
  onNavigate,
}) => {
  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Review center</h1>
          <p className="page-sub">
            {audit.needs_review_count} documents need a person · {audit.parsed_cleanly_count} parsed
            cleanly
          </p>
        </div>
      </div>

      <div className="info-banner">
        Missing extracted information does not mean the candidate lacks the qualification. Check the
        original file before making any hiring decision.
      </div>

      {audit.needs_review_items.map((item) => (
        <div
          key={item.candidate_id}
          className="card"
          style={{
            display: 'grid',
            gridTemplateColumns: '1fr 0.9fr',
            gap: 24,
            marginBottom: 14,
          }}
        >
          <div>
            <div className="mono" style={{ fontWeight: 600, fontSize: 14, marginBottom: 4 }}>
              {item.filename}
            </div>
            <div
              style={{
                fontSize: 12.5,
                color: item.status === 'failed' ? 'var(--coral)' : 'var(--blue)',
                marginBottom: 10,
              }}
            >
              {item.status === 'failed'
                ? 'Parse failed · not scored'
                : item.status === 'partial'
                ? `Layout warning · ranked (${item.score}), unreliable`
                : `Missing section/dates · ranked (${item.score}), needs review`}
            </div>
            <p style={{ margin: '0 0 14px', fontSize: 13, color: 'var(--text-muted)' }}>
              {item.error || item.warnings.join(' ')}
            </p>
            <div style={{ display: 'flex', gap: 10 }}>
              {item.status === 'failed' ? (
                <button className="btn btn-sm" onClick={() => onNavigate('resumes')}>
                  Replace file
                </button>
              ) : (
                <button className="btn btn-sm" onClick={() => onOpenLedger(item.candidate_id)}>
                  Open in ledger
                </button>
              )}
              <button
                className="btn btn-sm"
                disabled={item.reviewed}
                onClick={() => onMarkReviewed(item.candidate_id)}
              >
                {item.reviewed ? 'Reviewed ✓' : 'Mark reviewed'}
              </button>
            </div>
          </div>

          <div
            className="mono"
            style={{
              background: '#0C0C0F',
              border: '1px solid var(--border-subtle)',
              borderRadius: 10,
              padding: '14px 16px',
              fontSize: 12,
              color: 'var(--text-muted)',
              lineHeight: 1.7,
            }}
          >
            <div>Characters extracted: {item.char_count}</div>
            <div>Stopped at: {item.stopped_at || 'Completed'}</div>
            {item.error && <div style={{ color: 'var(--coral)' }}>Error: {item.error}</div>}
            {item.warnings.map((w, i) => (
              <div key={i}>Warning: {w}</div>
            ))}
          </div>
        </div>
      ))}

      <div className="card">
        <div className="card-label">
          <span>Parsed Cleanly</span>
        </div>
        <div className="mono" style={{ fontSize: 12.5, color: 'var(--text-muted)' }}>
          {audit.parsed_cleanly_files.length
            ? audit.parsed_cleanly_files.join(' · ')
            : 'No documents parsed cleanly without warnings.'}
        </div>
      </div>
    </div>
  )
}
