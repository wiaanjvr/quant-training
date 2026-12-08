// The office. Everything is drawn procedurally: no image assets, so the firm can grow
// (new rooms, new equipment) from data alone.

import Phaser from 'phaser'
import { api } from '../api'
import { useGame } from '../store'
import { interact, npcBusiness, playIntroIfNeeded } from './interactions'
import {
  ALWAYS_OPEN, ATRIUM_H, ATRIUM_Y, BOTTOM_Y, COL_W, DOOR_W, FIXED_INTERACTABLES, FURNITURE, LOOKS, NPC_SPOTS,
  PLAYER_START, ROOMS, ROOM_H, TOP_Y, WALL, WORLD, X0,
  type CharacterLook, type Furniture, type Interactable, type Room,
} from './layout'

type Facing = 'down' | 'up' | 'left' | 'right'

const C = {
  void: 0x07090d,
  floorRoom: 0x161b22,
  plank: 0x1c232c,
  floorAtrium: 0x11151b,
  tile: 0x181d25,
  wallTop: 0x2b3542,
  wallEdge: 0x3d4a5a,
  wallFace: 0x1b222b,
  wallFaceLow: 0x141a21,
  wood: 0x3b2d1f,
  woodEdge: 0x54412c,
  woodFace: 0x251b12,
  brass: 0xc9a45c,
  brassBright: 0xe6c680,
  leather: 0x202833,
  paper: 0xe9e3d5,
  screen: 0x12302f,
  glow: 0x4fa89a,
}
const FACE = 28
const PLAYER_SPEED = 172

/** The interactable the player is standing next to, shared with the HUD prompt. */
export const worldFocus: { target: Interactable | null } = { target: null }

// Phaser re-triangulates every Graphics path on every frame, whether or not it is on screen. With about 150
// pieces of furniture that was ~30 ms of a 33 ms frame on an integrated GPU. Static art is therefore drawn once
// into a texture and shown as an Image. It is baked at twice the world's resolution so it stays crisp under the
// camera's zoom (1.15 to 2.6).
const BAKE_SCALE = 2
const BAKE_PAD = 4

interface Bounds { minX: number; minY: number; maxX: number; maxY: number }

/** Makes `g` record the bounding box of everything drawn into it (in its own local space). */
function trackBounds(g: Phaser.GameObjects.Graphics): Bounds {
  const box: Bounds = { minX: Infinity, minY: Infinity, maxX: -Infinity, maxY: -Infinity }
  const grow = (x: number, y: number) => {
    box.minX = Math.min(box.minX, x)
    box.minY = Math.min(box.minY, y)
    box.maxX = Math.max(box.maxX, x)
    box.maxY = Math.max(box.maxY, y)
  }
  const rect = ([x, y, w, h]: number[]) => { grow(x, y); grow(x + w, y + h) }
  const circle = ([x, y, r]: number[]) => { grow(x - r, y - r); grow(x + r, y + r) }
  const point = ([x, y]: number[]) => grow(x, y)
  const shapes: Record<string, (args: number[]) => void> = {
    fillRect: rect, strokeRect: rect, fillRoundedRect: rect, strokeRoundedRect: rect,
    fillCircle: circle, strokeCircle: circle, slice: circle,
    fillEllipse: ([x, y, w, h]) => { grow(x - w / 2, y - h / 2); grow(x + w / 2, y + h / 2) },
    lineBetween: ([x1, y1, x2, y2]) => { grow(x1, y1); grow(x2, y2) },
    fillTriangle: ([x1, y1, x2, y2, x3, y3]) => { grow(x1, y1); grow(x2, y2); grow(x3, y3) },
    moveTo: point, lineTo: point,
  }
  const target = g as unknown as Record<string, (...args: number[]) => unknown>
  for (const [name, record] of Object.entries(shapes)) {
    const original = target[name].bind(g)
    target[name] = (...args: number[]) => {
      record(args)
      return original(...args)
    }
  }
  return box
}

/** Where a texture covering `bounds` starts in the Graphics' local space, and how big it is in local units. */
function bakeFrame(bounds: Bounds) {
  // A Graphics that drew nothing has no extent; give it a token one so it still becomes a (blank) texture.
  const box = Number.isFinite(bounds.minX) ? bounds : { minX: 0, minY: 0, maxX: 1, maxY: 1 }
  const x0 = Math.floor(box.minX - BAKE_PAD)
  const y0 = Math.floor(box.minY - BAKE_PAD)
  return { x0, y0, width: Math.ceil(box.maxX + BAKE_PAD) - x0, height: Math.ceil(box.maxY + BAKE_PAD) - y0 }
}

/**
 * Draws `g` once into a texture called `key`, then discards it. `bounds` is the area it covers in its own local
 * space; the result is `{ x0, y0 }`, where the texture's top left corner sits in that space.
 */
function bakeTexture(g: Phaser.GameObjects.Graphics, key: string, bounds: Bounds, scale = BAKE_SCALE) {
  const { x0, y0, width, height } = bakeFrame(bounds)
  // Graphics.generateTexture draws the Graphics with its own position as the origin of the texture; a zero
  // scroll factor lets it be placed anywhere, which is how local coordinates left of (0, 0) fit in.
  g.setScrollFactor(0).setPosition(-x0 * scale, -y0 * scale).setScale(scale)
  g.generateTexture(key, Math.ceil(width * scale), Math.ceil(height * scale))
  g.destroy()
  return { x0, y0 }
}

function shade(colour: number, factor: number): number {
  const r = Math.min(255, Math.round(((colour >> 16) & 255) * factor))
  const g = Math.min(255, Math.round(((colour >> 8) & 255) * factor))
  const b = Math.min(255, Math.round((colour & 255) * factor))
  return (r << 16) | (g << 8) | b
}

// A figure is at most about 28 wide, from its crown (about -46) to the shadow beneath its feet (about +6).
const CHARACTER_BOUNDS: Bounds = { minX: -16, minY: -48, maxX: 16, maxY: 8 }
const CHARACTER_FRAME = bakeFrame(CHARACTER_BOUNDS)

/** Draws one pose. `stride` is 0 or 1 for the two steps of a walk and -1 for standing still. */
function paintCharacter(g: Phaser.GameObjects.Graphics, look: CharacterLook, facing: Facing, stride: number) {
  const { skin, hair, suit, accent } = look
  const bob = stride === 1 ? -1 : 0
  g.fillStyle(0x000000, 0.34)
  g.fillEllipse(0, 1, 26, 9)
  // legs
  const left = stride === 0 ? 11 : stride === 1 ? 7 : 9
  const right = stride === 0 ? 7 : stride === 1 ? 11 : 9
  g.fillStyle(0x10141a, 1)
  g.fillRoundedRect(-7, -left, 6, left, 2)
  g.fillRoundedRect(1, -right, 6, right, 2)
  // arms then torso
  g.fillStyle(shade(suit, 0.78), 1)
  g.fillRoundedRect(-13.5, -25 + bob, 5.5, 13, 2.5)
  g.fillRoundedRect(8, -25 + bob, 5.5, 13, 2.5)
  g.fillStyle(suit, 1)
  g.fillRoundedRect(-11, -28 + bob, 22, 20, 6)
  if (facing !== 'up') {
    const lean = facing === 'left' ? -2 : facing === 'right' ? 2 : 0
    g.fillStyle(C.paper, 1)
    g.fillTriangle(-4 + lean, -28 + bob, 4 + lean, -28 + bob, lean, -20 + bob)
    g.fillStyle(accent, 1)
    g.fillRect(-1 + lean, -27 + bob, 2, 7)
  }
  // head
  g.fillStyle(skin, 1)
  g.fillCircle(0, -35 + bob, 8.5)
  g.fillStyle(hair, 1)
  if (facing === 'up') {
    g.fillCircle(0, -36 + bob, 8.7)
  } else {
    g.slice(0, -36 + bob, 8.9, Math.PI, Math.PI * 2, false)
    g.fillPath()
    if (facing === 'left') g.fillRect(2, -37 + bob, 6.5, 6)
    if (facing === 'right') g.fillRect(-8.5, -37 + bob, 6.5, 6)
    g.fillStyle(0x1a1410, 1)
    if (facing === 'down') {
      g.fillCircle(-3, -33 + bob, 1.1)
      g.fillCircle(3, -33 + bob, 1.1)
    } else {
      g.fillCircle(facing === 'left' ? -4.6 : 4.6, -33 + bob, 1.1)
    }
  }
}

/** The texture for one pose of one figure, drawn the first time it is wanted (there are only twelve per figure). */
function characterPose(scene: Phaser.Scene, look: CharacterLook, facing: Facing, stride: number): string {
  const key = `figure-${look.skin}-${look.hair}-${look.suit}-${look.accent}-${facing}-${stride}`
  if (!scene.textures.exists(key)) {
    const g = scene.add.graphics()
    paintCharacter(g, look, facing, stride)
    bakeTexture(g, key, CHARACTER_BOUNDS)
  }
  return key
}

const BADGE_BOUNDS: Bounds = { minX: -10.2, minY: -10.2, maxX: 10.2, maxY: 10.2 }
const BADGE_FRAME = bakeFrame(BADGE_BOUNDS)

/** The badge over a colleague who has something for the player. */
function markerBadge(scene: Phaser.Scene, kind: 'ticket' | 'debrief'): string {
  const key = `badge-${kind}`
  if (!scene.textures.exists(key)) {
    const g = scene.add.graphics()
    g.fillStyle(0x0b0e13, 0.9)
    g.fillCircle(0, 0, 9.5)
    g.lineStyle(1.4, kind === 'ticket' ? C.brass : C.glow, 1)
    g.strokeCircle(0, 0, 9.5)
    bakeTexture(g, key, BADGE_BOUNDS)
  }
  return key
}

class Character {
  container: Phaser.GameObjects.Container
  facing: Facing = 'down'
  moving = false
  private sprite: Phaser.GameObjects.Image
  private step = 0
  private stepClock = 0
  private drawnKey = ''
  marker?: Phaser.GameObjects.Container
  label?: Phaser.GameObjects.Text

  constructor(private scene: Phaser.Scene, x: number, y: number, private look: CharacterLook, name?: string) {
    this.sprite = scene.add
      .image(CHARACTER_FRAME.x0, CHARACTER_FRAME.y0, characterPose(scene, look, 'down', -1))
      .setOrigin(0, 0)
      .setScale(1 / BAKE_SCALE)
    this.container = scene.add.container(x, y, [this.sprite])
    if (name) {
      this.label = scene.add
        .text(0, -58, name.toUpperCase(), {
          fontFamily: '"IBM Plex Sans", sans-serif',
          fontSize: '8px',
          fontStyle: '600',
          color: '#E9E3D5',
          backgroundColor: 'rgba(11,14,19,0.82)',
          padding: { x: 5, y: 2 },
        })
        .setOrigin(0.5, 1)
        .setLetterSpacing(1.4)
        .setResolution(4)
        .setAlpha(0)
      this.container.add(this.label)
    }
    this.draw()
  }

  setMarker(scene: Phaser.Scene, kind: 'ticket' | 'debrief' | null) {
    this.marker?.destroy()
    this.marker = undefined
    if (!kind) return
    const badge = scene.add
      .image(BADGE_FRAME.x0, BADGE_FRAME.y0, markerBadge(scene, kind))
      .setOrigin(0, 0)
      .setScale(1 / BAKE_SCALE)
    const glyph = scene.add
      .text(0, 0, kind === 'ticket' ? '!' : '✓', {
        fontFamily: '"Fraunces Variable", serif',
        fontSize: '12px',
        fontStyle: '600',
        color: kind === 'ticket' ? '#E6C680' : '#7fd1c2',
      })
      .setOrigin(0.5, 0.52)
      .setResolution(4)
    this.marker = scene.add.container(0, -64, [badge, glyph])
    this.container.add(this.marker)
    scene.tweens.add({ targets: this.marker, y: -69, duration: 720, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' })
    this.label?.setY(-80)
  }

  update(delta: number) {
    if (this.moving) {
      this.stepClock += delta
      if (this.stepClock > 130) {
        this.stepClock = 0
        this.step = (this.step + 1) % 4
      }
    } else {
      this.step = 0
      this.stepClock = 0
    }
    this.draw()
  }

  private draw() {
    const key = `${this.facing}:${this.moving ? this.step : 'still'}`
    if (key === this.drawnKey) return
    this.drawnKey = key
    this.sprite.setTexture(characterPose(this.scene, this.look, this.facing, this.moving ? this.step % 2 : -1))
  }
}

interface Placed { def: Furniture; object: Phaser.GameObjects.Image; body?: Phaser.GameObjects.Rectangle }

/** True while something (a panel, a conversation, a celebration) covers the world and the player cannot move. */
function worldIsCovered(game: ReturnType<typeof useGame.getState>): boolean {
  return game.screen !== 'world' || game.overlay !== null || game.dialog !== null || game.celebrations.length > 0
}

export class OfficeScene extends Phaser.Scene {
  private player!: Character
  private playerBody!: Phaser.Physics.Arcade.Body
  private npcs = new Map<string, Character>()
  private solids!: Phaser.Physics.Arcade.StaticGroup
  private placed: Placed[] = []
  private doors = new Map<string, { slab: Phaser.GameObjects.Graphics; block: Phaser.GameObjects.Rectangle; dark: Phaser.GameObjects.Graphics; inlay: Phaser.GameObjects.Text }>()
  private interactables: Interactable[] = []
  private keys!: Record<string, Phaser.Input.Keyboard.Key>
  private unsubscribe?: () => void
  private built = new Set<string>()
  private roomLights = new Map<string, Phaser.GameObjects.Image>()
  private openRooms = new Set<string>()
  private furnitureLights = new Map<Furniture, Phaser.GameObjects.Image[]>()
  private drawing: Furniture | null = null
  private freshReveals: Placed[] = []
  private lastSaved = { x: 0, y: 0, at: 0 }
  private wasBlocked = false
  private alive = true
  private interactLock = 0

  constructor() {
    super('office')
  }

  create() {
    this.alive = true
    this.cameras.main.setBackgroundColor(C.void)
    this.physics.world.setBounds(0, 0, WORLD.w, WORLD.h)
    this.solids = this.physics.add.staticGroup()

    this.makeLightTexture('light-warm', 256, [255, 196, 120])
    this.makeLightTexture('light-cool', 256, [110, 210, 196])
    this.makeLightTexture('light-moon', 256, [120, 150, 200])

    this.drawFloors()
    this.drawWalls()
    this.drawDoorsAndSeals()
    this.placeFurniture()
    this.placeAmbientLight()
    this.spawnCharacters()

    const camera = this.cameras.main
    camera.setBounds(0, 0, WORLD.w, WORLD.h)
    camera.startFollow(this.player.container, true, 0.12, 0.12)
    camera.setFollowOffset(0, 20)
    this.applyZoom()
    this.scale.on('resize', this.onResize, this)

    this.keys = this.input.keyboard!.addKeys('W,A,S,D,UP,DOWN,LEFT,RIGHT', false) as Record<
      string,
      Phaser.Input.Keyboard.Key
    >
    // Interaction is event-driven rather than polled, so a quick tap is never missed on a slow frame.
    for (const key of ['E', 'ENTER', 'SPACE']) this.input.keyboard!.on(`keydown-${key}`, this.tryInteract, this)

    this.syncWithState(true)
    this.unsubscribe = useGame.subscribe((next, previous) => {
      if (next.state !== previous.state) this.syncWithState(false)
      if (!worldIsCovered(next)) this.resume()
    })
    // Leaving to the title screen destroys the game without a scene shutdown, so listen for both:
    // a subscription that outlives its scene would try to redraw objects that no longer exist.
    const release = () => {
      this.alive = false
      this.unsubscribe?.()
      this.unsubscribe = undefined
      this.scale.off('resize', this.onResize, this)
      worldFocus.target = null
    }
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, release)
    this.events.once(Phaser.Scenes.Events.DESTROY, release)
    this.time.delayedCall(500, () => playIntroIfNeeded())
    if (import.meta.env.DEV) (window as unknown as { __scene: OfficeScene }).__scene = this
  }

  private applyZoom() {
    const zoom = Phaser.Math.Clamp(this.scale.height / 540, 1.15, 2.6)
    this.cameras.main.setZoom(zoom)
  }

  private onResize() {
    this.applyZoom()
    // Resizing clears the canvas; while the loop is resting nothing would draw it again.
    const loop = this.game.loop
    if (!loop.running) {
      loop.resetDelta()
      loop.tick()
    }
  }

  /** Stops the render loop (see `update`). */
  private rest() {
    if (this.game.loop.running) this.game.loop.sleep()
  }

  /** Starts it again once the world is uncovered. */
  private resume() {
    const loop = this.game.loop
    if (loop.running) return
    loop.resetDelta()
    loop.wake(true)
  }

  // ------------------------------------------------------------------------------- drawing

  private makeLightTexture(key: string, size: number, rgb: [number, number, number]) {
    if (this.textures.exists(key)) return
    const texture = this.textures.createCanvas(key, size, size)!
    const context = texture.getContext()
    const gradient = context.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2)
    const [r, g, b] = rgb
    gradient.addColorStop(0, `rgba(${r},${g},${b},0.9)`)
    gradient.addColorStop(0.35, `rgba(${r},${g},${b},0.36)`)
    gradient.addColorStop(0.7, `rgba(${r},${g},${b},0.09)`)
    gradient.addColorStop(1, `rgba(${r},${g},${b},0)`)
    context.fillStyle = gradient
    context.fillRect(0, 0, size, size)
    texture.refresh()
  }

  private light(x: number, y: number, radius: number, alpha: number, key = 'light-warm') {
    const image = this.add
      .image(x, y, key)
      .setDisplaySize(radius * 2, radius * 2)
      .setAlpha(alpha)
      .setBlendMode(Phaser.BlendModes.ADD)
      .setDepth(-500)
    if (this.drawing) {
      const owned = this.furnitureLights.get(this.drawing) ?? []
      owned.push(image)
      this.furnitureLights.set(this.drawing, owned)
    }
    return image
  }

  private bakedCount = 0

  /** The largest scale (up to BAKE_SCALE) at which a w by h area still fits in one texture on this GPU. */
  private maxBakeScale(w: number, h: number): number {
    const gl = (this.game.renderer as Phaser.Renderer.WebGL.WebGLRenderer).gl
    const limit = gl ? (gl.getParameter(gl.MAX_TEXTURE_SIZE) as number) : 4096
    return Math.min(BAKE_SCALE, limit / (Math.max(w, h) + 2 * BAKE_PAD + 2))
  }

  /**
   * Replaces a finished Graphics with an Image of what it drew, at the same place and depth.
   * `bounds` is the area it covers in its own local space.
   */
  private bake(g: Phaser.GameObjects.Graphics, bounds: Bounds, scale = BAKE_SCALE): Phaser.GameObjects.Image {
    const { x, y, depth } = g
    const key = `baked-${this.bakedCount++}`
    const { x0, y0 } = bakeTexture(g, key, bounds, scale)
    return this.add.image(x + x0, y + y0, key).setOrigin(0, 0).setScale(1 / scale).setDepth(depth)
  }

  private drawFloors() {
    const g = this.add.graphics().setDepth(-1000)
    // atrium: large stone tiles
    g.fillStyle(C.floorAtrium, 1)
    g.fillRect(X0, ATRIUM_Y, COL_W * 5, ATRIUM_H)
    g.lineStyle(1, C.tile, 1)
    for (let x = X0; x <= X0 + COL_W * 5; x += 70) g.lineBetween(x, ATRIUM_Y, x, ATRIUM_Y + ATRIUM_H)
    for (let y = ATRIUM_Y; y <= ATRIUM_Y + ATRIUM_H; y += 70) g.lineBetween(X0, y, X0 + COL_W * 5, y)
    // rooms: staggered planks
    for (const room of ROOMS) {
      g.fillStyle(C.floorRoom, 1)
      g.fillRect(room.x, room.y, room.w, room.h)
      g.lineStyle(1, C.plank, 1)
      for (let y = room.y; y < room.y + room.h; y += 18) {
        g.lineBetween(room.x, y, room.x + room.w, y)
        const offset = ((y - room.y) / 18) % 2 === 0 ? 0 : 52
        for (let x = room.x + offset; x < room.x + room.w; x += 104) g.lineBetween(x, y, x, y + 18)
      }
    }
    this.bake(g, { minX: 0, minY: 0, maxX: WORLD.w, maxY: WORLD.h }, this.maxBakeScale(WORLD.w, WORLD.h))
    // the firm's name, inlaid in brass along the atrium floor
    this.add
      .text(X0 + (COL_W * 5) / 2, ATRIUM_Y + ATRIUM_H / 2 + 56, 'VALE  &  HARROW', {
        fontFamily: '"Fraunces Variable", serif',
        fontSize: '30px',
        color: '#C9A45C',
      })
      .setOrigin(0.5)
      .setLetterSpacing(14)
      .setAlpha(0.2)
      .setResolution(3)
      .setDepth(-950)
  }

  private solid(x: number, y: number, w: number, h: number) {
    const block = this.add.rectangle(x + w / 2, y + h / 2, w, h).setVisible(false)
    this.solids.add(block)
    return block
  }

  private drawWalls() {
    const g = this.add.graphics().setDepth(-300)
    const right = X0 + COL_W * 5
    const bottom = BOTTOM_Y + ROOM_H

    const horizontal = (x1: number, x2: number, y: number, face: boolean) => {
      if (face) {
        g.fillStyle(C.wallFace, 1)
        g.fillRect(x1, y + WALL / 2, x2 - x1, FACE)
        g.fillStyle(C.wallFaceLow, 1)
        g.fillRect(x1, y + WALL / 2 + FACE - 5, x2 - x1, 5)
      }
      g.fillStyle(C.wallTop, 1)
      g.fillRect(x1, y - WALL / 2, x2 - x1, WALL)
      g.fillStyle(C.wallEdge, 1)
      g.fillRect(x1, y - WALL / 2, x2 - x1, 1.5)
      this.solid(x1, y - WALL / 2, x2 - x1, WALL + (face ? FACE - 8 : 0))
    }
    const vertical = (x: number, y1: number, y2: number) => {
      g.fillStyle(C.wallTop, 1)
      g.fillRect(x - WALL / 2, y1, WALL, y2 - y1)
      g.fillStyle(C.wallEdge, 1)
      g.fillRect(x - WALL / 2, y1, 1.5, y2 - y1)
      this.solid(x - WALL / 2, y1, WALL, y2 - y1)
    }
    const withDoors = (y: number, rooms: Room[]) => {
      let cursor = X0 - WALL / 2
      for (const room of rooms) {
        horizontal(cursor, room.doorX - DOOR_W / 2, y, true)
        cursor = room.doorX + DOOR_W / 2
      }
      horizontal(cursor, right + WALL / 2, y, true)
    }

    horizontal(X0 - WALL / 2, right + WALL / 2, TOP_Y, true)
    withDoors(ATRIUM_Y, ROOMS.filter((r) => r.row === 'top'))
    withDoors(BOTTOM_Y, ROOMS.filter((r) => r.row === 'bottom'))
    horizontal(X0 - WALL / 2, right + WALL / 2, bottom, false)
    vertical(X0, TOP_Y, bottom)
    vertical(right, TOP_Y, bottom)
    for (let i = 1; i < 5; i++) {
      vertical(X0 + i * COL_W, TOP_Y, ATRIUM_Y)
      vertical(X0 + i * COL_W, BOTTOM_Y, bottom)
    }

    // night windows along the north wall
    for (const room of ROOMS.filter((r) => r.row === 'top')) {
      for (const dx of [70, 208, 346]) {
        const wx = room.x + dx - 36
        const wy = TOP_Y + WALL / 2 + 4
        g.fillStyle(0x0c1626, 1)
        g.fillRect(wx, wy, 72, 17)
        g.fillStyle(0x1b2c47, 1)
        g.fillRect(wx, wy + 10, 72, 7)
        g.fillStyle(0xe6c680, 0.55)
        for (let i = 0; i < 7; i++) g.fillRect(wx + 6 + ((i * 37 + dx) % 60), wy + 11 + ((i * 3) % 4), 1.5, 1.5)
        g.lineStyle(1, C.wallEdge, 1)
        g.strokeRect(wx, wy, 72, 17)
        g.lineBetween(wx + 36, wy, wx + 36, wy + 17)
      }
    }
  }

  private drawDoorsAndSeals() {
    const curriculum = useGame.getState().curriculum
    for (const room of ROOMS) {
      const location = curriculum?.locations.find((l) => l.id === room.id)
      const title = (room.id === 'quant_lab' ? location?.early_name ?? location?.name : location?.name) ?? room.id
      const top = room.row === 'top'
      const y = room.doorY

      // brass threshold and door posts
      const frame = this.add.graphics().setDepth(-290)
      frame.fillStyle(C.brass, 0.5)
      frame.fillRect(room.doorX - DOOR_W / 2, y - 1, DOOR_W, 2)
      frame.fillStyle(C.brass, 0.85)
      frame.fillRect(room.doorX - DOOR_W / 2 - 2, y - WALL / 2, 2, WALL + FACE)
      frame.fillRect(room.doorX + DOOR_W / 2, y - WALL / 2, 2, WALL + FACE)

      const inlay = this.add
        .text(room.doorX, top ? y + 64 : y - 34, title.toUpperCase(), {
          fontFamily: '"IBM Plex Sans", sans-serif',
          fontSize: '8.5px',
          fontStyle: '600',
          color: '#C9A45C',
        })
        .setOrigin(0.5)
        .setLetterSpacing(2.6)
        .setResolution(4)
        .setDepth(-940)

      // closed door slab and the darkness of a sealed room
      const slab = this.add.graphics().setDepth(-280)
      slab.fillStyle(C.woodFace, 1)
      slab.fillRect(room.doorX - DOOR_W / 2, y - WALL / 2, DOOR_W, WALL + FACE)
      slab.fillStyle(C.wood, 1)
      slab.fillRect(room.doorX - DOOR_W / 2 + 4, y + WALL / 2 + 2, DOOR_W - 8, FACE - 6)
      slab.lineStyle(1, C.brass, 0.7)
      slab.strokeRect(room.doorX - DOOR_W / 2 + 9, y + WALL / 2 + 6, DOOR_W - 18, FACE - 14)
      slab.fillStyle(C.brassBright, 1)
      slab.fillCircle(room.doorX + DOOR_W / 2 - 14, y + WALL / 2 + FACE / 2, 2)

      const block = this.solid(room.doorX - DOOR_W / 2, y - WALL / 2, DOOR_W, WALL + FACE - 8)
      const dark = this.add.graphics().setDepth(8000)
      dark.fillStyle(0x05070a, 0.8)
      dark.fillRect(room.x + WALL / 2, room.y + WALL / 2, room.w - WALL, room.h - WALL)
      this.doors.set(room.id, { slab, block, dark, inlay })
    }
  }

  private placeAmbientLight() {
    for (let x = X0 + 150; x < X0 + COL_W * 5; x += 330) this.light(x, ATRIUM_Y + ATRIUM_H / 2, 250, 0.2)
    for (const room of ROOMS.filter((r) => r.row === 'top')) {
      for (const dx of [70, 208, 346]) this.light(room.x + dx, TOP_Y + 46, 90, 0.16, 'light-moon')
    }
    for (const room of ROOMS) {
      this.roomLights.set(room.id, this.light(room.x + room.w / 2, room.y + room.h / 2 + 10, 300, 0.2))
    }
  }

  // ------------------------------------------------------------------------------- furniture

  private placeFurniture() {
    const sealedSheets: Furniture[] = []
    for (const room of ROOMS.filter((r) => !ALWAYS_OPEN.has(r.id))) {
      sealedSheets.push(
        { kind: 'sheet', x: room.x + 120, y: room.y + 170, w: 120, h: 50, sealed: room.id },
        { kind: 'sheet', x: room.x + 300, y: room.y + 250, w: 90, h: 44, sealed: room.id },
        { kind: 'sheet', x: room.x + 160, y: room.y + 310, w: 70, h: 38, sealed: room.id },
      )
    }
    for (const def of [...FURNITURE, ...sealedSheets]) {
      const drawn = this.add.graphics({ x: def.x, y: def.y })
      const bounds = trackBounds(drawn)
      this.drawing = def
      const footprint = this.drawFurniture(drawn, def)
      this.drawing = null
      const object = this.bake(drawn, bounds)
      let body: Phaser.GameObjects.Rectangle | undefined
      if (def.solid && footprint) body = this.solid(def.x + footprint[0], def.y + footprint[1], footprint[2], footprint[3])
      this.placed.push({ def, object, body })
    }
  }

  /** Draws one object around its base point. Returns its collision footprint [dx, dy, w, h]. */
  private drawFurniture(g: Phaser.GameObjects.Graphics, def: Furniture): [number, number, number, number] | null {
    const depthAt = (offset = 0) => g.setDepth(def.y + offset)
    switch (def.kind) {
      case 'rug': {
        const w = def.w ?? 200
        const h = def.h ?? 110
        g.setDepth(-900)
        g.fillStyle(def.tint ?? 0x33201f, 1)
        g.fillRoundedRect(-w / 2, -h / 2, w, h, 6)
        g.lineStyle(1, C.brass, 0.32)
        g.strokeRoundedRect(-w / 2 + 6, -h / 2 + 6, w - 12, h - 12, 4)
        g.lineStyle(1, C.brass, 0.14)
        g.strokeRoundedRect(-w / 2 + 11, -h / 2 + 11, w - 22, h - 22, 3)
        return null
      }
      case 'desk':
      case 'desk_wide': {
        const w = def.kind === 'desk' ? 118 : 176
        depthAt()
        g.fillStyle(0x000000, 0.28)
        g.fillRoundedRect(-w / 2 + 3, -8, w, 12, 3)
        g.fillStyle(C.woodFace, 1)
        g.fillRoundedRect(-w / 2, -16, w, 16, 2)
        g.fillStyle(C.wood, 1)
        g.fillRoundedRect(-w / 2, -50, w, 36, 3)
        g.fillStyle(C.woodEdge, 1)
        g.fillRect(-w / 2 + 2, -50, w - 4, 2)
        g.fillStyle(C.brass, 0.8)
        g.fillRect(-9, -9, 18, 1.5)
        return [-w / 2, -44, w, 42]
      }
      case 'monitor':
      case 'monitor_dual': {
        depthAt(36)
        const screens = def.kind === 'monitor' ? [0] : [-21, 21]
        for (const dx of screens) {
          g.fillStyle(0x0b0d11, 1)
          g.fillRect(dx - 2, -4, 4, 6)
          g.fillRect(dx - 8, 1, 16, 2.5)
          g.fillRoundedRect(dx - 19, -27, 38, 24, 2)
          g.fillStyle(C.screen, 1)
          g.fillRect(dx - 17, -25, 34, 20)
          g.lineStyle(1.2, C.glow, 0.95)
          g.beginPath()
          g.moveTo(dx - 14, -10)
          g.lineTo(dx - 7, -15)
          g.lineTo(dx - 1, -12)
          g.lineTo(dx + 6, -20)
          g.lineTo(dx + 14, -17)
          g.strokePath()
          g.fillStyle(C.brassBright, 0.9)
          g.fillRect(dx - 14, -23, 10, 1.5)
        }
        this.light(def.x, def.y - 6, 78, 0.34, 'light-cool')
        return null
      }
      case 'papers': {
        depthAt(34)
        g.fillStyle(0xcfc8b8, 1)
        g.fillRect(-9, -9, 15, 11)
        g.fillStyle(C.paper, 1)
        g.fillRect(-7, -12, 15, 11)
        g.lineStyle(1, 0x9a927f, 0.9)
        g.lineBetween(-5, -9, 5, -9)
        g.lineBetween(-5, -6, 5, -6)
        g.lineBetween(-5, -3, 2, -3)
        return null
      }
      case 'chair': {
        depthAt(-2)
        g.fillStyle(0x000000, 0.25)
        g.fillEllipse(0, 0, 26, 8)
        g.fillStyle(C.leather, 1)
        g.fillRoundedRect(-12, -22, 24, 20, 5)
        g.fillStyle(shade(C.leather, 1.35), 1)
        g.fillRoundedRect(-12, -26, 24, 8, 4)
        g.fillStyle(C.brass, 0.9)
        g.fillCircle(0, -22, 1.4)
        return null
      }
      case 'plant': {
        depthAt()
        g.fillStyle(0x000000, 0.3)
        g.fillEllipse(0, 0, 26, 8)
        g.fillStyle(0x4d3c2a, 1)
        g.fillRoundedRect(-9, -16, 18, 16, 3)
        g.fillStyle(0x6b5338, 1)
        g.fillRect(-10, -17, 20, 3)
        const leaves: [number, number, number, number][] = [
          [0, -32, 10, 0x2c5a48], [-9, -26, 8, 0x35705a], [9, -27, 8, 0x2f6450], [-4, -40, 7, 0x3d7d64], [6, -39, 6, 0x35705a],
        ]
        for (const [x, y, r, colour] of leaves) {
          g.fillStyle(colour, 1)
          g.fillCircle(x, y, r)
        }
        return [-9, -10, 18, 10]
      }
      case 'bookshelf': {
        const w = def.w ?? 90
        depthAt()
        g.fillStyle(C.woodFace, 1)
        g.fillRect(-w / 2, -62, w, 62)
        g.fillStyle(0x15100b, 1)
        g.fillRect(-w / 2 + 3, -59, w - 6, 56)
        const spines = [0x6c3b34, 0x2f4d63, 0x8c6f35, 0x2f5d4a, 0x4a3a5c, 0x7a6a52, 0x3b5a6b, 0x5d2f2f]
        for (let row = 0; row < 3; row++) {
          let x = -w / 2 + 5
          let i = row * 3 + Math.round(def.x) % 5
          while (x < w / 2 - 8) {
            const width = 4 + ((i * 7) % 4)
            const height = 12 + ((i * 5) % 4)
            g.fillStyle(spines[i % spines.length], 1)
            g.fillRect(x, -59 + row * 19 + (16 - height), width, height)
            x += width + 1
            i++
          }
          g.fillStyle(C.woodEdge, 1)
          g.fillRect(-w / 2 + 3, -43 + row * 19, w - 6, 2)
        }
        return [-w / 2, -22, w, 22]
      }
      case 'lamp': {
        depthAt()
        g.fillStyle(0x000000, 0.3)
        g.fillEllipse(0, 0, 14, 5)
        g.fillStyle(C.brass, 1)
        g.fillRect(-1, -40, 2, 40)
        g.fillRect(-5, -2, 10, 2)
        g.fillStyle(C.brassBright, 1)
        g.fillTriangle(-9, -38, 9, -38, 5, -50)
        g.fillTriangle(-9, -38, -5, -50, 5, -50)
        this.light(def.x, def.y - 10, 165, 0.5)
        return null
      }
      case 'table': {
        const w = def.w ?? 220
        const h = def.h ?? 80
        depthAt()
        g.fillStyle(0x000000, 0.3)
        g.fillRoundedRect(-w / 2 + 4, -h + 12, w, h, 22)
        g.fillStyle(C.woodFace, 1)
        g.fillRoundedRect(-w / 2, -h + 8, w, h, 22)
        g.fillStyle(C.wood, 1)
        g.fillRoundedRect(-w / 2, -h, w, h - 4, 22)
        g.lineStyle(1, C.brass, 0.45)
        g.strokeRoundedRect(-w / 2 + 9, -h + 8, w - 18, h - 20, 15)
        return [-w / 2 + 6, -h + 14, w - 12, h - 18]
      }
      case 'whiteboard': {
        depthAt()
        g.fillStyle(C.brass, 0.9)
        g.fillRect(-58, -30, 116, 34)
        g.fillStyle(0xd9d4c6, 1)
        g.fillRect(-56, -28, 112, 30)
        // the skill tree, sketched
        const nodes: [number, number, number][] = [
          [-42, -20, 0x6c9bd2], [-20, -20, 0x6c9bd2], [-20, -8, 0xb58bd6], [4, -14, 0xc9a45c], [26, -20, 0x4fa89a], [26, -6, 0xd97b66], [46, -12, 0x8fa3b8],
        ]
        g.lineStyle(1, 0x5b6470, 0.9)
        const links: [number, number][] = [[0, 1], [1, 2], [1, 3], [2, 3], [3, 4], [3, 5], [4, 6], [5, 6]]
        for (const [a, b] of links) g.lineBetween(nodes[a][0], nodes[a][1], nodes[b][0], nodes[b][1])
        for (const [x, y, colour] of nodes) {
          g.fillStyle(colour, 1)
          g.fillCircle(x, y, 3)
        }
        return null
      }
      case 'rules_board': {
        depthAt()
        g.fillStyle(C.woodEdge, 1)
        g.fillRect(-46, -30, 92, 34)
        g.fillStyle(0x1d3432, 1)
        g.fillRect(-44, -28, 88, 30)
        const notes: [number, number, number][] = [[-36, -24, 0xe9e3d5], [-14, -22, 0xe6c680], [8, -25, 0xe9e3d5], [28, -21, 0xd9903d], [-28, -11, 0xe6c680], [0, -10, 0xe9e3d5], [24, -9, 0xe9e3d5]]
        for (const [x, y, colour] of notes) {
          g.fillStyle(colour, 0.95)
          g.fillRect(x, y, 14, 9)
          g.fillStyle(C.brass, 1)
          g.fillCircle(x + 7, y + 1, 1)
        }
        return null
      }
      case 'cabinet': {
        depthAt()
        g.fillStyle(0x000000, 0.3)
        g.fillRect(-21, -4, 46, 8)
        g.fillStyle(0x2a3340, 1)
        g.fillRect(-22, -58, 44, 58)
        g.fillStyle(0x323d4b, 1)
        for (let i = 0; i < 3; i++) {
          g.fillRect(-19, -55 + i * 18, 38, 15)
        }
        g.fillStyle(C.brass, 1)
        for (let i = 0; i < 3; i++) {
          g.fillRect(-6, -49 + i * 18, 12, 2)
          g.fillRect(-16, -53 + i * 18, 8, 5)
        }
        return [-22, -20, 44, 20]
      }
      case 'printer': {
        depthAt()
        g.fillStyle(0x000000, 0.3)
        g.fillRect(-20, -3, 44, 7)
        g.fillStyle(0x232b36, 1)
        g.fillRoundedRect(-22, -28, 44, 28, 3)
        g.fillStyle(0x313b48, 1)
        g.fillRoundedRect(-22, -32, 44, 10, 3)
        g.fillStyle(C.paper, 1)
        g.fillRect(-13, -40, 26, 12)
        g.lineStyle(1, 0x9a927f, 1)
        g.lineBetween(-9, -36, 9, -36)
        g.lineBetween(-9, -33, 5, -33)
        g.fillStyle(C.glow, 1)
        g.fillCircle(15, -27, 1.6)
        return [-22, -18, 44, 18]
      }
      case 'screener': {
        depthAt()
        g.fillStyle(C.woodFace, 1)
        g.fillRoundedRect(-44, -16, 88, 16, 2)
        g.fillStyle(C.wood, 1)
        g.fillRoundedRect(-44, -44, 88, 30, 3)
        g.fillStyle(0x0b0d11, 1)
        g.fillRoundedRect(-30, -74, 60, 38, 3)
        g.fillStyle(0x0f2a29, 1)
        g.fillRect(-27, -71, 54, 32)
        g.fillStyle(C.glow, 0.9)
        for (let i = 0; i < 6; i++) g.fillRect(-23, -67 + i * 5, 14 + ((i * 11) % 26), 2)
        g.fillStyle(C.brassBright, 1)
        g.fillRect(-23, -67, 46, 2)
        g.fillStyle(C.brass, 1)
        g.fillRect(-12, -10, 24, 1.5)
        this.light(def.x, def.y - 40, 120, 0.45, 'light-cool')
        return [-44, -40, 88, 40]
      }
      case 'sofa': {
        depthAt()
        g.fillStyle(0x000000, 0.3)
        g.fillRoundedRect(-62, -6, 128, 12, 5)
        g.fillStyle(shade(0x3a2529, 0.8), 1)
        g.fillRoundedRect(-64, -40, 128, 20, 7)
        g.fillStyle(0x3a2529, 1)
        g.fillRoundedRect(-64, -26, 128, 26, 7)
        g.lineStyle(1, 0x241619, 1)
        g.lineBetween(-21, -24, -21, -2)
        g.lineBetween(21, -24, 21, -2)
        return [-64, -30, 128, 30]
      }
      case 'coffee': {
        depthAt()
        g.fillStyle(C.woodFace, 1)
        g.fillRect(-46, -18, 92, 18)
        g.fillStyle(0x2a3340, 1)
        g.fillRect(-46, -30, 92, 13)
        g.fillStyle(0x12161c, 1)
        g.fillRoundedRect(-30, -56, 30, 28, 3)
        g.fillStyle(C.brass, 1)
        g.fillRect(-25, -51, 20, 3)
        g.fillStyle(C.glow, 1)
        g.fillCircle(-7, -36, 1.4)
        g.fillStyle(C.paper, 1)
        for (const x of [10, 20, 30]) g.fillRoundedRect(x, -38, 7, 9, 1.5)
        return [-46, -24, 92, 24]
      }
      case 'lectern': {
        depthAt()
        g.fillStyle(0x000000, 0.3)
        g.fillEllipse(0, 0, 40, 9)
        g.fillStyle(C.woodFace, 1)
        g.fillRect(-5, -30, 10, 30)
        g.fillRect(-14, -3, 28, 4)
        g.fillStyle(C.wood, 1)
        g.fillRoundedRect(-24, -48, 48, 20, 2)
        g.fillStyle(C.paper, 1)
        g.fillRect(-19, -45, 18, 14)
        g.fillRect(1, -45, 18, 14)
        g.lineStyle(1, 0x9a927f, 1)
        for (let i = 0; i < 3; i++) {
          g.lineBetween(-16, -41 + i * 4, -4, -41 + i * 4)
          g.lineBetween(4, -41 + i * 4, 16, -41 + i * 4)
        }
        g.fillStyle(C.brass, 1)
        g.fillRect(-0.75, -46, 1.5, 16)
        this.light(def.x, def.y - 30, 100, 0.34)
        return [-16, -14, 32, 14]
      }
      case 'rack': {
        depthAt()
        g.fillStyle(0x000000, 0.32)
        g.fillRect(-20, -4, 46, 8)
        g.fillStyle(0x161b22, 1)
        g.fillRect(-22, -70, 44, 70)
        g.fillStyle(0x0b0d11, 1)
        g.fillRect(-19, -67, 38, 62)
        for (let i = 0; i < 7; i++) {
          g.fillStyle(0x232d39, 1)
          g.fillRect(-17, -65 + i * 8.5, 34, 6)
          g.fillStyle(i % 3 === 0 ? C.brassBright : C.glow, 0.95)
          g.fillRect(-14, -63 + i * 8.5, 2, 2)
          g.fillStyle(C.glow, 0.6)
          g.fillRect(-9, -63 + i * 8.5, 2, 2)
        }
        this.light(def.x, def.y - 36, 86, 0.3, 'light-cool')
        return [-22, -22, 44, 22]
      }
      case 'ticker': {
        // A quotes board on the wall: a dark strip of prices, green for up and claret for down.
        const w = def.w ?? 280
        depthAt()
        g.fillStyle(C.brass, 0.9)
        g.fillRoundedRect(-w / 2 - 3, -33, w + 6, 30, 3)
        g.fillStyle(0x07090c, 1)
        g.fillRect(-w / 2, -30, w, 24)
        const cells = Math.floor(w / 46)
        for (let i = 0; i < cells; i++) {
          const x = -w / 2 + 6 + i * 46
          g.fillStyle(C.paper, 0.85)
          g.fillRect(x, -26, 14, 3)
          const up = (i * 7) % 3 !== 0
          g.fillStyle(up ? C.glow : 0xc4574e, 0.95)
          g.fillRect(x + 18, -26, 16, 3)
          g.fillStyle(C.brassBright, 0.7)
          g.fillRect(x, -17, 30, 2)
        }
        this.light(def.x, def.y - 18, 140, 0.32, 'light-cool')
        return null
      }
      case 'console': {
        depthAt(36)
        g.fillStyle(0x0b0d11, 1)
        g.fillRoundedRect(-13, -20, 26, 20, 2)
        g.fillStyle(0x2a2012, 1)
        g.fillRect(-11, -18, 22, 13)
        g.fillStyle(C.brassBright, 0.95)
        for (let i = 0; i < 4; i++) g.fillRect(-9, -16 + i * 3, 8 + ((i * 5) % 10), 1.4)
        g.fillStyle(C.glow, 1)
        g.fillCircle(9, -3, 1.3)
        return null
      }
      case 'sheet': {
        const w = def.w ?? 90
        const h = def.h ?? 44
        depthAt()
        g.fillStyle(0x000000, 0.25)
        g.fillRoundedRect(-w / 2 + 3, -h + 6, w, h, 12)
        g.fillStyle(0x3a424e, 1)
        g.fillRoundedRect(-w / 2, -h, w, h, 14)
        g.fillStyle(0x47505d, 1)
        g.fillRoundedRect(-w / 2 + 4, -h, w - 8, h * 0.45, 12)
        g.lineStyle(1, 0x2a313b, 1)
        g.lineBetween(-w / 4, -h + 10, -w / 4 - 5, -4)
        g.lineBetween(w / 5, -h + 12, w / 5 + 6, -4)
        return [-w / 2, -h + 8, w, h - 8]
      }
      default:
        return null
    }
  }

  // ------------------------------------------------------------------------------- characters

  private spawnCharacters() {
    const { curriculum, state } = useGame.getState()
    for (const spot of NPC_SPOTS) {
      const member = curriculum?.cast.find((c) => c.id === spot.id)
      const npc = new Character(this, spot.x, spot.y, LOOKS[spot.id], member?.name ?? spot.id)
      npc.facing = spot.facing
      npc.update(0)
      npc.container.setDepth(spot.y)
      this.npcs.set(spot.id, npc)
      this.solid(spot.x - 10, spot.y - 10, 20, 12)
      this.interactables.push({
        kind: 'npc', id: spot.id, x: spot.x, y: spot.y + 26, radius: 82, label: `Talk to ${member?.name ?? spot.id}`,
      })
    }
    this.interactables.push(...FIXED_INTERACTABLES)

    const saved = state?.profile.world
    const start = saved && saved.x != null && saved.y != null ? { x: saved.x, y: saved.y } : PLAYER_START
    this.player = new Character(this, start.x, start.y, LOOKS.player)
    this.physics.add.existing(this.player.container)
    this.playerBody = this.player.container.body as Phaser.Physics.Arcade.Body
    this.playerBody.setSize(18, 10).setOffset(-9, -9).setCollideWorldBounds(true)
    this.physics.add.collider(this.player.container, this.solids)
    this.lastSaved = { x: start.x, y: start.y, at: 0 }
  }

  // ------------------------------------------------------------------------------- state

  /** A room opens when the first work set there becomes available to this player. */
  private roomIsOpen(roomId: string): boolean {
    if (ALWAYS_OPEN.has(roomId)) return true
    const { curriculum, state } = useGame.getState()
    if (!curriculum || !state) return false
    return Object.values(curriculum.lessons).some((lesson) => {
      const status = state.lessons[lesson.id]?.status
      return lesson.location === roomId && (status === 'available' || status === 'active' || status === 'mastered')
    })
  }

  private syncWithState(initial: boolean) {
    const { curriculum, state } = useGame.getState()
    if (!curriculum || !state || !this.alive) return
    const built = new Set(state.capabilities.map((c) => c.id))

    const open = new Set(ROOMS.filter((room) => this.roomIsOpen(room.id)).map((room) => room.id))
    for (const item of this.placed) {
      const { def } = item
      let visible = true
      if (def.capability) visible = built.has(def.capability)
      if (def.anyCapability) visible = def.anyCapability.some((c) => built.has(c))
      if (def.until) visible = !built.has(def.until)
      if (def.room) visible = visible && open.has(def.room)
      if (def.sealed) visible = !open.has(def.sealed)
      if (item.object.visible !== visible) {
        item.object.setVisible(visible)
        if (visible && def.capability && !initial) this.freshReveals.push(item)
      }
      for (const light of this.furnitureLights.get(def) ?? []) light.setVisible(visible)
      if (item.body) (item.body.body as Phaser.Physics.Arcade.StaticBody).enable = visible
    }
    this.built = built
    for (const [roomId, light] of this.roomLights) light.setVisible(open.has(roomId))
    // Colleagues who work in a room that is still sealed are not there yet.
    for (const spot of NPC_SPOTS) {
      const npc = this.npcs.get(spot.id)
      if (!npc || !spot.room) continue
      const present = open.has(spot.room)
      npc.container.setVisible(present)
      npc.marker?.setVisible(present)
    }
    if (!initial) {
      for (const roomId of open) {
        if (this.openRooms.has(roomId)) continue
        const location = curriculum.locations.find((l) => l.id === roomId)
        if (location) useGame.getState().toast('good', 'A room has opened', `${location.name}. The firm is growing.`)
      }
    }
    this.openRooms = open

    for (const room of ROOMS) {
      const door = this.doors.get(room.id)!
      const isOpen = open.has(room.id)
      door.slab.setVisible(!isOpen)
      door.dark.setVisible(!isOpen)
      door.inlay.setAlpha(isOpen ? 0.62 : 0.3)
      ;(door.block.body as Phaser.Physics.Arcade.StaticBody).enable = !isOpen
    }
    this.interactables = this.interactables.filter((i) => i.kind !== 'door')
    for (const room of ROOMS) {
      if (open.has(room.id)) continue
      this.interactables.push({
        kind: 'door', id: room.id, x: room.doorX, y: room.row === 'top' ? room.doorY + 50 : room.doorY - 22, radius: 56, label: 'Read the door plaque',
      })
    }

    for (const [id, npc] of this.npcs) {
      const business = npcBusiness(curriculum, state, id)
      npc.setMarker(this, business?.kind === 'ticket' ? 'ticket' : business?.kind === 'debrief' ? 'debrief' : null)
    }
  }

  private celebrate(item: Placed) {
    const ring = this.add.graphics({ x: item.def.x, y: item.def.y - 18 }).setDepth(7000)
    ring.lineStyle(2, C.brassBright, 1)
    ring.strokeCircle(0, 0, 26)
    this.tweens.add({
      targets: ring, scale: 2.4, alpha: 0, duration: 1100, repeat: 5, ease: 'Cubic.easeOut', onComplete: () => ring.destroy(),
    })
    item.object.setAlpha(0)
    this.tweens.add({ targets: item.object, alpha: 1, duration: 900, ease: 'Sine.easeOut' })
  }

  private tryInteract() {
    const game = useGame.getState()
    if (game.screen !== 'world' || game.overlay !== null || game.dialog !== null || game.celebrations.length > 0) return
    const target = worldFocus.target
    if (!target || this.time.now < this.interactLock) return
    this.interactLock = this.time.now + 300
    interact(target)
  }

  // ------------------------------------------------------------------------------- loop

  update(time: number, delta: number) {
    const game = useGame.getState()
    const blocked = worldIsCovered(game)
    const keyboard = this.input.keyboard!

    if (blocked) {
      if (!this.wasBlocked) {
        keyboard.enabled = false
        keyboard.resetKeys()
        this.playerBody.setVelocity(0, 0)
        this.player.moving = false
        this.player.update(delta)
        game.setPrompt(null)
        worldFocus.target = null
      }
      this.wasBlocked = true
      // Nothing in the world changes while it is covered, so stop drawing it: the last frame stays on the
      // canvas. This keeps the editor and the panels from competing with a 60 fps loop for the main thread.
      this.rest()
      return
    }
    if (this.wasBlocked) {
      keyboard.enabled = true
      keyboard.resetKeys()
      this.wasBlocked = false
      this.interactLock = time + 260
      for (const item of this.freshReveals.splice(0)) this.celebrate(item)
    }

    const k = this.keys
    let vx = (k.D.isDown || k.RIGHT.isDown ? 1 : 0) - (k.A.isDown || k.LEFT.isDown ? 1 : 0)
    let vy = (k.S.isDown || k.DOWN.isDown ? 1 : 0) - (k.W.isDown || k.UP.isDown ? 1 : 0)
    const moving = vx !== 0 || vy !== 0
    if (moving) {
      const length = Math.hypot(vx, vy)
      vx /= length
      vy /= length
      this.player.facing = Math.abs(vx) > Math.abs(vy) ? (vx < 0 ? 'left' : 'right') : vy < 0 ? 'up' : 'down'
    }
    this.playerBody.setVelocity(vx * PLAYER_SPEED, vy * PLAYER_SPEED)
    this.player.moving = moving
    this.player.update(delta)
    const px = this.player.container.x
    const py = this.player.container.y
    this.player.container.setDepth(py)

    // nearest thing worth interacting with
    let nearest: Interactable | null = null
    let best = Infinity
    for (const item of this.interactables) {
      if (item.radius <= 0) continue
      if (item.kind === 'capability' && !this.built.has(item.capability ?? '')) continue
      const distance = Math.hypot(item.x - px, item.y - py)
      if (distance <= item.radius && distance < best) {
        best = distance
        nearest = item
      }
    }
    worldFocus.target = nearest
    game.setPrompt(nearest ? nearest.label : null)
    for (const [id, npc] of this.npcs) {
      const near = Math.hypot(npc.container.x - px, npc.container.y - py) < 150
      npc.label?.setAlpha(Phaser.Math.Linear(npc.label.alpha, near ? 1 : 0, 0.18))
      if (nearest?.kind === 'npc' && nearest.id === id) {
        const dx = px - npc.container.x
        const dy = py - npc.container.y
        npc.facing = Math.abs(dx) > Math.abs(dy) * 1.4 ? (dx < 0 ? 'left' : 'right') : dy < 0 ? 'up' : 'down'
        npc.update(0)
      }
    }

    // autosave where the player is standing
    if (time - this.lastSaved.at > 4000 && Math.hypot(px - this.lastSaved.x, py - this.lastSaved.y) > 24) {
      this.lastSaved = { x: px, y: py, at: time }
      const id = game.state?.profile.id
      if (id != null) void api.saveWorld(id, Math.round(px), Math.round(py)).catch(() => undefined)
    }
  }
}
