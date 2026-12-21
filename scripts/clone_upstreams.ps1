# Third-party code is cloned separately, not bundled into TacticTwin.
# SkillCorner tracking files use Git LFS and can be large.
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force -Path 'upstream' | Out-Null
if (-not (Test-Path 'upstream/sn-gamestate')) {
  git clone --filter=blob:none https://github.com/SoccerNet/sn-gamestate.git upstream/sn-gamestate
}
if (-not (Test-Path 'upstream/the-invisible-game')) {
  git clone --filter=blob:none https://github.com/co-rtex/the-invisible-game.git upstream/the-invisible-game
}
if (-not (Test-Path 'upstream/opendata')) {
  git -c filter.lfs.smudge= -c filter.lfs.required=false clone --filter=blob:none https://github.com/SkillCorner/opendata.git upstream/opendata
}
Write-Host 'Upstream clones available under upstream/. They need separate setups.'
Write-Host 'To fetch SkillCorner tracked match files: cd upstream/opendata; git lfs install; git lfs pull --include="data/matches/<ID>/*"'
Write-Host 'SoccerNet is GPL-3.0 and requires its own environment. Do not merge code blindly.'
