import type { ComponentType } from 'react'
import { CltSampler } from './CltSampler'
import { CompoundGrowth } from './CompoundGrowth'
import { DiscountSensitivity } from './DiscountSensitivity'
import { DistributionExplorer } from './DistributionExplorer'
import { DrawdownStepper } from './DrawdownStepper'
import { FormatLab } from './FormatLab'
import { GradientDescent } from './GradientDescent'
import { MatrixTransform } from './MatrixTransform'
import { WeightsBar } from './WeightsBar'

/** Interactive demonstrations, addressed by name from lesson.yaml (`explore.widget`). */
export const WIDGETS: Record<string, { title: string; component: ComponentType<{ params: Record<string, unknown> }> }> = {
  compound_growth: { title: 'Compounding', component: CompoundGrowth },
  format_lab: { title: 'Format laboratory', component: FormatLab },
  weights_bar: { title: 'Portfolio weights', component: WeightsBar },
  drawdown_stepper: { title: 'Drawdown, one iteration at a time', component: DrawdownStepper },
  distribution_explorer: { title: 'Distribution explorer', component: DistributionExplorer },
  clt_sampler: { title: 'The Central Limit Theorem, sampled', component: CltSampler },
  matrix_transform: { title: 'A matrix acting on the plane', component: MatrixTransform },
  gradient_descent: { title: 'Gradient descent on a loss surface', component: GradientDescent },
  discount_sensitivity: { title: 'Discounting and its sensitivity', component: DiscountSensitivity },
}
