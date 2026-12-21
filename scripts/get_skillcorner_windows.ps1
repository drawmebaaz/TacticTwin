$ErrorActionPreference = "Stop"
Write-Host 'SkillCorner Open Data: download with Git and Git LFS. The data is NOT bundled.'
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Install Git for Windows first.' }
if (-not (Get-Command git-lfs -ErrorAction SilentlyContinue)) { throw 'Install Git LFS first (git-lfs.github.com). Try git lfs version.' }
New-Item -ItemType Directory -Force upstream | Out-Null
git lfs install
if (-not (Test-Path upstream/opendata/.git)) {
    git clone https://github.com/SkillCorner/opendata.git upstream/opendata
    if ($LASTEXITCODE -ne 0) { throw 'git clone failed' }
}
Push-Location upstream/opendata
try {
    git lfs pull
    if ($LASTEXITCODE -ne 0) { throw 'git lfs pull failed' }
    git rev-parse HEAD
} finally { Pop-Location }
Write-Host 'Data checkout created under upstream/opendata. Record the Git commit in your research report.'
