"""Publish the controlled ESP-IDF example; inspect portable evidence offline (no EDA)."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile


# Reviewed main/display.c binding, allowing only LF and CRLF encodings.
# Updating either digest requires re-review of actual driver arguments.
REVIEWED_DRIVER = {
    "a75b62ca408cfcc6e9e155edce4c42a60992e61f5be1c003a2e886314ba0f982",
    "5209267785e0144809ac4c4c7ac762b5320295beced678deb7ab814b1b979677",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def has_only_marker(data, expected):
    """A controlled ForgeLab build must contain the intended marker, not conflicting ones."""
    return set(re.findall(rb"FL-I2C-v1:SDA=[0-9]{1,3};SCL=[0-9]{1,3};END", data)) == {expected.encode("ascii")}


def parse(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def samepath(left, right):
    return Path(left).resolve() == Path(right).resolve()


def safe_file(root, ref):
    need(isinstance(ref, str) and ref and "\\" not in ref and ":" not in ref, "invalid relative path")
    rel = Path(ref)
    need(not rel.is_absolute() and ".." not in rel.parts, "path outside package")
    path = (root / rel).resolve(strict=True)
    need(root.resolve() in path.parents and path.is_file(), "not a file inside package")
    return path


def publish(run, dest):
    run = Path(run).resolve()
    status = parse(run / "status.json")
    bid, rev = status["build_id"], status["board_rev"]
    need(rev in ("A", "B") and re.fullmatch(rev + "-[0-9a-f]{12}", bid) and bid == run.name,
         "build id/directory mismatch")
    kind = status["evidence_kind"]
    need(kind in ("real", "simulated") and status["exit_codes"] == [0, 0], "incomplete or failed build")
    build, source = run / "build", run / "source"
    desc = parse(build / "project_description.json")
    need(desc["target"] == status["target"] == "esp32s3" and
         desc["project_name"] == "forgelab_display" and
         desc["app_bin"] == "forgelab_display.bin", "wrong target or application")
    need(samepath(desc["project_path"], source) and samepath(desc["build_dir"], build) and
         samepath(desc["config_file"], run / "sdkconfig"), "metadata from another run")
    snapshot = parse(run / "source_snapshot.json")
    required = {"main/display.c", "main/Kconfig.projbuild", "main/CMakeLists.txt",
                "CMakeLists.txt", "variants/" + rev + ".defaults"}
    need(snapshot.keys() == required and all(sha(safe_file(source, k).read_bytes()) == v
                                             for k, v in snapshot.items()), "source snapshot changed")
    need(snapshot["main/display.c"] in REVIEWED_DRIVER, "unreviewed driver binding")
    driver = source / "main/display.c"
    db = parse(build / "compile_commands.json")
    need(any(samepath(row["file"], driver) for row in db), "driver not in compilation database")
    header = (build / "config/sdkconfig.h").read_text(encoding="utf-8")
    values = {}
    for role in ("SDA", "SCL"):
        m = re.findall(r"(?m)^#define CONFIG_FORGELAB_" + role + r"[ \t]+(\d+)[ \t]*$", header)
        need(len(m) == 1, "missing or ambiguous effective config: " + role)
        values[role] = int(m[0])
    need(values["SDA"] != values["SCL"], "signals shorted in configuration")
    actual = safe_file(build, desc["app_bin"]).read_bytes()
    marker = "FL-I2C-v1:SDA={SDA};SCL={SCL};END".format(**values)
    need(has_only_marker(actual, marker), "compiled bus-config marker missing or conflicting")
    artifact = dict(kind="app_bin", relative_path="forgelab_display.bin",
                    sha256=sha(actual), size_bytes=len(actual))
    portable = dict(schema_version=1, evidence_kind=kind, build_id=bid, target=desc["target"],
                    idf_version=desc["git_revision"], signals=values,
                    driver_binding={"source": "main/display.c", "sha256": snapshot["main/display.c"],
                                    "SDA": "cfg.sda_io_num = CONFIG_FORGELAB_SDA",
                                    "SCL": "cfg.scl_io_num = CONFIG_FORGELAB_SCL",
                                    "consumer": "i2c_new_master_bus(&cfg, &bus)", "compiled_marker": marker},
                    effective_config={"source": "build/config/sdkconfig.h", "sha256": sha((build / "config/sdkconfig.h").read_bytes())},
                    source_files=snapshot, app_output_record={"source": "build/project_description.json",
                    "app_bin": desc["app_bin"], "sha256": sha((build / "project_description.json").read_bytes()),
                    "artifact_sha256": sha(actual), "size_bytes": len(actual)},
                    build_log={"sha256": sha((run / "build.log").read_bytes()), "exit_codes": [0, 0]})
    refs = {name: "portable-evidence.json#/" + name for name in
            ("effective_config", "driver_binding", "build_log", "app_output_record")}
    manifest = dict(schema_version=1, record_id="manifest:" + bid, build_id=bid, board_rev=rev,
                    evidence_kind=kind, build_status="success", target=desc["target"], idf_version=desc["git_revision"],
                    bus_role="display_i2c", signals=values, artifact=artifact, refs=refs,
                    source_snapshot_ref="portable-evidence.json#/source_files",
                    source_revision="sha256:" + sha(json.dumps(snapshot, sort_keys=True).encode()))
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    out = dest / bid
    need(not out.exists(), "release already exists")
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir()
        (stage / artifact["relative_path"]).write_bytes(actual)
        write(stage / "portable-evidence.json", portable)
        manifest["portable_sha256"] = sha((stage / "portable-evidence.json").read_bytes())
        write(stage / "BuildManifest.json", manifest)
        stage.rename(out)
    return out


def inspect(root):
    """Independent axes. Source is a publisher claim, not an issuer signature."""
    root = Path(root)
    m = parse(safe_file(root, "BuildManifest.json"))
    result = dict(file_check="UNKNOWN", build_evidence_check="UNKNOWN", evidence_kind="unknown")
    try:
        art = m["artifact"]
        need(re.fullmatch("[0-9a-f]{64}", art["sha256"]), "invalid file claim")
        data = safe_file(root, art["relative_path"]).read_bytes()
        actual = sha(data)
        result.update(actual_sha256=actual, expected_sha256=art["sha256"], size_bytes=len(data),
                      file_check="MATCH" if actual == art["sha256"] else "MISMATCH",
                      file_size_check="MATCH" if type(art.get("size_bytes")) is int
                      and len(data) == art["size_bytes"] else "MISMATCH")
    except (KeyError, OSError, TypeError, ValueError) as error:
        result["file_reason"] = str(error)
    try:
        need(type(m["artifact"]["size_bytes"]) is int and m["artifact"]["size_bytes"] > 0,
             "invalid declared application length")
        need(not (result["file_check"] == "MATCH" and result["file_size_check"] != "MATCH"),
             "declared size disagrees with digest-matching file")
        ep = safe_file(root, "portable-evidence.json").read_bytes()
        e = json.loads(ep)
        kinds = (m["evidence_kind"], e["evidence_kind"])
        result["evidence_kind"] = kinds[0] if kinds[0] == kinds[1] and kinds[0] in ("real","simulated") else "mixed"
        need(result["evidence_kind"] != "mixed", "mixed or unsupported evidence")
        need(m["schema_version"] == e["schema_version"] == 1 and sha(ep) == m["portable_sha256"],
             "portable evidence changed or unsupported")
        need(m["build_status"] == "success" and m["target"] == "esp32s3" and m["bus_role"] == "display_i2c"
             and m["artifact"]["kind"] == "app_bin" and e["build_log"]["exit_codes"] == [0, 0],
             "build gate not met")
        need(all(e[k] == m[k] for k in ("build_id", "target", "idf_version", "signals")), "build evidence mismatch")
        pins = m["signals"]
        need(set(pins) == {"SDA", "SCL"} and all(type(n) is int and 0 <= n <= 48 for n in pins.values())
             and pins["SDA"] != pins["SCL"], "invalid pin declarations")
        need(e["driver_binding"]["sha256"] in REVIEWED_DRIVER
             and e["driver_binding"]["SDA"] == "cfg.sda_io_num = CONFIG_FORGELAB_SDA"
             and e["driver_binding"]["SCL"] == "cfg.scl_io_num = CONFIG_FORGELAB_SCL"
             and e["driver_binding"]["sha256"] == e["source_files"]["main/display.c"]
             and e["app_output_record"]["app_bin"] == m["artifact"]["relative_path"], "evidence source mismatch")
        output = e["app_output_record"]
        need(type(output["size_bytes"]) is int and output["size_bytes"] == m["artifact"]["size_bytes"]
             and re.fullmatch("[0-9a-f]{64}", output["artifact_sha256"])
             and output["artifact_sha256"] == m["artifact"]["sha256"], "application claim disagrees with build output")
        for key in ("driver_binding", "effective_config", "app_output_record", "build_log"):
            need(re.fullmatch("[0-9a-f]{64}", e[key]["sha256"]) and
                 m["refs"][key] == "portable-evidence.json#/" + key, "incomplete evidence")
        need(e["driver_binding"]["consumer"] == "i2c_new_master_bus(&cfg, &bus)" and
             e["driver_binding"]["compiled_marker"] == "FL-I2C-v1:SDA={SDA};SCL={SCL};END".format(**pins),
             "incomplete driver binding")
        if result["evidence_kind"] == "real" and result["file_check"] == "MATCH":
            need(has_only_marker(data, e["driver_binding"]["compiled_marker"]),
                 "digest-matching application has missing or conflicting compiled marker")
        result["build_evidence_check"] = "PORTABLE_CONSISTENT"
    except (KeyError, OSError, TypeError, ValueError) as error:
        result["evidence_reason"] = str(error)
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Read-only local inspection of one release package")
    ap.add_argument("package_dir", type=Path)
    try:
        print(json.dumps(inspect(ap.parse_args().package_dir), indent=2))
    except (KeyError, TypeError, ValueError, OSError) as exc:
        raise SystemExit("cannot inspect package: " + str(exc))
