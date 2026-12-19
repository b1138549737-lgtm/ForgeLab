"""Generate small ForgeLab walkthrough fixtures. No firmware, EDA, SDK or network."""
import argparse
import json
from pathlib import Path
import stat

from src.check.compatibility import REPO, check, checked_path, digest
from src.eda.diagram import analyze
from src.package.manifest import REVIEWED_DRIVER

PAYLOAD = "SIMULATED-NOT-FIRMWARE.txt"
MAP = REPO / "examples" / "eda" / "interface.json"
STATES = {
    "T1": ("Diagram-A", "Package-A", "SCOPED_MATCH"),
    "T2": ("Diagram-B", "Package-A", "SIGNAL_CONFLICT"),
    "T2-recheck": ("Diagram-B", "Package-B", "SCOPED_MATCH"),
    "T3": ("Diagram-B", "Package-SameNameMismatch", "FILE_MISMATCH"),
    "T4": ("Diagram-B", "Package-MissingEvidence", "UNKNOWN"),
}


def _save(directory, name, obj):
    with (directory / name).open("x", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


def _payload(rev):
    return f"FORGELAB SIMULATED ASCII ONLY: revision {rev}. NOT FIRMWARE. DO NOT FLASH.\n".encode("ascii")


def _diagram(directory, rev, sda_pad):
    directory.mkdir()
    iface = MAP.read_bytes()
    sheet = ("1" if rev == "A" else "2") * 16
    cap = dict(schema_version=1, evidence_kind="simulated", board_rev=rev, sheet_id=sheet,
               expected_sheet_id=sheet, project_relpath=None, project_snapshot_ref=None,
               eda_version=None, format="Protel2", netlist_path="export.net", sync_ok=True)
    net = ("[\nJ1\nForgeLab OLED interface\n]\n[\nU1\nESP32-S3-WROOM-1\n]\n"
           f"(\nN_DATA\nJ1-3\nU1-{sda_pad}\n)\n(\nN_CLK\nJ1-4\nU1-17\n)\n").encode("ascii")
    (directory / "export.net").write_bytes(net)
    _save(directory, "capture.json", cap)
    _save(directory, "provenance.json", dict(export_page=sheet, sync_ok=True,
          raw_sha256=digest(net), raw_size=len(net), interface_sha256=digest(iface),
          note="Simulated schema values; no EDA export or sync was performed."))
    _save(directory, "diagram.json", analyze(net, cap, json.loads(iface)))


def _package(directory, rev, sda, *, replace_with=None, omit_evidence=False):
    directory.mkdir()
    artifact = _payload(rev)
    (directory / PAYLOAD).write_bytes(_payload(replace_with) if replace_with else artifact)
    pins = dict(SDA=sda, SCL=9)
    shared = dict(schema_version=1, evidence_kind="simulated",
                  build_id=f"{rev}-" + "0" * 12, target="esp32s3", idf_version="simulated", signals=pins)
    driver = sorted(REVIEWED_DRIVER)[0]  # contract token only; no vendor or compiled code included
    declared_sha = digest(artifact)
    portable = dict(**shared, source_files={"main/display.c": driver},
        driver_binding=dict(sha256=driver, SDA="cfg.sda_io_num = CONFIG_FORGELAB_SDA",
              SCL="cfg.scl_io_num = CONFIG_FORGELAB_SCL", consumer="i2c_new_master_bus(&cfg, &bus)",
              compiled_marker=f"FL-I2C-v1:SDA={sda};SCL=9;END"),
        effective_config={"sha256":digest(f"simulated-config-{rev}".encode())},
        app_output_record=dict(app_bin=PAYLOAD, size_bytes=len(artifact), artifact_sha256=declared_sha,
                               sha256=digest(f"simulated-output-{rev}".encode())),
        build_log=dict(exit_codes=[0,0], sha256=digest(b"simulated log; no compiler was called")),
        note="Simulated schema values only: no build was run, no device image is provided.")
    manifest = dict(**shared, record_id=f"simulated:{rev}", board_rev=rev, build_status="success",
                    bus_role="display_i2c", artifact=dict(kind="app_bin", relative_path=PAYLOAD,
                    sha256=declared_sha, size_bytes=len(artifact)),
                    refs={k: f"portable-evidence.json#/{k}" for k in
                          ("driver_binding","effective_config","app_output_record","build_log")})
    if not omit_evidence:
        _save(directory, "portable-evidence.json", portable)
        manifest["portable_sha256"] = digest((directory / "portable-evidence.json").read_bytes())
    _save(directory, "BuildManifest.json", manifest)


def create_demo(output):
    """Create a new local output folder; preserve all existing files."""
    output = Path(output)
    checked_path(output.parent, stat.S_ISDIR)
    checked_path(output, stat.S_ISDIR, allow_missing_leaf=True)
    output.mkdir(exist_ok=False)
    (output / "SIMULATED-DEMO.txt").write_text(
        "ForgeLab simulated fixtures. No executable firmware. No hardware tested.\n",
        encoding="ascii", newline="\n")
    _diagram(output / "Diagram-A", "A", "12")
    _diagram(output / "Diagram-B", "B", "18")
    _package(output / "Package-A", "A", 8)
    _package(output / "Package-B", "B", 10)
    _package(output / "Package-SameNameMismatch", "B", 10, replace_with="A")
    _package(output / "Package-MissingEvidence", "B", 10, omit_evidence=True)
    return output


def verify(output):
    verified = {}
    for name, (diagram, package, expected) in STATES.items():
        report = check(output / diagram, output / package)
        expect_kind = "mixed" if name == "T4" else "simulated"
        expect_file = "MISMATCH" if name == "T3" else "MATCH"
        if (report["overall"], report["evidence_kind"], report["file_check"]["status"],
            report["replacement"]) != (expected, expect_kind, expect_file, None):
            raise RuntimeError(f"{name}: demo contract not met: {report['overall']}")
        verified[name] = {k: report[k] for k in ("overall", "evidence_kind")}
    return verified


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="A new local folder under an existing directory")
    parser.add_argument("--verify", action="store_true", help="Also replay the five expected outcomes")
    args = parser.parse_args()
    try:
        output = create_demo(args.output)
        print(json.dumps(verify(output) if args.verify else {"simulated": True}, indent=2))
    except (OSError, RuntimeError, ValueError) as e:
        parser.exit(1, str(e) + "\n")
