import React from 'react'
import { CandidateResult } from '../types'

interface Props {
  candidate: CandidateResult
  size?: number
  showLabels?: boolean
}

/**
 * 100-filament radial bloom: one dot per point of the 100-point score.
 * Gold = demonstrated, Cream = listed, Coral = semantic/related, Dark = missed.
 */
export const SharinganBloom: React.FC<Props> = ({
  candidate,
  size = 260,
  showLabels = false,
}) => {
  const { score, evidence } = candidate
  const reqEntries = evidence.filter((e) => e.category === 'required')
  const prefEntries = evidence.filter((e) => e.category === 'preferred')

  // Build 100 filament colors in order: Required (50), Preferred (10), Semantic (25), Experience (10), Education (5)
  const filaments: string[] = []

  const pushSegment = (count: number, lit: number, color: string) => {
    const litRounded = Math.round(lit)
    for (let i = 0; i < count; i++) {
      filaments.push(i < litRounded ? color : '#27272E')
    }
  }

  // Required: 50 filaments distributed across required skills
  if (reqEntries.length > 0) {
    const perSkill = 50 / reqEntries.length
    reqEntries.forEach((e, idx) => {
      const targetEnd = Math.round((idx + 1) * perSkill)
      const count = targetEnd - filaments.length
      const color = e.status === 'listed' ? '#EAE5D9' : e.status === 'unreliable' ? '#7C93E8' : '#F5A623'
      pushSegment(count, e.credit * count, color)
    })
  } else {
    pushSegment(50, score.required_skills, '#F5A623')
  }

  // Preferred: 10 filaments
  const prefHasListedOnly = prefEntries.some((e) => e.status === 'listed') && !prefEntries.some((e) => e.status === 'demonstrated')
  pushSegment(10, score.preferred_skills, prefHasListedOnly ? '#EAE5D9' : '#F5A623')

  // Semantic: 25 filaments (coral)
  pushSegment(25, score.semantic_relevance, '#E06D53')

  // Experience: 10 filaments
  pushSegment(10, score.experience, '#F5A623')

  // Education: 5 filaments
  pushSegment(5, score.education, '#F5A623')

  while (filaments.length < 100) filaments.push('#27272E')

  const cx = 150
  const cy = 150
  const arms = 10
  const dotsPerArm = 10

  const dots: Array<{ x: number; y: number; color: string; r: number }> = []
  for (let arm = 0; arm < arms; arm++) {
    const baseAngle = (arm / arms) * Math.PI * 2 - Math.PI / 2
    for (let ring = 0; ring < dotsPerArm; ring++) {
      const idx = arm * dotsPerArm + ring
      const radius = 26 + ring * 8.6
      const swirl = ring * 0.045
      const angle = baseAngle + swirl
      dots.push({
        x: cx + Math.cos(angle) * radius,
        y: cy + Math.sin(angle) * radius,
        color: filaments[idx],
        r: 1.9 + ring * 0.08,
      })
    }
  }

  const labels = [
    { text: 'EDU', angle: -Math.PI / 2 },
    { text: 'PYTHON', angle: -Math.PI / 2 + 0.65 },
    { text: 'SKILLS', angle: -Math.PI / 2 + 1.45 },
    { text: 'REQUIRED', angle: -Math.PI / 2 + 2.35 },
    { text: 'PREFERRED', angle: -Math.PI / 2 + 3.15 },
    { text: 'SEMANTIC', angle: -Math.PI / 2 + 4.35 },
    { text: 'EXPERIENCE', angle: -Math.PI / 2 + 5.55 },
  ]

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 300 300"
      aria-label={`Evidence bloom for ${candidate.candidate_id}: ${score.total} of 100`}
    >
      <circle cx={cx} cy={cy} r="17" fill="none" stroke="rgba(245,166,35,0.28)" strokeWidth="1" />
      <circle cx={cx} cy={cy} r="11" fill="none" stroke="rgba(245,166,35,0.16)" strokeWidth="1" />
      {dots.map((d, i) => (
        <circle key={i} cx={d.x} cy={d.y} r={d.r} fill={d.color} opacity={d.color === '#27272E' ? 0.55 : 0.95} />
      ))}
      {showLabels &&
        labels.map((lb) => {
          const lx = cx + Math.cos(lb.angle) * 132
          const ly = cy + Math.sin(lb.angle) * 132
          return (
            <text
              key={lb.text}
              x={lx}
              y={ly}
              fill="#7A7A86"
              fontSize="8.5"
              fontFamily="Inter, sans-serif"
              letterSpacing="0.08em"
              textAnchor="middle"
              dominantBaseline="middle"
            >
              {lb.text}
            </text>
          )
        })}
    </svg>
  )
}
