<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { colorPaint } from '@/lib/colors.js'

const props = defineProps({
  cords: { type: Array, default: () => [] },
  partition: { type: Object, default: null },
  highlightOrders: { type: Array, default: () => [] },
})

const host = ref(null)
let renderer, scene, camera, controls, frameId
let cordGroup = null

const SCALE = 0.05
const SPACING = 0.16

function l1Cords() {
  return props.cords
    .filter((c) => c.okr_level === 1)
    .slice()
    .sort((a, b) => (a.recorded_order ?? 0) - (b.recorded_order ?? 0))
}

function cordLength(c) {
  // schematic: use value magnitude when length_cm absent
  const v = c.value_status === 'available' && c.total_value != null ? Number(c.total_value) : null
  if (v != null && v > 0) {
    const cm = Math.max(12, Math.min(48, 14 + Math.log10(v + 1) * 10))
    return cm * SCALE
  }
  return 20 * SCALE
}

function colorFor(pattern, block) {
  const paint = colorPaint(pattern)
  const base = paint.type === 'solid' ? paint.color : paint.colors?.[0] || '#8a7f72'
  if (block === 'A') return new THREE.Color(base).lerp(new THREE.Color('#9a3412'), 0.25)
  if (block === 'B') return new THREE.Color(base).lerp(new THREE.Color('#0f766e'), 0.25)
  return new THREE.Color(base)
}

function rebuild() {
  if (!scene) return
  if (cordGroup) {
    scene.remove(cordGroup)
    cordGroup.traverse((obj) => {
      if (obj.geometry) obj.geometry.dispose()
      if (obj.material) {
        if (Array.isArray(obj.material)) obj.material.forEach((m) => m.dispose())
        else obj.material.dispose()
      }
    })
  }
  cordGroup = new THREE.Group()
  const cords = l1Cords()
  const n = cords.length
  const width = Math.max(n - 1, 1) * SPACING
  const cut = props.partition?.cut_after_order ?? null

  // primary cord
  const primaryGeo = new THREE.CylinderGeometry(0.035, 0.035, width + 0.7, 14)
  const primaryMat = new THREE.MeshStandardMaterial({
    color: '#bdae93',
    roughness: 0.9,
  })
  const primary = new THREE.Mesh(primaryGeo, primaryMat)
  primary.rotation.z = Math.PI / 2
  cordGroup.add(primary)

  let sumLen = 0
  cords.forEach((c, i) => {
    const len = cordLength(c)
    sumLen += len
    const x = i * SPACING - width / 2
    const sway = Math.sin(i * 0.7) * 0.08
    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(x, 0, 0),
      new THREE.Vector3(x + sway * 0.3, -len * 0.35, sway),
      new THREE.Vector3(x + sway * 0.6, -len * 0.7, sway * 1.4),
      new THREE.Vector3(x + sway, -len, sway * 1.6),
    ])

    const block =
      cut != null && c.recorded_order != null
        ? c.recorded_order <= cut
          ? 'A'
          : 'B'
        : null
    const hi = props.highlightOrders.includes(c.recorded_order)
    const tube = new THREE.TubeGeometry(curve, 24, hi ? 0.03 : 0.02, 6, false)
    const mat = new THREE.MeshStandardMaterial({
      color: colorFor(c.color_pattern, block),
      roughness: 0.85,
      emissive: hi ? new THREE.Color('#c2410c') : new THREE.Color(0x000000),
      emissiveIntensity: hi ? 0.25 : 0,
    })
    cordGroup.add(new THREE.Mesh(tube, mat))

    // value bead
    if (c.value_status === 'available' && c.total_value != null) {
      const p = curve.getPoint(0.22)
      const bead = new THREE.Mesh(
        new THREE.SphereGeometry(0.028, 10, 10),
        new THREE.MeshStandardMaterial({ color: '#ebdbb2', roughness: 0.55 }),
      )
      bead.position.copy(p)
      cordGroup.add(bead)
    }

    // subsidiaries
    const subs = props.cords.filter(
      (s) => s.okr_level === 2 && s.parent_cord_id === c.cord_id,
    )
    subs.forEach((s, si) => {
      const attach = curve.getPoint(0.45 + si * 0.08)
      const subCurve = new THREE.CatmullRomCurve3([
        attach,
        new THREE.Vector3(attach.x + 0.08, attach.y - 0.12, attach.z + 0.04),
        new THREE.Vector3(attach.x + 0.12, attach.y - 0.22, attach.z + 0.06),
      ])
      const subTube = new THREE.TubeGeometry(subCurve, 12, 0.012, 5, false)
      cordGroup.add(
        new THREE.Mesh(
          subTube,
          new THREE.MeshStandardMaterial({
            color: colorFor(s.color_pattern, null),
            roughness: 0.85,
          }),
        ),
      )
    })
  })

  scene.add(cordGroup)

  const midY = n ? -sumLen / n / 2 : -0.5
  if (camera && controls) {
    const camZ = Math.max(4, width * 0.95 + 2)
    camera.position.set(0.6, midY + 0.4, camZ)
    controls.target.set(0, midY, 0)
    controls.update()
  }
}

function init() {
  if (!host.value) return
  const w = host.value.clientWidth || 640
  const h = 420

  scene = new THREE.Scene()
  scene.background = new THREE.Color('#1c1917')

  camera = new THREE.PerspectiveCamera(45, w / h, 0.1, 200)
  camera.position.set(0, -0.5, 6)

  renderer = new THREE.WebGLRenderer({ antialias: true })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  renderer.setSize(w, h)
  host.value.appendChild(renderer.domElement)

  scene.add(new THREE.AmbientLight(0xffffff, 0.55))
  const dir = new THREE.DirectionalLight(0xffffff, 1.1)
  dir.position.set(3, 4, 5)
  scene.add(dir)

  controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true

  rebuild()

  const animate = () => {
    frameId = requestAnimationFrame(animate)
    controls.update()
    renderer.render(scene, camera)
  }
  animate()

  window.addEventListener('resize', onResize)
}

function onResize() {
  if (!host.value || !renderer || !camera) return
  const w = host.value.clientWidth || 640
  const h = 420
  camera.aspect = w / h
  camera.updateProjectionMatrix()
  renderer.setSize(w, h)
}

function dispose() {
  window.removeEventListener('resize', onResize)
  if (frameId) cancelAnimationFrame(frameId)
  if (controls) controls.dispose()
  if (renderer) {
    renderer.dispose()
    if (renderer.domElement?.parentNode) {
      renderer.domElement.parentNode.removeChild(renderer.domElement)
    }
  }
  renderer = scene = camera = controls = null
}

onMounted(init)
onBeforeUnmount(dispose)

watch(
  () => [props.cords, props.partition, props.highlightOrders],
  () => rebuild(),
  { deep: true },
)
</script>

<template>
  <div
    ref="host"
    class="h-[420px] w-full overflow-hidden rounded-lg border bg-stone-900"
  />
</template>
