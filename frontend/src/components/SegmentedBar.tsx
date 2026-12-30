import React from 'react'
import { CandidateResult } from '../types'

/** 100-tick segmented score bar matching the Candidate Ranking mockup. */
export const SegmentedBar: React.FC<{ candidate: CandidateResult }> = ({ candidate }) => {
  const { score, evidence } = candidate
  const reqEntries = evidence.filter((e) => e.category === 'required')

  const ticks: string[] = []
  const pushBlock = (size: number, filled: number, color: string) => {
    const lit = Math.round(filled)
    for (let i = 0; i < size; i++) {
      ticks.push(i < lit ? color : '#2A2A32')
    }
  }

  // 50 ticks for required
  if (reqEntries.length > 0) {
    const perSkill = 50 / reqEntries.length
    reqEntries.forEach((e, idx) => {
      const targetEnd = Math.round((idx + 1) * perSkill)
      const count = targetEnd - ticks.length
      const color = e.status === 'listed' ? '#EAE5D9' : e.status === 'unreliable' ? '#7C93E8' : '#F5A623'
      pushBlock(count, e.credit * count, color)
    })
  } else {
    pushBlock(50, score.required_skills, '#F5A623')
  }

  // 10 ticks for preferred
  pushBlock(10, score.preferred_skills, '#F5A623')
  // 25 ticks for semantic (coral)
  pushBlock(25, score.semantic_relevance, '#E06D53')
  // 10 ticks for experience
  pushBlock(10, score.experience, '#F5A623')
  // 5 ticks for education
  pushBlock(5, score.education, '#F5A623')

  return (
    <div style={{ display: 'flex', gap: '2px', alignItems: 'center', margin: '8px 0' }} aria-label="100-point score bar">
      {ticks.slice(0, 100).map((color, idx) => (
        <span
          key={idx}
          style={{
            display: 'inline-block',
            width: '4px',
            height: '13px',
            borderRadius: '1px',
            background: color,
            marginRight: idx === 49 || idx === 59 || idx === 84 || idx === 94 ? '4px' : '0px',
          }}
        />
      ))}
    </div>
  )
}
