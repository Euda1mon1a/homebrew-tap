class ObjectHealer < Formula
  include Language::Python::Virtualenv

  desc "Inspect 3D prints, repair meshes in Blender and check Bambu plates with Fettle"
  homepage "https://github.com/Euda1mon1a/object-healer"
  url "https://files.pythonhosted.org/packages/b7/e0/3c05b828f792754de77e43ffe4fd898ab6cee53590b326d5fdd9af98ec14/object_healer-0.2.1-py3-none-any.whl"
  sha256 "82519b00d8a14925d43ea1b88e5e6f86e15d1daec8c0a23eede1a621c7a7466c"
  license "GPL-3.0-or-later"

  depends_on arch: :arm64
  depends_on :macos
  depends_on "python@3.14"

  # Fettle and the manifold extra use the exact Python 3.14 Apple silicon wheels from uv.lock.
  # The optional PyMeshLab scan extra is available separately through PyPI.
  # Regenerate on each release with .github/scripts/wheel_formula.py.
  resource "manifold3d" do
    url "https://files.pythonhosted.org/packages/bd/a0/729274861d0bb19ea4853a109426bc1b1c9e9d2f8dd94bf4c5819b818b53/manifold3d-3.5.5-cp314-cp314-macosx_11_0_arm64.whl"
    sha256 "a75125bbe245f5ada4e0463983ebdfd9a7443205a55c37bf2da6ab7f41cd0ae3"
  end

  resource "numpy" do
    url "https://files.pythonhosted.org/packages/f3/49/fee7587c33ee35f7977f9051d7f2023d4e7246d62710c80f20c2361ea232/numpy-2.5.4-cp314-cp314-macosx_11_0_arm64.whl"
    sha256 "ffa6ce09a1c6a08e9667dd9c97aa0b14184e8d18f2a14b78b2a2328c9147f076"
  end

  resource "pyqt6" do
    url "https://files.pythonhosted.org/packages/33/44/fcd3dd3f64c83c96bf9bce76ec16cca64bd9b91702c3d08fd8e3dafc73d9/pyqt6-6.11.0-cp310-abi3-macosx_10_14_universal2.whl"
    sha256 "f7100bc7f72b12581ec479a733f4ad11b8002668e6786e8a445ab6f4d1c743d4"
  end

  resource "pyqt6-qt6" do
    url "https://files.pythonhosted.org/packages/a0/72/f49e11b46eaa887e1250658b9c038f13c654ca7478c7c904ada13bb5133e/pyqt6_qt6-6.11.2-py3-none-macosx_11_0_arm64.whl"
    sha256 "4f21ff2ffaacfb8a8df6ab1d619d0da7aa4e808e86f41b6daa1a7bff9c0d6eab"
  end

  resource "pyqt6-sip" do
    url "https://files.pythonhosted.org/packages/ef/52/2ff2181c360501fa530e2f223442946d0f7bc4ce8b58af42ed17cb0268e8/pyqt6_sip-13.13.0-cp314-cp314-macosx_10_15_universal2.whl"
    sha256 "10ed8841786fe1a26c72cef8de070a56a495388ab2938b8cffff87ac1a104044"
  end

  resource "shapely" do
    url "https://files.pythonhosted.org/packages/a2/c8/e8117528eb96feafcd5fced50a939ecfdc6242b3782959d202755536bb9e/shapely-2.2.0-cp314-cp314-macosx_11_0_arm64.whl"
    sha256 "0a63e6b68ec785ef3aae3935c4aa9fb8edccced94e23c79d5d85276442c60859"
  end

  def install
    venv = virtualenv_create(libexec, "python3.14", system_site_packages: false)
    wheels = buildpath/"wheels"
    wheels.mkpath
    resources.each { |r| cp r.cached_download, wheels/File.basename(r.url) }
    cp cached_download, wheels/File.basename(stable.url)
    system "python3.14", "-m", "pip", "--python=#{venv.root}/bin/python", "install",
           "--no-deps", "--no-index", "--no-compile", *wheels.children
    # Qt's SQL drivers link to databases that aren't installed (PostgreSQL, Mimer, ODBC), and
    # object-healer doesn't use QtSql, so they go rather than fail the linkage audit.
    rm_r libexec.glob("lib/python*/site-packages/PyQt6/Qt6/plugins/sqldrivers")
    bin.install_symlink libexec/"bin/object-healer", libexec/"bin/fettle"
  end

  def caveats
    <<~EOS
      Run fettle to open the workbench. Mesh repair needs Blender 4 or later:
        brew install --cask blender
    EOS
  end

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
    (testpath/"box.obj").write "v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n"
    output = shell_output("BLENDER=/nonexistent #{bin}/object-healer heal box.obj -o box.stl 2>&1", 2)
    assert_match "not an executable file", output
    system libexec/"bin/python", "-c", "from PyQt6 import QtWidgets; import object_healer.gui"
  end
end
