#!/bin/sh
set -eu

force=0
if [ "${1-}" = "--force" ]; then
  force=1
  shift
fi
if [ "$#" -ne 1 ]; then
  echo "Usage: sh scripts/init-workspace.sh [--force] TARGET" >&2
  exit 2
fi

target=$1
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH= cd -- "$script_dir/.." && pwd)
workbench=$target/.workbench

manifest='START-HERE.md|START-HERE.md
POLICY.md|POLICY.md
WORKSPACE-LAYOUT.md|WORKSPACE-LAYOUT.md
MODEL-ROUTING.md|MODEL-ROUTING.md
MEMORY-PROTOCOL.md|MEMORY-PROTOCOL.md
SECURITY.md|SECURITY.md
templates/AGENTS.md|AGENTS.md
templates/PROJECT-PLAN.md|plans/PROJECT-PLAN.md
templates/TASK-CARD.md|tasks/TASK-CARD.md
templates/ACCEPTANCE.md|acceptance/ACCEPTANCE.md
templates/MEMORY.md|memory/MEMORY.md
templates/LOG.md|memory/LOG.md
templates/MEMORY-INDEX.md|memory/INDEX.md
templates/PROJECT-MEMORY.md|memory/projects/PROJECT.md
templates/RUNTIME-TRUTH.md|runtime/RUNTIME-TRUTH.md
templates/ENV.example|ENV.example
templates/GITIGNORE.snippet|GITIGNORE.snippet'

managed_paths=".workbench
.workbench/plans
.workbench/tasks
.workbench/acceptance
.workbench/memory
.workbench/memory/projects
.workbench/evidence
.workbench/runtime"
old_ifs=$IFS
IFS='
'
for relative in $managed_paths; do
  if [ -L "$target/$relative" ]; then
    echo "Refusing to write through a symlink: $target/$relative" >&2
    exit 1
  fi
done
for item in $manifest; do
  destination=${item#*|}
  if [ -L "$workbench/$destination" ]; then
    echo "Refusing to write through a symlink: $workbench/$destination" >&2
    exit 1
  fi
done
IFS=$old_ifs

if [ "$force" -eq 0 ]; then
  collisions=''
  old_ifs=$IFS
  IFS='
'
  for item in $manifest; do
    destination=${item#*|}
    if [ -e "$workbench/$destination" ]; then
      collisions="$collisions
  $workbench/$destination"
    fi
  done
  IFS=$old_ifs
  if [ -n "$collisions" ]; then
    echo "Refusing to overwrite existing workspace files. Re-run with --force only after review:$collisions" >&2
    exit 1
  fi
fi

mkdir -p "$workbench/plans" "$workbench/tasks" "$workbench/acceptance" \
  "$workbench/memory/projects" "$workbench/evidence" "$workbench/runtime"
old_ifs=$IFS
IFS='
'
for item in $manifest; do
  source=${item%%|*}
  destination=${item#*|}
  if [ "$force" -eq 1 ]; then
    cp -f "$root/$source" "$workbench/$destination"
  else
    cp "$root/$source" "$workbench/$destination"
  fi
done
IFS=$old_ifs

echo "Initialized portable workspace layer at: $workbench"
