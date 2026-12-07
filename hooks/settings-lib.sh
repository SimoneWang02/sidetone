# Rewriting a JSON settings file (sourced by install.sh, uninstall.sh and bin/sidetone).

# Copies file $1 beside itself as a backup and prints the copy's name. A second one in the same
# second gets a name of its own (install.sh --mode-events makes two).
settings_backup() {
  local backup; backup=$1.bak-sidetone-$(date +%Y%m%d-%H%M%S)
  while [ -e "$backup" ]; do backup=$backup+; done
  cp -p "$1" "$backup" && printf '%s\n' "$backup"
}

# Puts stdin, which must be JSON, in the place of file $1, in one move. The file keeps its
# permissions (it may hold keys), and a link to it (from a dotfiles folder) stays a link.
# One that may not be written (read-only) is left as it is, and nothing half-done beside it.
settings_write() {
  local file; file=$(readlink -f "$1") || return 1
  cp -p "$file" "$file.tmp" && cat > "$file.tmp" && jq -e . "$file.tmp" >/dev/null && mv "$file.tmp" "$file" && return 0
  rm -f "$file.tmp"
  return 1
}
