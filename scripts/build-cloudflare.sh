#!/usr/bin/env bash
# Build the Cloudflare Workers Static Assets bundle for flash.innkeray.com.
#
# Usage (Cloudflare build command):  bash scripts/build-cloudflare.sh
# Deploy command (unchanged):        npx wrangler deploy --assets ./dist --name flash --compatibility-date 2026-12-21
#
# Reads the GitHub Pages sources and writes ONLY to the output directory.
# Source files are never modified. The output directory is replaced only after the whole build succeeds.
# Set OUT_DIR to build somewhere else (used for tests); default is <repo>/dist.
#
# Production output is indexable; robots.txt and the canonical sitemap are generated below.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${OUT_DIR:-$ROOT/dist}"
OUT="${OUT%/}"

# The output directory is deleted and recreated, so only two targets are accepted:
#   1. <repo>/dist (the default and the Cloudflare case; an existing dist is replaced), or
#   2. for tests, a NEW directory (it must not exist yet) strictly inside the dedicated
#      workspace <tmp>/flash-cloudflare-build/, where <tmp> is $TMPDIR or /tmp.
# Anything else (a source folder, the repo root, $HOME, an existing directory such as /tmp itself
# or another project's files) is refused, so an unrelated temporary file can never be overwritten.
if [ -z "$OUT" ]; then echo "build-cloudflare: empty output directory" >&2; exit 2; fi
OUT="$(realpath -m -- "$OUT")"
WORKSPACE="$(realpath -m -- "${TMPDIR:-/tmp}")/flash-cloudflare-build"
SAFE=0
if [ "$OUT" = "$ROOT/dist" ]; then
  SAFE=1
else
  case "$OUT" in
    "$WORKSPACE"/?*)
      if [ ! -e "$OUT" ] && [ ! -L "$OUT" ]; then
        case "$ROOT/" in "$OUT"/*) ;; *) case "$OUT/" in "$ROOT"/*) ;; *) SAFE=1 ;; esac ;; esac
      fi ;;
  esac
fi
if [ "$SAFE" -ne 1 ]; then
  echo "build-cloudflare: refusing output directory '$OUT' (allowed: $ROOT/dist, or a new directory under $WORKSPACE)" >&2
  exit 2
fi

mkdir -p "$(dirname "$OUT")"
STAGE="$(mktemp -d "${OUT}.build.XXXXXX")"
cleanup() { rm -rf -- "$STAGE"; }
trap cleanup EXIT

cd "$ROOT"
mkdir -p "$STAGE/assets" "$STAGE/js" "$STAGE/data"

cp index.html privacy.html privacy-tr.html privacy-es.html terms.html styles.css demo.css consent.css consent.js script.js demo.js "$STAGE/"
mkdir -p "$STAGE/assets/fonts"
cp assets/fonts/* "$STAGE/assets/fonts/"
cp assets/*.png assets/*.svg "$STAGE/assets/"
for screen in question feedback library; do
  for width in 360 720; do
    cp "assets/flash-${screen}-${width}.webp" "$STAGE/assets/"
  done
done
cp assets/flash-app-*.webp "$STAGE/assets/"
cp js/*.js "$STAGE/js/"
cp data/play-installs.json "$STAGE/data/"

python3 - "$STAGE" <<'PY_BUILD'
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

dist = Path(sys.argv[1])
old = 'https://dark-matter3.github.io/flash/'
new = 'https://flash.innkeray.com/'

# page -> clean production route
routes = {
    'index.html': new,
    'privacy.html': new + 'privacy',
    'privacy-tr.html': new + 'privacy-tr',
    'privacy-es.html': new + 'privacy-es',
    'terms.html': new + 'terms',
}

canonical_re = re.compile(r'<link rel="canonical" href="([^"]+)">')

for name, route in routes.items():
    path = dist / name
    html = path.read_text(encoding='utf-8')

    # Accept exactly the known source states: the legacy GitHub Pages canonical, or the already
    # prepared production canonical with the .html suffix. Anything else stops the build.
    legacy = old if name == 'index.html' else old + name
    prepared = new if name == 'index.html' else new + name
    found = canonical_re.findall(html)
    if len(found) != 1 or found[0] not in {legacy, prepared, route}:
        sys.exit('Unexpected canonical source in %s: %r' % (name, found))

    html = canonical_re.sub('<link rel="canonical" href="%s">' % route, html, count=1)
    html = html.replace(old, new)
    html = html.replace('href="privacy.html"', 'href="/privacy"')
    html = html.replace('href="terms.html"', 'href="/terms"')
    for page in ('privacy', 'privacy-tr', 'privacy-es'):
        for suffix in ('"', '#'):
            html = html.replace('href="%s.html%s' % (page, suffix), 'href="/%s%s' % (page, suffix))
    # Absolute production links that still carry the .html suffix.
    html = html.replace(new + 'privacy.html', new + 'privacy')
    html = html.replace(new + 'terms.html', new + 'terms')

    if 'github.io' in html:
        sys.exit('Legacy host still present in ' + name)
    if canonical_re.findall(html) != [route]:
        sys.exit('Canonical check failed for ' + name)
    path.write_text(html, encoding='utf-8')

sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n'
sitemap += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
sitemap += ''.join('  <url><loc>' + escape(u) + '</loc></url>\n' for u in routes.values())
sitemap += '</urlset>\n'
(dist / 'sitemap.xml').write_text(sitemap, encoding='utf-8')

(dist / 'robots.txt').write_text(
    'User-agent: *\nDisallow:\nSitemap: ' + new + 'sitemap.xml\n', encoding='utf-8')
PY_BUILD

chmod 755 "$STAGE"
rm -rf -- "$OUT"
mv -- "$STAGE" "$OUT"
trap - EXIT
echo "build-cloudflare: wrote $(find "$OUT" -type f | wc -l) files to $OUT"
