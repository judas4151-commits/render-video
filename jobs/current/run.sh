#!/usr/bin/env bash
set -euo pipefail
# Job: stickman B1 "Menguap itu menular?" versi VO — render asli pertama di GitHub
# (reproduksi tes lokal 2026-12-30, pipeline directing-stickman-videos Code Engine B1)
JOB="$PWD/jobs/current"
WORK="$PWD/work"
mkdir -p "$WORK" out
cp "$JOB/project.json" "$JOB/naskah.txt" "$JOB/vo-gen.py" "$JOB/build-vo-project.py" "$WORK/"
cd "$WORK"

echo "== clone skill (sparse) =="
git clone --depth 1 --filter=blob:none --sparse https://github.com/doorlessai/stickman-video-director skill
cd skill
git sparse-checkout set scripts assets/b1 assets/b-audio-library assets/fonts examples/b1
ls
cd ..
# package.json ada di root repo skill; kalau tidak ikut sparse, ambil manual
[ -f skill/package.json ] || curl -sL https://raw.githubusercontent.com/doorlessai/stickman-video-director/main/package.json -o skill/package.json
[ -f skill/package-lock.json ] || curl -sL https://raw.githubusercontent.com/doorlessai/stickman-video-director/main/package-lock.json -o skill/package-lock.json
cd skill && npm ci --ignore-scripts=false && cd ..

echo "== generate VO Edge-TTS =="
python3 vo-gen.py
ffmpeg -y -v error -i vo-ardi.mp3 -af "adelay=250|250,apad=whole_dur=17.2" -ar 48000 vo-ardi-padded.wav

echo "== build project =="
python3 build-vo-project.py
SKILL="$WORK/skill"
sed -i "s|/home/hatch/workspace/custom-skills/directing_stickman_videos|$SKILL|g" project-vo.json

echo "== validate + render =="
node skill/scripts/autopilot.mjs validate project-vo.json || true
node skill/scripts/autopilot.mjs render project-vo.json --replace
find . -name "film.mp4" -not -path "./skill/*"
FILM="$(find . -name film.mp4 -not -path './skill/*' | head -1)"
cp "$FILM" ../out/tes-b1-menguap-menular-vo-github.mp4
ffprobe -v error -show_entries format=duration,size -of default=noprint_wrappers=1 ../out/tes-b1-menguap-menular-vo-github.mp4
