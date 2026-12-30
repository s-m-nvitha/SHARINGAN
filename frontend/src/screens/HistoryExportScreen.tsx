import React from 'react'
import { AppStatePayload } from '../types'

interface Props {
  state: AppStatePayload
}

export const HistoryExportScreen: React.FC<Props> = ({ state }) => {
  const { audit, job_description: jd, candidates } = state
  const sampleCand = candidates.find((c) => c.rank !== null)

  const sampleJsonSnippet = sampleCand
    ? JSON.stringify(
        {
          candidate_id: sampleCand.candidate_id,
          rank: sampleCand.rank,
          total: sampleCand.score.total,
          components: {
            required: sampleCand.score.required_skills,
            preferred: sampleCand.score.preferred_skills,
            semantic: sampleCand.score.semantic_relevance,
            experience: sampleCand.score.experience,
            education: sampleCand.score.education,
          },
          evidence: sampleCand.evidence.slice(0, 2).map((e) => ({
            requirement: e.requirement,
            status: e.status,
            excerpt: e.evidence,
            source: e.source,
          })),
        },
        null,
        2,
      )
    : '{}'

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">History and export</h1>
          <p className="page-sub">
            Download the current screening run as CSV or full evidence-backed JSON.
          </p>
        </div>
        <div className="header-actions">
          <a className="btn btn-primary" href="/api/export/csv" download="sharingan_ranked.csv">
            Export CSV
          </a>
          <a className="btn" href="/api/export/json" download="sharingan_ranked.json">
            Export JSON
          </a>
        </div>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <div className="card-label">
          <span>
            Current Run ·{' '}
            {(state.result_source && state.result_source !== 'none'
              ? state.result_source
              : state.staged_source) === 'uploaded'
              ? 'Recruiter-uploaded resumes'
              : (state.result_source && state.result_source !== 'none'
                  ? state.result_source
                  : state.staged_source) === 'samples'
              ? 'Synthetic sample data'
              : state.result_source === 'unknown'
              ? 'Mixed or unknown source'
              : 'No active batch'}{' '}
            · {state.model_name} ({state.model_backend})
          </span>
        </div>
        <div className="serif" style={{ fontSize: 28, marginBottom: 18 }}>
          {jd.title}
        </div>
        <div style={{ display: 'flex', gap: 48, flexWrap: 'wrap' }}>
          <div>
            <div className="big-stat">{audit.total_files}</div>
            <div className="stat-label">resumes added</div>
          </div>
          <div>
            <div className="big-stat">{audit.total_files - audit.failed_count}</div>
            <div className="stat-label">extracted</div>
          </div>
          <div>
            <div className="big-stat">{audit.needs_review_count}</div>
            <div className="stat-label">need review</div>
          </div>
          <div>
            <div className="big-stat">{audit.ranked_count}</div>
            <div className="stat-label">ranked</div>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-label">
          <span>CSV Columns</span>
        </div>
        <div className="mono" style={{ fontSize: 12.5, marginBottom: 20, color: 'var(--text)' }}>
          rank, candidate_id, filename, total, required, preferred, semantic, experience, education,
          extraction_status, review_flag, summary
        </div>

        <div className="card-label">
          <span>JSON · Sample Candidate</span>
        </div>
        <pre
          className="mono"
          style={{
            margin: 0,
            fontSize: 12,
            color: 'var(--text-muted)',
            overflowX: 'auto',
            lineHeight: 1.6,
          }}
        >
          {sampleJsonSnippet}
        </pre>
      </div>
    </div>
  )
}
