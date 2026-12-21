import { $, local, button, api, toast } from './common.mjs'
import { calibrate } from './calibrate.mjs'
export function videoPanel(open) {
  calibrate()
  $('mapFile').onchange = () => ($('confirm').checked = false)
  $('footage').onerror = () =>
    toast('Your browser cannot preview this codec. The local analyzer can still try it.')
  let selected = null,
    preview = null,
    poll = null,
    visited = false,
    busy = false
  function pick(file) {
    if (!file || busy) return
    if (!/\.(mp4|m4v|avi|mov|mkv)$/i.test(file.name) || file.size > 600 * 1024 * 1024 || file.size === 0)
      return toast('Choose a supported clip up to 600 MB.')
    selected = file
    $('mapFile').value = ''
    $('confirm').checked = false
    $('mark').disabled = false
    if (preview) URL.revokeObjectURL(preview)
    preview = URL.createObjectURL(file)
    $('footage').src = preview
    $('drop').hidden = true
    $('preview').hidden = false
    $('fileName').textContent = file.name
    $('send').disabled = local
    $('status').hidden = $('artifacts').hidden = true
    $('processed').pause()
  }
  $('videoFile').onchange = (e) => {
    pick(e.target.files[0])
    e.target.value = ''
  }
  $('change').onclick = () => $('videoFile').click()
  $('drop').ondragover = (e) => {
    e.preventDefault()
    $('drop').classList.add('over')
  }
  $('drop').ondragleave = () => $('drop').classList.remove('over')
  $('drop').ondrop = (e) => {
    e.preventDefault()
    $('drop').classList.remove('over')
    pick(e.dataTransfer.files[0])
  }
  function lock(state) {
    busy = state
    for (let id of [
      'change',
      'videoFile',
      'device',
      'profile',
      'model',
      'frames',
      'mapFile',
      'confirm',
      'direction',
      'team',
    ])
      $(id).disabled = state
    $('send').disabled = state || !selected || local
    $('mark').disabled = state || !selected
  }
  function show(stage, note, ratio = 0) {
    $('status').hidden = false
    $('stage').textContent = stage
    $('pct').textContent = Math.round(100 * ratio) + '%'
    $('progress').value = ratio
    $('statusText').textContent = note || ''
  }
  function error(e) {
    show('Analysis paused', e.message)
    lock(false)
  }
  function render(job) {
    clearTimeout(poll)
    $('artifacts').hidden = true
    show(job.stage, job.error || job.processed + ' of ' + job.total + ' frames', job.progress)
    if (job.status === 'complete') {
      lock(false)
      const r = job.result,
        s = r.summary
      $('footage').pause()
      $('preview').hidden = true
      $('drop').hidden = false
      selected = null
      $('send').disabled = true
      $('mark').disabled = true
      $('statusText').textContent =
        s.frames + ' frames · ' + s.effective_fps + ' FPS · ' + s.processing_wall_s + ' seconds'
      $('artifacts').hidden = false
      $('processed').src = r.video_url
      $('downloads').replaceChildren()
      for (const [type, url] of [
        ['Video', r.video_url],
        ['Tracks CSV', r.csv_url],
        ['Tracking JSONL', r.states_url],
      ])
        if (url) {
          const a = document.createElement('a')
          a.href = url
          a.className = 'ghost compact'
          a.download = type === 'Video' ? 'annotated.mp4' : ''
          a.textContent = type
          $('downloads').append(a)
        }
      if (r.dataset_id)
        $('downloads').append(button('Open in Film Room', () => open(r.dataset_id), 'primary compact'))
      $('warnings').textContent = r.warnings.join(' ')
      recent()
      if (!$('analyze').hidden) $('status').scrollIntoView({ block: 'start' })
    } else if (job.status === 'error') {
      lock(false)
      recent()
    } else {
      lock(true)
      poll = setTimeout(
        () =>
          api('/api/jobs/' + job.id)
            .then(render)
            .catch(error),
        850,
      )
    }
  }
  async function recent() {
    try {
      const { jobs } = await api('/api/jobs')
      $('past').hidden = !jobs.length
      $('jobs').replaceChildren(
        ...jobs.map((job) =>
          button(
            new Date(job.created_at * 1000).toLocaleString() + ' · ' + job.model + ' · ' + job.status,
            async () => {
              if (busy) return toast('Wait for the current analysis to finish.')
              try {
                render(await api('/api/jobs/' + job.id))
                $('status').scrollIntoView({ block: 'center' })
              } catch (e) {
                error(e)
              }
            },
          ),
        ),
      )
    } catch (e) {
      toast(e.message)
    }
  }
  $('send').onclick = async () => {
    if (busy || !selected || local) return
    if (!$('frames').reportValidity() || !$('frames').value) return toast('Select 1 to 30,000 frames.')
    const map = $('mapFile').files[0]
    if (map && (!$('confirm').checked || map.size > 50000))
      return toast('Check the mapping and use a JSON file under 50 KB.')
    $('artifacts').hidden = true
    $('processed').pause()
    $('footage').pause()
    lock(true)
    show('Opening clip', 'Sending to the local analyzer…')
    try {
      const data = new FormData()
      data.append('file', selected)
      for (const key of ['model', 'device', 'profile']) data.append(key, $(key).value)
      data.append('max_frames', $('frames').value)
      data.append('confidence', 0.2)
      data.append('home_attacks', $('direction').value)
      data.append('team0', $('team').value)
      if (map) data.append('calibration_json', await map.text())
      render(await api('/api/videos/analyze', { method: 'POST', body: data }))
    } catch (e) {
      error(e)
    }
  }
  return {
    visit() {
      if (local) {
        $('deviceNote').textContent =
          'This standalone edition previews clips and plays tracking data. Start the included Python app for YOLO video analysis.'
        lock(false)
        $('send').textContent = 'Requires local server'
        return
      }
      recent()
      if (!visited)
        api('/api/hardware')
          .then(
            (h) =>
              ($('deviceNote').textContent = h.cuda
                ? h.gpu + ' · CUDA enabled'
                : 'CPU ready. Start with a short clip.'),
          )
          .catch((e) => toast(e.message))
      visited = true
    },
  }
}
