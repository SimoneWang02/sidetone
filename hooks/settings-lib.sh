# Rewriting a JSON settings file (sourced by install.sh, uninstall.sh and bin/sidetone).

# Puts stdin, which must be JSON, in the place of file $1, in one move. The file keeps its
# permissions (it may hold keys), and a link to it (from a dotfiles folder) stays a link.
settings_write() {
  local file; file=$(readlink -f "$1") || return 1
  cp -p "$file" "$file.tmp" && cat > "$file.tmp" && jq -e . "$file.tmp" >/dev/null && mv "$file.tmp" "$file"
}
