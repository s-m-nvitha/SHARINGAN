import React from 'react'
import { EvidenceStatus } from '../types'

export const StatusGlyph: React.FC<{ status: EvidenceStatus; size?: number }> = ({
  status,
  size = 13,
}) => {
  if (status === 'demonstrated') {
    return (
      <svg width={size} height={size} viewBox="0 0 16 16" aria-label="Demonstrated">
        <circle cx="8" cy="8" r="6" fill="#F5A623" />
      </svg>
    )
  }
  if (status === 'listed') {
    return (
      <svg width={size} height={size} viewBox="0 0 16 16" aria-label="Listed">
        <circle cx="8" cy="8" r="5.2" fill="none" stroke="#EAE5D9" strokeWidth="1.8" />
      </svg>
    )
  }
  if (status === 'related') {
    return (
      <svg width={size} height={size} viewBox="0 0 16 16" aria-label="Related">
        <circle cx="8" cy="8" r="6" fill="#E06D53" />
        <path d="M8 2 A6 6 0 0 0 8 14 Z" fill="#131317" />
        <circle cx="8" cy="8" r="5.5" fill="none" stroke="#E06D53" strokeWidth="1.2" />
      </svg>
    )
  }
  if (status === 'unreliable') {
    return (
      <svg width={size} height={size} viewBox="0 0 16 16" aria-label="Unreliable">
        <circle
          cx="8"
          cy="8"
          r="5.5"
          fill="none"
          stroke="#7C93E8"
          strokeWidth="2"
          strokeDasharray="2.4 2.4"
        />
      </svg>
    )
  }
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" aria-label="Not found">
      <line x1="3.5" y1="8" x2="12.5" y2="8" stroke="#5E5E68" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  )
}

export const statusLabel = (s: string): string => {
  switch (s) {
    case 'demonstrated':
      return 'Demonstrated'
    case 'listed':
      return 'Listed'
    case 'related':
      return 'Related'
    case 'unreliable':
      return 'Unreliable'
    default:
      return 'Not found'
  }
}
