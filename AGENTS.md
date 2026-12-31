# Agent Development & Architecture Guide (`AGENTS.md`)

This document provides a comprehensive technical overview and operational guide for AI agents and maintainers working within the **`antigravity-packages`** repository.

---

## 1. Repository Purpose & Architecture

The **`antigravity-packages`** repository provides automated community packaging and distribution infrastructure for Google Antigravity on Linux. Google publishes standalone Linux tarballs without official package manager repositories; this project bridges that gap by providing native **RPM** (DNF/YUM) and **DEB** (APT) repositories with daily upstream synchronization.

### Applications Managed
1. **`antigravity-ide`** — Google's official AI-first desktop code editor (based on Code OSS). Packaged natively as RPM and DEB, installed into `/usr/share/antigravity-ide`, symlinked to `/usr/bin/antigravity-ide` (and `/usr/bin/agy-ide`), with `antigravity-ide://` OAuth URL handling and FreeDesktop desktop menu entries.
2. **`antigravity`** — Google's official Antigravity App (Antigravity 2.0 agent platform). Packaged natively as RPM and DEB (`Provides: antigravity-app` for Google naming compatibility, plus DEB `Replaces`/`Conflicts: antigravity-app` for clean repo switching), installed into `/usr/share/antigravity`, with launcher `/usr/bin/antigravity` and symlinks `/usr/bin/antigravity-app` and `/usr/bin/agy-app` (with `/usr/bin/agy-hub` retained for backwards compatibility), `antigravity://` OAuth URL handling, and FreeDesktop desktop menu entries.
3. **`agy` (Antigravity CLI)** — Google's official terminal agent. Seamlessly orchestrated via `install.sh` into `$HOME/.local/bin/agy` (user-space). Preserves Google's native background self-updating (every 15 min), requires zero root privileges for CLI-only installs, avoids filename collisions with `/usr/bin/antigravity` (App), and completely prevents `$PATH` shadowing conflicts with Google's canonical installer.

### Supported Architectures
- **`x86_64`** (`amd64` in Debian nomenclature)
- **`aarch64`** (`arm64` in Debian nomenclature)

---

## 2. Repository Layout & File Mapping

```
antigravity-packages/
├── .github/
│   └── workflows/
│       ├── build-and-publish.yml  # Daily cron & manual workflow: checks upstream, builds packages, runs smoke tests, publishes release, generates repos, deploys Pages
│       ├── deploy-pages.yml       # Triggers on changes to landing page templates, assets, or scripts to update GitHub Pages without rebuilding binaries
│       └── ci.yml                 # PR & push quality gate: validates desktop files, shell scripts (ShellCheck), and executes unit tests
├── assets/                        # Public images, logos, and high-resolution application icons
│   ├── antigravity.png            # App icon
│   ├── favicon.png                # Web browser tab icon for the landing page
│   ├── hub-logo.png / .webp       # Antigravity App visual branding assets
│   ├── icon.png                   # Fallback square icon
│   └── logo.png / .webp           # Antigravity IDE visual branding assets
├── desktop/                       # FreeDesktop application desktop entry templates & context menus
│   ├── antigravity.desktop        # Desktop entry for Antigravity App (Categories, Keywords, URL scheme: antigravity://)
│   ├── antigravity-ide.desktop    # Desktop entry for Antigravity IDE (Categories, Keywords, MIME types, %F)
│   ├── antigravity-ide-url-handler.desktop # Hidden protocol handler for antigravity-ide:// URLs (NoDisplay=true)
│   ├── dolphin/                   # KDE Dolphin context menu (KIO Service Menu)
│   ├── nautilus/                  # GNOME Files & Caja right-click Python extension
│   └── nemo/                      # Linux Mint / Cinnamon right-click Nemo Action
├── scripts/                       # Core Python & Bash build, automation, and diagnostic scripts
│   ├── build_packages.py          # Downloads upstream tarballs, normalizes permissions, extracts icons, and builds .rpm & .deb packages
│   ├── check_upstream.py          # Scrapes Google's download page for new releases, compares against latest GitHub Release, and sets CI outputs (pure `compute_build_plan()` is unit-tested; fails hard on incomplete scrapes)
│   ├── check_pages_size.sh        # Fails the deploy if the Pages artifact approaches GitHub's 1 GB limit (relevant while the APT pool is kept on Pages)
│   ├── generate_repos.sh          # Generates RPM (createrepo_c) and APT (dpkg-scanpackages) repository metadata, signs releases, prepares Pages dist/
│   ├── inject_versions.py         # Injects release versions from GitHub release tags into HTML landing pages during repo generation
│   ├── smoke_test.sh              # Containerized end-to-end installation test for Fedora and Ubuntu (Docker / Podman); x86_64 native, aarch64 via QEMU (`SMOKE_ARCH`)
│   ├── verify_packages.sh         # Asserts the complete set of 8 packages (2 apps x 2 arches x rpm/deb) exists before publishing / regenerating metadata
│   ├── verify_live_repos.sh       # Post-deploy live verification of rpm.x3m.industries (zypper/dnf) and apt.x3m.industries (apt) endpoints & redirects
│   └── stats.py                   # CLI analytics tool querying GitHub Releases API to track package downloads across arch and formats
├── site/                          # Astro + Tailwind CSS web frontend (managed with Bun)
│   ├── astro.config.mjs           # Astro configuration (base /antigravity-packages, static file format)
│   ├── package.json               # Dependencies (Astro, Tailwind v4, TypeScript)
│   └── src/
│       ├── components/            # Reusable UI components (Navbar, Footer, TerminalHero, Features, Faq)
│       ├── data/siteConfig.ts     # Single source of truth (release versions, commands, GPG keys, FAQs)
│       ├── layouts/BaseLayout.astro # Common SEO, OpenGraph, JSON-LD schema, and analytics layout
│       ├── pages/                 # Static pages (index.astro, docs.astro, arch.astro, uninstall.astro, ubuntu.astro, fedora.astro, opensuse.astro)
│       └── styles/global.css      # Tailwind v4 theme styling and terminal CSS
├── pkgbuild/                      # Standalone Arch Linux PKGBUILD definitions (makepkg)
│   ├── README.md                  # Arch installation instructions (makepkg, debtap, CLI)
│   ├── antigravity-bin/           # PKGBUILD for Google Antigravity App (Agent Platform)
│   └── antigravity-ide-bin/       # PKGBUILD for Google Antigravity IDE
├── vercel-apt/                    # Static Vercel project (apt.x3m.industries & rpm.x3m.industries): redirects .deb/.rpm downloads to GitHub Releases, proxies repo metadata from Pages
├── templates/                     # Pre-rendered HTML templates for fallback and test backwards compatibility
├── tests/
│   └── test_packaging.py          # Python unit test suite (version parsing, upstream regex matching, stats processing, desktop entries, templates)
├── AGENTS.md                      # This technical guide for AI agents and maintainers
├── SEO.md                         # Long-term cross-session SEO strategy, GSC baseline, URL map, and KPI playbook
├── antigravity.gpg                # Binary GPG public keyring for APT (/etc/apt/keyrings/antigravity.gpg)
├── google676aa476e852c7b0.html    # Google Search Console domain ownership verification
├── install.sh                     # Universal one-line shell installer script for client systems
├── mise.toml                      # Mise tool environment definition (Python, gh, bun, node)
├── README.md                      # User-facing documentation and installation guide
└── RPM-GPG-KEY-antigravity        # ASCII-armored GPG public key for RPM (DNF/YUM) and APT (.asc)
```

---

## 3. How Packages Get Built

The build workflow is driven by `scripts/check_upstream.py`, `scripts/build_packages.py`, and the GitHub Actions workflow `.github/workflows/build-and-publish.yml`.

### High-Level Build Pipeline

```mermaid
flowchart TD
    A["Cron / Workflow Dispatch"] --> B["check_upstream.py"]
    B -->|"Scrape https://antigravity.google/download"| C{"New upstream version or FORCE_BUILD?"}
    C -->|No| D["Exit: No action needed"]
    C -->|Yes| E["Download upstream tarball(s)"]
    E --> F["Extract & Sanitize Tree Permissions (0755 dirs/execs, 0644 files)"]
    F --> G["Extract Application Icons (ASAR unpacking or code.png)"]
    G --> H["Build RPM Package (rpmbuild -bb)"]
    G --> I["Build DEB Package (dpkg-deb --build)"]
    H --> J["Sign RPMs with GPG (rpmsign --addsign)"]
    I --> K["Combine Packages into ./dist/packages"]
    J --> K
    K --> L["Run Container Smoke Tests (Fedora & Ubuntu)"]
    L --> M["Publish GitHub Release (v<ide-version>_hub-<hub-version>)"]
```

### 3.1 Upstream Release Detection (`scripts/check_upstream.py`)
- **Scrapes**: `https://antigravity.google/download` with a browser User-Agent and queries the live Cloud Run auto-updater endpoints embedded in the page's client-side script (`antigravity-hub-auto-updater.../releases` and `antigravity-ide-auto-updater.../releases`), falling back to the static HTML download links if unreachable.
- **Regex Patterns**:
  - **Antigravity App**: `https://storage.googleapis.com/antigravity-public/antigravity-hub/([0-9a-zA-Z\.\-]+)/linux-(x64|arm)/Antigravity\.tar\.gz`
  - **Antigravity IDE**: `https://edgedl.me.gvt1.com/edgedl/release2/[^\"\' ]+/([0-9a-zA-Z\.\-]+)/linux-(x64|arm)/Antigravity(?:%20|\+)IDE\.tar\.gz`
- **Version Format**: Upstream versions follow `<semver>-<build_number>` (e.g. `2.5.5-4923483625488384` for IDE or `2.18.1-4945794252537856` for App).
- **Delta Optimization**:
  - The script checks assets attached to the latest GitHub Release (`gh release view --json tagName,assets`).
  - Sets output variables `ide_needs_build` and `hub_needs_build`.
  - If only one application was updated upstream, the CI workflow downloads the pre-built packages for the unchanged application from the previous release tag (`gh release download "$prev_tag"`), saving build time and avoiding redundant packaging.
- **GitHub Pages Drift Self-Healing**:
  - `check_upstream.py` also inspects the live GitHub Pages APT `Packages` index (`get_live_pages_versions()`). If the live Pages index lags behind the latest GitHub Release (for example, after a transient GitHub API error during a previous run), `pages_needs_sync=true` and `has_update=true` are set so the pipeline automatically reuses existing release binaries and syncs GitHub Pages.
- **Target Release Tag**: Format `v{ide_version}_hub-{hub_version}`, ensuring unique release tags whenever either app updates.
  - An app only counts as "present" when the release ships **all** four of its files (rpm x86_64/aarch64, deb amd64/arm64). When an app is reused, the exact published version string (including any `.N` revision) is kept, so the tag reflects what is really shipped.
- **Fail-Fast on Partial Scrapes**: If the download page lacks any version or x64/arm64 URL, `check_upstream.py` exits non-zero. The RPM/APT repositories only reference the newest release, so a release with missing packages would make them vanish for users.
- **Manual Overrides**: Supports `FORCE_BUILD=true`, `FORCE_IDE=true`, and `FORCE_HUB=true` (or `FORCE_APP=true`) via workflow dispatch inputs or environment variables. `PKG_REVISION=<n>` appends a `.n` packaging revision to the forced app(s), or to both apps when none is forced.

### 3.2 Packaging Pipeline (`scripts/build_packages.py`)

Executed separately for each package and architecture:
```bash
python3 scripts/build_packages.py \
  --package <antigravity|antigravity-ide> \
  --version-full "<version-full>" \
  --url "<download-url>" \
  --arch <x86_64|aarch64> \
  --output-dir ./dist/packages
```

#### Steps Executed:
1. **Version Splitting (`split_version`)**:
   - `2.5.5-4923483625488384` is split into Version: `2.5.5` and Release: `4923483625488384`.
2. **Extraction & Sanitization**:
   - Tarball extracted into an isolated `/tmp/` work folder.
   - Google tarballs often extract into directory names with spaces (e.g., `Antigravity IDE/`). The script renames the directory to `app_source/` to eliminate path issues.
   - `sanitize_tree_permissions` traverses the directory tree:
     - All directories: `0755`
     - Executables (ELF headers `\x7fELF`, shebangs `#!`, `bin/` directories, `language_server`, `rg`): `0755`
     - Chromium SUID Sandbox (`chrome-sandbox`): `4755 root:root` (enforced via RPM `%install` / `%post` and DEB staging / `postinst` to ensure process isolation on Ubuntu 24.04+, Debian, and hardened kernels)
     - Regular data files: `0644`
3. **Icon Resolution**:
   - **Antigravity IDE**: Extracts icon from `resources/app/resources/linux/code.png`.
   - **Antigravity App**: Electron application with assets inside `resources/app.asar`. `extract_asar_file()` parses the ASAR binary header table to extract `icon.png` without requiring Node.js or `asar` npm packages.
   - **Fallback**: Uses `assets/icon.png` if dynamic extraction fails.
4. **RPM Generation (`build_rpm`)**:
   - Creates RPM build tree: `BUILD`, `RPMS`, `SOURCES`, `SPECS`, `SRPMS`.
   - Generates `.spec` file:
     - Sets `AutoReqProv: no` to avoid pulling unnecessary internal Electron bundled shared libraries.
     - Declares soname-based dependencies (resolve on Fedora/RHEL **and** openSUSE): `libgtk-3.so.0, libnotify.so.4, libnss3.so, libasound.so.2, libXss.so.1, libgbm.so.1, libxkbfile.so.1` (all `()(64bit)`) plus `xdg-utils`; `libsecret` is a weak dependency.
     - Uses `%defattr(-,root,root,-)` so files are root-owned regardless of who runs `rpmbuild`; permission modes come from `sanitize_tree_permissions()` (no duplicated find/chmod logic).
     - Places application files in `/usr/share/<package_name>/`.
     - Creates symlink `/usr/bin/<package_name>`.
     - Installs desktop entry in `/usr/share/applications/<package_name>.desktop`.
     - Installs 512x512 icons in `/usr/share/icons/hicolor/512x512/apps/<package_name>.png` and `/usr/share/pixmaps/<package_name>.png`.
     - Includes `%post` and `%postun` triggers for `update-desktop-database` and `gtk-update-icon-cache`.
   - Invokes `rpmbuild -bb --define '_rpmformat 4' --target <rpm_arch> <spec_file>`. Pinning RPM v4 ensures `rpmsign` writes legacy `RPMSIGTAG_RSA` (tag 268) signatures verified by both `rpm 4.x` (openSUSE, RHEL 9, Fedora ≤ 42) and `rpm 6.x` (Ubuntu 26.04's `rpm 6` defaults to `%_rpmformat 6`, whose `RPMSIGTAG_OPENPGP` tag 278 is rejected as unsigned by `rpm 4.x`).
5. **DEB Generation (`build_deb`)**:
   - Creates Debian staging directory structure: `usr/share/<package_name>`, `usr/bin`, `usr/share/applications`, `usr/share/icons`, `usr/share/pixmaps`, `DEBIAN`.
   - Generates `DEBIAN/control` with package metadata, version (`<ver>-<rel>`), architecture (`amd64` or `arm64`), and system dependencies (`libgtk-3-0t64 | libgtk-3-0, libnotify4, libnss3, libxss1, libasound2t64 | libasound2, libgbm1, libxkbfile1, xdg-utils`; `libsecret-1-0` recommended), `Installed-Size`, `Homepage`, and `md5sums`.
   - Generates executable `postinst` and `postrm` scripts that update desktop database and GTK icon cache if present.
   - Invokes `dpkg-deb --build --root-owner-group <stage_dir> <output_deb>`.

### 3.3 Package Signing
- **RPM Signing**: In CI, private key `GPG_PRIVATE_KEY` is imported, and RPMs are signed using `rpmsign --addsign ./dist/packages/*.rpm` configured with `~/.rpmmacros`. A verification check runs `rpm -qpi` to guarantee that no unsigned package is released.
- **DEB Signing**: The APT `Release` index is signed during repository generation (see Section 4).
- **Signing is mandatory in CI**: the workflows fail if `GPG_PRIVATE_KEY` is missing, `generate_repos.sh` runs with `REQUIRE_SIGNING=true`, and a step verifies every RPM (`rpm -K`) against the committed `RPM-GPG-KEY-antigravity`.
- **GPG Identity**:
  - Key ID: `7A48CA4D7E7B6601`
  - Fingerprint: `E83A 23BC 57FE 6953 E4B5  F465 7A48 CA4D 7E7B 6601`
  - Maintainer: `X3M Antigravity Packagers <packaging@x3m.industries>`

---

## 4. How GitHub Pages & Repositories Are Built

GitHub Pages serves both the **user-facing landing page** and the **package manager repository metadata** for DNF and APT.

### 4.1 Repository Structure in `./dist`

The script `scripts/generate_repos.sh <RELEASE_TAG> <DIST_DIR>` builds the deployment bundle:

```
./dist/
├── index.html                   # Landing page built from site/ (synced to templates/index.html)
├── docs.html                    # Documentation page built from site/ (synced to templates/docs.html)
├── _astro/                      # Compiled Astro CSS bundles
├── install.sh                   # Universal curl installer script
├── llms.txt                     # Canonical LLM summary
├── llms-full.txt                # Deep technical LLM context guide
├── RPM-GPG-KEY-antigravity       # ASCII armored GPG key
├── antigravity.gpg              # Binary GPG keyring
├── favicon.png                  # Site favicon
├── assets/                      # Logos, icons, webp images
├── google*.html                 # Search Console verification
├── robots.txt                   # Search crawler directives
├── sitemap.xml                  # Dynamic sitemap with current UTC timestamp
├── rpm/
│   ├── repodata/                # Generated by createrepo_c
│   │   ├── repomd.xml
│   │   ├── <hash>-primary.xml.gz
│   │   └── ...
│   ├── antigravity.repo         # Client repo configuration for /etc/yum.repos.d/
│   └── RPM-GPG-KEY-antigravity
└── deb/
    ├── pool/
    │   └── main/                # DEB packages during generation (only kept when KEEP_DEB_POOL=true)
    ├── dists/
    │   └── stable/
    │       ├── Release          # APT Release file
    │       ├── Release.gpg      # Detached GPG signature
    │       ├── InRelease        # Clearsigned inline GPG release
    │       └── main/
    │           ├── binary-amd64/
    │           │   ├── Packages
    │           │   └── Packages.gz
    │           └── binary-arm64/
    │               ├── Packages
    │               └── Packages.gz
    ├── antigravity.sources      # Modern DEB822 repository file for /etc/apt/sources.list.d/
    ├── antigravity.list         # Traditional APT list file
    ├── antigravity.gpg          # Binary GPG keyring
    └── antigravity.asc          # ASCII armored public key
```

### 4.2 RPM Repository Generation (DNF/YUM)
- **`createrepo_c` with External URLs & Gzip Metadata**:
  ```bash
  createrepo_c --general-compress-type=gz -u "https://github.com/x3m-industries/antigravity-packages/releases/download/${RELEASE_TAG}/" "${RPM_DIR}"
  ```
  The `-u` parameter directs DNF/RPM to download the `.rpm` binaries directly from GitHub Releases CDN (keeping GitHub Pages lightweight). `--general-compress-type=gz` keeps `repodata` universally readable on older RPM clients (RHEL/Rocky 8, openSUSE Leap 15.x) where Ubuntu 26.04's default `.zst` repodata can fail.
- **Signed Metadata**: `repodata/repomd.xml` is detached-signed (`repomd.xml.asc`, plus `repomd.xml.key`), which `zypper` requires.
- **Client Configuration**: `dist/rpm/antigravity.repo` points to `baseurl=https://rpm.x3m.industries/rpm/` with `gpgcheck=1` and `repo_gpgcheck=1`.

### 4.3 DEB Repository Generation (APT)
- **Package Scanning**: `dpkg-scanpackages --arch <arch> --multiversion pool/main` generates `Packages` and `Packages.gz` for `amd64` and `arm64`.
- **Release Index**: Creates `dists/stable/Release` declaring Origin, Suite, Codename, Architectures, and Date.
- **Cryptographic Signing**:
  - `Release.gpg`: Detached signature created with `gpg --detach-sign`.
  - `InRelease`: Inline clearsigned release created with `gpg --clearsign`.
- **Client Configurations**:
  - `antigravity.sources`: Modern DEB822 format referencing `Signed-By: /etc/apt/keyrings/antigravity.gpg`.
  - `antigravity.list`: Traditional one-line format.

### 4.4 Size Optimization Before Deployment
Before publishing to GitHub Pages via `actions/upload-pages-artifact@v5`:
```bash
rm -rf ./dist/packages
rm -f ./dist/rpm/*.rpm
```
**RPMs and the staging `dist/packages` are purged from `dist/`**. 

### 4.4.1 APT Delivery via `apt.x3m.industries` (Vercel redirect)
APT resolves `Filename:` relative to the repository URL and does not accept absolute URLs there. APT *does* follow HTTP redirects, but GitHub Pages is static and cannot emit them. The repo therefore ships a tiny, static Vercel project in `vercel-apt/` (Vercel team `x3m-industries`, project `antigravity-apt`, custom domain `apt.x3m.industries`):
- `redirects`: `/deb/pool/main/:file` → `https://github.com/x3m-industries/antigravity-packages/releases/latest/download/:file` (307). The `.deb` bytes come from GitHub Releases, so Vercel serves only a redirect.
- `rewrites`: `/deb/:path*` → `https://x3m-industries.github.io/antigravity-packages/deb/:path*`. Signed metadata (`InRelease`, `Packages`, keys, `.sources`) is proxied unchanged from Pages, so the signatures stay valid.
- Clients use `https://apt.x3m.industries/deb` (`antigravity.sources`, `antigravity.list` and `install.sh` all point there). The Vercel config is static and deployed manually (`cd vercel-apt && vercel deploy --prod --scope x3m-industries`); the project is **not** linked to GitHub, so pushes do not trigger deployments. It only needs redeploying when `vercel-apt/` changes.
- `generate_repos.sh` removes `dist/deb/pool` after indexing, unless `KEEP_DEB_POOL=true`. Both workflows set `KEEP_DEB_POOL: 'false'`, keeping the GitHub Pages artifact tiny (~3 MB instead of ~630 MB) while `.deb` bytes are served from GitHub Releases via `https://apt.x3m.industries/deb`.
- Constraints: Vercel Hobby is free for non-commercial use (100 GB/month, hard caps); `releases/latest` always contains all 8 assets; a client with a stale `Packages` index can get a 404 immediately after a release (same as before).
- `scripts/check_pages_size.sh` guards against accidental Pages bloat (warns at 700 MB, fails at 950 MB; hard Pages limit: 1 GB).

### 4.4.2 RPM Delivery via `rpm.x3m.industries` (Vercel redirect for Zypper)
DNF honors the `xml:base` attribute written by `createrepo_c -u ...`, so DNF downloads `.rpm` files straight from GitHub Releases. `zypper`/`libzypp` ignores `xml:base` (and does not accept absolute `href`s) and instead requests `<baseurl>/<file>.rpm` relative to the repository URL. Because `.rpm` files are purged from Pages, `rpm.x3m.industries` is attached to the same static Vercel project in `vercel-apt/` (`x3m-industries/antigravity-apt`):
- `redirects`: `/rpm/:file([^/]+\.rpm)` → `https://github.com/x3m-industries/antigravity-packages/releases/latest/download/:file` (307).
- `rewrites`: `/rpm/:path*` → `https://x3m-industries.github.io/antigravity-packages/rpm/:path*`. Signed metadata (`repodata/repomd.xml`, `repomd.xml.asc`, keys, `antigravity.repo`) is proxied unchanged from Pages, so signatures remain valid.
- `createrepo_c -u` is intentionally kept so DNF (including legacy `github.io` DNF clients) continues fetching directly from the exact release tag, while `zypper` uses `https://rpm.x3m.industries/rpm/` (`antigravity.repo`, `install.sh`, and docs all point there). Deploy manually via `cd vercel-apt && vercel deploy --prod --scope x3m-industries` whenever `vercel-apt/` changes.

### 4.5 GitHub Pages Workflows
1. **`build-and-publish.yml`**: Runs nightly or on demand; updates metadata after publishing a new binary release.
2. **`deploy-pages.yml`**: Triggers on `push` to `main` whenever landing page templates, assets, or scripts change, downloading existing release packages to rebuild and deploy updated repository metadata without needing a new binary release. It fails (instead of deploying broken metadata) if the release download, the 8-package check, or signing fails.

Both workflows share the concurrency group `packages-and-pages` (queued, never cancelled), so a landing-page deploy can never overwrite metadata from a newer release. Releases are published atomically: assets go to a draft that is published afterwards; an existing release with the same tag is updated in place rather than deleted first.

---

## 5. How Validation Works

Quality assurance consists of three layers: **Static Analysis / Linting**, **Unit Tests**, and **Container Smoke Tests**.

```mermaid
flowchart LR
    subgraph CI ["CI Workflow (ci.yml)"]
        L1["desktop-file-validate"]
        L2["shellcheck"]
        UT["python3 -m unittest"]
    end

    subgraph CD ["Packaging Workflow (build-and-publish.yml)"]
        SM["Container Smoke Tests (scripts/smoke_test.sh)"]
        SIG["GPG Signature Check (rpm -qpi)"]
    end
```

### 5.1 Static Analysis & Linting (in `ci.yml`)
1. **Desktop Entry Validation**:
   ```bash
   desktop-file-validate desktop/*.desktop
   ```
   Validates compliance with FreeDesktop desktop entry specifications (valid categories, action keys, URL handlers, syntax).
2. **Bash Script Linting**:
   ```bash
   shellcheck --severity=warning scripts/generate_repos.sh scripts/smoke_test.sh scripts/verify_packages.sh scripts/check_pages_size.sh install.sh
   ```
   Ensures POSIX / bash compliance, safe quoting, correct error trapping, and zero syntax errors.

### 5.2 Unit Test Suite (`tests/test_packaging.py`)
Run locally or in CI:
```bash
python3 -m unittest discover tests -v
```

The test suite covers:
- **`test_split_version`**: Tests version/release splitting for standard Google build numbers (`2.5.5-4923483625488384`), semver (`2.18.1`), and complex pre-release tags.
- **`test_build_plan_*` / `test_app_complete_*`**: Tests `check_upstream.compute_build_plan()` (no-op runs, single-app updates, incomplete releases, revisions, force flags, rejection of partial scrapes).
- **`test_verify_packages_script`, `test_signing_is_mandatory_in_ci`, `test_package_dependencies`, `test_smoke_test_is_strict`**: Guard the release safety nets (complete package set, mandatory signing, dependency lists, strict smoke tests).
- **`test_upstream_regex_matching`**: Tests Google download page HTML scraping regexes against real HTML markup for both Hub and IDE, on both x64 and arm.
- **`test_analyze_downloads`**: Tests `scripts/stats.py` metrics aggregation (by package, format, architecture, asset size).
- **`test_desktop_files`**: Validates required sections (`[Desktop Entry]`), keys (`Exec`, `Icon`, `Type`), and invokes `desktop-file-validate` if installed.
- **`test_installer_script`**: Validates `install.sh` integrity, error handling, function names, and repo URLs.
- **`test_html_template`**: Validates `templates/index.html` structure, client-side tabs, OS detection, GPG keys, and author branding.

### 5.3 Container Package Smoke Tests (`scripts/smoke_test.sh`)
Runs inside `.github/workflows/build-and-publish.yml` immediately after packages are built and signed:
- **Fedora Container (`docker.io/library/fedora:latest`)**:
  - Mounts `./dist/packages` read-only.
  - Installs RPMs using `dnf install -y /packages/*x86_64.rpm`.
  - Verifies package database: `rpm -q antigravity`, `rpm -q antigravity-ide`.
  - Verifies `/usr/bin/antigravity` and `/usr/bin/antigravity-ide` binaries are executable symlinks.
  - Verifies `/usr/share/applications/*.desktop` integration.
- **Ubuntu Container (`docker.io/library/ubuntu:24.04`)**:
  - Mounts `./dist/packages` read-only.
  - Updates apt and installs DEBs using `apt-get install -y /packages/*amd64.deb`.
  - Verifies package database: `dpkg -s antigravity`, `dpkg -s antigravity-ide`.
  - Verifies binary execution and desktop entries.
- **Strict checks**: every expected binary, symlink and desktop entry is required (no `|| true`); all ELF files at the top of the install dir are `ldd`-checked for unresolved libraries (catches missing package dependencies); RPM file ownership (`root`) and DEB `md5sums` are verified; `antigravity-ide --version` is run informationally.
- **aarch64**: `SMOKE_ARCH=aarch64 ./scripts/smoke_test.sh` runs the same checks under QEMU (`docker/setup-qemu-action` in CI).
- **Fallback**: If no container engine (Docker or Podman) is available, it performs structural header inspection using `rpm -qpi` and `dpkg-deb -I`.

---

## 6. Download Statistics & Analytics (`scripts/stats.py`)

The repository includes a dedicated CLI analytics tool to inspect download metrics:
```bash
# Pretty dashboard output
./scripts/stats.py

# Raw JSON output for automation
./scripts/stats.py --json
```

- Queries the GitHub Releases API (`https://api.github.com/repos/x3m-industries/antigravity-packages/releases`).
- Optional authentication: set `GH_TOKEN` or `GITHUB_TOKEN` to prevent rate limits.
- Breaks down downloads across:
  - **Package**: `antigravity-ide` vs `antigravity`
  - **Architecture**: `x86_64` vs `aarch64`
  - **Format**: `rpm` vs `deb`
  - Detailed asset table showing size and download count per release.

---

## 7. Guidelines for Agents Working in this Repository

### 7.1 Local Verification Commands
Before submitting any changes, always run the validation suite:

```bash
# 1. Run unit tests
python3 -m unittest discover tests -v

# 2. Validate Astro site type safety and static build
cd site && bun run check && bun run build && cd ..

# 3. Run ShellCheck on scripts (if shellcheck is available)
shellcheck --severity=warning scripts/generate_repos.sh scripts/smoke_test.sh scripts/verify_packages.sh scripts/check_pages_size.sh install.sh

# 4. Validate desktop entries (if desktop-file-utils is available)
desktop-file-validate desktop/*.desktop

# 5. Test upstream detection logic (safe read-only HTTP request)
python3 scripts/check_upstream.py
```

### 7.2 Safety & Best Practices for Agents
1. **Never Commit Large Binaries**: Never commit `.rpm`, `.deb`, `.tar.gz`, or `./dist` build artifacts to git. The `.gitignore` is configured to ignore `dist/`, `tmp/`, `site/dist/`, `site/node_modules/`, and package files. Releases host the binaries.
2. **Preserve Path Sanitization**: Google's upstream IDE tarballs expand to folders containing spaces (e.g. `Antigravity IDE/`). Any changes to `scripts/build_packages.py` must maintain sanitization (`app_dir = work_dir / "app_source"`) and path quoting.
3. **Synchronize Documentation, Templates & Installers**:
   - If changing package dependencies, repository URLs, or GPG keys, update:
     1. `README.md`
     2. `site/src/data/siteConfig.ts` (single source of truth for web pages)
     3. `install.sh`
     4. `scripts/generate_repos.sh`
4. **File Manager Integrations Are Package-Owned**: Nautilus/Caja/Dolphin/Nemo files and shell completions are installed by the `antigravity-ide` RPM/DEB from `desktop/`. `install.sh` must not write them (it only removes them on `--no-desktop-integrations` and installs `python3-nautilus`/`nautilus-python`).
5. **Desktop Entry Protocol Handlers**:
   - Keep `MimeType=...;x-scheme-handler/antigravity;` in `desktop/antigravity.desktop`.
   - Keep `MimeType=x-scheme-handler/antigravity-ide;` in `desktop/antigravity-ide-url-handler.desktop` with `NoDisplay=true`.
   These handlers are required for Google OAuth browser login redirects to work.
6. **GPG Key Integrity**:
   - Maintainer: `X3M Antigravity Packagers <packaging@x3m.industries>`
   - Fingerprint: `E83A 23BC 57FE 6953 E4B5  F465 7A48 CA4D 7E7B 6601`
   - Public keys are stored as `RPM-GPG-KEY-antigravity` (ASCII) and `antigravity.gpg` (binary keyring). Do not modify these files unless rotating keys.
