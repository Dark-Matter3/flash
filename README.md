# Flash landing site

Public landing page and policy pages for **Flash**, an English-learning app by Innkeray.

- Live site: https://flash.innkeray.com/
- Legacy address (kept for existing links): https://dark-matter3.github.io/flash/

This repository holds the static website only. It does not contain the mobile app, backend code, credentials or business documents.

## What is here

- `index.html`, `privacy.html`, `terms.html`: the pages
- `styles.css`, `demo.css`, `script.js`, `demo.js`, `js/`: presentation and behaviour
- `assets/`: images used by the pages
- `data/`: public data files read by the page
- `scripts/build-cloudflare.sh`: builds the Cloudflare deployment from an explicit file allowlist

## Preview locally

```bash
python3 -m http.server 8000
```

## Build for Cloudflare

```bash
bash scripts/build-cloudflare.sh   # writes dist/
```

A custom output folder is accepted only if it is new and inside `<tmp>/flash-cloudflare-build/`.

## Changing this repository

The site is deployed automatically from `main`, and existing URLs are linked from app stores. Please do not change the repository name, the Pages settings or the URL structure without the maintainer's agreement.

## Contact

See the contact details on the [privacy page](https://flash.innkeray.com/privacy.html). Security reports: see [SECURITY.md](SECURITY.md).
