#!/usr/bin/env bash
# 새 클라우드 세션에서 한 번 실행: 편집에 필요한 도구 설치
set -e
apt-get install -y -q fonts-noto-cjk fonts-noto-cjk-extra libegl1 libgles2 libgl1 >/dev/null 2>&1 \
  || (apt-get update -q >/dev/null && apt-get install -y -q fonts-noto-cjk fonts-noto-cjk-extra libegl1 libgles2 libgl1 >/dev/null)
pip install -q faster-whisper gdown fonttools brotli scipy opencv-contrib-python-headless mediapipe
# 자세 추적 모델 (MediaPipe Pose Landmarker)
mkdir -p models
[ -f models/pose.task ] || curl -s -o models/pose.task \
  https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task
echo "setup done"
