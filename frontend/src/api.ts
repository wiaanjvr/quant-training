// Typed client for the QUANTUM game server.

export interface DialogLine { who: string; text: string }
export interface ConceptRef { id: string; name: string; state?: string; weak?: boolean }
export interface CastMember { id: string; name: string; role: string; location: string; colour: string; idle?: string[] }
export interface Capability { id: string; name: string; description: string; lesson_id?: string }

export interface LessonRefInfo {
  id: string; name: string; kind: 'lesson' | 'boss' | 'project'; topics: string[]
  concepts: { id: string; name: string }[]; revisits: string[]; context: string; milestone: number; authored: boolean
}
export interface ModuleInfo {
  id: string; name: string; summary: string; tier: number; stage: number; milestone: number; location: string
  requires: string[]; independence: string; environment: string | null; outcome: string; lessons: LessonRefInfo[]
}
export interface TrackInfo { id: string; name: string; short: string; colour: string; environment: string; modules: ModuleInfo[] }
export interface LessonBrief {
  id: string; title: string; kind: string; npc: string; location: string; module_id: string; environment?: string; estimated_minutes: number
  ticket: { subject: string; summary: string }; dialog: DialogLine[]; debrief: DialogLine[]
  capability: Capability | null; stages: { id: string; label: string; kind: string }[]
}
export interface Curriculum {
  firm: { name: string; short: string }
  ranks: { tier: number; id: string; name: string; independence: string; gate: { modules: string[]; capstones: string[] } }[]
  stages: { id: number; name: string; summary: string; modules: string[]; builds: string[]; sign_off?: DialogLine[] }[]
  independence: Record<string, string>
  locations: { id: string; name: string; early_name?: string; opens_stage: number }[]
  cast: CastMember[]
  intro?: DialogLine[]
  rules: Record<string, unknown>
  tracks: TrackInfo[]
  capstones: { id: string; name: string; stage: number; tier: number; requires: string[]; brief: string; independence: string }[]
  lessons: Record<string, LessonBrief>
  totals: { modules: number; lessons: number; concepts: number; authored_lessons: number; authored_challenges: number }
  problems: string[]
}

export type LessonStatus = 'planned' | 'locked' | 'available' | 'active' | 'mastered'
export interface Notice {
  kind: 'stage' | 'lesson_mastered' | 'capability' | 'promotion' | 'stage_complete' | 'stage_signed_off'
  lesson?: string; stage?: string | number; xp?: number; title?: string; concepts?: string[]; id?: string; name?: string; description?: string; rank?: string
}
export interface FirmStage {
  id: number; name: string; summary: string; builds: string[]
  modules: { id: string; name: string; mastered: boolean }[]
  capstones: { id: string; name: string; done: boolean; authored: boolean }[]
  complete: boolean; signed_off: boolean
}
export interface ReviewDue {
  drill_id: string; title: string; npc: string | null; concepts: string[]; concept_names: string[]; weak: boolean; overdue_days: number
}
export interface GameState {
  profile: {
    id: number; name: string; xp: number
    rank: { tier: number; id: string; name: string }
    rank_xp_floor: number; rank_xp_ceiling: number | null
    next_rank: null | {
      id: string; name: string
      modules: { id: string; name: string; mastered: boolean }[]
      capstones: { id: string; name: string; done: boolean }[]
    }
    stage: { id: number; name: string; summary: string }
    seconds_played: number
    world: { x: number | null; y: number | null }
    flags: Record<string, unknown>
    clock_offset_days: number
    debug: boolean
  }
  lessons: Record<string, { status: LessonStatus; stages: Record<string, { done: boolean; unlocked: boolean }>; mastered_at: string | null; seconds_spent: number }>
  challenges: Record<string, { passed: boolean; submissions: number; failed_submissions: number; hints_revealed: number; solution_revealed: boolean; best_score: number; xp_awarded: number; understanding_done: boolean; submissions_to_pass: number | null }>
  concepts: Record<string, { name: string; state: string; weak: boolean; weak_reason: string | null; due_at: string | null; interval_index: number; reviews_passed: number; reviews_failed: number; max_hint_level: number }>
  modules: Record<string, { mastered: boolean; available: boolean; lessons_total: number; lessons_authored: number; lessons_mastered: number }>
  stages: FirmStage[]
  capabilities: Capability[]
  reviews: ReviewDue[]
  stats: { lessons_mastered: number; challenges_passed: number; hints_used: number; concepts_mastered: number; concepts_weak: number; reviews_passed: number; attempts: number }
  notices: Notice[]
}

export interface Question {
  id: string; type: 'mcq' | 'numeric' | 'predict'; prompt: string; code: string | null; options: string[] | null
  concept: string | null; correct: boolean; tries: number; explain?: string; answer?: unknown
}
export interface CheckOutline { id: string; title: string; category: string; hidden: boolean }
export interface MarketEnvironment {
  id: string; story: string; acceptance_rule: string
  statistics: { total_return: number; annual_return: number; volatility_annualised: number; max_drawdown: number }
}
export interface ChallengeData {
  id: string; lesson_id: string | null; stage: string; title: string; type: string; brief_mode: string; independent: boolean
  language: 'python' | 'sql'
  npc: string | null; brief: string; acceptance: string[]; concepts: ConceptRef[]; revisits: ConceptRef[]
  starter: string; draft: string | null; datasets: string[]
  market_environments?: MarketEnvironment[]
  checks: CheckOutline[]
  hints: { total: number; cap: number; revealed: string[] }
  passed: boolean; submissions: number; failed_submissions: number; solution_revealed: boolean
  can_reveal: { allowed: boolean; reason: string }
  xp: { base: number; factor: number; available: number; awarded: number }
  understanding: Question[]; understanding_pending: boolean
  solution: string | null; passed_code: string | null; debrief: string
}
export interface MLExperiment {
  id: number
  name: string
  challenge_id: string | null
  parameters: Record<string, unknown>
  metrics: Record<string, number>
  seed: number | null
  tags: string[]
  baseline_name: string | null
  baseline_metric: number | null
  validation: string | null
  created_at: string
}
export interface MLModelCard {
  id: number
  name: string
  challenge_id: string | null
  intended_use: string
  limitations: string
  validation: string
  baseline: string
  metrics: Record<string, number>
  seed: number | null
  created_at: string
}
export interface MLJob {
  id: string
  kind: string
  status: 'queued' | 'running' | 'completed' | 'cancelled' | 'error'
  progress: number
  error: string | null
  result?: Execution
}
export interface AITrace {
  id: number
  name: string
  challenge_id: string | null
  model: string
  prompt: string
  answer: string
  usage: Record<string, number>
  trace: Record<string, unknown>[]
  guardrails: Record<string, unknown>
  created_at: string
  cached?: boolean
  budget?: { remaining_tokens: number }
  fallback?: boolean
}
export interface AIEvaluation {
  id: number
  name: string
  challenge_id: string | null
  kind: string
  metrics: Record<string, unknown>
  details: Record<string, unknown>
  created_at: string
}
export interface StageInfo { id: string; kind: 'understand' | 'explore' | 'challenge'; label: string; challenge_id: string | null; done: boolean; unlocked: boolean }
export interface LessonData {
  id: string; module_id: string; module_name: string; track: string; kind: string; title: string; npc: string; location: string
  estimated_minutes: number; context: string; ticket: { subject: string; summary: string; dialog: DialogLine[] }
  status: LessonStatus
  understand: { markdown: string; questions: Question[] }
  explore: null | {
    intro: string; widget: string | null; widget_params: Record<string, unknown>; starter: string; code: string; skipped: boolean
    language: 'python' | 'sql'; datasets: string[]
    experiments: { id: string; prompt: string; done: boolean; insight: string }[]
  }
  stages: StageInfo[]
  challenges: Record<string, ChallengeData>
  capability: Capability | null; debrief: DialogLine[]; concepts: ConceptRef[]
  fast_track: { eligible: boolean; used: boolean; reason: string }
}

export interface ErrorInfo { type: string; message: string; line: number | null; offset: number | null; text: string; function: string | null; traceback: string; phase: string }
export interface Explanation { title: string; what: string; concept: string; ask: string }
export interface VariableInfo {
  name: string; type: string; kind: 'value' | 'function' | 'class' | 'ndarray' | 'dataframe'
  repr?: string; doc?: string; shape?: number[]; dtype?: string; length?: number
  preview?: { columns: string[]; index: string[]; rows: unknown[][]; dtypes: string[]; total_rows: number }
}
export interface Execution {
  status: 'ok' | 'error' | 'timeout' | 'memory' | 'crashed' | 'cancelled'
  stdout: string; stderr: string; stdout_truncated: boolean
  error: ErrorInfo | null; explanation: Explanation | null
  variables: VariableInfo[]; figures: string[]; plotly?: PlotlyFigureJson[]; documents?: { name: string; text: string; truncated: boolean }[]; duration_ms: number; sandbox: string
}
export interface PlotlyFigureJson { data: unknown[]; layout?: Record<string, unknown> }
export interface CheckResult {
  id: string; title: string; category: string; hidden: boolean; concept: string | null; points: number
  passed: boolean; kind: string; message: string; duration_ms: number
}
export interface ReviewNote { rule: string; line: number; message: string; why: string }
export interface Report {
  passed: boolean; score: number
  categories: Record<string, { label: string; earned: number; total: number; ratio: number }>
  checks: CheckResult[]; checks_total: number; checks_passed: number
  review_notes: ReviewNote[]; execution: Execution
}
export interface SubmitResponse {
  report: Report
  outcome: { xp: number; first_pass: boolean; stage_complete: boolean; credited?: string[]; review: null | { clean: boolean; xp: number; concepts: string[]; next_due_days: number | null } }
  challenge: ChallengeData
  state: GameState
}
export interface ProfileSummary { id: number; name: string; xp: number; rank: string; seconds_played: number; lessons_mastered: number; created_at: string; last_played_at: string }

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, 'The game server is not reachable. Is the backend running on port 8765?')
  }
  if (!response.ok) {
    let detail = response.statusText
    try {
      const data = await response.json()
      detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)
    } catch { /* keep the status text */ }
    throw new ApiError(response.status, detail)
  }
  return response.json() as Promise<T>
}

const p = (id: number) => `/profiles/${id}`

export const api = {
  health: () => request<{ ok: boolean; sandbox: string; libraries: string[]; debug: boolean }>('GET', '/health'),
  curriculum: () => request<Curriculum>('GET', '/curriculum'),
  profiles: () => request<ProfileSummary[]>('GET', '/profiles'),
  createProfile: (name: string) => request<GameState>('POST', '/profiles', { name }),
  deleteProfile: (id: number) => request<{ deleted: number }>('DELETE', p(id)),
  state: (id: number) => request<GameState>('GET', `${p(id)}/state`),
  saveWorld: (id: number, x: number, y: number) => request<{ ok: boolean }>('POST', `${p(id)}/world`, { x, y }),
  setFlag: (id: number, key: string, value: unknown = true) => request<GameState>('POST', `${p(id)}/flags`, { key, value }),
  signOffStage: (id: number, stageId: number) => request<GameState>('POST', `${p(id)}/stages/${stageId}/sign-off`),
  heartbeat: (id: number, seconds: number, lesson_id?: string | null, challenge_id?: string | null) =>
    request<{ seconds_played: number }>('POST', `${p(id)}/heartbeat`, { seconds, lesson_id, challenge_id }),
  advanceClock: (id: number, days: number) => request<GameState>('POST', `${p(id)}/debug/advance`, { days }),
  exportSave: (id: number) => request<Record<string, unknown>>('GET', `${p(id)}/export`),
  importSave: (save: unknown) => request<GameState>('POST', '/profiles/import', { save }),

  lesson: (id: number, lessonId: string) => request<LessonData>('GET', `${p(id)}/lessons/${lessonId}`),
  accept: (id: number, lessonId: string) => request<GameState>('POST', `${p(id)}/lessons/${lessonId}/accept`),
  answerConcept: (id: number, lessonId: string, question_id: string, answer: unknown) =>
    request<{ correct: boolean; tries: number; explain: string | null; lesson: LessonData; state: GameState }>(
      'POST', `${p(id)}/lessons/${lessonId}/answer`, { question_id, answer }),
  completeBriefing: (id: number, lessonId: string) =>
    request<{ lesson: LessonData; state: GameState }>('POST', `${p(id)}/lessons/${lessonId}/understand/complete`),
  runExplore: (id: number, lessonId: string, code: string) =>
    request<{ execution: Execution; newly_detected: string[]; lesson: LessonData; state: GameState }>(
      'POST', `${p(id)}/lessons/${lessonId}/explore/run`, { code }),
  fastTrack: (id: number, lessonId: string) =>
    request<{ lesson: LessonData; state: GameState }>('POST', `${p(id)}/lessons/${lessonId}/fast-track`),
  skipExplore: (id: number, lessonId: string) =>
    request<{ lesson: LessonData; state: GameState }>('POST', `${p(id)}/lessons/${lessonId}/explore/skip`),

  challenge: (id: number, challengeId: string) => request<ChallengeData>('GET', `${p(id)}/challenges/${challengeId}`),
  runScratch: (id: number, code: string) => request<{ execution: Execution }>('POST', `${p(id)}/run`, { code }),
  run: (id: number, challengeId: string, code: string, environment?: string) =>
    request<{ execution: Execution }>('POST', `${p(id)}/challenges/${challengeId}/run`, { code, environment }),
  submit: (id: number, challengeId: string, code: string) =>
    request<SubmitResponse>('POST', `${p(id)}/challenges/${challengeId}/submit`, { code }),
  saveDraft: (id: number, challengeId: string, code: string) =>
    request<{ saved: boolean }>('PUT', `${p(id)}/challenges/${challengeId}/draft`, { code }),
  hint: (id: number, challengeId: string) =>
    request<{ level: number; text: string; challenge: ChallengeData }>('POST', `${p(id)}/challenges/${challengeId}/hint`),
  reveal: (id: number, challengeId: string) =>
    request<{ solution: string; challenge: ChallengeData }>('POST', `${p(id)}/challenges/${challengeId}/reveal`),
  answerUnderstanding: (id: number, challengeId: string, question_id: string, answer: unknown) =>
    request<{ correct: boolean; tries: number; explain: string | null; stage_complete: boolean; challenge: ChallengeData; state: GameState }>(
      'POST', `${p(id)}/challenges/${challengeId}/answer`, { question_id, answer }),
  attempts: (id: number, challengeId: string) =>
    request<{ id: number; created_at: string; passed: boolean; score: number; status: string; error_type: string | null; code: string }[]>(
      'GET', `${p(id)}/challenges/${challengeId}/attempts`),
  mlExperiments: (id: number) => request<MLExperiment[]>('GET', `${p(id)}/ml/experiments`),
  recordMLExperiment: (id: number, body: Omit<MLExperiment, 'id' | 'created_at'>) =>
    request<MLExperiment>('POST', `${p(id)}/ml/experiments`, body),
  deleteMLExperiment: (id: number, experimentId: number) =>
    request<{ deleted: number }>('DELETE', `${p(id)}/ml/experiments/${experimentId}`),
  mlModelCards: (id: number) => request<MLModelCard[]>('GET', `${p(id)}/ml/model-cards`),
  recordMLModelCard: (id: number, body: Omit<MLModelCard, 'id' | 'created_at'>) =>
    request<MLModelCard>('POST', `${p(id)}/ml/model-cards`, body),
  deleteMLModelCard: (id: number, cardId: number) =>
    request<{ deleted: number }>('DELETE', `${p(id)}/ml/model-cards/${cardId}`),
  startMLJob: (id: number, challengeId: string, code: string, environment?: string) =>
    request<MLJob>('POST', `${p(id)}/challenges/${challengeId}/jobs/run`, { code, environment }),
  mlJob: (id: number, jobId: string) =>
    request<MLJob>('GET', `${p(id)}/ml/jobs/${jobId}`),
  cancelMLJob: (id: number, jobId: string) =>
    request<MLJob>('DELETE', `${p(id)}/ml/jobs/${jobId}`),
  aiGateway: (id: number, prompt: string, name = 'Recorded model call', challengeId?: string) =>
    request<AITrace>('POST', `${p(id)}/ai/gateway`, {
      prompt, name, challenge_id: challengeId, model: 'recorded', max_tokens: 256, token_budget: 4096,
    }),
  aiTraces: (id: number) => request<AITrace[]>('GET', `${p(id)}/ai/traces`),
  aiVectorSearch: (id: number, query: string, documents: Record<string, unknown>[], topK = 5) =>
    request<{ results: { id: string; score: number; text: string; metadata: Record<string, unknown> }[] }>(
      'POST', `${p(id)}/ai/vector-search`, { query, documents, top_k: topK }),
  aiRetrievalEvaluation: (id: number, rankings: Record<string, string[]>, relevantByQuery: Record<string, string[]>, k = 5, name = 'Retrieval evaluation', challengeId?: string) =>
    request<AIEvaluation>('POST', `${p(id)}/ai/evaluations/retrieval`, {
      name, challenge_id: challengeId, rankings, relevant_by_query: relevantByQuery, k,
    }),
  aiRubricEvaluation: (id: number, answer: string, rubric: Record<string, unknown>[], name = 'Explanation rubric', challengeId?: string) =>
    request<AIEvaluation>('POST', `${p(id)}/ai/evaluations/rubric`, {
      name, challenge_id: challengeId, answer, rubric,
    }),
  aiEvaluations: (id: number) => request<AIEvaluation[]>('GET', `${p(id)}/ai/evaluations`),
}
