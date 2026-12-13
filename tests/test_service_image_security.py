from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_service_image_keeps_digest_pin_and_repairs_observed_os_cves() -> None:
    dockerfile = (ROOT / "Dockerfile.service").read_text(encoding="utf-8")

    assert dockerfile.startswith("FROM python:")
    assert "@sha256:" in dockerfile.splitlines()[0]
    assert "--only-upgrade" in dockerfile
    required_packages = (
        "apt",
        "libapt-pkg6.0",
        "openssl",
        "libssl3",
        "libpam-modules",
        "libpam-modules-bin",
        "libpam-runtime",
        "libpam0g",
        "libzstd1",
        "zlib1g",
        "bsdutils",
        "libblkid1",
        "libmount1",
        "libsmartcols1",
        "libuuid1",
        "mount",
        "util-linux",
        "util-linux-extra",
        "libc-bin",
        "libc6",
    )
    for package in required_packages:
        assert package in dockerfile
        assert f"dpkg-query -W -f='${{Version}}' {package}" in dockerfile
    assert dockerfile.count('ge "2.6.2"') == 2
    assert dockerfile.count("3.0.22-1~deb12u2") == 2
    assert dockerfile.count("1.5.2-6+deb12u3") == 4
    assert dockerfile.count("1.5.4+dfsg2-5+deb12u1") == 1
    assert dockerfile.count("1:1.2.13.dfsg-1+deb12u1") == 1
    assert dockerfile.count("2.38.1-5+deb12u4") == 8
    assert dockerfile.count("2.36-9+deb12u15") == 2
    assert "rm -rf /var/lib/apt/lists/*" in dockerfile


def test_service_image_scan_policy_is_not_weakened() -> None:
    workflow = (ROOT / ".github/workflows/service-image.yml").read_text(
        encoding="utf-8"
    )

    assert 'exit-code: "1"' in workflow
    assert 'ignore-unfixed: true' in workflow
    assert 'vuln-type: "os,library"' in workflow
    assert 'severity: "CRITICAL,HIGH"' in workflow
    assert "Record security package versions" in workflow
    for package in (
        "apt",
        "libapt-pkg6.0",
        "openssl",
        "libssl3",
        "libpam-modules",
        "libpam-modules-bin",
        "libpam-runtime",
        "libpam0g",
        "libzstd1",
        "zlib1g",
        "bsdutils",
        "libblkid1",
        "libmount1",
        "libsmartcols1",
        "libuuid1",
        "mount",
        "util-linux",
        "util-linux-extra",
        "libc-bin",
        "libc6",
    ):
        assert package in workflow
