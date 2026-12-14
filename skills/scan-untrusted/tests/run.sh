#!/usr/bin/env bash
# Synthetic fixtures only, generated here. Set SCAN_TEST_TMP to a disk with ~6 GiB free
# (default is the system temp dir, which may be RAM).
set -uo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
scan=${SCAN:-$here/../bin/scan-untrusted}
tmp=$(mktemp -d "${SCAN_TEST_TMP:-${TMPDIR:-/tmp}}/scan-untrusted-tests.XXXXXX")
trap 'chmod -R u+rwX "$tmp" 2>/dev/null; rm -rf -- "$tmp"' EXIT
export XDG_CACHE_HOME=$tmp/cache
export SCAN_UNTRUSTED_TEST=1
fails=0
out=''
rc=0

run() {
  out=$("$scan" "$@" 2>&1)
  rc=$?
}

check() {
  local name=$1 ok=$2
  if [[ $ok == 1 ]]; then
    printf 'ok    %s\n' "$name"
  else
    printf 'FAIL  %s (exit %s)\n%s\n' "$name" "$rc" "$out" | sed 's/^/      /'
    fails=$((fails + 1))
  fi
}

normalize() { tail -n +2 | sed -E 's/sha256 [0-9a-f]{64}/sha256 X/'; }

has() { [[ $out == *"$1"* ]] && echo 1 || echo 0; }
lacks() { [[ $out != *"$1"* ]] && echo 1 || echo 0; }
is_exit() { ((rc == $1)) && echo 1 || echo 0; }

mkzip() {
  python3 -I - "$@" <<'PY'
import sys, zipfile
kind, path = sys.argv[1], sys.argv[2]
MIB = 1024 * 1024
def stream(z, name, size, compress, head=b""):
    zero = bytes(MIB)
    with z.open(zipfile.ZipInfo(name), "w", force_zip64=True) as f:
        done = 0
        if head:
            f.write(head); done = len(head)
        while done < size:
            n = min(MIB, size - done)
            f.write(zero[:n]); done += n
def zf(compress):
    return zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED if compress else zipfile.ZIP_STORED)
if kind == "small":
    with zf(True) as z:
        z.writestr("README.md", "hello\n"); z.writestr("src/app.js", "console.log(1)\n"); z.writestr("notes.txt", "x\n")
elif kind == "clip":
    size = int(sys.argv[3])
    with zf(False) as z:
        z.writestr("notes.txt", "x\n")
        info = zipfile.ZipInfo("clip.mov"); info.compress_type = zipfile.ZIP_STORED
        stream(z, "clip.mov", size, False, head=b"\x00\x00\x00\x14ftypqt  \x00\x00\x00\x00qt  ")
elif kind == "many":
    with zf(False) as z:
        for i in range(300):
            stream(z, "c%03d.mov" % i, MIB, False)
elif kind == "bigbin":
    import os
    with zf(False) as z:
        with z.open(zipfile.ZipInfo("installer.bin"), "w", force_zip64=True) as f:
            for _ in range(70): f.write(os.urandom(MIB))
elif kind == "bomb":
    with zf(True) as z:
        info = zipfile.ZipInfo("zeros.mov"); info.compress_type = zipfile.ZIP_DEFLATED
        with z.open(info, "w", force_zip64=True) as f:
            zero = bytes(MIB)
            for _ in range(512): f.write(zero)
elif kind == "fakemp4":
    with zf(True) as z:
        z.writestr("fake.mp4", "#!/bin/sh\necho hi\n"); z.writestr("fake.mov", "#!/bin/sh\necho hi\n"); z.writestr("README.md", "x\n")
elif kind == "bigscript":
    with zf(False) as z:
        stream(z, "payload", 70 * MIB, False, head=b"#!/bin/sh\necho hi\n")
        z.writestr("README.md", "x\n")
elif kind == "names":
    with zf(True) as z:
        for n in ("a.mogrt", "run.ps1", "setup.bat", "script.jsx", "x.jsxbin", "y.cmd", "z.exe", "w.url", "v.command", "README.md"):
            z.writestr(n, "x\n")
PY
}

mkzip small "$tmp/small.zip"
run "$tmp/small.zip"
check "small zip, no flag: exit 0, output equal to the one from main" "$([[ $rc == 0 && $(normalize <<<"$out") == "$(cat "$here/golden/small-zip.out")" ]] && echo 1 || echo 0)"

run --large-media "$tmp/small.zip"
check "small zip, --large-media: still clean" "$(is_exit 0)"

clip=$((2 * 1024 * 1024 * 1024 + 256 * 1024 * 1024))
mkzip clip "$tmp/clip.zip" "$clip"
run "$tmp/clip.zip"
check "stored zip over 2 GiB, no flag: STOP on size" "$([[ $rc == 2 && $out == *'too large to unpack safely'* ]] && echo 1 || echo 0)"

run --large-media --keep --work-dir "$tmp/wd" "$tmp/clip.zip"
size=$(find "$tmp/wd" -name clip.mov -printf '%s' 2>/dev/null)
check "stored zip over 2 GiB, --large-media: scanned, exit 0" "$([[ $rc == 0 && $out != *'too large'* && $out == *'Large-media mode'* ]] && echo 1 || echo 0)"
check "clip over 2 GiB extracted whole" "$([[ $size == "$clip" ]] && echo 1 || echo 0)"
check "media not read is declared in Skipped" "$(has 'not inspected inside')"
chmod -R u+rwX "$tmp/wd"
rm -rf -- "$tmp/wd" "$tmp/clip.zip"

mkzip bomb "$tmp/bomb.zip"
run --large-media --work-dir "$tmp/wd" "$tmp/bomb.zip"
check "zero-filled bomb: HIGH even with the flag" "$([[ $rc == 2 && $out == *'possible archive bomb'* && $out == *'near 1:1'* ]] && echo 1 || echo 0)"
rm -f "$tmp/bomb.zip"

mkzip fakemp4 "$tmp/fake.zip"
run "$tmp/fake.zip"
check ".mp4 that is a shell script, no flag: HIGH" "$([[ $rc == 2 && $out == *'fake.mp4| text/x-shellscript'* ]] && echo 1 || echo 0)"
check ".mov that is a shell script, no flag: HIGH" "$([[ $out == *'fake.mov| text/x-shellscript'* ]] && echo 1 || echo 0)"
run --large-media "$tmp/fake.zip"
check ".mp4 that is a shell script, --large-media: HIGH" "$([[ $rc == 2 && $out == *'fake.mp4| text/x-shellscript'* ]] && echo 1 || echo 0)"

mkzip bigbin "$tmp/bigbin.zip"
run --large-media "$tmp/bigbin.zip"
check "large file that is not recognisably media: WARN naming it" "$([[ $rc == 1 && $out == *'installer.bin| application/octet-stream'* && $out == *'not recognisably media'* ]] && echo 1 || echo 0)"
rm -f "$tmp/bigbin.zip"

mkzip bigscript "$tmp/bigscript.zip"
run --large-media "$tmp/bigscript.zip"
check "large script without media extension: HIGH, not read" "$([[ $rc == 2 && $out == *'were not read, and their content is text, script or executable'* && $out == *'payload| text/x-shellscript'* ]] && echo 1 || echo 0)"
rm -f "$tmp/bigscript.zip"

XDG_CACHE_HOME=$tmp/cache-unused run --large-media --work-dir "$tmp/wd" "$tmp/small.zip"
leftover=$(find "$tmp/wd/scan-untrusted" -maxdepth 1 -name 'run.*' | wc -l)
mode=$(stat -c %a "$tmp/wd/scan-untrusted")
check "--work-dir: run folder removed at the end" "$([[ $rc == 0 && $leftover == 0 ]] && echo 1 || echo 0)"
check "--work-dir: folder is mode 700" "$([[ $mode == 700 ]] && echo 1 || echo 0)"
check "--work-dir: default cache untouched" "$([[ ! -d $tmp/cache-unused/scan-untrusted ]] && echo 1 || echo 0)"

SCAN_UNTRUSTED_DISK_MARGIN=1125899906842624 run --large-media "$tmp/small.zip"
check "disk budget exceeded: HIGH" "$([[ $rc == 2 && $out == *'free on the work disk'* ]] && echo 1 || echo 0)"

mkzip many "$tmp/real.zip"
SCAN_UNTRUSTED_REAL_SLACK=$((-100 * 1024 * 1024)) run --large-media "$tmp/real.zip"
check "extraction past the real-bytes cap: HIGH, stopped" "$([[ $rc == 2 && $out == *'wrote more bytes than the archive declared'* ]] && echo 1 || echo 0)"
rm -f "$tmp/real.zip"

mkzip names "$tmp/names.zip"
run --large-media "$tmp/names.zip"
check "launcher names and .jsx flagged with the flag" "$([[ $rc == 1 && $out == *run.ps1* && $out == *setup.bat* && $out == *script.jsx* && $out == *x.jsxbin* && $out == *y.cmd* && $out == *z.exe* && $out == *w.url* && $out == *v.command* && $out == *'.mogrt is a ZIP'* ]] && echo 1 || echo 0)"
run "$tmp/names.zip"
check "launcher names flagged, .jsx not, without the flag" "$([[ $rc == 1 && $out == *run.ps1* && $out != *script.jsx* ]] && echo 1 || echo 0)"

run --work-dir --large-media "$tmp/small.zip"
check "--work-dir refuses a value that looks like a flag" "$(is_exit 3)"

mkdir -p "$tmp/stub"
printf '#!/bin/sh\necho "yara: unknown option" >&2\nexit 1\n' >"$tmp/stub/yara"
chmod +x "$tmp/stub/yara"
: >"$tmp/rules.yar"
PATH=$tmp/stub:$PATH SCAN_UNTRUSTED_YARA_RULES=$tmp/rules.yar run --large-media "$tmp/small.zip"
check "yara failing in large mode is declared in Skipped" "$(has 'YARA: did not run cleanly')"

if bwrap --unshare-all --ro-bind / / -- /usr/bin/true 2>/dev/null; then
  printf '#!/bin/sh\necho hi\n' >"$tmp/loose.mp4"
  run "$tmp/loose.mp4"
  check "loose file is read in place through the sandbox" "$([[ $rc == 2 && $out == *'loose.mp4| text/x-shellscript'* ]] && echo 1 || echo 0)"
  head -c $((70 * 1024 * 1024)) /dev/zero >"$tmp/loose-big.txt"
  printf '#!/bin/sh\necho hi\n' | cat - "$tmp/loose-big.txt" >"$tmp/loose-big.bin"
  run --large-media "$tmp/loose-big.bin"
  check "loose file over 64 MiB: listed and HIGH through the bind" "$([[ $rc == 2 && $out == *'loose-big.bin| text/x-shellscript'* ]] && echo 1 || echo 0)"
  rm -f "$tmp/loose-big.txt" "$tmp/loose-big.bin"
  run --keep "$tmp/loose.mp4"
  check "loose file: nothing copied, --keep says so" "$(has 'Nothing was copied')"
else
  echo 'skip  loose file in place (no bwrap)'
fi

((fails == 0)) && echo 'all passed' || echo "$fails failed"
exit $((fails > 0))
