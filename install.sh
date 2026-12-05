#!/usr/bin/env bash
# Install these skills into ~/.claude/skills and put scan-untrusted on PATH.
#
#   install.sh           copy (cloud setup scripts, one-off installs)
#   install.sh --link    symlink to this clone (a local clone you edit and pull)
#
# A skill folder already there that is not a link to this clone is moved to
# ~/.claude/skills-backup/<time>/ first, outside the folder Claude reads.
set -euo pipefail

src=$(cd "$(dirname "$0")" && pwd)
mode=copy
case "${1:-}" in
  --link) mode=link ;;
  "") ;;
  *) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 1 ;;
esac

dest=${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}
backup=$HOME/.claude/skills-backup/$(date +%Y%m%dT%H%M%S)-$$
mkdir -p "$dest"

for dir in "$src"/skills/*/; do
  name=$(basename "$dir")
  target=$dest/$name
  if [ -L "$target" ]; then
    rm -f "$target"
  elif [ -e "$target" ]; then
    mkdir -p "$backup"
    mv "$target" "$backup/"
    echo "moved old $name to $backup/"
  fi
  if [ "$mode" = link ]; then
    ln -s "${dir%/}" "$target"
  else
    cp -R "${dir%/}" "$target"
  fi
  echo "$mode $name -> $target"
done

bin_dir=$HOME/.local/bin
[ -w /usr/local/bin ] && bin_dir=/usr/local/bin
mkdir -p "$bin_dir"
if [ "$mode" = link ]; then
  ln -sf "$src/skills/scan-untrusted/bin/scan-untrusted" "$bin_dir/scan-untrusted"
else
  install -m 755 "$src/skills/scan-untrusted/bin/scan-untrusted" "$bin_dir/scan-untrusted"
fi
echo "$mode scan-untrusted -> $bin_dir/scan-untrusted"
