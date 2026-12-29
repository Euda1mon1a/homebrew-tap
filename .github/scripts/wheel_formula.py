"""Write a Formula/<name>.rb that installs a Python app from the exact wheels in its uv.lock.

Usage: python3 .github/scripts/wheel_formula.py <formula> <project checkout at the release tag> <version> \
           Formula/<formula>.rb [python minor, default 3.14]
Needs uv and the `packaging` module. Run it for each release of that project; it is not in the weekly bump.
The resource set is `uv export --locked` filtered by markers for CPython on macOS arm64; each
resource is the lock's wheel for that Python (cpXY, then abi3, then pure), with the lock's sha256.
The project's wheel comes from PyPI. CAC_SIGN_WHEEL_SOURCE=github selects the
matching public release asset for cac-sign. Resource checksums always come from uv.lock.
"""
import ast, hashlib, json, re, subprocess, sys, tomllib, urllib.request, ssl, os
from packaging.markers import Marker

# Per-formula text. Everything else (resources, install) is shared.
FORMULAS = {
    "cac-sign": {
        "dist": "cac-sign",
        "class": "CacSign",
        "desc": "Convert Word forms, detect fields, fill and CAC-sign PDFs",
        "license": "MIT",
        "depends": [],
        "comment": """\
  # The exact wheels in cac-sign's uv.lock for Python {py} on Apple silicon, so this installs
  # what the project tests and its security review covered. Several are compiled (cryptography,
  # pikepdf, pyobjc, python-pkcs11, lxml), and their pinned builds are what was tested.
  # Regenerate on each release with .github/scripts/cac_sign_formula.py.
""",
        "link": """\
    bin.install_symlink libexec/"bin/cac-sign"
""",
        "caveats": """\
  def caveats
    <<~EOS
      To add the Finder Quick Actions ("CAC Sign" and "CAC Sign…") and your details for forms, run:
        cac-sign --setup
      DOCX conversion also needs LibreOffice installed in /Applications or on PATH.
    EOS
  end
""",
        "test": """\
  test do
    assert_equal "cac-sign #{version}", shell_output("#{bin}/cac-sign --version").strip
    assert_match "usage: cac-sign", shell_output("#{bin}/cac-sign --help")
    assert_match "No signatures recorded yet", shell_output("#{bin}/cac-sign --history")
    system libexec/"bin/python", "-c",
           "import cac_sign_app as a; a._modules(); import cac_sign_editor, cac_sign_finder, pdf_readers, document_inputs, field_detection, wet_to_cac, Quartz, Security"
  end
""",
    },
    "marquetry": {
        "dist": "marquetry-svg",
        "class": "Marquetry",
        "macos": "macos: :monterey",  # scikit-learn and scipy target macOS 12.
        "desc": "Turn a flat logo into one-path-per-colour SVGs for multi-colour 3D printing",
        "license": "GPL-3.0-or-later",
        "depends": ['depends_on "maturin" => :build', 'depends_on "rust" => :build'],
        # vtracer's wheel is a Rust dylib with no header room, so brew can't rewrite its install
        # name; built here from the locked sdist with room to spare.
        "from_source": ["vtracer"],
        "comment": """\
  # The exact wheels in marquetry's uv.lock for Python {py} on Apple silicon. Several are
  # compiled (numpy, scipy, scikit-learn, pillow, vtracer, PyQt6 and its bundled Qt), and their
  # pinned builds are what the project tests. Regenerate on each release with
  # .github/scripts/wheel_formula.py.
""",
        "link": """\
    # Qt's SQL drivers link to databases that aren't installed (PostgreSQL, Mimer, ODBC), and
    # marquetry doesn't use QtSql, so they go rather than fail the linkage audit.
    rm_r libexec.glob("lib/python*/site-packages/PyQt6/Qt6/plugins/sqldrivers")
    bin.install_symlink libexec/"bin/marquetry"
""",
        "caveats": "",
        "test": """\
  test do
    assert_match version.to_s, shell_output("#{bin}/marquetry --version")
    # A real trace: a red ring on white. vtracer's Python 3.14 build crashes on keyword
    # arguments, so this is the check that catches a regression there.
    system libexec/"bin/python", "-c", <<~PY
      from PIL import Image, ImageDraw
      im = Image.new("RGB", (240, 240), "white")
      ImageDraw.Draw(im).ellipse((40, 40, 200, 200), outline=(200, 30, 30), width=30)
      im.save("ring.png")
    PY
    system bin/"marquetry", "coaster", "ring.png", "--palette", "C81E1E"
    design = (testpath/"ring.png-coaster/ring-design.svg").read
    assert_equal 1, design.scan("<path").length
    assert_path_exists testpath/"ring.png-coaster/ring-coaster.svg"
    system libexec/"bin/python", "-c", "from PyQt6 import QtSvg, QtWidgets; import marquetry_svg.gui"
  end
""",
    },
    "object-healer": {
        "dist": "object-healer",
        "class": "ObjectHealer",
        "extras": ["manifold"],
        "desc": "Inspect 3D prints, repair meshes in Blender and check Bambu plates with Fettle",
        "license": "GPL-3.0-or-later",
        "depends": [],
        "comment": """\
  # Fettle and the manifold extra use the exact Python {py} Apple silicon wheels from uv.lock.
  # The optional PyMeshLab scan extra is available separately through PyPI.
  # Regenerate on each release with .github/scripts/wheel_formula.py.
""",
        "link": """\
    # Qt's SQL drivers link to databases that aren't installed (PostgreSQL, Mimer, ODBC), and
    # object-healer doesn't use QtSql, so they go rather than fail the linkage audit.
    rm_r libexec.glob("lib/python*/site-packages/PyQt6/Qt6/plugins/sqldrivers")
    bin.install_symlink libexec/"bin/object-healer", libexec/"bin/fettle"
""",
        "caveats": """\
  def caveats
    <<~EOS
      Run fettle to open the workbench. Mesh repair needs Blender 4 or later:
        brew install --cask blender
    EOS
  end
""",
        "test": """\
  test do
    assert_equal "object-healer #{version}", shell_output("#{bin}/object-healer --version").strip
    assert_equal "fettle #{version}", shell_output("#{bin}/fettle --version").strip
    system libexec/"bin/python", "-c", <<~PY
      import struct
      from pathlib import Path
      from object_healer.manifold_repair import available
      assert available()
      face = struct.pack("<12fH", 0, 0, 1, 0, 0, 0, 5, 0, 0, 0, 8, 0, 0)
      Path("part.stl").write_bytes(bytes(80) + struct.pack("<I", 1) + face)
    PY
    mesh = JSON.parse(shell_output("#{bin}/fettle tool inspect part.stl"))
    assert_equal 1, mesh.dig("geometry", "faces")
    assert_equal [5, 8, 0], mesh.dig("geometry", "size_mm")
    (testpath/"box.obj").write "v 0 0 0\\nv 1 0 0\\nv 0 1 0\\nf 1 2 3\\n"
    output = shell_output("BLENDER=/nonexistent #{bin}/object-healer heal box.obj -o box.stl 2>&1", 2)
    assert_match "not an executable file", output
    system libexec/"bin/python", "-c", "from PyQt6 import QtWidgets; import object_healer.gui"
  end
""",
    },
}

name, repo, version, out = sys.argv[1:5]
pyminor = sys.argv[5] if len(sys.argv) > 5 else "3.14"
cfg = FORMULAS[name]
if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) or not re.fullmatch(r"3\.[0-9]+", pyminor):
    raise SystemExit("Pass a numeric release version and Python minor")
project = tomllib.load(open(os.path.join(repo, "pyproject.toml"), "rb"))
if project["project"]["name"] != cfg["dist"]:
    raise SystemExit("Wrong project for this formula")
actual = project["project"].get("version")
if actual is None:
    # Read the hatchling version without importing project code or loading Qt.
    source_file = project["tool"]["hatch"]["version"]["path"]
    with open(os.path.join(repo, source_file), encoding="utf-8") as stream:
        definitions = ast.parse(stream.read()).body
    actual, = (ast.literal_eval(node.value) for node in definitions
               if isinstance(node, ast.Assign) and len(node.targets) == 1
               and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "__version__")
if actual != version:
    raise SystemExit(f"Expected {version}, checkout reports {actual}")
extras = [arg for extra in cfg.get("extras", []) for arg in ("--extra", extra)]
cp = "cp" + pyminor.replace(".", "")
env = {"sys_platform": "darwin", "platform_system": "Darwin", "os_name": "posix", "platform_machine": "arm64",
       "platform_python_implementation": "CPython", "implementation_name": "cpython",
       "python_version": pyminor, "python_full_version": pyminor + ".0"}

exported = subprocess.run(["uv", "export", "--locked", *extras, "--no-dev", "--no-emit-project", "--no-hashes",
                           "--format", "requirements-txt"], cwd=repo, capture_output=True, text=True, check=True).stdout
wanted = {}
for line in exported.splitlines():
    line = line.strip()
    if not line or line.startswith("#"):
        continue
    req, _, marker = line.partition(";")
    pkgname, _, ver = req.strip().partition("==")
    if marker.strip() and not Marker(marker.strip()).evaluate(env):
        continue
    wanted[pkgname.lower()] = ver

lock = {(p["name"].lower(), p.get("version")): p
        for p in tomllib.load(open(os.path.join(repo, "uv.lock"), "rb"))["package"]}


def pick(pkg):
    best = None
    for w in pkg.get("wheels", []):
        fn = w["url"].rsplit("/", 1)[1]
        pyt, abi, plat = fn[:-4].split("-")[-3:]
        if abi.endswith("t"):
            continue  # free-threaded build
        if not (plat == "any" or ("macosx" in plat and ("arm64" in plat or "universal2" in plat))):
            continue
        if pyt == cp and abi == cp:
            rank = 0
        elif abi == "abi3" and int(pyt[2:]) <= int(cp[2:]):
            rank = 1
        elif abi == "none" and "py3" in pyt.split("."):
            rank = 2  # pure, or py3-none built for macOS (e.g. pyqt6-qt6, which bundles Qt)
        else:
            continue
        rank = (rank, 0 if "arm64" in plat else 1)
        if best is None or rank < best[0]:
            best = (rank, w)
    if best is None:
        raise SystemExit(f"no usable wheel for {pkg['name']} {pkg['version']} on {cp} arm64")
    return best[1]


from_source = cfg.get("from_source", [])
resources = []
for pkgname, ver in sorted(wanted.items()):
    pkg = lock[pkgname, ver]
    w = pkg["sdist"] if pkgname in from_source else pick(pkg)
    resources.append((pkgname, w["url"], w["hash"].split(":", 1)[1]))

ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE"))
source = os.environ.get("CAC_SIGN_WHEEL_SOURCE", "pypi") if name == "cac-sign" else "pypi"
filename = f"{cfg['dist'].replace('-', '_')}-{version}-py3-none-any.whl"
if source == "github":
    url = f"https://github.com/Euda1mon1a/cac-sign/releases/download/v{version}/{filename}"
    with urllib.request.urlopen(url, context=ctx, timeout=60) as response:
        checksum = hashlib.sha256(response.read()).hexdigest()
    main = {"url": url, "filename": filename, "digests": {"sha256": checksum}}
elif source == "pypi":
    with urllib.request.urlopen(f"https://pypi.org/pypi/{cfg['dist']}/{version}/json", context=ctx, timeout=60) as response:
        meta = json.load(response)
    main, = (u for u in meta["urls"] if u["filename"] == filename and not u["yanked"])
    if meta["info"]["name"] != cfg["dist"] or meta["info"]["version"] != version:
        raise SystemExit("PyPI returned the wrong distribution")
else:
    raise SystemExit("CAC_SIGN_WHEEL_SOURCE must be pypi or github")

for url, digest in [(main["url"], main["digests"]["sha256"]), *[(u, h) for _, u, h in resources]]:
    if not (re.fullmatch(r"https://files\.pythonhosted\.org/packages/[a-zA-Z0-9/_.+-]+", url)
            or (source == "github" and url == main["url"])):
        raise SystemExit("Unexpected distribution URL")
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise SystemExit("Invalid SHA-256")

res_blocks = "\n".join(f'''  resource "{n}" do
    url "{u}"
    sha256 "{h}"
  end
''' for n, u, h in resources)
depends = "".join(f"  {d}\n" for d in cfg["depends"])
if from_source:
    names = ", ".join(f'"{n}"' for n in from_source)
    copy_block = (f"    from_source = [{names}]\n"
                  "    resources.each do |r|\n"
                  "      next if from_source.include?(r.name)\n\n"
                  "      cp r.cached_download, wheels/File.basename(r.url)\n"
                  "    end\n"
                  '    ENV.append "RUSTFLAGS", "-C link-arg=-Wl,-headerpad_max_install_names"\n'
                  "    from_source.each do |name|\n"
                  "      resource(name).stage do\n"
                  "        # --locked fails here: the shipped Cargo.lock also covers upstream's web-app crates,\n"
                  "        # which cargo prunes from this workspace. So check instead that every crate it\n"
                  "        # builds is in the shipped lock with the same version and checksum.\n"
                  '        shipped = locked_crates(Pathname("Cargo.lock"))\n'
                  f'        system "maturin", "build", "--release", "--interpreter", "python{pyminor}", "--out", wheels\n'
                  '        resolved = locked_crates(Pathname("Cargo.lock"))\n'
                  '        extra = resolved - shipped\n'
                  '        odie "#{name}: crates not in its Cargo.lock: #{extra.map(&:first).join(", ")}" unless extra.empty?\n'
                  "      end\n"
                  "    end\n")
    helper_block = """
  # [name, version, checksum] for every package in a Cargo.lock, whatever its format version.
  def locked_crates(lock)
    lock.read.split("[[package]]").drop(1).map do |pkg|
      %w[name version checksum].map { |k| pkg[/^#{k} = "([^"]*)"/, 1] }
    end.sort
  end
"""
else:
    copy_block = "    resources.each { |r| cp r.cached_download, wheels/File.basename(r.url) }\n"
    helper_block = ""
caveats = "\n" + cfg["caveats"] if cfg["caveats"] else ""

formula = f'''class {cfg["class"]} < Formula
  include Language::Python::Virtualenv

  desc "{cfg["desc"]}"
  homepage "https://github.com/Euda1mon1a/{cfg.get("repo", name)}"
  url "{main["url"]}"
  sha256 "{main["digests"]["sha256"]}"
  license "{cfg["license"]}"

  depends_on arch: :arm64
{depends}  depends_on {cfg.get("macos", ":macos")}
  depends_on "python@{pyminor}"

{cfg["comment"].format(py=pyminor)}{res_blocks}
  def install
    venv = virtualenv_create(libexec, "python{pyminor}", system_site_packages: false)
    wheels = buildpath/"wheels"
    wheels.mkpath
{copy_block}    cp cached_download, wheels/File.basename(stable.url)
    system "python{pyminor}", "-m", "pip", "--python=#{{venv.root}}/bin/python", "install",
           "--no-deps", "--no-index", "--no-compile", *wheels.children
{cfg["link"]}  end
{helper_block}{caveats}
{cfg["test"]}end
'''
open(out, "w").write(formula)
print(f"{len(resources)} resources, {main['filename']} from {source}")
