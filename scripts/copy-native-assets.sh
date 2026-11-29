#!/bin/sh
# Build/install tooling: publish a copied snapshot, preserving binary bytes.
set -eu
source_dir=$1
destination=$2
prefix=$3
includes=${4:-}
sh "$(dirname "$0")/make-install-dirs.sh" "$(dirname "$destination")"
if [ -z "$source_dir" ]; then
    # Only this product's managed snapshot is removed when assets are disabled.
    rm -rf "$destination"
    exit 0
fi
staging=$destination.new
previous=$destination.old
rm -rf "$staging"
mkdir -p "$staging"
if [ -n "$includes" ]; then
    source_dir=$(realpath "$source_dir")
    # These are checked relative path words, not shell patterns or commands.
    set -f
    for entry in $includes; do
        selected=$(realpath "$source_dir/$entry")
        case "$selected" in
            "$source_dir"/*) ;;
            *) echo "asset $entry must exist inside the assets directory" >&2; exit 1 ;;
        esac
        mkdir -p "$staging/$(dirname "$entry")"
        cp -R "$source_dir/$entry" "$staging/$entry"
    done
else
    cp -R "$source_dir/." "$staging/"
fi
printf '%s' "$prefix" > "$staging/.kryon-prefix"
# Assets are data, including the prefix marker. Source modes and caller umask
# must not make a shared/system installation unreadable to its users.
find "$staging" -type d -exec chmod 755 {} +
find "$staging" -type f -exec chmod 644 {} +
rm -rf "$previous"
if [ -e "$destination" ]; then mv "$destination" "$previous"; fi
if ! mv "$staging" "$destination"; then
    if [ -e "$previous" ]; then mv "$previous" "$destination"; fi
    exit 1
fi
rm -rf "$previous"
