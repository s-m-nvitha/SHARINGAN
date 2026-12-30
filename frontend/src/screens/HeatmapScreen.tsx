import React, { useState } from 'react'
import { StatusGlyph, statusLabel } from '../components/StatusGlyph'
import { HeatmapData, ScreenId } from '../types'

interface Props {
  heatmap: HeatmapData
  onOpenLedger: (candidateId: string) => void
  onNavigate: (screen: ScreenId) => void
}

export const HeatmapScreen: React.FC<Props> = ({ heatmap, onOpenLedger, onNavigate }) => {
  const [selected, setSelected] = useState<{ rowIdx: number; colIdx: number }>({
    rowIdx: 0,
    colIdx: 0,
  })

  if (!heatmap.rows.length) {
    return <div className="card">Run screening to generate the requirement heatmap.</div>
  }

  const activeRow = heatmap.rows[selected.rowIdx] || heatmap.rows[0]
  const activeCell = activeRow?.cells[selected.colIdx] || activeRow?.cells[0]

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Requirement heatmap</h1>
          <p className="page-sub">
            Candidates in rank order · R = required, P = preferred · pick a cell to read its
            evidence
          </p>
        </div>
        <div className="header-actions">
          <button className="btn" onClick={() => onNavigate('ranking')}>
            Ranking
          </button>
          {activeRow && (
            <button className="btn btn-primary" onClick={() => onOpenLedger(activeRow.candidate_id)}>
              Open ledger
            </button>
          )}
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

      <div className="card" style={{ overflowX: 'auto', marginBottom: 16 }}>
        <table className="table">
          <thead>
            <tr>
              <th style={{ minWidth: 110 }}>Candidate</th>
              {heatmap.columns.map((col) => (
                <th key={col.req_id} style={{ textAlign: 'center', minWidth: 84 }}>
                  <div className="mono" style={{ fontSize: 11, color: 'var(--text-dim)' }}>
                    {col.req_id}
                  </div>
                  <div style={{ color: 'var(--text)', fontWeight: 500 }}>{col.label}</div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {heatmap.rows.map((row, rIdx) => (
              <tr key={row.candidate_id}>
                <td>
                  <div className="mono" style={{ fontWeight: 600, fontSize: 13 }}>
                    {row.candidate_id}
                  </div>
                  <div style={{ fontSize: 11.5, color: row.needs_review ? 'var(--blue)' : 'var(--text-muted)' }}>
                    {row.total}
                    {row.needs_review ? ' · review' : ''}
                  </div>
                </td>
                {row.cells.map((cell, cIdx) => {
                  const isSel = selected.rowIdx === rIdx && selected.colIdx === cIdx
                  return (
                    <td key={cell.req_id} style={{ padding: '6px 5px' }}>
                      <button
                        type="button"
                        className={`heatmap-cell ${cell.status} ${isSel ? 'selected' : ''}`}
                        onClick={() => setSelected({ rowIdx: rIdx, colIdx: cIdx })}
                        title={`${row.candidate_id} · ${cell.requirement}: ${statusLabel(cell.status)}`}
                      >
                        <StatusGlyph status={cell.status} size={14} />
                      </button>
                    </td>
                  )
                })}
              </tr>
            ))}
            <tr>
              <td style={{ fontSize: 12, color: 'var(--text-muted)' }}>Shown or listed</td>
              {heatmap.columns.map((col) => (
                <td
                  key={col.req_id}
                  className="mono"
                  style={{ textAlign: 'center', fontSize: 12, color: 'var(--text-muted)' }}
                >
                  {col.shown_or_listed}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>

      {activeRow && activeCell && (
        <div className="card" style={{ display: 'flex', justifyContent: 'space-between', gap: 24, alignItems: 'center' }}>
          <div>
            <div style={{ fontWeight: 600, marginBottom: 4 }}>
              {activeRow.candidate_id} · {activeCell.requirement}
            </div>
            <div style={{ fontSize: 12.5, color: 'var(--text-muted)' }}>
              {statusLabel(activeCell.status)} · {activeCell.earned_points} of{' '}
              {activeCell.max_points} points
            </div>
          </div>
          <div style={{ flex: 1 }}>
            <div className="serif" style={{ fontSize: 22, lineHeight: 1.25 }}>
              “{activeCell.evidence}”
            </div>
            <div className="mono" style={{ fontSize: 11.5, color: 'var(--text-dim)', marginTop: 4 }}>
              {activeCell.source} · {activeCell.section}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
