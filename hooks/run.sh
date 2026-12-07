#!/usr/bin/env sh
system=${OSTYPE:-$(uname -s)}
machine=${HOSTTYPE:-$(uname -m)}
case "$system" in
  msys*|cygwin*|win32|MSYS*|MINGW*|CYGWIN*) os=windows; extension=.exe ;;
  darwin*|Darwin*) os=darwin; extension= ;;
  linux*|Linux*) os=linux; extension= ;;
  *) echo "metier: no hook program for $system/$machine" >&2; exit 1 ;;
esac
case "$machine" in
  x86_64|amd64) arch=amd64 ;;
  aarch64|arm64) arch=arm64 ;;
  *) echo "metier: no hook program for $system/$machine" >&2; exit 1 ;;
esac
# Parameter expansion rather than dirname: this runs on every message, and each process start
# costs time on Windows, where the path may use either separator.
case "$0" in
  */*) here=${0%/*} ;;
  *\\*) here=${0%\\*} ;;
  *) here=. ;;
esac
program=$here/bin/$1-$os-$arch$extension
shift
if [ ! -f "$program" ]; then
  echo "metier: no hook program for $system/$machine" >&2
  exit 1
fi
exec "$program" "$@"
