#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# Package Smoke Test for Antigravity & Antigravity IDE
# Validates that generated .rpm and .deb packages install and integrate cleanly.
#
# Usage: smoke_test.sh [PKG_DIR]
# Env:   SMOKE_ARCH=x86_64|aarch64  Architecture to test (default: host arch).
#                                   Non-native arches run through QEMU emulation
#                                   (e.g. docker/setup-qemu-action in CI).
# ==============================================================================

PKG_DIR="${1:-./dist/packages}"

if [ ! -d "${PKG_DIR}" ]; then
    echo "Error: Package directory '${PKG_DIR}' does not exist." >&2
    exit 1
fi

case "${SMOKE_ARCH:-$(uname -m)}" in
    x86_64|amd64)  RPM_ARCH="x86_64";  DEB_ARCH="amd64"; PLATFORM="linux/amd64" ;;
    aarch64|arm64) RPM_ARCH="aarch64"; DEB_ARCH="arm64"; PLATFORM="linux/arm64" ;;
    *) echo "Error: unsupported SMOKE_ARCH '${SMOKE_ARCH:-$(uname -m)}'." >&2; exit 1 ;;
esac

ENGINE=""
if command -v docker > /dev/null 2>&1; then
    ENGINE="docker"
elif command -v podman > /dev/null 2>&1; then
    ENGINE="podman"
fi

echo "=== Running Package Smoke Tests (${RPM_ARCH}) ==="
echo "Package directory: ${PKG_DIR}"
echo "Container runtime: ${ENGINE:-None (inspect only)}"

for pkg in "${PKG_DIR}"/*.rpm; do
    [ -e "${pkg}" ] || continue
    echo "Inspecting RPM: $(basename "${pkg}")..."
    if command -v rpm > /dev/null 2>&1; then
        rpm -qpi "${pkg}" > /dev/null
        rpm_fmt=$(rpm -qp --qf '%{RPMFORMAT}\n' "${pkg}" 2>/dev/null || echo "")
        if [ -n "${rpm_fmt}" ] && [ "${rpm_fmt}" != "4" ]; then
            echo "ERROR: ${pkg} has RPMFORMAT=${rpm_fmt}, expected 4 (required for rpm 4.x compatibility)" >&2
            exit 1
        fi
        rpm_listing=$(rpm -qlvp "${pkg}" 2>/dev/null || true)
        if grep -q "chrome-sandbox" <<< "${rpm_listing}"; then
            perms=$(grep "chrome-sandbox" <<< "${rpm_listing}" | awk '{print $1}')
            if [[ "$perms" == *"-rwsr-xr-x"* ]]; then
                echo "  ✓ chrome-sandbox packaged with SUID mode 4755 (-rwsr-xr-x)"
            else
                echo "ERROR: chrome-sandbox in ${pkg} does not have SUID mode 4755 (found ${perms})" >&2
                exit 1
            fi
        fi
    fi
done

for pkg in "${PKG_DIR}"/*.deb; do
    [ -e "${pkg}" ] || continue
    echo "Inspecting DEB: $(basename "${pkg}")..."
    if command -v dpkg-deb > /dev/null 2>&1; then
        dpkg-deb -I "${pkg}" > /dev/null
        tmp_ctrl=$(mktemp -d)
        if dpkg-deb -e "${pkg}" "${tmp_ctrl}" 2>/dev/null; then
            if [ -f "${tmp_ctrl}/postinst" ] && grep -q "chmod 4755" "${tmp_ctrl}/postinst"; then
                echo "  ✓ deb postinst configures SUID permissions (chmod 4755)"
            else
                rm -rf "${tmp_ctrl}"
                echo "ERROR: deb postinst in ${pkg} does not configure SUID permissions (chmod 4755)" >&2
                exit 1
            fi
        fi
        rm -rf "${tmp_ctrl}"
    fi
done

if [ -z "${ENGINE}" ]; then
    echo "No container engine available (docker/podman). Skipping container install tests."
    exit 0
fi

SELINUX_FLAG=""
if [ "${ENGINE}" = "podman" ]; then
    SELINUX_FLAG=",Z"
fi

PKG_DIR_ABS="$(cd "${PKG_DIR}" && pwd)"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "${SCRIPT_DIR}")"
RPM_GPG_KEY="${REPO_ROOT}/RPM-GPG-KEY-antigravity"
REQUIRE_RPM_SIG="${REQUIRE_RPM_SIG:-false}"

# Which apps are present for this architecture decides what must be installed and verified
has_pkg() { compgen -G "${PKG_DIR_ABS}/$1" > /dev/null; }

# Shared in-container verification. Every expected file is REQUIRED: a missing binary,
# desktop entry or unresolved shared library fails the smoke test.
read -r -d '' VERIFY_COMMON <<'VERIFY_EOF' || true
fail() { echo "ERROR: $*" >&2; exit 1; }

verify_app() {
    local name="$1" bin="$2" short="$3" desktop="$4" dir="/usr/share/$1"

    test -x "$bin" || fail "$bin is missing or not executable"
    echo "  ✓ $bin is executable"
    test -x "$short" || fail "$short is missing or not executable"
    echo "  ✓ $short is executable"
    test -e "/usr/share/applications/$desktop" || fail "/usr/share/applications/$desktop not installed"
    echo "  ✓ /usr/share/applications/$desktop installed"
    test -e "/usr/share/metainfo/$name.metainfo.xml" || fail "/usr/share/metainfo/$name.metainfo.xml not installed"
    echo "  ✓ /usr/share/metainfo/$name.metainfo.xml installed"
    test -s "/usr/share/icons/hicolor/512x512/apps/$name.png" || fail "/usr/share/icons/hicolor/512x512/apps/$name.png missing or empty"
    for sz in 48x48 64x64 128x128 256x256 512x512; do
        icon_p="/usr/share/icons/hicolor/$sz/apps/$name.png"
        if [ -e "$icon_p" ]; then
            test -s "$icon_p" || fail "$icon_p is empty"
        fi
    done
    test -s "/usr/share/pixmaps/$name.png" || fail "/usr/share/pixmaps/$name.png missing or empty"
    echo "  ✓ application icons installed ($name.png)"

    echo "Verifying chrome-sandbox SUID permissions ($name)..."
    cs="$dir/chrome-sandbox"
    if [ -f "$cs" ]; then
        perms=$(stat -c "%a" "$cs")
        if [ "$perms" != "4755" ]; then
            echo "ERROR: $cs has permissions $perms, expected 4755" >&2
            exit 1
        fi
        echo "  ✓ $cs has correct SUID permissions (4755)"
    fi

    echo "Verifying shared libraries resolve ($name)..."
    command -v ldd > /dev/null 2>&1 || fail "ldd not available in container"
    bad=0
    while IFS= read -r f; do
        head -c 4 "$f" | grep -aq "ELF" || continue
        unresolved=$(ldd "$f" 2>/dev/null | grep "not found" || true)
        if [ -n "$unresolved" ]; then
            echo "ERROR: $f has unresolved libraries:" >&2
            echo "$unresolved" >&2
            bad=1
        fi
    done < <(find "$dir" -maxdepth 1 -type f \( -perm -u+x -o -name "*.so*" \))
    [ "$bad" -eq 0 ] || fail "unresolved shared libraries in $dir (missing package dependency?)"
    echo "  ✓ all shared libraries resolve in $dir"
}

verify_flags_wrapper() {
    local wrapper="$1"
    test -x "$wrapper" || fail "$wrapper is missing or not executable"
    local target
    target=$(sed -n 's/^exec "\(\/[^"]*\)".*/\1/p' "$wrapper" | head -n 1)
    [ -n "$target" ] || fail "$wrapper does not contain an absolute exec target"
    test -x "$target" || fail "$wrapper exec target '$target' is missing or not executable"
    head -c 4 "$target" | grep -aq "ELF" || fail "$wrapper exec target '$target' is not an ELF executable"
    echo "  ✓ $wrapper -> $target (executable ELF)"
}

verify_ide_integrations() {
    echo "Verifying IDE desktop integrations..."
    verify_flags_wrapper /usr/share/antigravity-ide/bin/antigravity-ide-gui
    for f in \
        /usr/share/applications/antigravity-ide-url-handler.desktop \
        /usr/share/mime/packages/antigravity-ide-workspace.xml \
        /usr/share/nautilus-python/extensions/open-in-antigravity-ide.py \
        /usr/share/caja-python/extensions/open-in-antigravity-ide.py \
        /usr/share/kio/servicemenus/open-in-antigravity-ide.desktop \
        /usr/share/nemo/actions/open-in-antigravity-ide.nemo_action; do
        test -e "$f" || fail "$f not installed"
        echo "  ✓ $f installed"
    done
    grep -q "complete -F _antigravity-ide agy-ide" /usr/share/bash-completion/completions/agy-ide || fail "agy-ide bash completion missing binding"
    echo "  ✓ agy-ide bash completion binds _antigravity-ide"
    head -n 1 /usr/share/zsh/site-functions/_agy-ide | grep -q "^#compdef agy-ide$" || fail "_agy-ide zsh completion missing #compdef agy-ide"
    echo "  ✓ _agy-ide zsh completion declares #compdef agy-ide"
}

verify_launch() {
    # Informational: report whether the CLI starts headless; does not gate the release
    if timeout 60 "$1" --version > /tmp/launch.out 2>&1; then
        echo "  ✓ $1 --version: $(head -n 1 /tmp/launch.out)"
    else
        echo "  ! $1 --version did not succeed headless (informational):" >&2
        head -n 5 /tmp/launch.out >&2 || true
    fi
}

if [ "${EXPECT_HUB:-0}" = 1 ]; then
    verify_app antigravity /usr/bin/antigravity /usr/bin/agy-app antigravity.desktop
    verify_flags_wrapper /usr/bin/antigravity
    test -x /usr/bin/antigravity-app || fail "/usr/bin/antigravity-app alias symlink is missing or not executable"
    echo "  ✓ /usr/bin/antigravity-app alias symlink is executable"
    test -x /usr/bin/agy-hub || fail "/usr/bin/agy-hub compatibility symlink is missing or not executable"
    echo "  ✓ /usr/bin/agy-hub compatibility symlink is executable"
fi
if [ "${EXPECT_IDE:-0}" = 1 ]; then
    verify_app antigravity-ide /usr/bin/antigravity-ide /usr/bin/agy-ide antigravity-ide.desktop
    verify_ide_integrations
    verify_launch /usr/bin/antigravity-ide
fi
VERIFY_EOF

EXPECT_IDE=0
EXPECT_HUB=0

# 1. Fedora / RPM Installation Test
if has_pkg "*${RPM_ARCH}.rpm"; then
    EXPECT_IDE=0; EXPECT_HUB=0
    has_pkg "antigravity-ide-[0-9]*.${RPM_ARCH}.rpm" && EXPECT_IDE=1
    has_pkg "antigravity-[0-9]*.${RPM_ARCH}.rpm" && EXPECT_HUB=1

    echo -e "\n---> [1/3] Testing RPM installation in Fedora container (${PLATFORM})..."
    RPM_SCRIPT='
        set -euo pipefail
        echo "Installing packages with DNF..."
        dnf_ok=false
        for attempt in 1 2 3; do
            if dnf install -y /packages/*'"${RPM_ARCH}"'.rpm glibc-common; then
                dnf_ok=true
                break
            fi
            echo "DNF install failed (attempt ${attempt}/3); refreshing metadata and retrying..." >&2
            dnf clean metadata || true
            sleep $((attempt * 10))
        done
        [ "$dnf_ok" = "true" ] || { echo "ERROR: dnf install failed after 3 attempts" >&2; exit 1; }

        echo "Verifying package database..."
        if [ "$EXPECT_HUB" = 1 ]; then
            rpm -q antigravity
            rpm -q --provides antigravity | grep -q "^antigravity-app = " || {
                echo "ERROR: antigravity RPM does not provide antigravity-app alias" >&2
                exit 1
            }
        fi
        [ "$EXPECT_IDE" = 1 ] && rpm -q antigravity-ide
        if [ "$EXPECT_IDE" = 1 ] && rpm -q nautilus > /dev/null 2>&1; then
            echo "ERROR: antigravity-ide unexpectedly pulled in nautilus!" >&2
            exit 1
        fi

        echo "Verifying installed file ownership..."
        bad_owner=$(rpm -qa --qf "[%{FILEUSERNAME}\n]" antigravity antigravity-ide 2>/dev/null | grep -v "^root$" | head -n 1 || true)
        [ -z "$bad_owner" ] || { echo "ERROR: package has files not owned by root (found owner $bad_owner)" >&2; exit 1; }

        '
    # shellcheck disable=SC2016
    "${ENGINE}" run --rm --platform "${PLATFORM}" \
        -e "EXPECT_IDE=${EXPECT_IDE}" -e "EXPECT_HUB=${EXPECT_HUB}" \
        -v "${PKG_DIR_ABS}:/packages:ro${SELINUX_FLAG}" \
        docker.io/library/fedora:latest bash -c "${RPM_SCRIPT}
        ${VERIFY_COMMON}
        echo \"RPM installation smoke test PASSED!\"
        "

    # 2. openSUSE Tumbleweed (rpm 4.x) Signature Verification Test
    # Guards against RPM v6 (RPMSIGTAG_OPENPGP, tag 278) regressions that rpm 4.x ignores as unsigned.
    if [ -f "${RPM_GPG_KEY}" ]; then
        echo -e "\n---> [2/3] Verifying RPM v4 signatures in openSUSE Tumbleweed container (${PLATFORM})..."
        SUSE_SCRIPT='
            set -euo pipefail
            rpm --version
            rpm --import /keys/RPM-GPG-KEY-antigravity
            for pkg in /packages/*'"${RPM_ARCH}"'.rpm; do
                echo "Checking signature: $(basename "$pkg")"
                out=$(rpm -Kv "$pkg")
                echo "$out"
                if ! echo "$out" | grep -qiE "Header .*Signature.*: OK"; then
                    if [ "${REQUIRE_RPM_SIG:-false}" = "true" ]; then
                        echo "ERROR: rpm 4.x did not verify a header OpenPGP/RSA signature on $pkg" >&2
                        exit 1
                    else
                        echo "Warning: $pkg has no verified header signature (set REQUIRE_RPM_SIG=true to enforce)." >&2
                    fi
                fi
            done
            echo "openSUSE rpm 4.x signature check PASSED!"
        '
        # shellcheck disable=SC2016
        "${ENGINE}" run --rm --platform "${PLATFORM}" \
            -e "REQUIRE_RPM_SIG=${REQUIRE_RPM_SIG}" \
            -v "${PKG_DIR_ABS}:/packages:ro${SELINUX_FLAG}" \
            -v "${RPM_GPG_KEY}:/keys/RPM-GPG-KEY-antigravity:ro${SELINUX_FLAG}" \
            docker.io/opensuse/tumbleweed:latest bash -c "${SUSE_SCRIPT}"
    fi
fi

# 3. Ubuntu / DEB Installation Test
if has_pkg "*_${DEB_ARCH}.deb"; then
    EXPECT_IDE=0; EXPECT_HUB=0
    has_pkg "antigravity-ide_[0-9]*_${DEB_ARCH}.deb" && EXPECT_IDE=1
    has_pkg "antigravity_[0-9]*_${DEB_ARCH}.deb" && EXPECT_HUB=1

    echo -e "\n---> [3/3] Testing DEB installation in Ubuntu container (${PLATFORM})..."
    DEB_SCRIPT='
        set -euo pipefail
        apt_ok=false
        for attempt in 1 2 3; do
            echo "Updating apt indexes and installing packages (attempt ${attempt}/3)..."
            if apt-get update -qq -o Acquire::Retries=3 && \
               DEBIAN_FRONTEND=noninteractive apt-get install -y -o Acquire::Retries=3 /packages/*_'"${DEB_ARCH}"'.deb; then
                apt_ok=true
                break
            fi
            echo "APT install failed (attempt ${attempt}/3); clearing apt lists and retrying..." >&2
            rm -rf /var/lib/apt/lists/*
            sleep $((attempt * 10))
        done
        [ "$apt_ok" = "true" ] || { echo "ERROR: apt-get install failed after 3 attempts" >&2; exit 1; }

        echo "Verifying package database..."
        if [ "$EXPECT_HUB" = 1 ]; then
            dpkg -s antigravity > /dev/null
            dpkg -s antigravity | grep -q "^Provides:.*antigravity-app" || {
                echo "ERROR: antigravity DEB does not provide antigravity-app alias" >&2
                exit 1
            }
        fi
        [ "$EXPECT_IDE" = 1 ] && dpkg -s antigravity-ide > /dev/null
        if [ "$EXPECT_IDE" = 1 ] && dpkg -s nautilus > /dev/null 2>&1; then
            echo "ERROR: antigravity-ide unexpectedly pulled in nautilus!" >&2
            exit 1
        fi
        [ "$EXPECT_HUB" = 1 ] && test -s /usr/share/antigravity/apparmor-profile
        [ "$EXPECT_IDE" = 1 ] && test -s /usr/share/antigravity-ide/apparmor-profile

        echo "Verifying package file integrity (md5sums)..."
        if command -v dpkg > /dev/null && dpkg --verify antigravity antigravity-ide 2>/dev/null | grep -q .; then
            dpkg --verify antigravity antigravity-ide >&2 || true
            echo "ERROR: dpkg --verify reported modified files" >&2
            exit 1
        fi

        '
    # shellcheck disable=SC2016
    "${ENGINE}" run --rm --platform "${PLATFORM}" \
        -e "EXPECT_IDE=${EXPECT_IDE}" -e "EXPECT_HUB=${EXPECT_HUB}" \
        -v "${PKG_DIR_ABS}:/packages:ro${SELINUX_FLAG}" \
        docker.io/library/ubuntu:24.04 bash -c "${DEB_SCRIPT}
        ${VERIFY_COMMON}
        echo \"DEB installation smoke test PASSED!\"
        "
fi

echo -e "\n=== All Package Smoke Tests Completed Successfully! ==="
