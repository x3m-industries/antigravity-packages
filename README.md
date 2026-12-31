# Google Antigravity for Linux

<p align="center">
  <img src="assets/logo.png" width="72" height="72" alt="Google Antigravity IDE" title="Antigravity IDE" style="border-radius: 16px; margin-right: 12px; vertical-align: middle;" />
  <img src="assets/hub-logo.png" width="72" height="72" alt="Google Antigravity App" title="Antigravity App" style="border-radius: 16px; vertical-align: middle;" />
</p>

<p align="center">
  <a href="https://github.com/x3m-industries/antigravity-packages"><img src="https://img.shields.io/github/stars/x3m-industries/antigravity-packages?style=flat&color=334155&logo=github&label=Stars" alt="GitHub Stars" /></a>
  <a href="https://github.com/x3m-industries/antigravity-packages/actions/workflows/build-and-publish.yml"><img src="https://img.shields.io/github/actions/workflow/status/x3m-industries/antigravity-packages/build-and-publish.yml?style=flat&label=Build" alt="Build Status" /></a>
  <a href="https://github.com/x3m-industries/antigravity-packages/releases"><img src="https://img.shields.io/github/downloads/x3m-industries/antigravity-packages/total?style=flat&color=2563eb&logo=github&label=Downloads" alt="Total Downloads" /></a>
  <a href="https://x3m-industries.github.io/antigravity-packages/"><img src="https://img.shields.io/badge/Repository-Online-059669?style=flat" alt="Repository Status" /></a>
  <img src="https://img.shields.io/badge/Arch-x86__64%20%7C%20aarch64-475569?style=flat" alt="Architectures" />
  <img src="https://img.shields.io/badge/GPG-Signed-0284c7?style=flat" alt="GPG Signed" />
</p>

<p align="center">
  Signed RPM (DNF / Zypper) and DEB (APT) repositories for Google Antigravity IDE, Antigravity App, and the <code>agy</code> CLI.<br />
  Synced daily with upstream Google releases for Fedora, Ubuntu, Debian, openSUSE, and Arch Linux.<br />
  Maintained by <a href="https://github.com/stevenceuppens"><strong>Steven Ceuppens</strong></a> at <a href="https://x3m.industries"><strong>X3M Industries</strong></a>.
</p>

```bash
# Universal Linux installer (interactive; selects IDE + App + CLI by default)
curl -fsSL https://x3m-industries.github.io/antigravity-packages/install.sh | bash
```

**Jump to:**
[Quick Install](#quick-installation) · [Fedora DNF](#fedora-dnf) · [Ubuntu APT](#ubuntu-apt) · [openSUSE Zypper](#opensuse-zypper) · [Arch Linux](#arch-linux) · [Desktop Integration](#desktop--shell-integration) · [Uninstall](#maintenance-status--uninstallation) · [Security](#security-trust--verification)

**Web Guides:**
[Home](https://x3m-industries.github.io/antigravity-packages/) · [Ubuntu](https://x3m-industries.github.io/antigravity-packages/ubuntu.html) · [Fedora](https://x3m-industries.github.io/antigravity-packages/fedora.html) · [openSUSE](https://x3m-industries.github.io/antigravity-packages/opensuse.html) · [Arch](https://x3m-industries.github.io/antigravity-packages/arch.html) · [Uninstall](https://x3m-industries.github.io/antigravity-packages/uninstall.html) · [Docs & CLI](https://x3m-industries.github.io/antigravity-packages/docs.html)

---

## Included Components

Google distributes standalone Linux tarballs for Antigravity IDE (and no official RPM repositories). This project packages both desktop apps into signed RPM and DEB repositories alongside the user-space CLI installer:

| Icon | Package / Command | Component | Highlights | Architectures | Official Docs |
| :---: | :--- | :--- | :--- | :--- | :--- |
| <img src="assets/logo.png" width="32" height="32" alt="Antigravity IDE" style="border-radius:8px;"> | **`antigravity-ide`** | **[Google Antigravity IDE](https://antigravity.google/product/antigravity-ide)** | AI-first desktop code editor. Native RPM/DEB, desktop entry, `antigravity-ide://` OAuth handler, file manager menus. | `x86_64`, `aarch64` / `arm64` | [IDE Docs](https://antigravity.google/product/antigravity-ide) |
| <img src="assets/hub-logo.png" width="32" height="32" alt="Antigravity App" style="border-radius:8px;"> | **`antigravity`** *(alias: `antigravity-app`)* | **[Google Antigravity App](https://antigravity.google/product/antigravity-2)** | Desktop agent platform (2.0). Native RPM/DEB (`Provides: antigravity-app`), desktop entry, `antigravity://` OAuth handler. | `x86_64`, `aarch64` / `arm64` | [App Docs](https://antigravity.google/product/antigravity-2) |
| <img src="assets/antigravity.png" width="32" height="32" alt="Antigravity CLI" style="border-radius:8px;"> | **`agy`** | **[Google Antigravity CLI](https://antigravity.google/docs/cli/reference)** | Terminal coding agent installed into `~/.local/bin/agy` with built-in background auto-updates. | `x86_64`, `aarch64` / `arm64` | [CLI Docs](https://antigravity.google/docs/cli/reference) |

---

## Why Native Packages vs. Raw Tarballs

Unpacking upstream tarballs directly into `/opt` skips your distribution's package database and breaks system integration:

| Capability | Raw Tarball Scripts (`/opt`) | X3M Native Repositories (RPM & DEB) |
| :--- | :--- | :--- |
| **Package Database** | Untracked files on disk | Tracked natively by **DNF, APT & Zypper** |
| **System Updates** | In-app updater fails on root-owned `/opt` | ✓ Standard `dnf update` / `apt upgrade` / `zypper update` |
| **Cryptographic Signing** | Unsigned archives | ✓ GPG-signed packages & metadata (`7A48CA4D7E7B6601`) |
| **Shared Libraries** | Manual missing-library fixes | ✓ Declared RPM soname & DEB (`t64`-compatible) dependencies |
| **Application Icons** | Generic fallback icon (App icon is inside `app.asar`) | ✓ 512×512 icons extracted during build and indexed in `hicolor` |
| **OAuth Redirects** | Broken browser login callbacks | ✓ Registered `antigravity://` & `antigravity-ide://` URI handlers |
| **Chromium Sandbox** | Crashes on Ubuntu 24.04+ restricted namespaces | ✓ Hardened `chrome-sandbox` permissions (`04755 root:root`) |
| **Desktop & Shell** | Minimal launcher | ✓ GNOME, KDE, Mint, MATE, COSMIC menus + Bash/Zsh completions |
| **Legacy Cleanup** | `$PATH` collisions from old `/opt` symlinks | ✓ Detects and cleans legacy `/opt` residue |
| **Clean Removal** | Orphaned files across `/usr` or `/opt` | ✓ Complete removal (`dnf remove`, `apt purge`, or `--uninstall`) |

### System Requirements
- **glibc**: `>= 2.28` (Ubuntu 20.04+, Debian 10+, Fedora 29+, RHEL/Rocky 8+, openSUSE Leap 15.2+)
- **libstdc++**: `>= 3.4.25`
- **Architectures**: `x86_64` (`amd64`) and `aarch64` (`arm64`)
- **Desktop Environments**: GNOME (Nautilus), KDE Plasma (Dolphin), Cinnamon (Nemo), MATE (Caja), COSMIC, XFCE

---

## Quick Installation

### Universal Installer (Interactive)
Detects your Linux distribution (Fedora, RHEL, CentOS, Ubuntu, Debian, Rocky, Alma, openSUSE), reports existing installs, and prompts for components with **all three selected by default**:

```bash
curl -fsSL https://x3m-industries.github.io/antigravity-packages/install.sh | bash
```

Press **Enter** to install the full suite (IDE + App + CLI), or enter specific numbers (for example `1, 3` for IDE and CLI).

#### Headless & CI Execution

> [!IMPORTANT]
> **Passing flags to piped scripts (`bash -s --`)**:
> When piping into `bash`, pass flags after `bash -s --` so they reach `install.sh` rather than `curl` or `bash` itself.

```bash
# 1. Install full suite without prompts (IDE + App + CLI)
curl -fsSL https://x3m-industries.github.io/antigravity-packages/install.sh | bash -s -- -y

# 2. Check installed versions and repository status (no sudo)
curl -fsSL https://x3m-industries.github.io/antigravity-packages/install.sh | bash -s -- --status

# 3. Uninstall helper-configured packages, repos, and integrations
curl -fsSL https://x3m-industries.github.io/antigravity-packages/install.sh | bash -s -- --uninstall

# 4. Install only the CLI ('agy') into ~/.local/bin/agy (no sudo)
curl -fsSL https://x3m-industries.github.io/antigravity-packages/install.sh | bash -s -- --cli-only

# 5. Print official Google tarball and package download URLs
curl -fsSL https://x3m-industries.github.io/antigravity-packages/install.sh | bash -s -- --print-downloads

# 6. Preview installation plan without making changes
curl -fsSL https://x3m-industries.github.io/antigravity-packages/install.sh | bash -s -- --dry-run
```

Process substitution works as well:
```bash
bash <(curl -fsSL https://x3m-industries.github.io/antigravity-packages/install.sh) --status
```

#### Command-Line Flags

| Option Flag | Description | Scope / Privileges |
| :--- | :--- | :--- |
| `-y`, `--yes`, `--non-interactive` | Run without prompts (installs IDE, App, CLI) | Sudo (desktop packages) |
| `--all` | Install all three components (IDE, App, CLI) | Sudo (desktop packages) |
| `--status` | Show installed components, versions, and repo status | User (no sudo) |
| `--print-downloads` | Print upstream tarball and package asset URLs | User (no sudo) |
| `--uninstall` | Remove helper-configured repos, packages, and integrations | Sudo |
| `--cli-only` | Install only `agy` into `~/.local/bin/agy` | User (no sudo) |
| `--ide-only` | Install only Antigravity IDE via RPM/DEB | Sudo |
| `--app-only`, `--hub-only` | Install only Antigravity App via RPM/DEB | Sudo |
| `--no-cli` | Skip `agy` CLI installation | Sudo |
| `--no-ide` | Skip Antigravity IDE installation | Sudo / User |
| `--no-app`, `--no-hub` | Skip Antigravity App installation | Sudo / User |
| `--no-nautilus` | Remove file manager integrations from the IDE package (alias: `--no-desktop-integrations`) | Sudo |
| `--dry-run` | Print planned actions and exit without changes | None |
| `-h`, `--help` | Show built-in help and examples | None |

---

### Manual Repository Setup

Prefer configuring repositories yourself without curl-to-bash? Dedicated guides are also published on the [website](https://x3m-industries.github.io/antigravity-packages/docs.html#manual-repos).

<a id="fedora-dnf"></a>
#### Fedora, RHEL & CentOS (DNF) — [Web Guide](https://x3m-industries.github.io/antigravity-packages/fedora.html)

```bash
# 1. Add the RPM repository definition
sudo curl -fsSL https://rpm.x3m.industries/rpm/antigravity.repo -o /etc/yum.repos.d/antigravity.repo

# 2. Install Antigravity IDE & App
sudo dnf install antigravity-ide antigravity

# 3. Update anytime
sudo dnf update antigravity-ide antigravity
```

<a id="ubuntu-apt"></a>
#### Ubuntu, Debian, Pop!_OS & Linux Mint (APT) — [Web Guide](https://x3m-industries.github.io/antigravity-packages/ubuntu.html)

```bash
# 1. Add the GPG keyring and DEB822 APT source
sudo mkdir -p /etc/apt/keyrings
sudo curl -fsSL https://apt.x3m.industries/deb/antigravity.gpg -o /etc/apt/keyrings/antigravity.gpg
sudo curl -fsSL https://apt.x3m.industries/deb/antigravity.sources -o /etc/apt/sources.list.d/antigravity.sources

# 2. Update index and install
sudo apt update
sudo apt install antigravity-ide antigravity

# 3. Update anytime
sudo apt update && sudo apt install --only-upgrade antigravity-ide antigravity
```

> [!NOTE]
> **Using Google's official APT repo for Antigravity App?** Google now provides an official Debian/Ubuntu APT repository (`antigravity-app` on [antigravity.google/download](https://antigravity.google/download)) for **Antigravity App only** (not Antigravity IDE, and no RPM/DNF/Zypper repo). You can use Google's official `antigravity-app` alongside `antigravity-ide` from this repository without conflicts — our `antigravity` package provides the `antigravity-app` alias for convenience without hijacking Google's package on `apt upgrade`.

<a id="opensuse-zypper"></a>
#### openSUSE Tumbleweed & Leap (Zypper) — [Web Guide](https://x3m-industries.github.io/antigravity-packages/opensuse.html)

```bash
# 1. Add the Zypper repository and import the GPG signing key
sudo zypper addrepo -f https://rpm.x3m.industries/rpm/ antigravity
sudo rpm --import https://rpm.x3m.industries/rpm/RPM-GPG-KEY-antigravity

# 2. Install Antigravity IDE & App
sudo zypper install antigravity-ide antigravity

# 3. Update anytime
sudo zypper refresh && sudo zypper update antigravity-ide antigravity
```

<a id="arch-linux"></a>
#### Arch Linux, Manjaro & EndeavourOS — [Web Guide](https://x3m-industries.github.io/antigravity-packages/arch.html)

- **Option 1 — User-space CLI (`agy`, no root):**
  ```bash
  curl -fsSL https://x3m-industries.github.io/antigravity-packages/install.sh | bash -s -- --cli-only
  ```
- **Option 2 — Native Arch PKGBUILD (`makepkg -si`):**
  ```bash
  git clone https://github.com/x3m-industries/antigravity-packages.git
  cd antigravity-packages/pkgbuild/antigravity-ide-bin && makepkg -si
  ```
- **Option 3 — Convert `.deb` with `debtap`:**
  ```bash
  curl -fsSLO https://github.com/x3m-industries/antigravity-packages/releases/latest/download/antigravity-ide_2.10.0-5643617398816768.1_amd64.deb
  debtap -u && debtap antigravity-ide_*.deb && sudo pacman -U antigravity-ide-*.pkg.tar.zst
  ```

---

## Standalone Package Downloads

Direct `.rpm` and `.deb` artifacts for offline or air-gapped environments are attached to every release:

| Application | Package Format | Direct Asset Link |
| :--- | :--- | :--- |
| **Antigravity IDE** | `.rpm` (`x86_64` / `aarch64`) | [Latest IDE .RPM](https://github.com/x3m-industries/antigravity-packages/releases/latest) |
| **Antigravity IDE** | `.deb` (`amd64` / `arm64`) | [Latest IDE .DEB](https://github.com/x3m-industries/antigravity-packages/releases/latest) |
| **Antigravity App** | `.rpm` (`x86_64` / `aarch64`) | [Latest App .RPM](https://github.com/x3m-industries/antigravity-packages/releases/latest) |
| **Antigravity App** | `.deb` (`amd64` / `arm64`) | [Latest App .DEB](https://github.com/x3m-industries/antigravity-packages/releases/latest) |

---

## Antigravity CLI (`agy`) Integration

Google's terminal agent (`agy`) installs into `$HOME/.local/bin/agy` without root privileges:

- **Built-in auto-updates:** Checks upstream every 15 minutes during normal CLI sessions and updates in place.
- **Zero conflict:** If `agy` is already installed, `install.sh` keeps it and reports its version. Running Google's official CLI script afterward also detects `~/.local/bin/agy` cleanly.

```bash
agy                                           # Start interactive terminal session
agy --add-dir ./my-project                    # Open with a specific project directory
agy -p "Review this file for memory leaks"    # Run a single non-interactive prompt
```

---

## Desktop & Shell Integration

Both packages install binaries and short CLI aliases under `/usr/bin`:

| Command | Target | Description | Scope |
| :--- | :--- | :--- | :--- |
| **`agy`** | Antigravity CLI | Terminal agent & background runner | User-space (`~/.local/bin/agy`) |
| **`agy-ide`** | Antigravity IDE | Alias for `/usr/bin/antigravity-ide` (e.g. `agy-ide .`) | System (`/usr/bin/agy-ide`) |
| **`agy-app`** | Antigravity App | Alias for `/usr/bin/antigravity` (`antigravity-app` & `agy-hub` also linked) | System (`/usr/bin/agy-app`) |

```bash
antigravity-ide ./my-project                  # Open a project folder
antigravity-ide --diff old.py new.py          # Open built-in diff viewer
antigravity                                   # Launch Antigravity App
```

### Included Desktop Features
- **OAuth URI Handlers:** Registers `antigravity-ide://` (`antigravity-ide-url-handler.desktop` with `NoDisplay=true`) and `antigravity://` so browser login redirects return to the app.
- **Workspace MIME Types:** Associates `.code-workspace` and `.antigravity-workspace` files via Shared MIME-info XML (`/usr/share/mime/packages/antigravity-ide-workspace.xml`).
- **Hardened Sandbox & AppArmor:** Sets `04755 root:root` on `chrome-sandbox` and ships Ubuntu 24.04+ AppArmor 4.0 `userns` profiles so Electron runs cleanly without `--no-sandbox`.
- **Multi-Size Icons & AppStream MetaInfo:** Installs spec-compliant `48×48` through `512×512` icons in `hicolor` (plus `/usr/share/pixmaps`) and AppStream XML for GNOME Software / KDE Discover.
- **Upgrade-Safe User Flags:** Place custom Electron/Wayland flags (e.g. `--enable-wayland-ime`) in `~/.config/antigravity-ide-flags.conf` or `~/.config/antigravity-flags.conf` (or `~/.config/antigravity-app-flags.conf`) to persist across updates.
- **Shell Completions:** Ships Bash (`/usr/share/bash-completion`) and Zsh (`/usr/share/zsh`) completions for both `antigravity-ide` and `agy-ide`.

### File Manager Right-Click Menus
The `antigravity-ide` package installs native context menu entries across desktop environments:
- **GNOME Files (Nautilus):** `/usr/share/nautilus-python/extensions/open-in-antigravity-ide.py` (Nautilus 4.x & 3.x; run `nautilus -q` if a restart is needed).
- **KDE Plasma (Dolphin):** `/usr/share/kio/servicemenus/open-in-antigravity-ide.desktop`.
- **Linux Mint / Cinnamon (Nemo):** `/usr/share/nemo/actions/open-in-antigravity-ide.nemo_action`.
- **MATE (Caja):** `/usr/share/caja-python/extensions/open-in-antigravity-ide.py`.
- **COSMIC Desktop:** Native workspace and text MIME registration (`text/plain`, `.code-workspace`, `.antigravity-workspace`) for `cosmic-files` and `cosmic-launcher`.
- **Opt-out:** Pass `--no-desktop-integrations` (or `--no-nautilus`) to `install.sh` to remove file manager extensions (subsequent package upgrades restore package-owned files):
  ```bash
  curl -fsSL https://x3m-industries.github.io/antigravity-packages/install.sh | bash -s -- --no-desktop-integrations
  ```

---

## Maintenance: Status & Uninstallation

See the dedicated [Linux Uninstall Guide](https://x3m-industries.github.io/antigravity-packages/uninstall.html) or run directly from your terminal:

```bash
# Inspect installed versions, repo files, GPG keys, and integrations (no sudo)
curl -fsSL https://x3m-industries.github.io/antigravity-packages/install.sh | bash -s -- --status

# Remove helper-configured packages, repos, keys, and integrations (preserves ~/.config and code folders)
curl -fsSL https://x3m-industries.github.io/antigravity-packages/install.sh | bash -s -- --uninstall
```

Manual package removal:
- **Ubuntu / Debian / Mint:** `sudo apt remove antigravity-ide antigravity && rm -f ~/.local/bin/agy`
- **Fedora / RHEL / AlmaLinux:** `sudo dnf remove antigravity-ide antigravity && rm -f ~/.local/bin/agy`
- **openSUSE:** `sudo zypper remove antigravity-ide antigravity && rm -f ~/.local/bin/agy`
- **Legacy `/opt` tarball cleanup:** `sudo rm -rf /opt/Antigravity* /opt/antigravity* && sudo rm -f /usr/local/bin/antigravity* && rm -f ~/.local/share/applications/antigravity*.desktop`

---

## LLM & AI Search Index (`llms.txt`)

Machine-readable documentation for coding assistants and search crawlers:
- **Summary:** [`https://x3m-industries.github.io/antigravity-packages/llms.txt`](https://x3m-industries.github.io/antigravity-packages/llms.txt)
- **Full Technical Guide:** [`https://x3m-industries.github.io/antigravity-packages/llms-full.txt`](https://x3m-industries.github.io/antigravity-packages/llms-full.txt)

---

## Security, Trust & Verification

1. **Unmodified Upstream Binaries:** Tarballs are fetched directly from Google's official download endpoints (`storage.googleapis.com` and `edgedl.me.gvt1.com`).
2. **Standard FHS Packaging:** Binaries are packaged as-is with standard `/usr/share` + `/usr/bin` paths, desktop entries, and icons.
3. **Public CI/CD:** Every release is built, GPG-signed, and smoke-tested in Fedora, Ubuntu, and openSUSE containers via [GitHub Actions](https://github.com/x3m-industries/antigravity-packages/actions).
4. **GPG Signing Key:**
   - **Packager:** `X3M Antigravity Packagers <packaging@x3m.industries>`
   - **Key ID:** `7A48CA4D7E7B6601`
   - **Fingerprint:** `E83A 23BC 57FE 6953 E4B5  F465 7A48 CA4D 7E7B 6601`
   - **Public Key:** [RPM-GPG-KEY-antigravity](https://x3m-industries.github.io/antigravity-packages/RPM-GPG-KEY-antigravity)

---

## Development & Automation

### Pipeline Overview
1. **Daily Check:** GitHub Actions runs at `02:30 UTC` to check [antigravity.google/download](https://antigravity.google/download) and upstream auto-updater endpoints.
2. **Delta Builds:** Only updated applications are rebuilt for `x86_64` and `aarch64`; unchanged packages are reused from the previous release.
3. **Signing, Smoke Tests & Publish:** Packages are GPG-signed, tested in containers, attached to a GitHub Release, and indexed into GitHub Pages (`repodata/` and APT `Packages.gz`).

### Local Development
Uses [mise](https://mise.jdx.dev/) for tool management:

```bash
git clone https://github.com/x3m-industries/antigravity-packages.git
cd antigravity-packages
mise install
python3 scripts/check_upstream.py
```

### Download Analytics
```bash
./scripts/stats.py         # Print download summary across package, format, and arch
./scripts/stats.py --json  # Export raw JSON metrics
```

---

<p align="center">
  Maintained by <a href="https://www.linkedin.com/in/stevenceuppens/"><strong>Steven Ceuppens</strong></a> at <a href="https://x3m.industries"><strong>X3M Industries</strong></a>
</p>
