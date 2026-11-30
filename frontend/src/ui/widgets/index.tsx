import type { ComponentType } from 'react'
import { CompoundGrowth } from './CompoundGrowth'
import { DrawdownStepper } from './DrawdownStepper'
import { FormatLab } from './FormatLab'
import { WeightsBar } from './WeightsBar'

/** Interactive demonstrations, addressed by name from lesson.yaml (`explore.widget`). */
export const WIDGETS: Record<string, { title: string; component: ComponentType<{ params: Record<string, unknown> }> }> = {
  compound_growth: { title: 'Compounding', component: CompoundGrowth },
  format_lab: { title: 'Format laboratory', component: FormatLab },
  weights_bar: { title: 'Portfolio weights', component: WeightsBar },
  drawdown_stepper: { title: 'Drawdown, one iteration at a time', component: DrawdownStepper },
}
