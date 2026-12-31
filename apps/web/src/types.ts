export interface User { id: string; email: string; display_name: string }
export interface Member { user_id: string; display_name: string; role: string; consented: boolean }
export interface Case {
  id: string; title: string; summary: string; category: string; scope_status: string; scope_reasons: string[]
  state: string | null; dispute_date: string | null; amount_claimed: number | string | null; status: string; created_at: string
  my_role: string; my_consent: boolean; my_external_ai_consent: boolean; members: Member[]; one_sided: boolean
}
export type Side = 'A' | 'B'
export interface Evidence {
  id: number; side: Side; title: string; kind: string; filename: string; media_type: string; size: number; sha256: string
  disclosed: boolean; scan_status: string; version_of: number | null; duplicate_of: number | null
  other_side_stance: string | null; other_side_note: string | null; created_at: string; indicators: string[]; integrity_note: string
  text?: string; dates?: { date: string; snippet: string }[]; amounts?: unknown[]
}
export interface StatuteRef { act_key: string; number: string }
export interface CaseRef { key: string; scr_page?: number | null; paragraph?: string | null; quote?: string | null; proposition?: string | null }
export interface JudgmentSummary {
  key: string; title: string; citation: string | null; neutral_citation: string | null; court: string; decision_date: string
  bench: string[]; bench_strength: number | null; verification_status: string; pages?: number; seed_topic?: string
}
export interface Constitutional {
  nature: string; note: string
  articles: { article: string; relevance: string; why: string; requires_review: boolean }[]
}
export interface Coverage { material_assertions: number; with_validated_support: number; share: number | null; unsupported_refs: string[]; definition: string }
export interface Report { source_coverage?: Coverage; repairs?: null | { points_without_support: number; given_support: number; marked_unsupported: number }; recovered_evidence_mentions?: number }
export interface Support { level: 'lexical_support' | 'partial' | 'not_shown' | 'no_evidence_cited'; overlap: number; flags: string[]; kinds: string[] }
export interface Refs { support?: Support; evidence_ids?: number[]; opposing_evidence_ids?: number[]; statutes?: StatuteRef[]; judgments?: CaseRef[] }
export interface Argument {
  ref: string; side: Side; stage: string; round: number; kind: string; issue_id: string; claim: string; basis: string; refs: Refs
  responds_to: string | null; ground: string | null; outcome: string | null; reasoning: string; weaknesses: string[]
  uncertainty: string; verification: string
}
export interface Question { id: string; to_side: Side; question: string; why: string; answer: string | null; source?: string }
export type Mode = 'express' | 'standard' | 'comprehensive' | 'symbolic'
type ModeInfo = { target: string; model_calls: string; performs: string[]; omits: string[]; warning?: string }
export interface Modes { modes: Record<string, ModeInfo>; always_on: string[]; experimental?: Record<string, ModeInfo> }
export interface ProceedingEvent { id: number; type: string; payload: { stage?: string; agent?: string; seconds?: number; tokens?: number; problems?: string[]; status?: string; waiting_for?: string }; at: string }
export interface Summary {
  id: string; case_id: string; kind: string; parent_id: string | null; status: string; stage: string | null; stages: string[]
  error: string | null; provider: string | null; model: string | null; tokens_used: number; labels: string[]; round: number
  questions: Question[]; mode: Mode; created_at: string; updated_at: string; has_report: boolean
}
export interface Condition { status: string; extent: string; contradicted: boolean; source: string; passage: string; note: string; review?: { agreed: boolean; judge_status: string } }
export interface Symbolic {
  advocacy?: {
    mode: string; triggers: { trigger: string; why: string; conditions: string[] }[]; conditions_reread: string[]
    challenges: { by: string; id: string; should_be: string; standing: string; after?: string; outcome?: string }[]; state_before_argument: string; state_after_argument: string
  }
  candidate_authorities?: { key: string; title: string; citation: string | null; court: string; decided: string; names_provision: string; subsequent_treatment: string }[]
  rule: string; rule_version: number; legal_review_status: string; provisional_template_choice: boolean
  conditions: Record<string, Condition>; condition_text: Record<string, string>; burden: Record<string, string>
  evaluation: { state: string; basis: string }; conflicts: string[]; unsettled: string[]
  remedy: { eligibility: string; calculation: string }; procedural: string[]
  deterministic?: Deterministic
}
export interface DeterministicCorrection {
  condition: string; field: string; before: unknown; after: unknown; reason: string; source?: string; kind?: string
}
export interface Deterministic {
  identity?: {
    posture?: Record<string, { bound_as: string; capacity_in_issue: boolean; summary: string }>
    review_flags?: string[]; provisional_assumptions?: string[]
    bindings?: { side: string; display_name: string; role: string; confidence: string }[]
  }
  authority?: {
    row_id: string; outcome: string; binds_principal: boolean | null; p3_status: string; n2_status: string
    payment_to_agent_binds: boolean | null; open_questions?: string[]
  }
  remedy?: {
    refund_due?: string; amount_due?: string; excess_deductions?: string
    formula?: string[]; warnings?: string[]; legal_questions?: string[]
  } | null
  extent_checks?: { condition_id: string; model_extent: string; arithmetic_extent: string; consistent: boolean; note: string }[]
  reference_log?: { condition?: string; status: string; recovered: boolean; matched_doc?: string | null; note?: string }[]
  corrections?: DeterministicCorrection[]
  review_flags?: string[]
}
export interface Finding extends Refs {
  issue_id: string; state: string; reasoning: string; burden: string; unresolved: string[]; guards: string[]; argument_ids: string[]
  symbolic?: Symbolic
}
export interface ArgumentGraph { defensible: string[]; defeated: string[]; undecided: string[]; issues_with_material_disagreement: string[]; note: string }
export interface Pointer { act_key: string; number: string; act_title: string; title: string }
export interface Opening { position: string; requested_resolution: string; known_weaknesses: string[]; adverse_authorities: CaseRef[] }
export interface Closing { summary: string; concessions: string[]; disputed_facts: string[]; requested_resolution: string; uncertainty: string }
export interface Proceeding extends Summary {
  state: {
    argument_graph?: null | ArgumentGraph
    timeline: null | { ambiguous: unknown[]; contradictions: string[]; clarifications: string[] }
    usage: null | Record<string, { calls: number; tokens: number; seconds: number; repairs?: number }>
    jurisdiction: null | {
      forums: { forum: string; why: string; check: string | null; provisions: Pointer[] }[]
      limitation: { rule: string; status: string; assumption: string; last_day?: string; provision?: Pointer }[]
      flags: string[]; note: string
    }
    issues: { id: string; question: string }[] | null
    openings: Partial<Record<Side, Opening>> | null
    closings: Partial<Record<Side, Closing>> | null
    debate_ended: { reason: string } | null
    reverse_trial: null | {
      by_side: Record<string, { prepared_by: string; used_only_in_reversal: Record<string, unknown[]>; used_only_originally: Record<string, unknown[]>; weaknesses_named_in_reversal: string[] }>
      escalated_to_judge: boolean; note: string
    }
    assessment: null | { version: number; by: string; findings: Finding[]; recommendation: string }
    stress_test: null | { items: { issue_id: string; verdict: string; strongest_counter: string; hidden_assumptions: string[] }[] }
    bias_audit: null | {
      procedural_checks: { check: string; passed: boolean; detail: string }[]
      label_swap: null | { inconsistent: string[]; explanation: string; issues: { issue_id: string; original: string; got_when_swapped: string; consistent: boolean }[] }
      note: string
    }
    review: null | { outcome: string; reasons: string[]; note: string }
    rejected: null | { agent: string; problems: string[] }[]
    constitutional: null | Constitutional
  }
}
