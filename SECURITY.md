# Security policy: Flash landing site (public repo)

Maintainer: Innkeray

## What this repository contains

Only the static Flash landing site: HTML, CSS, JavaScript, public images, and the privacy and terms pages. There is no backend, API key for a paid service, service account or user data here.

## Firebase web configuration

`script.js` contains a Firebase **web** configuration, including a web API key. Firebase web keys identify the project; they are not secrets and are designed to be present in client code. Access is controlled by Firebase Security Rules and by the restrictions set on the key in Google Cloud.


If GitHub secret scanning flags this key, it can be dismissed as "used in client-side code".

## What must never be committed

Service-account files, private keys, signing keys, `.env` files, Android/iOS signing material, admin tokens, analytics exports, personal data, and internal business documents. A pre-commit secret scan runs on this repository.

## Reporting a security issue

Please do not open a public issue for a vulnerability or an exposed secret. Use GitHub's "Report a vulnerability" button on this repository's Security tab, or the contact on the privacy page.


## Deployment

The repository stays public while the site is served from GitHub Pages and while the Cloudflare project is connected to it. Do not change the repository visibility or the deployment branch without checking both.
