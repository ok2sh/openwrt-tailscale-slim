#!/bin/sh
# Usage: build.sh <tailscale source dir> <output dir> <package release>
set -eu

repo=$(cd "$(dirname "$0")/.." && pwd)
src=$(cd "$1" && pwd)
mkdir -p "$2"
out=$(cd "$2" && pwd)
rel=$3

export TS_USE_TOOLCHAIN=1
cd "$src"
go=./tool/go
keep=$(grep -v '^#' "$repo/features.txt" | paste -sd, -)
tags=$(GOOS= GOARCH= $go run ./cmd/featuretags --min --add="$keep")
eval "$(./build_dist.sh shellvars)"
version="$VERSION_SHORT-$rel"

grep -v '^#' "$repo/arches.txt" | while read -r arch goarch sub; do
	bin="$out/bin/tailscaled-$goarch-$sub"
	if [ ! -f "$bin" ]; then
		goarm= gomips=
		case $goarch in
		arm) goarm=$sub ;;
		mips | mipsle) gomips=$sub ;;
		esac
		echo "building $goarch $sub"
		GOOS=linux GOARCH=$goarch GOARM=$goarm GOMIPS=$gomips CGO_ENABLED=0 \
			TAGS="ts_include_cli,$tags" ./build_dist.sh --strip -o "$bin" ./cmd/tailscaled
	fi
	python3 "$repo/scripts/package.py" "$repo/files" "$bin" "$version" "$arch" "$out/feed/$arch"
done

echo "$version" >"$out/version"
