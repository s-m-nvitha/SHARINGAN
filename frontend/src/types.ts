export type ScreenId =
  | 'workspace'
  | 'library'
  | 'jd'
  | 'resumes'
  | 'ranking'
  | 'ledger'
  | 'breakdown'
  | 'compare'
  | 'heatmap'
  | 'review'
  | 'history'

export interface JDLibraryRunSummary {
  run_id: string
  timestamp: string
  ranked_count: number
  total_files: number
}

export interface JDLibraryEntry {
  id: string
  title: string
  department: string
  is_sample: boolean
  created_at: string
  run_count: number
  last_run_at: string | null
  required_count: number
  preferred_count: number
  raw_text: string
  runs: JDLibraryRunSummary[]
}

export type EvidenceStatus = 'demonstrated' | 'listed' | 'related' | 'not_found' | 'unreliable'

export interface JDRequirement {
  req_id: string
  text: string
  category: 'required' | 'preferred' | 'experience' | 'education' | 'semantic'
  source: string
  original_category?: string | null
  highlight_phrase?: string | null
}

export interface JobDescription {
  title: string
  raw_text: string
  requirements: JDRequirement[]
  required_skills: string[]
  preferred_skills: string[]
  required_experience_years: number | null
  education_requirement: string | null
  semantic_passages: string[]
}

export interface EvidenceEntry {
  candidate_id: string
  req_id: string
  requirement: string
  category: string
  status: EvidenceStatus
  match_type: string
  evidence: string
  section: string
  source: string
  semantic_similarity: number | null
  credit: number
  max_points: number
  earned_points: number
  warning?: string | null
  matched_term?: string | null
}

export interface ScoreBreakdown {
  required_skills: number
  preferred_skills: number
  semantic_relevance: number
  experience: number
  education: number
  total: number
  weights: {
    required_skills: number
    preferred_skills: number
    semantic_relevance: number
    experience: number
    education: number
  }
  details: {
    avg_raw_cosine_similarity: number
    avg_normalized_similarity: number
    documented_experience_years: number | null
    required_experience_years: number | null
    education_met: boolean
    top_semantic_matches: Array<{
      jd_passage: string
      resume_passage: string
      similarity: number
    }>
  }
}

export interface CandidateResult {
  candidate_id: string
  filename: string
  rank: number | null
  score: ScoreBreakdown
  evidence: EvidenceEntry[]
  extraction_status: 'success' | 'partial' | 'failed'
  char_count: number
  warnings: string[]
  error?: string | null
  stopped_at?: string | null
  pipeline_steps: Record<string, string>
  documented_experience_years: number | null
  education_found: string[]
  extracted_skills: string[]
  sections: Record<string, string[]>
  explanation_summary: string
  screening_trace: Array<{ step: string; title: string; detail: string }>
  needs_review: boolean
  reviewed: boolean
  review_reasons: string[]
}

export interface HeatmapData {
  columns: Array<{
    req_id: string
    label: string
    category: string
    shown_or_listed: string
  }>
  rows: Array<{
    candidate_id: string
    rank: number | null
    total: number
    needs_review: boolean
    cells: Array<{
      req_id: string
      requirement: string
      category: string
      status: EvidenceStatus
      evidence: string
      section: string
      source: string
      earned_points: number
      max_points: number
    }>
  }>
}

export interface AuditReport {
  total_files: number
  parsed_cleanly_count: number
  needs_review_count: number
  failed_count: number
  ranked_count: number
  needs_review_items: Array<{
    candidate_id: string
    filename: string
    status: string
    rank: number | null
    score: number | null
    char_count: number
    stopped_at?: string | null
    error?: string | null
    warnings: string[]
    reviewed: boolean
    review_reasons: string[]
  }>
  parsed_cleanly_files: string[]
}

export interface StagedFileEntry {
  name: string
  size: number
  ext?: string
  valid?: boolean
  error?: string | null
}

export interface AppStatePayload {
  active_jd_id: string
  active_run_id: string | null
  jd_library: JDLibraryEntry[]
  job_description: JobDescription
  staged_source?: 'samples' | 'uploaded' | 'none'
  result_source?: 'samples' | 'uploaded' | 'unknown' | 'none'
  staged_files: StagedFileEntry[]
  candidates: CandidateResult[]
  heatmap: HeatmapData
  audit: AuditReport
  model_name: string
  model_backend: string
}

export interface ComparePayload {
  candidate_a: string
  candidate_b: string
  a_rank: number | null
  b_rank: number | null
  a_total: number
  b_total: number
  total_diff: number
  winner_id?: string | null
  loser_id?: string | null
  headline_reason?: string
  positive_drivers?: Array<{ component: string; delta: number }>
  negative_drivers?: Array<{ component: string; delta: number }>
  component_diffs: {
    required: number
    preferred: number
    semantic: number
    experience: number
    education: number
  }
  rows: Array<{
    requirement: string
    category: string
    a_status: string
    b_status: string
    a_points: number
    b_points: number
    delta: number
    note: string
  }>
}
