#!/bin/sh
# Build the impeccable engine from this vendored source and install it at
# ~/.impeccable/bin/impeccable: the skill launcher finds it there, and other
# skills (screen-creator's detect pass) call it by that fixed path.
set -eu
cd "$(dirname "$0")"
cargo build --release -p impeccable
dest="$HOME/.impeccable/bin"
mkdir -p "$dest"
# Copy then rename: overwriting a signed binary in place gets it killed on macOS.
cp target/release/impeccable "$dest/.impeccable.new"
mv -f "$dest/.impeccable.new" "$dest/impeccable"
echo "installed $dest/impeccable"
