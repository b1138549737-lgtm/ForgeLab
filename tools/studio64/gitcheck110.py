"""Read-only, local pre-commit and release checks. Never edit the index or refs."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def git(root, *args, stdin=None, allowed=(0,)):
    result = subprocess.run(["git", "--no-optional-locks", *args], cwd=root, input=stdin,
                            capture_output=True, timeout=90)
    if result.returncode not in allowed:
        # Do not print diff contents, author identities, local paths or remotes.
        raise ValueError(f"git {args[0]} failed ({result.returncode})")
    return result.stdout


def check(root, base="HEAD", clean=False):
    commit = git(root, "rev-parse", "--verify", "--end-of-options", base + "^{commit}").strip().decode("ascii")
    git(root, "merge-base", "--is-ancestor", commit, "HEAD")
    if git(root, "ls-files", "-u", "-z"):
        raise ValueError("unresolved index entries")
    if clean and git(root, "status", "--porcelain=v1", "-z", "--untracked-files=normal"):
        raise ValueError("release requires a clean working tree")
    # Treat renames as delete/add, including renames into ignored directories.
    args = ("diff", "--cached", "--no-renames", "--no-ext-diff", "--no-textconv")
    git(root, *args, "--check", commit, "--")
    names = git(root, *args, "--name-only", "--diff-filter=ACMRT", "-z", commit, "--")
    if names:
        ignored = git(root, "check-ignore", "--no-index", "-z", "--stdin", stdin=names, allowed=(0, 1))
        if ignored:
            raise ValueError(f"{ignored.count(bytes(1))} new or changed ignored file(s), inspect locally")
    indexed = git(root, "ls-files", "--stage", "-z").split(b"\0")
    changed = set(names.split(b"\0")) - {b""}
    for record in filter(None, indexed):
        mode, name = record.split(b"\t", 1)
        if name in changed and not mode.startswith((b"100644 ", b"100755 ")):
            raise ValueError("unexpected symlink or nested repository")
    git(root, "fsck", "--full", "--no-dangling", "--no-progress")
    return len(changed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="HEAD", help="compare the index to an ancestor, e.g. local/preview-109")
    parser.add_argument("--clean", action="store_true", help="also reject local edits and untracked files")
    args = parser.parse_args()
    try:
        count = check(ROOT, args.base, args.clean)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print("FAIL", exc if isinstance(exc, ValueError) else type(exc).__name__, file=sys.stderr)
        return 1
    print(f"PASS git objects, ancestry, index and ignored paths ({count} new/modified files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
