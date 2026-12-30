import React, { useId } from 'react'
import { CandidateResult, JobDescription } from '../types'
import { PetalDatum, buildSevenPetals } from '../utils/petalData'

interface Props {
  candidate: CandidateResult
  jd?: JobDescription
  size?: number
  showLabels?: boolean
  fullGlow?: boolean
  selectedPetalId?: string | null
  onSelectPetal?: (petal: PetalDatum) => void
}

// Deterministic pseudo-random helper so particle veins never flicker on re-render
const seeded = (seed: number) => {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453
  return x - Math.floor(x)
}

/**
 * Seven-petal glowing particle-vein flower inspired by the reference artwork.
 * Each petal maps to one of SHARINGAN's 7 permanent categories and illuminates
 * proportionally to actual candidate evidence.
 */
export const SharinganBloom: React.FC<Props> = ({
  candidate,
  jd,
  size = 280,
  showLabels = false,
  fullGlow = false,
  selectedPetalId = null,
  onSelectPetal,
}) => {
  const uid = useId().replace(/:/g, '')
  const petals = buildSevenPetals(candidate, jd)
  const cx = 180
  const cy = 180
  const isCompact = size < 120

  const numVeins = isCompact ? 7 : 13
  const dotsPerVein = isCompact ? 5 : 11

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 360 360"
      aria-label={`Seven-petal evidence flower for ${candidate.candidate_id}: ${candidate.score.total} of 100`}
      style={{ overflow: 'visible' }}
    >
      <defs>
        <filter id={`glow-${uid}`} x="-30%" y="-30%" width="160%" height="160%">
          <feGaussianBlur stdDeviation="3.2" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>

        {petals.map((p) => {
          const tier = fullGlow ? 'strong' : p.tier
          const baseOpacity =
            tier === 'strong'
              ? 0.92
              : tier === 'partial'
              ? 0.62
              : tier === 'weak'
              ? 0.34
              : 0.16
          const innerColor = tier === 'missing' ? '#24242B' : '#D64B75'
          const midColor = tier === 'missing' ? '#1E1E24' : '#F27D3B'
          const rimColor = tier === 'missing' ? '#2A2A32' : '#F5B041'
          return (
            <radialGradient
              key={p.id}
              id={`grad-${uid}-${p.index}`}
              cx="50%"
              cy="85%"
              r="85%"
            >
              <stop offset="0%" stopColor={innerColor} stopOpacity={baseOpacity} />
              <stop offset="58%" stopColor={midColor} stopOpacity={baseOpacity * 0.9} />
              <stop offset="100%" stopColor={rimColor} stopOpacity={baseOpacity} />
            </radialGradient>
          )
        })}
      </defs>

      {petals.map((petal) => {
        const angleDeg = (petal.index * 360) / 7 - 90
        const isSelected = selectedPetalId === petal.id
        const displayTier = fullGlow ? 'strong' : petal.tier
        const isMissing = displayTier === 'missing'
        const isWeak = displayTier === 'weak'
        const isPartial = displayTier === 'partial'

        // Particle brightness & count scale with evidence strength
        const activeDots = isMissing
          ? 2
          : isWeak
          ? Math.ceil(dotsPerVein * 0.45)
          : isPartial
          ? Math.ceil(dotsPerVein * 0.72)
          : dotsPerVein

        const strokeRim = isSelected
          ? '#FFFFFF'
          : isMissing
          ? '#34343E'
          : isWeak
          ? 'rgba(242, 125, 59, 0.45)'
          : 'rgba(245, 176, 65, 0.78)'

        // Label coordinates around the perimeter with radial alignment so side labels never overlap petals
        const rad = (angleDeg * Math.PI) / 180
        const cos = Math.cos(rad)
        const labelRadius = Math.abs(cos) > 0.5 ? 148 : 158
        const lx = cx + cos * labelRadius
        const ly = cy + Math.sin(rad) * labelRadius
        const labelAnchor = cos > 0.5 ? 'start' : cos < -0.5 ? 'end' : 'middle'

        return (
          <g key={petal.id}>
            <g
              transform={`translate(${cx}, ${cy}) rotate(${angleDeg + 90})`}
              onClick={() => onSelectPetal?.(petal)}
              style={{ cursor: onSelectPetal ? 'pointer' : 'default' }}
              filter={!isMissing && !isCompact ? `url(#glow-${uid})` : undefined}
            >
              <title>{`${petal.title}: ${petal.scoreText} (${petal.tier})`}</title>

              {/* Organic ruffled petal silhouette */}
              <path
                d="M 0,-18 C -46,-36 -66,-92 -34,-122 C -14,-136 0,-128 0,-128 C 0,-128 14,-136 34,-122 C 66,-92 46,-36 0,-18 Z"
                fill={`url(#grad-${uid}-${petal.index})`}
                fillOpacity={isMissing ? 0.35 : isWeak ? 0.35 : isPartial ? 0.55 : 0.72}
                stroke={strokeRim}
                strokeWidth={isSelected ? 2.1 : isCompact ? 1.0 : 1.1}
              />

              {/* Glowing particle veins inside the petal */}
              {Array.from({ length: numVeins }).map((_, vIdx) => {
                const spread = (vIdx / (numVeins - 1) - 0.5) * 1.15
                return Array.from({ length: dotsPerVein }).map((__, dIdx) => {
                  const t = (dIdx + 1) / (dotsPerVein + 0.5)
                  const dist = 24 + t * 98
                  const curve = spread * dist * 0.52 + Math.sin(t * 3.1 + spread) * 5
                  const px = curve
                  const py = -dist + Math.abs(spread) * 14
                  const isLit = dIdx < activeDots
                  const jitter = seeded(petal.index * 100 + vIdx * 17 + dIdx)
                  const dotColor = isMissing
                    ? '#3A3A44'
                    : !isLit
                    ? '#2D2D35'
                    : t < 0.35
                    ? '#E85D88'
                    : t < 0.72
                    ? '#F27D3B'
                    : '#F7C25B'

                  return (
                    <circle
                      key={`${vIdx}-${dIdx}`}
                      cx={px}
                      cy={py}
                      r={isCompact ? 1.0 : 0.95 + t * 0.65 + jitter * 0.35}
                      fill={dotColor}
                      opacity={!isLit ? 0.28 : isWeak ? 0.55 : isPartial ? 0.78 : 0.95}
                    />
                  )
                })
              })}
            </g>

            {showLabels && (
              <text
                x={lx}
                y={ly}
                fill={isSelected ? '#F5B041' : isMissing ? '#5E5E68' : '#A2A2AE'}
                fontSize="9"
                fontWeight={isSelected ? 600 : 500}
                fontFamily="Inter, sans-serif"
                letterSpacing="0.08em"
                textAnchor={labelAnchor}
                dominantBaseline="middle"
                style={{ cursor: onSelectPetal ? 'pointer' : 'default', userSelect: 'none' }}
                onClick={() => onSelectPetal?.(petal)}
              >
                {petal.shortLabel}
              </text>
            )}
          </g>
        )
      })}

      {/* Stamen & Anther Center Ring */}
      <circle cx={cx} cy={cy} r={isCompact ? 22 : 27} fill="#0B0B0D" stroke="#F27D3B" strokeOpacity="0.45" strokeWidth="1" />
      {!isCompact &&
        Array.from({ length: 14 }).map((_, i) => {
          const a = (i / 14) * Math.PI * 2
          const sx = cx + Math.cos(a) * 23
          const sy = cy + Math.sin(a) * 23
          const ax = cx + Math.cos(a) * 30
          const ay = cy + Math.sin(a) * 30
          return (
            <g key={i}>
              <line x1={sx} y1={sy} x2={ax} y2={ay} stroke="#E05285" strokeWidth="1" strokeOpacity="0.7" />
              <circle cx={ax} cy={ay} r="2.1" fill="#F5B041" opacity="0.9" />
            </g>
          )
        })}

      {/* Overall Relevance Score in Center */}
      <text
        x={cx}
        y={cy + 1}
        fill="#F3F2EE"
        fontSize={isCompact ? '13' : '18'}
        fontFamily="Instrument Serif, Georgia, serif"
        textAnchor="middle"
        dominantBaseline="middle"
      >
        {candidate.score.total}
      </text>
    </svg>
  )
}
