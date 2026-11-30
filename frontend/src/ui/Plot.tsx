import { useEffect, useRef } from 'react'
import type { Data, Layout } from 'plotly.js-dist-min'

type PlotlyModule = typeof import('plotly.js-dist-min')

/** The bundle is CommonJS: depending on the bundler it arrives as the namespace or as its default export. */
async function loadPlotly(): Promise<PlotlyModule> {
  const loaded = (await import('plotly.js-dist-min')) as PlotlyModule & { default?: PlotlyModule }
  return loaded.default ?? loaded
}

/** Plotly, loaded on demand and styled to the house palette. */
export const PLOT_COLOURS = ['#C9A45C', '#4FA89A', '#6C9BD2', '#D97B66', '#B58BD6', '#8FA3B8']

export function Plot({ data, layout, height = 280 }: { data: Data[]; layout?: Partial<Layout>; height?: number }) {
  const host = useRef<HTMLDivElement>(null)

  useEffect(() => {
    let cancelled = false
    const element = host.current
    void loadPlotly().then((Plotly) => {
      if (cancelled || !element) return
      const axis = {
        gridcolor: '#232D39', zerolinecolor: '#33404F', linecolor: '#33404F', tickcolor: '#33404F',
        tickfont: { color: '#A5ADB8', size: 11, family: 'JetBrains Mono Variable, monospace' },
        title: { font: { color: '#A5ADB8', size: 12 } },
      }
      void Plotly.react(
        element,
        data,
        {
          paper_bgcolor: 'rgba(0,0,0,0)',
          plot_bgcolor: 'rgba(0,0,0,0)',
          font: { family: 'IBM Plex Sans, sans-serif', color: '#E9E3D5', size: 12 },
          colorway: PLOT_COLOURS,
          margin: { l: 58, r: 16, t: 14, b: 40 },
          height,
          showlegend: false,
          hovermode: 'x unified',
          hoverlabel: { bgcolor: '#11151C', bordercolor: '#33404F', font: { color: '#E9E3D5', family: 'JetBrains Mono Variable, monospace', size: 12 } },
          ...layout,
          xaxis: { ...axis, ...(layout?.xaxis ?? {}) },
          yaxis: { ...axis, ...(layout?.yaxis ?? {}) },
        },
        { displayModeBar: false, responsive: true },
      )
    })
    return () => {
      cancelled = true
    }
  }, [data, layout, height])

  useEffect(() => {
    const element = host.current
    return () => {
      if (element) void loadPlotly().then((Plotly) => Plotly.purge(element))
    }
  }, [])

  return <div ref={host} style={{ height }} className="w-full" />
}
