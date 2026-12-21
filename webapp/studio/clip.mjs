import { $, toast } from './common.mjs'
// Capture only our two pitch canvases. No microphone, desktop or footage access.
export async function saveClip(pitch, description) {
  const { ink, canvas, w, h, sim, pin } = pitch
  const mime = ['video/webm;codecs=vp8', 'video/webm', 'video/mp4'].find((type) =>
    window.MediaRecorder?.isTypeSupported(type),
  )
  if (!mime || !ink.captureStream)
    return toast(
      'Video export needs a browser with canvas recording. Use Export play to save the simulation instead.',
    )
  const duration = Math.max(sim.duration, pin?.duration || 0)
  const frame = document.createElement('canvas')
  const g = frame.getContext('2d')
  const scale = Math.min(2, 1440 / w)
  frame.width = 2 * Math.round((w * scale) / 2)
  const height = 2 * Math.round((h * scale) / 2)
  frame.height = height + 120
  const stream = frame.captureStream(30)
  const dialog = $('recording')
  let recorder,
    aborted = false
  const cancel = () => {
    aborted = true
  }
  const paint = (t) => {
    pitch.draw(t)
    g.fillStyle = '#0c0e12'
    g.fillRect(0, 0, frame.width, frame.height)
    if (!canvas.hidden) g.drawImage(canvas, 0, 56, frame.width, height)
    g.drawImage(ink, 0, 56, frame.width, height)
    g.font = '24px Anton, sans-serif'
    g.fillStyle = '#ff4235'
    g.fillText('TACTICTWIN', 18, 37)
    g.fillStyle = '#f4f6fb'
    g.font = 'bold 18px Manrope, sans-serif'
    g.fillText(description, 156, 36, frame.width - 313)
    g.fillText('SIMULATION', frame.width - 134, 36)
    g.fillStyle = '#ff4235'
    g.fillRect(0, height + 55, (frame.width * t) / duration, 3)
    const label = (s, prefix) =>
      prefix +
      '#' +
      s.config.target +
      '  /  ' +
      s.config.pace +
      ' m/s' +
      (t >= s.duration ? '  /  ' + s.result : '')
    const width = frame.width / (pin ? 2 : 1)
    if (pin) {
      g.fillStyle = '#ffcf66'
      g.fillText(label(pin, 'A    '), 18, height + 95, width - 36)
    }
    g.fillStyle = 'white'
    g.fillText(label(sim, pin ? 'B    ' : ''), frame.width - width + 18, height + 95, width - 36)
  }
  try {
    dialog.showModal()
    dialog.oncancel = cancel
    $('stopCapture').onclick = cancel
    const parts = []
    recorder = new MediaRecorder(stream, { mimeType: mime, videoBitsPerSecond: 5800000 })
    recorder.ondataavailable = (e) => {
      if (e.data.size) parts.push(e.data)
    }
    const ending = new Promise((resolve) => {
      recorder.onstop = resolve
      recorder.onerror = () => {
        aborted = true
        resolve()
      }
    })
    recorder.start()
    paint(0)
    const start = performance.now()
    while (!aborted) {
      await new Promise((r) => requestAnimationFrame(r))
      if (document.hidden || pitch.w !== w || pitch.h !== h || pitch.sim !== sim) {
        aborted = true
        break
      }
      const t = ((performance.now() - start) / 1000 - 0.5) / 2
      paint(Math.max(0, Math.min(t, duration)))
      $('clipProgress').value = Math.min(1, Math.max(0, t / duration))
      if (t > duration + 0.55) break
    }
    if (recorder.state !== 'inactive') recorder.stop()
    await ending
    if (aborted || !parts.length) return toast('Recording stopped.')
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob(parts, { type: mime }))
    link.download = 'TacticTwin-replay.' + (mime.includes('mp4') ? 'mp4' : 'webm')
    link.click()
    setTimeout(() => URL.revokeObjectURL(link.href), 5000)
  } catch (e) {
    toast('Recording unavailable. You can still export this play as JSON.')
  } finally {
    dialog.close()
    stream.getTracks().forEach((t) => t.stop())
    $('clipProgress').value = 0
  }
}
