#!/bin/bash
# F2G-Pose 인식기 기동(멱등, 12.09 사용자 "f2g도 연결 미리 해두기") — FP++ 대신 고를 때(미션 생성기 S2R_PERCEPTION_BACKEND=f2g).
# usage: f2g_up.sh [--extrinsics <yaml>] [F2G ros_node 인자…]   예: f2g_up.sh --extrinsics config/global_camera_extrinsics_arm4090_live.yaml
# docker 가 아니라 F2G 저장소의 setup/run_ros_node.sh(F2G_HOME, 기본 ~/vision/F2G-Pose)를 띄운다. 기본 color 모드 · mesh 규약 →
# /f2g/<물체>/live_pose(FP++ live_pose 와 같은 규약, object_pose_node --input-ns /f2g). 카메라(camera_up.sh)가 떠 있어야 한다.
# 외부 파라미터는 scene · focus 모드에서만 쓴다(color 는 무시) — FP++ 와 같은 미션 파일을 넘긴다. 상대 경로는 sim2real 기준.
# 내릴 때는 f2g_down.sh — 이 스크립트가 남긴 PID 파일의 프로세스만 끈다(패턴 kill 안 함).
source "$(dirname "$0")/common.sh"
F2G_HOME="${F2G_HOME:-$HOME/vision/F2G-Pose}"
RUN="$F2G_HOME/setup/run_ros_node.sh"
[ -f "$RUN" ] || { echo "F2G 가 없다: $RUN (F2G_HOME 확인)" >&2; exit 1; }
OLDPID=$(latest_pidfile f2g.pid)
if [ -f "$OLDPID" ] && kill -0 "$(cat "$OLDPID")" 2>/dev/null && tr '\0' ' ' <"/proc/$(cat "$OLDPID")/cmdline" | grep -q "f2g_vision.ros_node"; then
  echo "f2g already up (pid $(cat "$OLDPID"))"; exit 0; fi
PIDFILE="$LOGDIR/f2g.pid"
cd "$SIM2REAL"
ARGS=()
while [ $# -gt 0 ]; do
  if [ "$1" = --extrinsics ]; then ARGS+=(--extrinsics "$(realpath "${2:?--extrinsics 값}")"); shift 2
  else ARGS+=("$1"); shift; fi
done
# run_ros_node.sh 가 exec 로 python 이 된다 — $! 가 곧 노드 PID. S2R_COMMON 으로 이 저장소의 도메인 · DDS 설정을 쓴다
S2R_COMMON="$SIM2REAL/scripts/vision/common.sh" setsid bash "$RUN" "${ARGS[@]}" </dev/null >"$LOGDIR/f2g.log" 2>&1 &
echo $! >"$PIDFILE"
# 모델 로드가 길다 — 노드가 살아 있고 시작 로그가 찍힐 때까지(최대 120 s)
for _ in $(seq 1 120); do
  kill -0 "$(cat "$PIDFILE")" 2>/dev/null || { tail -20 "$LOGDIR/f2g.log" >&2; rm -f "$PIDFILE"; exit 1; }
  if grep -q "F2G .*mode\|F2G live pose" "$LOGDIR/f2g.log"; then echo "f2g up (pid $(cat "$PIDFILE"))"; exit 0; fi
  sleep 1
done
echo "F2G 시작 로그가 120 s 안에 안 나왔다 (see $LOGDIR/f2g.log) — 노드는 떠 있다(pid $(cat "$PIDFILE"))" >&2; exit 1
