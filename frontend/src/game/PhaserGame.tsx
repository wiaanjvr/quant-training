import { useEffect, useRef } from 'react'
import Phaser from 'phaser'
import { OfficeScene } from './OfficeScene'

/** Mounts the Phaser world under the React interface. One game instance per visit to the office. */
export function PhaserGame() {
  const host = useRef<HTMLDivElement>(null)

  useEffect(() => {
    let game: Phaser.Game | null = null
    let cancelled = false
    const fonts = [
      '600 12px "IBM Plex Sans"',
      '400 30px "Fraunces Variable"',
      '600 12px "Fraunces Variable"',
    ]
    Promise.all(fonts.map((f) => document.fonts.load(f)))
      .catch(() => undefined)
      .then(() => {
        if (cancelled || !host.current) return
        game = new Phaser.Game({
          type: Phaser.AUTO,
          parent: host.current,
          backgroundColor: '#07090d',
          scale: { mode: Phaser.Scale.RESIZE, width: '100%', height: '100%' },
          physics: { default: 'arcade', arcade: { gravity: { x: 0, y: 0 }, debug: false } },
          render: { antialias: true, roundPixels: false },
          audio: { noAudio: true },
          banner: false,
          scene: [OfficeScene],
        })
      })
    return () => {
      cancelled = true
      game?.destroy(true)
    }
  }, [])

  return <div ref={host} className="absolute inset-0" />
}
