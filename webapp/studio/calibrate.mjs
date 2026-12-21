import { $, toast } from './common.mjs'

// Four landmarks in clockwise screen order. Positive y is the far sideline.
// All coordinates refer to the same paused frame in the original video size.
export function calibrate() {
  const dialog = $('calibrate'),
    video = $('footage'),
    canvas = $('calFrame'),
    ctx = canvas.getContext('2d')
  const anchors = {
    field: [
      [-52.5, 34],
      [52.5, 34],
      [52.5, -34],
      [-52.5, -34],
    ],
    left: [
      [-52.5, 20.16],
      [-36, 20.16],
      [-36, -20.16],
      [-52.5, -20.16],
    ],
    right: [
      [36, 20.16],
      [52.5, 20.16],
      [52.5, -20.16],
      [36, -20.16],
    ],
  }
  const names = ['far left', 'far right', 'near right', 'near left']
  let points = []
  function draw() {
    ctx.drawImage(video, 0, 0)
    const r = Math.max(7, canvas.width / 80)
    ctx.lineWidth = r * 0.25
    ctx.strokeStyle = '#ffdf55'
    ctx.beginPath()
    points.forEach((p) => ctx.lineTo(...p))
    if (points.length === 4) ctx.closePath()
    ctx.stroke()
    points.forEach(([x, y], i) => {
      ctx.beginPath()
      ctx.arc(x, y, r, 0, 2 * Math.PI)
      ctx.fillStyle = '#ffdf55'
      ctx.fill()
      ctx.fillStyle = '#101018'
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.font = 'bold ' + r + 'px sans-serif'
      ctx.fillText(i + 1, x, y)
    })
    const convex =
      points.length === 4 &&
      points.every(([x, y], i) => {
        const [a, b] = points[(i + 1) % 4],
          [c, d] = points[(i + 2) % 4]
        return (a - x) * (d - b) - (b - y) * (c - a) > 0
      })
    $('applyMap').disabled = !convex
    $('pointHelp').textContent =
      points.length < 4
        ? 'Select the ' + names[points.length] + ' corner of the marked area.'
        : convex
          ? 'Check all four corners before applying.'
          : 'Check the order. Use four distinct corners clockwise from the far left.'
  }
  $('mark').onclick = () => {
    if (!video.videoWidth || video.readyState < 2)
      return toast('Load a browser-playable clip or use a landmark file.')
    video.pause()
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    points = []
    draw()
    dialog.showModal()
  }
  $('zone').onchange = () => {
    points = []
    draw()
  }
  $('undoPoint').onclick = () => {
    points.pop()
    draw()
  }
  canvas.onclick = (e) => {
    if (points.length === 4) return
    const box = canvas.getBoundingClientRect()
    points.push([
      Math.min(canvas.width - 1, Math.round(((e.clientX - box.left) / box.width) * canvas.width)),
      Math.min(canvas.height - 1, Math.round(((e.clientY - box.top) / box.height) * canvas.height)),
    ])
    draw()
  }
  $('applyMap').onclick = () => {
    const data = { image_points: points, pitch_points_m: anchors[$('zone').value] }
    const bundle = new DataTransfer()
    bundle.items.add(
      new File([JSON.stringify(data)], 'pitch-' + $('zone').value + '.json', {
        type: 'application/json',
      }),
    )
    $('mapFile').files = bundle.files
    $('confirm').checked = false
    dialog.close()
    toast('Four landmarks added. Check team mapping before analysis.')
  }
}
