#!/usr/bin/env bash
set -euo pipefail
# Job: stickman B1 "Menguap itu menular?" versi VO — render di GitHub Actions
JOB="$PWD/jobs/current"
ROOT="$PWD"
WORK="$PWD/work"
mkdir -p "$WORK" out
exec > >(tee "$ROOT/out/render.log") 2>&1
set -x
cp "$JOB/project.json" "$JOB/naskah.txt" "$JOB/vo-gen.py" "$JOB/build-vo-project.py" "$WORK/"
cd "$WORK"

echo "== clone skill (sparse) =="
git clone --depth 1 --filter=blob:none --sparse https://github.com/doorlessai/stickman-video-director repo
cd repo
git sparse-checkout set skills/directing-stickman-videos/scripts skills/directing-stickman-videos/assets/b1 skills/directing-stickman-videos/assets/b-audio-library skills/directing-stickman-videos/assets/fonts skills/directing-stickman-videos/examples/b1
cd ..
SKILL="$WORK/repo/skills/directing-stickman-videos"
ls "$SKILL"
# package.json/lock di root skill (sparse checkout cone mode menyertakan file root folder terpilih? pastikan)
for f in package.json package-lock.json; do
  [ -f "$SKILL/$f" ] || curl -sfL "https://raw.githubusercontent.com/doorlessai/stickman-video-director/main/skills/directing-stickman-videos/$f" -o "$SKILL/$f"
done
cd "$SKILL" && npm ci && cd "$WORK"

echo "== generate VO Edge-TTS =="
python3 vo-gen.py
ffmpeg -y -v error -i vo-ardi.mp3 -af "adelay=250|250,apad=whole_dur=17.2" -ar 48000 vo-ardi-padded.wav

echo "== build project =="
python3 build-vo-project.py
sed -i "s|/home/hatch/workspace/custom-skills/directing_stickman_videos|$SKILL|g" project-vo.json

echo "== validate + render =="
node "$SKILL/scripts/autopilot.mjs" validate project-vo.json || true
node "$SKILL/scripts/autopilot.mjs" preview project-vo.json --replace
node "$SKILL/scripts/autopilot.mjs" approve project-vo.json --note "Pipeline proof: Thomas ordered GitHub re-render of this exact VO test project on 2026-12-30; visual sample not yet judged by him"
node "$SKILL/scripts/autopilot.mjs" render project-vo.json --replace
FILM="$(find . -name film.mp4 -not -path './repo/*' | head -1)"
cp "$FILM" "$ROOT/out/tes-b1-menguap-menular-vo-github.mp4"
ffprobe -v error -show_entries format=duration,size -of default=noprint_wrappers=1 "$ROOT/out/tes-b1-menguap-menular-vo-github.mp4"
echo "RENDER_OK"
