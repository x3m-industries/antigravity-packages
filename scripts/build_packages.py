#!/usr/bin/env python3
"""
Package builder for Antigravity & Antigravity IDE.
Builds both .rpm and .deb packages from Google's official tarballs.
Supports x86_64 and aarch64 / arm64.
"""

import os
import sys
import hashlib
import shutil
import subprocess
import tarfile
import struct
import json
import argparse
import urllib.request
from pathlib import Path

def extract_asar_bytes(asar_path, target_file):
    """Read a specific top-level file's bytes from an Electron asar archive."""
    try:
        with open(asar_path, "rb") as f:
            buf = f.read(16)
            if len(buf) < 16:
                return None
            magic, header_size, header_json_size, header_len = struct.unpack('<IIII', buf)
            header_json = f.read(header_len).decode('utf-8', errors='ignore')
            header = json.loads(header_json)

            file_info = header.get("files", {}).get(target_file)
            if not file_info:
                return None

            offset = int(file_info["offset"])
            size = int(file_info["size"])
            payload_start = 8 + header_size
            f.seek(payload_start + offset)
            data = f.read(size)
            if len(data) != size:
                return None
            return data
    except Exception as e:
        print(f"Warning extracting {target_file} from {asar_path}: {e}")
        return None


def extract_asar_file(asar_path, target_file, output_path):
    """Extract a specific file from an Electron asar archive."""
    data = extract_asar_bytes(asar_path, target_file)
    if data is None:
        return False
    with open(output_path, "wb") as out:
        out.write(data)
    return True


def extract_asar_wm_class(asar_path):
    """Return the Wayland app_id / StartupWMClass derived from app.asar package.json desktopName."""
    data = extract_asar_bytes(asar_path, "package.json")
    if not data:
        return None
    try:
        pkg = json.loads(data.decode("utf-8"))
    except Exception:
        return None
    desktop_name = (pkg.get("desktopName") or "").strip()
    if not desktop_name:
        return None
    if desktop_name.endswith(".desktop"):
        desktop_name = desktop_name[:-len(".desktop")]
    return desktop_name or None


def sync_desktop_wm_class(desktop_template_path, output_path, wm_class):
    """Write a copy of desktop_template_path with StartupWMClass updated to wm_class."""
    text = Path(desktop_template_path).read_text(encoding="utf-8")
    if wm_class:
        lines = text.splitlines(keepends=True)
        replaced = False
        for idx, line in enumerate(lines):
            if line.startswith("StartupWMClass="):
                lines[idx] = f"StartupWMClass={wm_class}\n"
                replaced = True
                break
        if not replaced:
            lines.append(f"StartupWMClass={wm_class}\n")
        text = "".join(lines)
    Path(output_path).write_text(text, encoding="utf-8")
    return Path(output_path)

def download_file(url, output_path):
    print(f"Downloading {url} -> {output_path}")
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}
    )
    with urllib.request.urlopen(req) as resp, open(output_path, "wb") as out:
        shutil.copyfileobj(resp, out)
    print("Download complete.")

ICON_SIZES = (48, 64, 128, 256, 512)


def generate_icon_sizes(src_icon, out_dir, package_name, sizes=ICON_SIZES):
    """Generate PNG icons at standard hicolor dimensions from src_icon."""
    src_path = Path(src_icon)
    if not src_path.exists():
        return {}

    out_base = Path(out_dir)
    generated = {}

    try:
        from PIL import Image
        resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS", Image.BICUBIC)
        with Image.open(src_path) as img:
            rgba = img.convert("RGBA")
            for size in sizes:
                dest = out_base / f"{size}x{size}" / f"{package_name}.png"
                dest.parent.mkdir(parents=True, exist_ok=True)
                resized = rgba.resize((size, size), resample)
                resized.save(dest, format="PNG")
                generated[size] = dest
        return generated
    except ImportError:
        pass
    except Exception as exc:
        print(f"Warning: Pillow icon resize failed ({exc}); trying ImageMagick.")

    magick = shutil.which("magick") or shutil.which("convert")
    if magick:
        try:
            for size in sizes:
                dest = out_base / f"{size}x{size}" / f"{package_name}.png"
                dest.parent.mkdir(parents=True, exist_ok=True)
                subprocess.run(
                    [magick, str(src_path), "-resize", f"{size}x{size}!", str(dest)],
                    check=True,
                )
                generated[size] = dest
            return generated
        except Exception as exc:
            print(f"Warning: ImageMagick icon resize failed ({exc}); falling back to 512x512 copy.")

    print("Warning: neither Pillow nor ImageMagick is available; copying original icon as 512x512.")
    fallback = out_base / "512x512" / f"{package_name}.png"
    fallback.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src_path, fallback)
    return {512: fallback}


def make_flags_launcher(binary_path, flags_conf_name, extra_conf_name=None):
    """Return a bash launcher script reading user flags from ~/.config/<flags_conf_name>."""
    conf_files = [flags_conf_name]
    if extra_conf_name and extra_conf_name != flags_conf_name:
        conf_files.append(extra_conf_name)
    conf_list_bash = " ".join(f'"${{XDG_CONFIG_HOME:-$HOME/.config}}/{name}"' for name in conf_files)
    conf_comment = " and ".join(f"${{XDG_CONFIG_HOME:-$HOME/.config}}/{name}" for name in conf_files)
    return (
        "#!/usr/bin/env bash\n"
        "# Launcher wrapper reading optional user flags (comments '#' and blank lines ignored)\n"
        f"# from {conf_comment}\n"
        "USER_FLAGS=()\n"
        f"for FLAGS_FILE in {conf_list_bash}; do\n"
        '    if [ -r "$FLAGS_FILE" ]; then\n'
        '        while IFS= read -r line || [ -n "$line" ]; do\n'
        '            line="${line#"${line%%[![:space:]]*}"}"\n'
        '            line="${line%"${line##*[![:space:]]}"}"\n'
        '            [ -z "$line" ] && continue\n'
        '            [[ "$line" == "#"* ]] && continue\n'
        '            read -r -a parts <<< "$line"\n'
        '            USER_FLAGS+=("${parts[@]}")\n'
        '        done < "$FLAGS_FILE"\n'
        '    fi\n'
        "done\n"
        f'exec "{binary_path}" "${{USER_FLAGS[@]}}" "$@"\n'
    )


def make_bash_alias_completion(base_cmd, alias_cmd):
    """Return a bash completion file that loads base_cmd's completion and binds alias_cmd."""
    func_name = f"_{base_cmd}"
    return (
        f"# Load {base_cmd} completion and bind it to {alias_cmd}\n"
        f"declare -F {func_name} >/dev/null || . /usr/share/bash-completion/completions/{base_cmd}\n"
        f"complete -F {func_name} {alias_cmd}\n"
    )


def make_zsh_alias_completion(src_zsh_path, alias_cmd):
    """Return a standalone zsh completion script with #compdef rewritten for alias_cmd."""
    text = Path(src_zsh_path).read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    if lines and lines[0].startswith("#compdef "):
        lines[0] = f"#compdef {alias_cmd}\n"
    else:
        lines.insert(0, f"#compdef {alias_cmd}\n")
    return "".join(lines)


def resolve_app_binary(package_name, app_source_dir):
    """Return the relative path to the main application binary inside app_source_dir.

    Fails fast with FileNotFoundError if upstream renames or removes the expected
    executable so we never ship a launcher wrapper pointing at a missing file.
    """
    src_dir = Path(app_source_dir)
    if package_name == "antigravity":
        candidates = ("antigravity-app", "antigravity")
    elif package_name == "antigravity-ide":
        cli_bin = src_dir / "bin" / "antigravity-ide"
        if not cli_bin.is_file():
            raise FileNotFoundError(
                f"Expected CLI binary 'bin/antigravity-ide' not found in {src_dir}"
            )
        candidates = ("antigravity-ide",)
    else:
        raise ValueError(f"Unsupported package_name: {package_name}")

    for rel in candidates:
        if (src_dir / rel).is_file():
            return rel

    top_entries = sorted(p.name for p in src_dir.iterdir()) if src_dir.is_dir() else []
    raise FileNotFoundError(
        f"Expected binary for {package_name} not found in {src_dir} "
        f"(checked: {', '.join(candidates)}; top-level entries: {', '.join(top_entries)})"
    )


def split_version(version_full):
    """Split 2.5.5-4923483625488384 into version and release."""
    if "-" in version_full:
        parts = version_full.split("-", 1)
        return parts[0], parts[1]
    return version_full, "1"

def sanitize_tree_permissions(directory):
    """Ensure correct executable and file permissions for packaged tree.
    Directories -> 0755
    Executables (ELF binaries, scripts with shebang, binaries in bin/) -> 0755
    Regular files -> 0644
    """
    for root, dirs, files in os.walk(directory):
        for d in dirs:
            os.chmod(os.path.join(root, d), 0o755)
        for f in files:
            p = os.path.join(root, f)
            if os.path.islink(p):
                continue
            is_exec = False
            if f in ["antigravity", "antigravity-app", "antigravity-ide", "chrome-sandbox", "chrome_crashpad_handler", "language_server", "webm_encoder", "rg"] or f.startswith("language_server"):
                is_exec = True
            elif f.endswith(".sh") or "/bin/" in p or "/node_modules/.bin/" in p:
                is_exec = True
            else:
                try:
                    with open(p, "rb") as fp:
                        header = fp.read(4)
                        if header == b"\x7fELF" or header[:2] == b"#!":
                            is_exec = True
                except Exception:
                    pass
            
            os.chmod(p, 0o755 if is_exec else 0o644)

def build_rpm(package_name, version, release, arch, app_source_dir, output_dir, desktop_file, icon_file):
    rpm_arch = "aarch64" if arch in ["aarch64", "arm64", "arm"] else "x86_64"
    print(f"\n--- Building RPM: {package_name}-{version}-{release}.{rpm_arch}.rpm ---")
    work_dir = Path(f"/tmp/rpmbuild-work-{package_name}-{rpm_arch}")
    if work_dir.exists():
        shutil.rmtree(work_dir)
    
    rpm_root = work_dir / "rpmbuild"
    for sub in ["BUILD", "RPMS", "SOURCES", "SPECS", "SRPMS", "TMP"]:
        (rpm_root / sub).mkdir(parents=True, exist_ok=True)

    install_dest = f"/usr/share/{package_name}"
    app_bin_rel = resolve_app_binary(package_name, app_source_dir)
    bin_target = f"{install_dest}/bin/{package_name}" if package_name == "antigravity-ide" else f"{install_dest}/{app_bin_rel}"

    gen_dir = work_dir / "generated"
    gen_dir.mkdir(parents=True, exist_ok=True)

    icon_install = ""
    icon_files = ""
    icon_map = generate_icon_sizes(icon_file, work_dir / "icons", package_name)
    if icon_map:
        for size, src_png in sorted(icon_map.items()):
            icon_install += f"""
mkdir -p %{{buildroot}}/usr/share/icons/hicolor/{size}x{size}/apps
cp "{src_png}" %{{buildroot}}/usr/share/icons/hicolor/{size}x{size}/apps/{package_name}.png
chmod 0644 %{{buildroot}}/usr/share/icons/hicolor/{size}x{size}/apps/{package_name}.png
"""
            icon_files += f"/usr/share/icons/hicolor/{size}x{size}/apps/{package_name}.png\n"
        pix_src = icon_map.get(512) or next(iter(icon_map.values()))
        icon_install += f"""
mkdir -p %{{buildroot}}/usr/share/pixmaps
cp "{pix_src}" %{{buildroot}}/usr/share/pixmaps/{package_name}.png
chmod 0644 %{{buildroot}}/usr/share/pixmaps/{package_name}.png
"""
        icon_files += f"/usr/share/pixmaps/{package_name}.png\n"

    extra_install = ""
    extra_files = ""
    repo_root = Path(__file__).resolve().parent.parent
    desktop_dir = repo_root / "desktop"
    nautilus_src = desktop_dir / "nautilus" / "open-in-antigravity-ide.py"
    dolphin_src = desktop_dir / "dolphin" / "open-in-antigravity-ide.desktop"
    nemo_src = desktop_dir / "nemo" / "open-in-antigravity-ide.nemo_action"
    url_handler_src = desktop_dir / "antigravity-ide-url-handler.desktop"
    mime_src = desktop_dir / "mime" / "antigravity-ide-workspace.xml"
    metainfo_src = desktop_dir / "metainfo" / f"{package_name}.metainfo.xml"

    short_bin = "agy-ide" if package_name == "antigravity-ide" else "agy-app"
    legacy_short_bin = "" if package_name == "antigravity-ide" else "agy-hub"

    if metainfo_src.exists():
        extra_install += f"""
mkdir -p %{{buildroot}}/usr/share/metainfo
cp "{metainfo_src}" %{{buildroot}}/usr/share/metainfo/{package_name}.metainfo.xml
chmod 0644 %{{buildroot}}/usr/share/metainfo/{package_name}.metainfo.xml
"""
        extra_files += f"/usr/share/metainfo/{package_name}.metainfo.xml\n"

    if package_name == "antigravity":
        launcher_src = gen_dir / "antigravity-launcher"
        launcher_src.write_text(
            make_flags_launcher(
                f"{install_dest}/{app_bin_rel}",
                "antigravity-flags.conf",
                extra_conf_name="antigravity-app-flags.conf",
            ),
            encoding="utf-8",
        )
        bin_install = f"""mkdir -p "%{{buildroot}}/usr/bin"
cp "{launcher_src}" "%{{buildroot}}/usr/bin/{package_name}"
chmod 0755 "%{{buildroot}}/usr/bin/{package_name}"
ln -sf "/usr/bin/{package_name}" "%{{buildroot}}/usr/bin/antigravity-app"
ln -sf "/usr/bin/{package_name}" "%{{buildroot}}/usr/bin/{short_bin}"
ln -sf "/usr/bin/{package_name}" "%{{buildroot}}/usr/bin/{legacy_short_bin}"
"""
    else:
        gui_launcher_src = gen_dir / "antigravity-ide-gui"
        gui_launcher_src.write_text(
            make_flags_launcher(f"{install_dest}/{app_bin_rel}", "antigravity-ide-flags.conf"),
            encoding="utf-8",
        )
        bin_install = f"""mkdir -p "%{{buildroot}}{install_dest}/bin"
cp "{gui_launcher_src}" "%{{buildroot}}{install_dest}/bin/antigravity-ide-gui"
chmod 0755 "%{{buildroot}}{install_dest}/bin/antigravity-ide-gui"
mkdir -p "%{{buildroot}}/usr/bin"
ln -sf "{bin_target}" "%{{buildroot}}/usr/bin/{package_name}"
ln -sf "/usr/bin/{package_name}" "%{{buildroot}}/usr/bin/{short_bin}"
"""

    if package_name == "antigravity-ide":
        if url_handler_src.exists():
            extra_install += f"""
cp "{url_handler_src}" "%{{buildroot}}/usr/share/applications/antigravity-ide-url-handler.desktop"
chmod 0644 "%{{buildroot}}/usr/share/applications/antigravity-ide-url-handler.desktop"
"""
            extra_files += "/usr/share/applications/antigravity-ide-url-handler.desktop\n"

        if mime_src.exists():
            extra_install += f"""
mkdir -p %{{buildroot}}/usr/share/mime/packages
cp "{mime_src}" %{{buildroot}}/usr/share/mime/packages/antigravity-ide-workspace.xml
chmod 0644 %{{buildroot}}/usr/share/mime/packages/antigravity-ide-workspace.xml
"""
            extra_files += "/usr/share/mime/packages/antigravity-ide-workspace.xml\n"

        if nautilus_src.exists():
            extra_install += f"""
mkdir -p %{{buildroot}}/usr/share/nautilus-python/extensions
cp "{nautilus_src}" %{{buildroot}}/usr/share/nautilus-python/extensions/open-in-antigravity-ide.py
chmod 0644 %{{buildroot}}/usr/share/nautilus-python/extensions/open-in-antigravity-ide.py

mkdir -p %{{buildroot}}/usr/share/caja-python/extensions
cp "{nautilus_src}" %{{buildroot}}/usr/share/caja-python/extensions/open-in-antigravity-ide.py
chmod 0644 %{{buildroot}}/usr/share/caja-python/extensions/open-in-antigravity-ide.py
"""
            extra_files += """%dir /usr/share/nautilus-python
%dir /usr/share/nautilus-python/extensions
%dir /usr/share/caja-python
%dir /usr/share/caja-python/extensions
/usr/share/nautilus-python/extensions/open-in-antigravity-ide.py
/usr/share/caja-python/extensions/open-in-antigravity-ide.py
"""

        if dolphin_src.exists():
            extra_install += f"""
mkdir -p %{{buildroot}}/usr/share/kio/servicemenus
mkdir -p %{{buildroot}}/usr/share/kservices5/ServiceMenus
cp "{dolphin_src}" %{{buildroot}}/usr/share/kio/servicemenus/open-in-antigravity-ide.desktop
chmod 0644 %{{buildroot}}/usr/share/kio/servicemenus/open-in-antigravity-ide.desktop
ln -sf /usr/share/kio/servicemenus/open-in-antigravity-ide.desktop %{{buildroot}}/usr/share/kservices5/ServiceMenus/open-in-antigravity-ide.desktop
"""
            extra_files += """%dir /usr/share/kio
%dir /usr/share/kio/servicemenus
%dir /usr/share/kservices5
%dir /usr/share/kservices5/ServiceMenus
/usr/share/kio/servicemenus/open-in-antigravity-ide.desktop
/usr/share/kservices5/ServiceMenus/open-in-antigravity-ide.desktop
"""

        if nemo_src.exists():
            extra_install += f"""
mkdir -p %{{buildroot}}/usr/share/nemo/actions
cp "{nemo_src}" %{{buildroot}}/usr/share/nemo/actions/open-in-antigravity-ide.nemo_action
chmod 0644 %{{buildroot}}/usr/share/nemo/actions/open-in-antigravity-ide.nemo_action
"""
            extra_files += """%dir /usr/share/nemo
%dir /usr/share/nemo/actions
/usr/share/nemo/actions/open-in-antigravity-ide.nemo_action
"""

        bash_comp = Path(app_source_dir) / "resources" / "completions" / "bash" / "antigravity-ide"
        if bash_comp.exists():
            bash_alias_src = gen_dir / "agy-ide.bash"
            bash_alias_src.write_text(
                make_bash_alias_completion("antigravity-ide", "agy-ide"),
                encoding="utf-8",
            )
            extra_install += f"""
mkdir -p %{{buildroot}}/usr/share/bash-completion/completions
cp "%{{buildroot}}{install_dest}/resources/completions/bash/antigravity-ide" "%{{buildroot}}/usr/share/bash-completion/completions/antigravity-ide"
chmod 0644 "%{{buildroot}}/usr/share/bash-completion/completions/antigravity-ide"
cp "{bash_alias_src}" "%{{buildroot}}/usr/share/bash-completion/completions/agy-ide"
chmod 0644 "%{{buildroot}}/usr/share/bash-completion/completions/agy-ide"
"""
            extra_files += """/usr/share/bash-completion/completions/antigravity-ide
/usr/share/bash-completion/completions/agy-ide
"""

        zsh_comp = Path(app_source_dir) / "resources" / "completions" / "zsh" / "_antigravity-ide"
        if zsh_comp.exists():
            zsh_alias_src = gen_dir / "_agy-ide"
            zsh_alias_src.write_text(
                make_zsh_alias_completion(zsh_comp, "agy-ide"),
                encoding="utf-8",
            )
            extra_install += f"""
mkdir -p %{{buildroot}}/usr/share/zsh/site-functions
cp "%{{buildroot}}{install_dest}/resources/completions/zsh/_antigravity-ide" "%{{buildroot}}/usr/share/zsh/site-functions/_antigravity-ide"
chmod 0644 "%{{buildroot}}/usr/share/zsh/site-functions/_antigravity-ide"
cp "{zsh_alias_src}" "%{{buildroot}}/usr/share/zsh/site-functions/_agy-ide"
chmod 0644 "%{{buildroot}}/usr/share/zsh/site-functions/_agy-ide"
"""
            extra_files += """/usr/share/zsh/site-functions/_antigravity-ide
/usr/share/zsh/site-functions/_agy-ide
"""

    rpm_recommends = (
        "Recommends:     libsecret-1.so.0()(64bit)\n"
        "Recommends:     ((nautilus-python or python3-nautilus) if nautilus)"
        if package_name == "antigravity-ide"
        else "Provides:       antigravity-app = %{version}-%{release}\n"
        "Recommends:     libsecret-1.so.0()(64bit)\n"
        "Recommends:     (libayatana-appindicator3.so.1()(64bit) or libappindicator3.so.1()(64bit))"
    )
    mime_update_rpm = "update-mime-database /usr/share/mime &> /dev/null || true\n" if package_name == "antigravity-ide" else ""

    spec_content = f"""
%define _topdir {rpm_root}
%define _rpmdir {output_dir}
%define __strip /bin/true
%define __brp_mangle_shebangs %{{nil}}
%define __brp_python_bytecompile %{{nil}}
%define _missing_doc_files_terminate_build 0
%define _build_id_links none

Name:           {package_name}
Version:        {version}
Release:        {release}%{{?dist}}
Summary:        Google Antigravity - {"Agentic IDE" if "ide" in package_name else "Antigravity App (Agent Platform)"}
License:        Proprietary
URL:            https://antigravity.google
AutoReqProv:    no

# Soname-based dependencies resolve on both Fedora/RHEL and openSUSE (package names differ there)
Requires:       libgtk-3.so.0()(64bit), libnotify.so.4()(64bit), libnss3.so()(64bit), libasound.so.2()(64bit), libXss.so.1()(64bit), libgbm.so.1()(64bit), libxkbfile.so.1()(64bit), xdg-utils
{rpm_recommends}

%description
Google Antigravity packages distributed for Linux.

%install
mkdir -p "%{{buildroot}}{install_dest}"
cp -a "{app_source_dir}"/* "%{{buildroot}}{install_dest}/"

# Modes were normalized by sanitize_tree_permissions() before packaging and are
# preserved by cp -a; ownership is forced to root:root via defattr in the files section.
chmod 0755 "%{{buildroot}}{install_dest}"
if [ -f "%{{buildroot}}{install_dest}/chrome-sandbox" ]; then
    chmod 4755 "%{{buildroot}}{install_dest}/chrome-sandbox"
fi

# Launchers & /usr/bin symlinks
{bin_install}

# Desktop entry
mkdir -p "%{{buildroot}}/usr/share/applications"
cp "{desktop_file}" "%{{buildroot}}/usr/share/applications/{package_name}.desktop"
chmod 0644 "%{{buildroot}}/usr/share/applications/{package_name}.desktop"
{icon_install}
{extra_install}

%files
%defattr(-,root,root,-)
{install_dest}
/usr/bin/{package_name}
{f"/usr/bin/antigravity-app" if package_name == "antigravity" else ""}
/usr/bin/{short_bin}
{f"/usr/bin/{legacy_short_bin}" if legacy_short_bin else ""}
/usr/share/applications/{package_name}.desktop
{icon_files}
{extra_files}

%post
if [ -f "{install_dest}/chrome-sandbox" ]; then
    chmod 4755 "{install_dest}/chrome-sandbox" 2>/dev/null || true
fi
update-desktop-database /usr/share/applications &> /dev/null || true
{mime_update_rpm}gtk-update-icon-cache -f /usr/share/icons/hicolor &> /dev/null || true

%postun
update-desktop-database /usr/share/applications &> /dev/null || true
{mime_update_rpm}gtk-update-icon-cache -f /usr/share/icons/hicolor &> /dev/null || true
"""

    spec_file = rpm_root / "SPECS" / f"{package_name}.spec"
    with open(spec_file, "w") as f:
        f.write(spec_content)

    try:
        # Force RPM v4 package format so rpmsign writes legacy RPMSIGTAG_RSA (tag 268)
        # signatures recognized by rpm 4.x (openSUSE, RHEL 9, Fedora <= 42) as well as rpm 6.x.
        # Ubuntu 26.04's rpm 6 defaults to %_rpmformat 6 (RPMSIGTAG_OPENPGP, tag 278).
        subprocess.run(
            [
                "rpmbuild",
                "-bb",
                "--define", f"_topdir {rpm_root}",
                "--define", f"_rpmdir {output_dir}",
                "--define", f"_tmppath {rpm_root / 'TMP'}",
                "--define", "_rpmformat 4",
                "--target", rpm_arch,
                str(spec_file),
            ],
            check=True,
        )
    finally:
        # The build tree holds a full copy of the application (~1 GB)
        shutil.rmtree(work_dir, ignore_errors=True)
    print("RPM build successful.")

def build_deb(package_name, version, release, arch, app_source_dir, output_dir, desktop_file, icon_file):
    deb_arch = "arm64" if arch in ["aarch64", "arm64", "arm"] else "amd64"
    deb_version = f"{version}-{release}"
    print(f"\n--- Building DEB: {package_name}_{deb_version}_{deb_arch}.deb ---")

    stage_dir = Path(f"/tmp/debbuild-work-{package_name}-{deb_arch}") / f"{package_name}_{deb_version}_{deb_arch}"
    if stage_dir.exists():
        shutil.rmtree(stage_dir)

    install_dest = stage_dir / "usr" / "share" / package_name
    install_dest.mkdir(parents=True, exist_ok=True)
    shutil.copytree(app_source_dir, install_dest, symlinks=True, dirs_exist_ok=True)

    # Permissions
    sanitize_tree_permissions(install_dest)
    cs_bin = install_dest / "chrome-sandbox"
    if cs_bin.exists():
        try:
            os.chmod(cs_bin, 0o4755)
        except Exception:
            pass

    # Launchers & /usr/bin symlinks
    app_bin_rel = resolve_app_binary(package_name, app_source_dir)
    bin_dir = stage_dir / "usr" / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    short_bin = "agy-ide" if package_name == "antigravity-ide" else "agy-app"
    legacy_short_bin = "" if package_name == "antigravity-ide" else "agy-hub"
    if package_name == "antigravity":
        launcher_path = bin_dir / package_name
        launcher_path.write_text(
            make_flags_launcher(
                f"/usr/share/{package_name}/{app_bin_rel}",
                "antigravity-flags.conf",
                extra_conf_name="antigravity-app-flags.conf",
            ),
            encoding="utf-8",
        )
        os.chmod(launcher_path, 0o755)
        os.symlink(f"/usr/bin/{package_name}", bin_dir / "antigravity-app")
    else:
        gui_bin_dir = install_dest / "bin"
        gui_bin_dir.mkdir(parents=True, exist_ok=True)
        gui_launcher = gui_bin_dir / "antigravity-ide-gui"
        gui_launcher.write_text(
            make_flags_launcher(f"/usr/share/{package_name}/{app_bin_rel}", "antigravity-ide-flags.conf"),
            encoding="utf-8",
        )
        os.chmod(gui_launcher, 0o755)
        target_link = f"/usr/share/{package_name}/bin/{package_name}"
        os.symlink(target_link, bin_dir / package_name)

    os.symlink(f"/usr/bin/{package_name}", bin_dir / short_bin)
    if legacy_short_bin:
        os.symlink(f"/usr/bin/{package_name}", bin_dir / legacy_short_bin)

    # Desktop file
    apps_dir = stage_dir / "usr" / "share" / "applications"
    apps_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(desktop_file, apps_dir / f"{package_name}.desktop")
    os.chmod(apps_dir / f"{package_name}.desktop", 0o644)

    # Multi-size icons
    icon_map = generate_icon_sizes(icon_file, stage_dir.parent / "icons", package_name)
    if icon_map:
        for size, src_png in sorted(icon_map.items()):
            icon_dir = stage_dir / "usr" / "share" / "icons" / "hicolor" / f"{size}x{size}" / "apps"
            icon_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy(src_png, icon_dir / f"{package_name}.png")
            os.chmod(icon_dir / f"{package_name}.png", 0o644)
        pix_dir = stage_dir / "usr" / "share" / "pixmaps"
        pix_dir.mkdir(parents=True, exist_ok=True)
        pix_src = icon_map.get(512) or next(iter(icon_map.values()))
        shutil.copy(pix_src, pix_dir / f"{package_name}.png")
        os.chmod(pix_dir / f"{package_name}.png", 0o644)

    repo_root = Path(__file__).resolve().parent.parent
    desktop_dir = repo_root / "desktop"
    nautilus_src = desktop_dir / "nautilus" / "open-in-antigravity-ide.py"
    dolphin_src = desktop_dir / "dolphin" / "open-in-antigravity-ide.desktop"
    nemo_src = desktop_dir / "nemo" / "open-in-antigravity-ide.nemo_action"
    url_handler_src = desktop_dir / "antigravity-ide-url-handler.desktop"
    mime_src = desktop_dir / "mime" / "antigravity-ide-workspace.xml"
    metainfo_src = desktop_dir / "metainfo" / f"{package_name}.metainfo.xml"
    apparmor_src = desktop_dir / "apparmor" / package_name

    # AppStream MetaInfo
    if metainfo_src.exists():
        metainfo_dir = stage_dir / "usr" / "share" / "metainfo"
        metainfo_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy(metainfo_src, metainfo_dir / f"{package_name}.metainfo.xml")
        os.chmod(metainfo_dir / f"{package_name}.metainfo.xml", 0o644)

    # Ubuntu 24.04+ AppArmor profile (installed into /etc/apparmor.d in postinst only when ABI 4.0 exists)
    if apparmor_src.exists():
        shutil.copy(apparmor_src, install_dest / "apparmor-profile")
        os.chmod(install_dest / "apparmor-profile", 0o644)

    if package_name == "antigravity-ide":
        # URL handler desktop entry
        if url_handler_src.exists():
            shutil.copy(url_handler_src, apps_dir / "antigravity-ide-url-handler.desktop")
            os.chmod(apps_dir / "antigravity-ide-url-handler.desktop", 0o644)

        # Shared MIME-info for .antigravity-workspace / .code-workspace
        if mime_src.exists():
            mime_dir = stage_dir / "usr" / "share" / "mime" / "packages"
            mime_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy(mime_src, mime_dir / "antigravity-ide-workspace.xml")
            os.chmod(mime_dir / "antigravity-ide-workspace.xml", 0o644)

        # Nautilus & Caja
        if nautilus_src.exists():
            nautilus_dir = stage_dir / "usr" / "share" / "nautilus-python" / "extensions"
            nautilus_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy(nautilus_src, nautilus_dir / "open-in-antigravity-ide.py")
            os.chmod(nautilus_dir / "open-in-antigravity-ide.py", 0o644)

            caja_dir = stage_dir / "usr" / "share" / "caja-python" / "extensions"
            caja_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy(nautilus_src, caja_dir / "open-in-antigravity-ide.py")
            os.chmod(caja_dir / "open-in-antigravity-ide.py", 0o644)

        # KDE Dolphin Service Menu
        if dolphin_src.exists():
            kio_dir = stage_dir / "usr" / "share" / "kio" / "servicemenus"
            kio_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy(dolphin_src, kio_dir / "open-in-antigravity-ide.desktop")
            os.chmod(kio_dir / "open-in-antigravity-ide.desktop", 0o644)

            kservice_dir = stage_dir / "usr" / "share" / "kservices5" / "ServiceMenus"
            kservice_dir.mkdir(parents=True, exist_ok=True)
            os.symlink("/usr/share/kio/servicemenus/open-in-antigravity-ide.desktop", kservice_dir / "open-in-antigravity-ide.desktop")

        # Nemo Action
        if nemo_src.exists():
            nemo_dir = stage_dir / "usr" / "share" / "nemo" / "actions"
            nemo_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy(nemo_src, nemo_dir / "open-in-antigravity-ide.nemo_action")
            os.chmod(nemo_dir / "open-in-antigravity-ide.nemo_action", 0o644)

        # Shell completions
        bash_src = Path(app_source_dir) / "resources" / "completions" / "bash" / "antigravity-ide"
        if bash_src.exists():
            bash_dir = stage_dir / "usr" / "share" / "bash-completion" / "completions"
            bash_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy(bash_src, bash_dir / "antigravity-ide")
            os.chmod(bash_dir / "antigravity-ide", 0o644)
            (bash_dir / "agy-ide").write_text(
                make_bash_alias_completion("antigravity-ide", "agy-ide"),
                encoding="utf-8",
            )
            os.chmod(bash_dir / "agy-ide", 0o644)

        zsh_src = Path(app_source_dir) / "resources" / "completions" / "zsh" / "_antigravity-ide"
        if zsh_src.exists():
            zsh_dir = stage_dir / "usr" / "share" / "zsh" / "site-functions"
            zsh_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy(zsh_src, zsh_dir / "_antigravity-ide")
            os.chmod(zsh_dir / "_antigravity-ide", 0o644)
            (zsh_dir / "_agy-ide").write_text(
                make_zsh_alias_completion(zsh_src, "agy-ide"),
                encoding="utf-8",
            )
            os.chmod(zsh_dir / "_agy-ide", 0o644)

    # DEBIAN control
    debian_dir = stage_dir / "DEBIAN"
    debian_dir.mkdir(parents=True, exist_ok=True)

    # md5sums + Installed-Size (computed on the staged payload, excluding DEBIAN/)
    installed_bytes = 0
    md5_lines = []
    for root, dirs, files in os.walk(stage_dir):
        if Path(root) == stage_dir:
            dirs[:] = [d for d in dirs if d != "DEBIAN"]
        for name in sorted(files):
            path = Path(root) / name
            if path.is_symlink():
                continue
            installed_bytes += path.stat().st_size
            digest = hashlib.md5()
            with open(path, "rb") as fp:
                for chunk in iter(lambda: fp.read(1024 * 1024), b""):
                    digest.update(chunk)
            md5_lines.append(f"{digest.hexdigest()}  {path.relative_to(stage_dir).as_posix()}")
    installed_size_kb = (installed_bytes + 1023) // 1024
    with open(debian_dir / "md5sums", "w") as f:
        f.write("\n".join(sorted(md5_lines, key=lambda l: l.split("  ", 1)[1])) + "\n")

    if package_name == "antigravity-ide":
        dep_extra_deb = "Recommends: libsecret-1-0\nSuggests: python3-nautilus\n"
    else:
        dep_extra_deb = (
            f"Provides: antigravity-app (= {deb_version})\n"
            "Replaces: antigravity-app\n"
            "Conflicts: antigravity-app\n"
            "Recommends: libsecret-1-0, libayatana-appindicator3-1 | libappindicator3-1\n"
        )
    # libgtk-3-0 / libasound2 are provided by their t64 replacements on Ubuntu 24.04+ / Debian 13+
    control_content = f"""Package: {package_name}
Version: {deb_version}
Section: devel
Priority: optional
Architecture: {deb_arch}
Installed-Size: {installed_size_kb}
Depends: libgtk-3-0t64 | libgtk-3-0, libnotify4, libnss3, libxss1, libasound2t64 | libasound2, libgbm1, libxkbfile1, xdg-utils
{dep_extra_deb}Maintainer: X3M Antigravity Packagers <packaging@x3m.industries>
Homepage: https://github.com/x3m-industries/antigravity-packages
Description: Google Antigravity - {"Agentic IDE" if "ide" in package_name else "Antigravity App (Agent Platform)"}
 Google Antigravity packages for Debian and Ubuntu based distributions.
"""
    with open(debian_dir / "control", "w") as f:
        f.write(control_content)

    mime_update_deb = (
        "if command -v update-mime-database > /dev/null 2>&1; then\n"
        "    update-mime-database /usr/share/mime >/dev/null 2>&1 || true\n"
        "fi\n"
        if package_name == "antigravity-ide"
        else ""
    )

    postinst_content = f"""#!/bin/sh
set -e
if [ -f "/usr/share/{package_name}/chrome-sandbox" ]; then
    chown root:root "/usr/share/{package_name}/chrome-sandbox" 2>/dev/null || true
    chmod 4755 "/usr/share/{package_name}/chrome-sandbox" 2>/dev/null || true
fi
if [ -f "/etc/apparmor.d/abi/4.0" ] && [ -d "/etc/apparmor.d" ] && [ -f "/usr/share/{package_name}/apparmor-profile" ]; then
    cp "/usr/share/{package_name}/apparmor-profile" "/etc/apparmor.d/{package_name}"
    chmod 0644 "/etc/apparmor.d/{package_name}"
    if command -v apparmor_parser > /dev/null 2>&1 && command -v aa-enabled > /dev/null 2>&1 && aa-enabled --quiet 2>/dev/null; then
        apparmor_parser -r -T -W "/etc/apparmor.d/{package_name}" 2>/dev/null || true
    fi
fi
if command -v update-desktop-database > /dev/null 2>&1; then
    update-desktop-database /usr/share/applications || true
fi
{mime_update_deb}if command -v gtk-update-icon-cache > /dev/null 2>&1; then
    gtk-update-icon-cache -f /usr/share/icons/hicolor || true
fi
"""
    with open(debian_dir / "postinst", "w") as f:
        f.write(postinst_content)
    os.chmod(debian_dir / "postinst", 0o755)

    postrm_content = f"""#!/bin/sh
set -e
if [ "$1" = "remove" ] || [ "$1" = "purge" ]; then
    if [ -f "/etc/apparmor.d/{package_name}" ]; then
        if command -v apparmor_parser > /dev/null 2>&1 && command -v aa-enabled > /dev/null 2>&1 && aa-enabled --quiet 2>/dev/null; then
            apparmor_parser -R "/etc/apparmor.d/{package_name}" 2>/dev/null || true
        fi
        rm -f "/etc/apparmor.d/{package_name}"
    fi
fi
if command -v update-desktop-database > /dev/null 2>&1; then
    update-desktop-database /usr/share/applications || true
fi
{mime_update_deb}if command -v gtk-update-icon-cache > /dev/null 2>&1; then
    gtk-update-icon-cache -f /usr/share/icons/hicolor || true
fi
"""
    with open(debian_dir / "postrm", "w") as f:
        f.write(postrm_content)
    os.chmod(debian_dir / "postrm", 0o755)

    output_deb = Path(output_dir) / f"{package_name}_{deb_version}_{deb_arch}.deb"
    try:
        subprocess.run(["dpkg-deb", "--build", "--root-owner-group", str(stage_dir), str(output_deb)], check=True)
    finally:
        # The staging tree holds a full copy of the application (~1 GB)
        shutil.rmtree(stage_dir.parent, ignore_errors=True)
    print(f"DEB build successful: {output_deb}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", required=True, choices=["antigravity", "antigravity-ide"])
    parser.add_argument("--version-full", required=True)
    parser.add_argument("--url", required=True)
    parser.add_argument("--arch", default="x86_64")
    parser.add_argument("--output-dir", default="./dist/packages")
    parser.add_argument("--tarball", help="Optional local tarball path instead of downloading")
    parser.add_argument("--pkg-revision", help="Optional packaging release revision (e.g. 1)")
    args = parser.parse_args()

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    version, release = split_version(args.version_full)
    if args.pkg_revision:
        release = f"{release}.{args.pkg_revision}"
    work_dir = Path(f"/tmp/pkg-work-{args.package}-{args.arch}")
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    try:
        tar_path = args.tarball
        if not tar_path or not os.path.exists(tar_path):
            tar_path = str(work_dir / "download.tar.gz")
            download_file(args.url, tar_path)

        print(f"Extracting {tar_path}...")
        with tarfile.open(tar_path, "r:gz") as t:
            # Pin the filter so extraction semantics are identical on Python 3.12 (CI) and 3.14+
            # (whose default is the stricter "data" filter that strips special mode bits).
            if hasattr(tarfile, "tar_filter"):
                t.extractall(work_dir, filter="tar")
            else:
                t.extractall(work_dir)

        # Identify unpacked directory and rename it to a clean path with no spaces
        dirs = [d for d in work_dir.iterdir() if d.is_dir() and d.name != "app_source"]
        if len(dirs) != 1:
            raise SystemExit(
                f"Error: expected exactly one top-level directory in {tar_path}, "
                f"found {len(dirs)}: {sorted(d.name for d in dirs)}"
            )
        raw_dir = dirs[0]
        app_dir = work_dir / "app_source"
        raw_dir.rename(app_dir)
        print(f"App directory sanitized: {app_dir}")
        sanitize_tree_permissions(app_dir)

        # Desktop & icon setup
        repo_root = Path(__file__).resolve().parent.parent
        desktop_file = repo_root / "desktop" / f"{args.package}.desktop"
        icon_file = work_dir / f"{args.package}.png"

        if args.package == "antigravity-ide":
            ide_icon = app_dir / "resources" / "app" / "resources" / "linux" / "code.png"
            if ide_icon.exists() and ide_icon.stat().st_size > 0:
                shutil.copy(ide_icon, icon_file)
            else:
                fallback_icon = repo_root / "assets" / "logo.png"
                if not fallback_icon.exists():
                    fallback_icon = repo_root / "assets" / "icon.png"
                if fallback_icon.exists():
                    print(f"Using fallback icon: {fallback_icon}")
                    shutil.copy(fallback_icon, icon_file)
        else:
            asar_path = app_dir / "resources" / "app.asar"
            extracted = False
            if asar_path.exists():
                extracted = extract_asar_file(str(asar_path), "icon.png", str(icon_file))
                wm_class = extract_asar_wm_class(str(asar_path))
                if wm_class:
                    synced_desktop = work_dir / f"{args.package}.desktop"
                    sync_desktop_wm_class(desktop_file, synced_desktop, wm_class)
                    desktop_file = synced_desktop
                    print(f"Synced StartupWMClass={wm_class} from app.asar desktopName")
            if not extracted or not icon_file.exists() or icon_file.stat().st_size == 0:
                fallback_icon = repo_root / "assets" / "icon.png"
                if fallback_icon.exists():
                    print(f"Using fallback icon: {fallback_icon}")
                    shutil.copy(fallback_icon, icon_file)

        # Build RPM
        build_rpm(args.package, version, release, args.arch, str(app_dir), str(out_dir), str(desktop_file), str(icon_file))

        # Build DEB if dpkg-deb available
        if shutil.which("dpkg-deb"):
            build_deb(args.package, version, release, args.arch, str(app_dir), str(out_dir), str(desktop_file), str(icon_file))
        else:
            print("Note: dpkg-deb not found on this system, skipping local DEB build.")
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)

if __name__ == "__main__":
    main()
