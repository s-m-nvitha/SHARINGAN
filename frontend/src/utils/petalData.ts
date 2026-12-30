import { CandidateResult, EvidenceEntry, EvidenceStatus, JobDescription } from '../types'

export type PetalTier = 'strong' | 'partial' | 'weak' | 'missing'

export interface PetalDatum {
  id:
    | 'required_skills'
    | 'preferred_skills'
    | 'experience'
    | 'education'
    | 'projects'
    | 'tools'
    | 'semantic'
  index: number
  title: string
  shortLabel: string
  description: string
  strength: number // 0..1
  tier: PetalTier
  scoreText: string
  requirements: string[]
  evidenceItems: Array<{
    label: string
    status: EvidenceStatus | 'not_found'
    excerpt: string
    section: string
  }>
  missingNote: string
}

const tierFromStrength = (s: number): PetalTier => {
  if (s >= 0.75) return 'strong'
  if (s >= 0.35) return 'partial'
  if (s > 0.0) return 'weak'
  return 'missing'
}

const TOOL_KEYWORDS = new Set([
  'python',
  'pytorch',
  'tensorflow',
  'scikit-learn',
  'pandas',
  'numpy',
  'sql',
  'fastapi',
  'rest apis',
  'git',
  'docker',
  'aws',
  'ci/cd',
  'redis',
  'java',
  'javascript',
  'mlflow',
])

export const buildSevenPetals = (
  candidate: CandidateResult,
  jd?: JobDescription,
): PetalDatum[] => {
  const { score, evidence, sections } = candidate

  // 1. Required Skills
  const reqEv = evidence.filter((e) => e.category === 'required')
  const reqStrength =
    score.weights.required_skills > 0 ? score.required_skills / score.weights.required_skills : 0
  const reqMissing = reqEv.filter((e) => e.status === 'not_found').map((e) => e.requirement)

  // 2. Preferred Skills
  const prefEv = evidence.filter((e) => e.category === 'preferred')
  const prefStrength =
    score.weights.preferred_skills > 0 ? score.preferred_skills / score.weights.preferred_skills : 0
  const prefMissing = prefEv.filter((e) => e.status === 'not_found').map((e) => e.requirement)

  // 3. Experience
  const expStrength =
    score.weights.experience > 0 ? score.experience / score.weights.experience : 0
  const expLines = [...(sections.experience || []), ...(sections.internships || [])]

  // 4. Education
  const eduStrength =
    score.weights.education > 0 ? score.education / score.weights.education : 0

  // 5. Projects (practical implementation in projects / internships — visual dimension only)
  const projLines = [...(sections.projects || []), ...(sections.internships || [])]
  const projSkillHits = evidence.filter(
    (e) => e.status === 'demonstrated' && (e.section === 'projects' || e.section === 'internships' || e.section === 'experience'),
  )
  const projStrength =
    projLines.length > 0
      ? Math.min(1, 0.45 + projSkillHits.length * 0.14)
      : projSkillHits.length > 0
      ? Math.min(0.7, projSkillHits.length * 0.15)
      : 0

  // 6. Tools & Technologies (languages, frameworks, libraries, DBs, tools from JD)
  const toolEv = evidence.filter((e) => TOOL_KEYWORDS.has(e.requirement.toLowerCase()))
  const activeToolEv = toolEv.length > 0 ? toolEv : evidence
  const toolCreditSum = activeToolEv.reduce((acc, e) => acc + e.credit, 0)
  const toolStrength = activeToolEv.length > 0 ? toolCreditSum / activeToolEv.length : 0
  const toolMissing = activeToolEv.filter((e) => e.status === 'not_found').map((e) => e.requirement)

  // 7. Semantic Relevance
  const semStrength =
    score.weights.semantic_relevance > 0
      ? score.semantic_relevance / score.weights.semantic_relevance
      : 0
  const topSem = score.details.top_semantic_matches || []

  const mapEvItems = (items: EvidenceEntry[]) =>
    items.map((e) => ({
      label: e.requirement,
      status: e.status,
      excerpt: e.evidence,
      section: e.section,
    }))

  return [
    {
      id: 'required_skills',
      index: 0,
      title: 'Required Skills',
      shortLabel: 'REQUIRED',
      description: 'Mandatory technical and functional skills specified in the selected job description.',
      strength: reqStrength,
      tier: tierFromStrength(reqStrength),
      scoreText: `${score.required_skills}/${score.weights.required_skills}`,
      requirements: reqEv.map((e) => e.requirement),
      evidenceItems: mapEvItems(reqEv),
      missingNote:
        reqMissing.length > 0
          ? `Not found in resume: ${reqMissing.join(', ')}.`
          : 'All required skills have supporting evidence.',
    },
    {
      id: 'preferred_skills',
      index: 1,
      title: 'Preferred Skills',
      shortLabel: 'PREFERRED',
      description: 'Desirable or bonus skills mentioned in the job description.',
      strength: prefStrength,
      tier: tierFromStrength(prefStrength),
      scoreText: `${score.preferred_skills}/${score.weights.preferred_skills}`,
      requirements: prefEv.map((e) => e.requirement),
      evidenceItems: mapEvItems(prefEv),
      missingNote:
        prefMissing.length > 0
          ? `Not found in resume: ${prefMissing.join(', ')}.`
          : prefEv.length === 0
          ? 'No preferred skills specified in this JD.'
          : 'All preferred skills have supporting evidence.',
    },
    {
      id: 'experience',
      index: 2,
      title: 'Experience',
      shortLabel: 'EXPERIENCE',
      description: 'Documented relevant practical experience, including internships and employment.',
      strength: expStrength,
      tier: tierFromStrength(expStrength),
      scoreText: `${score.experience}/${score.weights.experience}`,
      requirements: jd?.required_experience_years
        ? [`${jd.required_experience_years}+ years relevant experience`]
        : ['Relevant work or internship experience'],
      evidenceItems:
        expLines.length > 0
          ? expLines.slice(0, 4).map((ln, i) => ({
              label: `Experience line ${i + 1}`,
              status: candidate.documented_experience_years !== null ? 'demonstrated' : 'unreliable',
              excerpt: ln,
              section: 'experience',
            }))
          : [],
      missingNote:
        expLines.length === 0
          ? 'No work or internship experience section found in resume.'
          : candidate.documented_experience_years === null
          ? 'Experience listed, but employment dates were not found in resume.'
          : `Documented ${candidate.documented_experience_years} years of relevant experience.`,
    },
    {
      id: 'education',
      index: 3,
      title: 'Education',
      shortLabel: 'EDUCATION',
      description: 'Educational qualifications aligned with the job description (without institution prestige).',
      strength: eduStrength,
      tier: tierFromStrength(eduStrength),
      scoreText: `${score.education}/${score.weights.education}`,
      requirements: [jd?.education_requirement || 'Stated degree requirement'],
      evidenceItems: candidate.education_found.map((ed, i) => ({
        label: `Degree ${i + 1}`,
        status: score.details.education_met ? 'demonstrated' : 'listed',
        excerpt: ed,
        section: 'education',
      })),
      missingNote:
        candidate.education_found.length === 0
          ? 'Not found in resume.'
          : score.details.education_met
          ? 'Stated education aligns with the job requirement.'
          : 'Extracted degree does not match the stated requirement.',
    },
    {
      id: 'projects',
      index: 4,
      title: 'Projects',
      shortLabel: 'PROJECTS',
      description: 'Practical implementation demonstrated through projects, research, and internships.',
      strength: projStrength,
      tier: tierFromStrength(projStrength),
      scoreText: `${projLines.length} lines · ${projSkillHits.length} skills shown`,
      requirements: ['Applied implementation in projects or internships'],
      evidenceItems:
        projLines.length > 0
          ? projLines.slice(0, 4).map((ln, i) => ({
              label: `Project / Internship ${i + 1}`,
              status: 'demonstrated',
              excerpt: ln,
              section: 'projects',
            }))
          : mapEvItems(projSkillHits.slice(0, 4)),
      missingNote:
        projLines.length === 0 && projSkillHits.length === 0
          ? 'No project or internship implementation passages found in resume.'
          : `${projSkillHits.length} required/preferred skills demonstrated in practical work.`,
    },
    {
      id: 'tools',
      index: 5,
      title: 'Tools & Technologies',
      shortLabel: 'TOOLS',
      description: 'Programming languages, frameworks, libraries, databases, and tools for this role.',
      strength: toolStrength,
      tier: tierFromStrength(toolStrength),
      scoreText: `${activeToolEv.filter((e) => e.credit > 0).length}/${activeToolEv.length} matched`,
      requirements: activeToolEv.map((e) => e.requirement),
      evidenceItems: mapEvItems(activeToolEv),
      missingNote:
        toolMissing.length > 0
          ? `Not found in resume: ${toolMissing.join(', ')}.`
          : 'All tracked tools have supporting evidence.',
    },
    {
      id: 'semantic',
      index: 6,
      title: 'Semantic Relevance',
      shortLabel: 'SEMANTIC',
      description: 'Passage-level NLP similarity (all-MiniLM-L6-v2). Signal of relevance, not proof of skill.',
      strength: semStrength,
      tier: tierFromStrength(semStrength),
      scoreText: `${score.semantic_relevance}/${score.weights.semantic_relevance}`,
      requirements: ['Overall alignment between JD requirements and resume passages'],
      evidenceItems: topSem.slice(0, 4).map((m) => ({
        label: `cos ${m.similarity.toFixed(2)} — ${m.jd_passage.slice(0, 42)}`,
        status: m.similarity >= 0.45 ? 'demonstrated' : m.similarity >= 0.25 ? 'related' : 'not_found',
        excerpt: m.resume_passage || 'No passage matched',
        section: 'semantic',
      })),
      missingNote: `Mean cosine similarity: ${score.details.avg_raw_cosine_similarity}. Similarity does not prove skill possession.`,
    },
  ]
}
