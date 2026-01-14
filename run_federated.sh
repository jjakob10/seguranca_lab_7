#!/usr/bin/env bash
set -euo pipefail

# Usage: ./run_federated.sh <num_clients>
# Starts the FL server and N clients (cid 0..N-1) in separate terminals.

WORKDIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

usage() {
  echo "Usage: $0 <num_clients>" >&2
  exit 1
}

if [[ $# -lt 1 ]]; then
  usage
fi

NUM_CLIENTS="$1"
if ! [[ "$NUM_CLIENTS" =~ ^[0-9]+$ ]] || [[ "$NUM_CLIENTS" -le 0 ]]; then
  echo "Error: <num_clients> must be a positive integer" >&2
  exit 1
fi

# If a local venv exists, activate it for each spawned terminal
ACTIVATE_CMD=""
if [[ -f "$WORKDIR/.venv/bin/activate" ]]; then
  ACTIVATE_CMD="source \"$WORKDIR/.venv/bin/activate\" && "
elif [[ -f "$WORKDIR/.env/bin/activate" ]]; then
  # Fallback support
  ACTIVATE_CMD="source \"$WORKDIR/.env/bin/activate\" && "
fi

spawn_in_terminal() {
  local title="$1"
  local keep_open="$2"
  shift 2
  local cmd="$*"

  local final_cmd
  if [[ "$keep_open" == "true" ]]; then
    final_cmd="$cmd; exec bash"
  else
    final_cmd="$cmd"
  fi

  if command -v gnome-terminal >/dev/null 2>&1; then
    gnome-terminal --title="$title" -- bash -lc "$final_cmd" &
  elif command -v konsole >/dev/null 2>&1; then
    konsole -p tabtitle="$title" -e bash -lc "$final_cmd" &
  elif command -v xfce4-terminal >/dev/null 2>&1; then
    xfce4-terminal --title="$title" --command="bash -lc '$final_cmd'" &
  elif command -v mate-terminal >/dev/null 2>&1; then
    mate-terminal --title="$title" -- bash -lc "$final_cmd" &
  elif command -v lxterminal >/dev/null 2>&1; then
    lxterminal --title="$title" -e bash -lc "$final_cmd" &
  elif command -v alacritty >/dev/null 2>&1; then
    alacritty -t "$title" -e bash -lc "$final_cmd" &
  elif command -v xterm >/dev/null 2>&1; then
    xterm -T "$title" -e bash -lc "$final_cmd" &
  else
    echo "Error: No supported terminal emulator found (gnome-terminal/konsole/xfce4-terminal/mate-terminal/lxterminal/alacritty/xterm)." >&2
    exit 1
  fi
}

# Start server first (keep terminal open)
SERVER_CMD="cd \"$WORKDIR\"; ${ACTIVATE_CMD}python server.py"
spawn_in_terminal "FL Server" "true" "$SERVER_CMD"

# Give the server a moment to bind
sleep 2

# Start clients cid = 0..N-1 (close terminal after execution)
for (( cid=0; cid<NUM_CLIENTS; cid++ )); do
  CLIENT_CMD="cd \"$WORKDIR\"; ${ACTIVATE_CMD}python client.py --cid ${cid}"
  spawn_in_terminal "FL Client ${cid}" "false" "$CLIENT_CMD"
  sleep 0.2
done

echo "Launched server and ${NUM_CLIENTS} clients in separate terminals."