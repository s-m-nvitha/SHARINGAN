import React, { useState } from 'react'
import { JDRequirement, JobDescription, ScreenId } from '../types'

interface Props {
  jd: JobDescription
  onAnalyzeJD: (rawText: string) => Promise<void>
  onUpdateRequirements: (reqs: JDRequirement[]) => Promise<void>
  onNavigate: (screen: ScreenId) => void
}

export const JobDescriptionScreen: React.FC<Props> = ({
  jd,
  onAnalyzeJD,
  onUpdateRequirements,
  onNavigate,
}) => {
  const [editingText, setEditingText] = useState(false)
  const [draftText, setDraftText] = useState(jd.raw_text)

  const requiredReqs = jd.requirements.filter((r) => r.category === 'required')
  const preferredReqs = jd.requirements.filter((r) => r.category === 'preferred')
  const expReq = jd.requirements.find((r) => r.category === 'experience')
  const eduReq = jd.requirements.find((r) => r.category === 'education')
  const semReq = jd.requirements.find((r) => r.category === 'semantic')

  const toggleSkillCategory = (reqId: string) => {
    const updated = jd.requirements.map((r) => {
      if (r.req_id !== reqId) return r
      const nextCat = r.category === 'required' ? 'preferred' : 'required'
      return { ...r, category: nextCat as JDRequirement['category'] }
    })
    onUpdateRequirements(updated)
  }

  const renderHighlightedJD = () => {
    const phrases = jd.requirements
      .map((r) => r.highlight_phrase)
      .filter((p): p is string => Boolean(p && p.length > 1))

    if (phrases.length === 0) {
      return <div style={{ whiteSpace: 'pre-wrap' }}>{jd.raw_text}</div>
    }

    const escaped = phrases.map((p) => p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
    const regex = new RegExp(`(${escaped.join('|')})`, 'gi')
    const parts = jd.raw_text.split(regex)

    return (
      <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.75, fontSize: 13.5 }}>
        {parts.map((part, idx) => {
          const isMatch = phrases.some((p) => p.toLowerCase() === part.toLowerCase())
          return isMatch ? (
            <span key={idx} className="highlight-phrase">
              {part}
            </span>
          ) : (
            <span key={idx}>{part}</span>
          )
        })}
      </div>
    )
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Job description analysis</h1>
          <p className="page-sub">
            {jd.requirements.length} requirements extracted · click a skill pill to toggle Required ↔
            Preferred
          </p>
        </div>
        <div className="header-actions">
          <button
            className="btn"
            onClick={() => {
              setDraftText(jd.raw_text)
              setEditingText(!editingText)
            }}
          >
            {editingText ? 'Cancel edit' : 'Edit JD text'}
          </button>
          <button className="btn btn-primary" onClick={() => onNavigate('resumes')}>
            Confirm and add resumes
          </button>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 0.72fr 0.62fr', gap: 18 }}>
        <div className="card">
          <div className="card-label">
            <span>Original Text · Never Modified</span>
          </div>
          {editingText ? (
            <div>
              <textarea
                className="textarea-dark"
                value={draftText}
                onChange={(e) => setDraftText(e.target.value)}
              />
              <div style={{ marginTop: 12, display: 'flex', gap: 10 }}>
                <button
                  className="btn btn-primary btn-sm"
                  onClick={async () => {
                    await onAnalyzeJD(draftText)
                    setEditingText(false)
                  }}
                >
                  Re-analyze JD
                </button>
              </div>
            </div>
          ) : (
            renderHighlightedJD()
          )}
        </div>

        <div>
          <div className="card-label">
            <span>Required Skills</span>
            <span>
              50 pts · {requiredReqs.length ? (50 / requiredReqs.length).toFixed(1) : '0'} each
            </span>
          </div>
          {requiredReqs.map((r) => (
            <div
              key={r.req_id}
              className={`req-pill ${r.source === 'edited by you' ? 'edited' : ''}`}
              onClick={() => toggleSkillCategory(r.req_id)}
              title="Click to move to Preferred"
            >
              <div>
                <span className="mono" style={{ color: 'var(--text-muted)', marginRight: 10, fontSize: 12 }}>
                  {r.req_id}
                </span>
                <span>{r.text}</span>
              </div>
              <span style={{ fontSize: 11.5, color: r.source === 'edited by you' ? 'var(--blue)' : 'var(--text-dim)' }}>
                {r.source}
              </span>
            </div>
          ))}

          <div className="card-label" style={{ marginTop: 20 }}>
            <span>Preferred Skills</span>
            <span>
              10 pts · {preferredReqs.length ? (10 / preferredReqs.length).toFixed(1) : '0'} each
            </span>
          </div>
          {preferredReqs.map((r) => (
            <div
              key={r.req_id}
              className={`req-pill ${r.source === 'edited by you' ? 'edited' : ''}`}
              onClick={() => toggleSkillCategory(r.req_id)}
              title="Click to move to Required"
            >
              <div>
                <span className="mono" style={{ color: 'var(--text-muted)', marginRight: 10, fontSize: 12 }}>
                  {r.req_id}
                </span>
                <span>{r.text}</span>
              </div>
              <span style={{ fontSize: 11.5, color: r.source === 'edited by you' ? 'var(--blue)' : 'var(--text-dim)' }}>
                {r.source}
              </span>
            </div>
          ))}
        </div>

        <div>
          <div className="card-label">
            <span>Experience</span>
            <span>10 pts</span>
          </div>
          <div className="req-pill">
            <div>
              <span className="mono" style={{ color: 'var(--text-muted)', marginRight: 10, fontSize: 12 }}>
                E1
              </span>
              <span>{expReq ? expReq.text : 'Not specified'}</span>
            </div>
            <span style={{ fontSize: 11.5, color: 'var(--text-dim)' }}>from text</span>
          </div>

          <div className="card-label" style={{ marginTop: 20 }}>
            <span>Education</span>
            <span>5 pts</span>
          </div>
          <div className="req-pill">
            <div>
              <span className="mono" style={{ color: 'var(--text-muted)', marginRight: 10, fontSize: 12 }}>
                D1
              </span>
              <span>{eduReq ? eduReq.text : 'Not specified'}</span>
            </div>
            <span style={{ fontSize: 11.5, color: 'var(--text-dim)' }}>from text</span>
          </div>

          <div className="card-label" style={{ marginTop: 20 }}>
            <span>Semantic Relevance</span>
            <span>25 pts</span>
          </div>
          <div className="req-pill">
            <div>
              <span className="mono" style={{ color: 'var(--text-muted)', marginRight: 10, fontSize: 12 }}>
                S1
              </span>
              <span>{semReq ? semReq.text : 'Whole description vs resume'}</span>
            </div>
            <span style={{ fontSize: 11.5, color: 'var(--text-dim)' }}>no keywords</span>
          </div>
        </div>
      </div>
    </div>
  )
}
