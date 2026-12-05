// The floor plan of Vale & Harrow, Level 3. Pure data: the scene draws whatever is declared here.
// Two rows of five rooms either side of a long atrium.

export const WORLD = { w: 2160, h: 1080 }
export const COL_W = 416
export const X0 = 40
export const TOP_Y = 40
export const ROOM_H = 360
export const ATRIUM_Y = TOP_Y + ROOM_H // 400
export const ATRIUM_H = 280
export const BOTTOM_Y = ATRIUM_Y + ATRIUM_H // 680
export const WALL = 12
export const DOOR_W = 88

export interface Room {
  id: string
  col: number
  row: 'top' | 'bottom'
  x: number
  y: number
  w: number
  h: number
  doorX: number
  doorY: number
}

function room(id: string, col: number, row: 'top' | 'bottom'): Room {
  const x = X0 + col * COL_W
  const y = row === 'top' ? TOP_Y : BOTTOM_Y
  return { id, col, row, x, y, w: COL_W, h: ROOM_H, doorX: x + COL_W / 2, doorY: row === 'top' ? ATRIUM_Y : BOTTOM_Y }
}

export const ROOMS: Room[] = [
  room('data_eng', 0, 'top'),
  room('quant_lab', 1, 'top'),
  room('ai_lab', 2, 'top'),
  room('cloud', 3, 'top'),
  room('markets', 4, 'top'),
  room('research', 0, 'bottom'),
  room('portfolio', 1, 'bottom'),
  room('boardroom', 2, 'bottom'),
  room('risk', 3, 'bottom'),
  room('client', 4, 'bottom'),
]

export const roomById = (id: string) => ROOMS.find((r) => r.id === id)!

/** Rooms that exist from the first day, whether or not a lesson is set there. */
export const ALWAYS_OPEN = new Set(['quant_lab', 'research', 'boardroom'])

export type FurnitureKind =
  | 'desk' | 'desk_wide' | 'monitor' | 'monitor_dual' | 'chair' | 'plant' | 'bookshelf' | 'lamp' | 'rug'
  | 'table' | 'whiteboard' | 'cabinet' | 'printer' | 'rules_board' | 'screener' | 'sofa' | 'coffee'
  | 'lectern' | 'papers' | 'sheet' | 'window' | 'rack' | 'console' | 'ticker'

export interface Furniture {
  kind: FurnitureKind
  x: number // centre x (world)
  y: number // base y (world): the line the object stands on, used for depth
  w?: number
  h?: number
  tint?: number
  solid?: boolean
  capability?: string // appears only once this firm capability has been built
  anyCapability?: string[] // appears once any one of these capabilities has been built
  until?: string // disappears once this capability has been built
  room?: string // belongs to a room that opens later: shown only once that room is open
  sealed?: string // dust sheet in a sealed room: shown only while that room is sealed
}

const Q = roomById('quant_lab')
const R = roomById('research')
const B = roomById('boardroom')
const D = roomById('data_eng')
const M = roomById('markets')
const P = roomById('portfolio')
const K = roomById('risk')
const A = roomById('ai_lab')
const C = roomById('client')

export const FURNITURE: Furniture[] = [
  // ---- Quant Corner (the converted storeroom) ----
  { kind: 'rug', x: Q.x + 208, y: Q.y + 250, w: 250, h: 130, tint: 0x1c3331 },
  { kind: 'desk_wide', x: Q.x + 170, y: Q.y + 150, solid: true },
  { kind: 'monitor', x: Q.x + 150, y: Q.y + 128 },
  { kind: 'monitor', x: Q.x + 200, y: Q.y + 128, capability: 'returns_toolkit' },
  { kind: 'lamp', x: Q.x + 96, y: Q.y + 122 },
  { kind: 'whiteboard', x: Q.x + 318, y: Q.y + 44 },
  { kind: 'printer', x: Q.x + 58, y: Q.y + 250, solid: true, capability: 'report_formatter' },
  { kind: 'cabinet', x: Q.x + 372, y: Q.y + 236, solid: true, capability: 'holdings_book' },
  { kind: 'bookshelf', x: Q.x + 372, y: Q.y + 150, w: 56, solid: true, capability: 'analytics_library' },
  { kind: 'sheet', x: Q.x + 364, y: Q.y + 160, w: 70, h: 46, solid: true, until: 'analytics_library' },
  { kind: 'plant', x: Q.x + 40, y: Q.y + 330, solid: true },
  { kind: 'papers', x: Q.x + 250, y: Q.y + 140 },

  // ---- Atrium ----
  { kind: 'rug', x: 1080, y: ATRIUM_Y + 196, w: 520, h: 120, tint: 0x33201f },
  { kind: 'desk', x: Q.x + 80, y: ATRIUM_Y + 150, solid: true }, // Dev's operations desk
  { kind: 'monitor_dual', x: Q.x + 80, y: ATRIUM_Y + 128 },
  { kind: 'papers', x: Q.x + 128, y: ATRIUM_Y + 142, until: 'ingestion_script' },
  { kind: 'console', x: Q.x + 126, y: ATRIUM_Y + 128, capability: 'ingestion_script' },
  { kind: 'lamp', x: Q.x + 22, y: ATRIUM_Y + 124 },
  { kind: 'coffee', x: 1010, y: ATRIUM_Y + 62, solid: true },
  { kind: 'sofa', x: 1380, y: ATRIUM_Y + 80, solid: true },
  { kind: 'plant', x: 1290, y: ATRIUM_Y + 70, solid: true },
  { kind: 'plant', x: 1475, y: ATRIUM_Y + 70, solid: true },
  { kind: 'plant', x: 760, y: BOTTOM_Y - 26, solid: true },
  { kind: 'plant', x: 1700, y: BOTTOM_Y - 26, solid: true },
  { kind: 'lamp', x: 1560, y: ATRIUM_Y + 76 },
  { kind: 'lamp', x: 600, y: BOTTOM_Y - 40 },

  // ---- Data Engineering (opens when the first SQL work arrives) ----
  { kind: 'rug', x: D.x + 190, y: D.y + 250, w: 240, h: 120, tint: 0x1b2f36, room: 'data_eng' },
  { kind: 'desk_wide', x: D.x + 150, y: D.y + 150, solid: true, room: 'data_eng' },
  { kind: 'monitor_dual', x: D.x + 150, y: D.y + 128, room: 'data_eng' },
  { kind: 'chair', x: D.x + 150, y: D.y + 178, room: 'data_eng' },
  { kind: 'desk', x: D.x + 110, y: D.y + 320, solid: true, room: 'data_eng' },
  { kind: 'monitor', x: D.x + 110, y: D.y + 298, room: 'data_eng' },
  { kind: 'rack', x: D.x + 356, y: D.y + 110, solid: true, room: 'data_eng' },
  { kind: 'rack', x: D.x + 356, y: D.y + 190, solid: true, room: 'data_eng', capability: 'research_database' },
  { kind: 'lamp', x: D.x + 60, y: D.y + 122, room: 'data_eng' },
  { kind: 'plant', x: D.x + 372, y: D.y + 330, solid: true, room: 'data_eng' },
  { kind: 'cabinet', x: D.x + 40, y: D.y + 236, solid: true, room: 'data_eng' },

  // ---- The Quant Lab grows: a second desk arrives with the first mathematics build ----
  { kind: 'desk', x: Q.x + 330, y: Q.y + 334, solid: true, anyCapability: ['factor_lens', 'funding_planner', 'retirement_simulator', 'manager_review'] },
  { kind: 'monitor', x: Q.x + 312, y: Q.y + 312, capability: 'retirement_simulator' },
  { kind: 'monitor', x: Q.x + 352, y: Q.y + 312, capability: 'funding_planner' },
  { kind: 'rules_board', x: Q.x + 120, y: Q.y + 44, capability: 'factor_lens' },
  { kind: 'lectern', x: Q.x + 250, y: Q.y + 338, solid: true, capability: 'manager_review' },
  { kind: 'whiteboard', x: Q.x + 210, y: Q.y + 44, capability: 'factor_model' },
  { kind: 'rack', x: Q.x + 40, y: Q.y + 150, solid: true, capability: 'factor_research_platform' },
  { kind: 'papers', x: Q.x + 140, y: Q.y + 146, capability: 'backtest_audit' },
  { kind: 'printer', x: Q.x + 140, y: Q.y + 334, solid: true, capability: 'tail_model' },

  // ---- Financial Markets Room (opens when the first markets work arrives) ----
  { kind: 'rug', x: M.x + 208, y: M.y + 236, w: 280, h: 120, tint: 0x2b2617, room: 'markets' },
  { kind: 'ticker', x: M.x + 208, y: M.y + 46, w: 300, room: 'markets' },
  { kind: 'desk_wide', x: M.x + 208, y: M.y + 172, solid: true, room: 'markets' },
  { kind: 'monitor_dual', x: M.x + 172, y: M.y + 150, room: 'markets' },
  { kind: 'monitor_dual', x: M.x + 244, y: M.y + 150, room: 'markets' },
  { kind: 'chair', x: M.x + 172, y: M.y + 200, room: 'markets' },
  { kind: 'chair', x: M.x + 244, y: M.y + 200, room: 'markets' },
  { kind: 'desk', x: M.x + 92, y: M.y + 320, solid: true, room: 'markets' },
  { kind: 'monitor', x: M.x + 92, y: M.y + 298, room: 'markets' },
  { kind: 'lamp', x: M.x + 56, y: M.y + 150, room: 'markets' },
  { kind: 'plant', x: M.x + 384, y: M.y + 120, solid: true, room: 'markets' },
  { kind: 'plant', x: M.x + 36, y: M.y + 332, solid: true, room: 'markets' },
  { kind: 'lectern', x: M.x + 340, y: M.y + 316, solid: true, room: 'markets', capability: 'client_briefing_book' },
  { kind: 'screener', x: M.x + 230, y: M.y + 330, solid: true, room: 'markets', capability: 'equity_screening_engine' },
  { kind: 'console', x: M.x + 92, y: M.y + 300, room: 'markets', capability: 'rates_options_module' },
  { kind: 'rules_board', x: M.x + 80, y: M.y + 46, room: 'markets', capability: 'founder_hedge' },

  // ---- Portfolio Management (Naledi; opens with Portfolio Theory) ----
  { kind: 'rug', x: P.x + 208, y: P.y + 236, w: 280, h: 120, tint: 0x2a2236, room: 'portfolio' },
  { kind: 'desk_wide', x: P.x + 208, y: P.y + 190, solid: true, room: 'portfolio' },
  { kind: 'monitor_dual', x: P.x + 190, y: P.y + 168, room: 'portfolio' },
  { kind: 'lamp', x: P.x + 120, y: P.y + 160, room: 'portfolio' },
  { kind: 'bookshelf', x: P.x + 46, y: P.y + 72, w: 60, solid: true, room: 'portfolio' },
  { kind: 'plant', x: P.x + 384, y: P.y + 180, solid: true, room: 'portfolio' },
  { kind: 'desk', x: P.x + 96, y: P.y + 320, solid: true, room: 'portfolio' },
  { kind: 'monitor', x: P.x + 96, y: P.y + 298, room: 'portfolio', capability: 'portfolio_analytics' },
  { kind: 'whiteboard', x: P.x + 232, y: P.y + 44, room: 'portfolio', capability: 'factor_analysis' },
  { kind: 'rules_board', x: P.x + 340, y: P.y + 44, room: 'portfolio', capability: 'return_analysis' },
  { kind: 'console', x: P.x + 236, y: P.y + 168, room: 'portfolio', capability: 'rebalancing_engine' },
  { kind: 'printer', x: P.x + 370, y: P.y + 268, solid: true, room: 'portfolio', capability: 'attribution_system' },
  { kind: 'screener', x: P.x + 250, y: P.y + 334, solid: true, room: 'portfolio', capability: 'portfolio_optimiser' },

  // ---- Risk Management (Ingrid; opens with Risk Management) ----
  { kind: 'rug', x: K.x + 208, y: K.y + 236, w: 280, h: 120, tint: 0x36201d, room: 'risk' },
  { kind: 'desk_wide', x: K.x + 208, y: K.y + 190, solid: true, room: 'risk' },
  { kind: 'monitor_dual', x: K.x + 208, y: K.y + 168, room: 'risk', capability: 'risk_dashboard' },
  { kind: 'monitor', x: K.x + 208, y: K.y + 168, room: 'risk', until: 'risk_dashboard' },
  { kind: 'lamp', x: K.x + 300, y: K.y + 160, room: 'risk' },
  { kind: 'cabinet', x: K.x + 40, y: K.y + 236, solid: true, room: 'risk' },
  { kind: 'plant', x: K.x + 384, y: K.y + 330, solid: true, room: 'risk' },
  { kind: 'rack', x: K.x + 356, y: K.y + 120, solid: true, room: 'risk', capability: 'risk_engine' },
  { kind: 'lectern', x: K.x + 110, y: K.y + 330, solid: true, room: 'risk', capability: 'risk_review' },
  { kind: 'ticker', x: K.x + 180, y: K.y + 46, w: 220, room: 'risk' },

  // ---- AI Research Laboratory (opens with Stage 5) ----
  { kind: 'rug', x: A.x + 208, y: A.y + 236, w: 280, h: 120, tint: 0x302224, room: 'ai_lab' },
  { kind: 'desk_wide', x: A.x + 208, y: A.y + 180, solid: true, room: 'ai_lab' },
  { kind: 'monitor_dual', x: A.x + 190, y: A.y + 158, room: 'ai_lab' },
  { kind: 'monitor_dual', x: A.x + 250, y: A.y + 158, room: 'ai_lab' },
  { kind: 'chair', x: A.x + 208, y: A.y + 210, room: 'ai_lab' },
  { kind: 'whiteboard', x: A.x + 208, y: A.y + 44, room: 'ai_lab' },
  { kind: 'rack', x: A.x + 370, y: A.y + 150, solid: true, room: 'ai_lab' },
  { kind: 'cabinet', x: A.x + 48, y: A.y + 236, solid: true, room: 'ai_lab' },
  { kind: 'lamp', x: A.x + 120, y: A.y + 150, room: 'ai_lab' },
  { kind: 'plant', x: A.x + 384, y: A.y + 330, solid: true, room: 'ai_lab' },

  // ---- Client Advisory (opens with Stage 5) ----
  { kind: 'rug', x: C.x + 208, y: C.y + 236, w: 280, h: 120, tint: 0x2d2a20, room: 'client' },
  { kind: 'desk_wide', x: C.x + 208, y: C.y + 190, solid: true, room: 'client' },
  { kind: 'monitor_dual', x: C.x + 208, y: C.y + 168, room: 'client' },
  { kind: 'chair', x: C.x + 208, y: C.y + 220, room: 'client' },
  { kind: 'bookshelf', x: C.x + 48, y: C.y + 72, w: 90, solid: true, room: 'client' },
  { kind: 'table', x: C.x + 208, y: C.y + 310, w: 180, h: 60, solid: true, room: 'client' },
  { kind: 'chair', x: C.x + 130, y: C.y + 300, room: 'client' },
  { kind: 'chair', x: C.x + 286, y: C.y + 300, room: 'client' },
  { kind: 'lamp', x: C.x + 360, y: C.y + 150, room: 'client' },
  { kind: 'plant', x: C.x + 384, y: C.y + 330, solid: true, room: 'client' },

  // ---- Investment Research ----
  { kind: 'rug', x: R.x + 208, y: R.y + 236, w: 270, h: 120, tint: 0x1b2a3d },
  { kind: 'bookshelf', x: R.x + 42, y: R.y + 72, w: 58, solid: true },
  { kind: 'bookshelf', x: R.x + 334, y: R.y + 72, w: 116, solid: true },
  { kind: 'desk_wide', x: R.x + 208, y: R.y + 190, solid: true }, // Tobias
  { kind: 'monitor', x: R.x + 180, y: R.y + 168 },
  { kind: 'papers', x: R.x + 250, y: R.y + 180 },
  { kind: 'lamp', x: R.x + 132, y: R.y + 162 },
  { kind: 'desk', x: R.x + 90, y: R.y + 318, solid: true },
  { kind: 'monitor', x: R.x + 90, y: R.y + 296 },
  { kind: 'chair', x: R.x + 90, y: R.y + 342 },
  { kind: 'rules_board', x: R.x + 118, y: R.y + 44, capability: 'screening_rules' },
  { kind: 'screener', x: R.x + 330, y: R.y + 318, solid: true, capability: 'screener_v0' },
  { kind: 'sheet', x: R.x + 330, y: R.y + 318, w: 84, h: 44, solid: true, until: 'screener_v0' },
  { kind: 'plant', x: R.x + 384, y: R.y + 180, solid: true },
  { kind: 'printer', x: R.x + 44, y: R.y + 240, solid: true, capability: 'company_analysis_tool' },
  { kind: 'whiteboard', x: R.x + 232, y: R.y + 44, capability: 'valuation_model' },
  { kind: 'cabinet', x: R.x + 384, y: R.y + 268, solid: true, capability: 'company_analysis_system' },

  // ---- Boardroom ----
  { kind: 'rug', x: B.x + 208, y: B.y + 250, w: 320, h: 170, tint: 0x33201f },
  { kind: 'table', x: B.x + 208, y: B.y + 240, w: 230, h: 84, solid: true },
  { kind: 'chair', x: B.x + 130, y: B.y + 176 },
  { kind: 'chair', x: B.x + 208, y: B.y + 176 },
  { kind: 'chair', x: B.x + 286, y: B.y + 176 },
  { kind: 'chair', x: B.x + 130, y: B.y + 290 },
  { kind: 'chair', x: B.x + 208, y: B.y + 290 },
  { kind: 'chair', x: B.x + 286, y: B.y + 290 },
  { kind: 'lectern', x: B.x + 70, y: B.y + 96, solid: true },
  { kind: 'bookshelf', x: B.x + 340, y: B.y + 72, w: 110, solid: true },
  { kind: 'lamp', x: B.x + 384, y: B.y + 330 },
  { kind: 'plant', x: B.x + 36, y: B.y + 330, solid: true },
]

export interface NpcSpot { id: string; x: number; y: number; facing: 'down' | 'up' | 'left' | 'right'; room?: string }

export const NPC_SPOTS: NpcSpot[] = [
  { id: 'dev', x: Q.x + 80, y: ATRIUM_Y + 122, facing: 'down' },
  { id: 'tobias', x: R.x + 208, y: R.y + 160, facing: 'down' },
  { id: 'eleanor', x: B.x + 208, y: B.y + 120, facing: 'down' },
  { id: 'naledi', x: P.x + 208, y: P.y + 158, facing: 'down', room: 'portfolio' },
  { id: 'ingrid', x: K.x + 208, y: K.y + 158, facing: 'down', room: 'risk' },
  { id: 'mira', x: A.x + 208, y: A.y + 150, facing: 'down', room: 'ai_lab' },
  { id: 'camille', x: C.x + 208, y: C.y + 158, facing: 'down', room: 'client' },
]

export const PLAYER_START = { x: Q.x + 208, y: Q.y + 250 }

export type InteractKind = 'npc' | 'terminal' | 'whiteboard' | 'door' | 'capability' | 'ledger'
export interface Interactable {
  kind: InteractKind
  id: string
  x: number
  y: number
  radius: number
  label: string
  capability?: string
}

export const FIXED_INTERACTABLES: Interactable[] = [
  { kind: 'terminal', id: 'terminal', x: Q.x + 170, y: Q.y + 176, radius: 62, label: 'Use your terminal' },
  { kind: 'whiteboard', id: 'whiteboard', x: Q.x + 318, y: Q.y + 78, radius: 60, label: 'Study the curriculum board' },
  { kind: 'ledger', id: 'ledger', x: B.x + 70, y: B.y + 118, radius: 58, label: 'Open the firm ledger' },
  { kind: 'capability', id: 'returns_toolkit', capability: 'returns_toolkit', x: Q.x + 200, y: Q.y + 176, radius: 0, label: '' },
  { kind: 'capability', id: 'report_formatter', capability: 'report_formatter', x: Q.x + 58, y: Q.y + 268, radius: 50, label: 'Inspect the report printer' },
  { kind: 'capability', id: 'holdings_book', capability: 'holdings_book', x: Q.x + 356, y: Q.y + 250, radius: 50, label: 'Inspect the holdings ledger' },
  { kind: 'capability', id: 'analytics_library', capability: 'analytics_library', x: Q.x + 356, y: Q.y + 168, radius: 46, label: 'Inspect the analytics shelf' },
  { kind: 'capability', id: 'screening_rules', capability: 'screening_rules', x: R.x + 118, y: R.y + 84, radius: 50, label: 'Read the rules board' },
  { kind: 'capability', id: 'screener_v0', capability: 'screener_v0', x: R.x + 330, y: R.y + 340, radius: 56, label: 'Inspect the Screener terminal' },
  { kind: 'capability', id: 'research_database', capability: 'research_database', x: D.x + 330, y: D.y + 210, radius: 54, label: 'Inspect the research database' },
  { kind: 'capability', id: 'client_briefing_book', capability: 'client_briefing_book', x: M.x + 340, y: M.y + 330, radius: 50, label: 'Read the client briefing book' },
  { kind: 'capability', id: 'equity_screening_engine', capability: 'equity_screening_engine', x: M.x + 230, y: M.y + 346, radius: 54, label: 'Inspect the screening engine' },
  { kind: 'capability', id: 'company_analysis_tool', capability: 'company_analysis_tool', x: R.x + 44, y: R.y + 258, radius: 50, label: 'Inspect the analysis pack printer' },
  { kind: 'capability', id: 'valuation_model', capability: 'valuation_model', x: R.x + 232, y: R.y + 84, radius: 52, label: 'Study the valuation board' },
  { kind: 'capability', id: 'company_analysis_system', capability: 'company_analysis_system', x: R.x + 370, y: R.y + 282, radius: 50, label: 'Open the company files' },
  { kind: 'capability', id: 'factor_lens', capability: 'factor_lens', x: Q.x + 120, y: Q.y + 84, radius: 50, label: 'Inspect the factor lens' },
  { kind: 'capability', id: 'retirement_simulator', capability: 'retirement_simulator', x: Q.x + 312, y: Q.y + 350, radius: 40, label: 'Run the retirement simulator' },
  { kind: 'capability', id: 'funding_planner', capability: 'funding_planner', x: Q.x + 352, y: Q.y + 350, radius: 40, label: 'Open the funding planner' },
  { kind: 'capability', id: 'manager_review', capability: 'manager_review', x: Q.x + 250, y: Q.y + 352, radius: 42, label: 'Read the manager reviews' },
  { kind: 'capability', id: 'portfolio_analytics', capability: 'portfolio_analytics', x: P.x + 96, y: P.y + 340, radius: 44, label: 'Open the portfolio analytics' },
  { kind: 'capability', id: 'factor_analysis', capability: 'factor_analysis', x: P.x + 232, y: P.y + 84, radius: 50, label: 'Study the factor analysis' },
  { kind: 'capability', id: 'return_analysis', capability: 'return_analysis', x: P.x + 340, y: P.y + 84, radius: 46, label: 'Read the return analysis' },
  { kind: 'capability', id: 'rebalancing_engine', capability: 'rebalancing_engine', x: P.x + 250, y: P.y + 214, radius: 36, label: 'Inspect the rebalancing engine' },
  { kind: 'capability', id: 'attribution_system', capability: 'attribution_system', x: P.x + 360, y: P.y + 286, radius: 46, label: 'Read the attribution report' },
  { kind: 'capability', id: 'portfolio_optimiser', capability: 'portfolio_optimiser', x: P.x + 250, y: P.y + 350, radius: 50, label: 'Run the portfolio optimiser' },
  { kind: 'capability', id: 'risk_dashboard', capability: 'risk_dashboard', x: K.x + 208, y: K.y + 214, radius: 50, label: 'Watch the risk dashboard' },
  { kind: 'capability', id: 'risk_engine', capability: 'risk_engine', x: K.x + 340, y: K.y + 140, radius: 50, label: 'Inspect the risk engine' },
  { kind: 'capability', id: 'risk_review', capability: 'risk_review', x: K.x + 110, y: K.y + 346, radius: 44, label: "Read Ingrid's review" },
  { kind: 'capability', id: 'factor_model', capability: 'factor_model', x: Q.x + 210, y: Q.y + 84, radius: 44, label: 'Study the factor model' },
  { kind: 'capability', id: 'factor_research_platform', capability: 'factor_research_platform', x: Q.x + 56, y: Q.y + 168, radius: 44, label: 'Inspect the factor research platform' },
  { kind: 'capability', id: 'backtest_audit', capability: 'backtest_audit', x: Q.x + 140, y: Q.y + 166, radius: 36, label: 'Read the backtest audit' },
  { kind: 'capability', id: 'tail_model', capability: 'tail_model', x: Q.x + 140, y: Q.y + 352, radius: 40, label: 'Read the tail model' },
  { kind: 'capability', id: 'rates_options_module', capability: 'rates_options_module', x: M.x + 92, y: M.y + 316, radius: 40, label: 'Inspect the rates and options module' },
  { kind: 'capability', id: 'founder_hedge', capability: 'founder_hedge', x: M.x + 80, y: M.y + 86, radius: 46, label: 'Read the founder hedge' },
]

export interface CharacterLook { skin: number; hair: number; suit: number; accent: number }

export const LOOKS: Record<string, CharacterLook> = {
  player: { skin: 0xd9a57e, hair: 0x2a2018, suit: 0x23404a, accent: 0xc9a45c },
  dev: { skin: 0xb07a52, hair: 0x15110e, suit: 0x2d4a45, accent: 0x4fa89a },
  tobias: { skin: 0xe2b594, hair: 0x9a9a98, suit: 0x27344a, accent: 0x6c9bd2 },
  eleanor: { skin: 0xe6c2a4, hair: 0xd9d4c8, suit: 0x3a2a30, accent: 0xc9a45c },
  naledi: { skin: 0x8a5a3c, hair: 0x120d0b, suit: 0x2e2840, accent: 0xb58bd6 },
  ingrid: { skin: 0xf0cdb4, hair: 0xd8c28a, suit: 0x2b3038, accent: 0xd97b66 },
  mira: { skin: 0xb87552, hair: 0x21140f, suit: 0x3a2b30, accent: 0xd97b66 },
  camille: { skin: 0xe0b18e, hair: 0xc7c1b6, suit: 0x3a3430, accent: 0xe6c680 },
}
