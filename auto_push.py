#!/usr/bin/env python3
"""
auto_push.py — safe helper for: git add → commit → push

Usage:
  python auto_push.py
  python auto_push.py -m "feat: improve confluence scoring"
  python auto_push.py --dry-run
  python auto_push.py --no-push
  python auto_push.py --confirm

Safety defaults:
  - Never force-push
  - Skip commit if working tree clean
  - Refuse to run outside a git repo
  - Refuse push if no upstream/remote (clear error)
  - Optional interactive confirm before push
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent


class GitError(RuntimeError):
    pass


def run(
    args: list[str],
    *,
    check: bool = True,
    capture: bool = True,
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        args,
        cwd=REPO_ROOT,
        text=True,
        capture_output=capture,
        check=False,
    )
    if check and result.returncode != 0:
        err = (result.stderr or result.stdout or "").strip()
        raise GitError(f"$ {' '.join(args)}\n{err}")
    return result


def ensure_git_repo() -> None:
    r = run(["git", "rev-parse", "--is-inside-work-tree"], check=False)
    if r.returncode != 0 or r.stdout.strip() != "true":
        raise GitError(
            "Bukan git repository.\n"
            "Inisialisasi dulu:\n"
            "  git init\n"
            "  git remote add origin <URL_REPO_KAMU>\n"
            "  git branch -M main"
        )


def current_branch() -> str:
    r = run(["git", "branch", "--show-current"])
    branch = r.stdout.strip()
    if not branch:
        raise GitError("Detached HEAD — checkout branch dulu (mis. main).")
    return branch


def has_changes() -> bool:
    # staged + unstaged + untracked
    r = run(["git", "status", "--porcelain"])
    return bool(r.stdout.strip())


def default_message() -> str:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"chore: auto push @ {ts}"


def git_add(dry_run: bool) -> None:
    cmd = ["git", "add", "-A"]
    if dry_run:
        print(f"[dry-run] would run: {' '.join(cmd)}")
        return
    run(cmd)
    print("✓ git add -A")


def git_commit(message: str, dry_run: bool) -> bool:
    """Return True if a commit was created (or would be)."""
    if dry_run:
        print(f"[dry-run] would commit: {message!r}")
        return True
    # Allow empty only never — skip if nothing staged after add
    staged = run(["git", "diff", "--cached", "--name-only"])
    if not staged.stdout.strip():
        print("Nothing to commit (no staged changes).")
        return False
    # Avoid hanging on GPG/editor; identity must already be configured by user
    env = os.environ.copy()
    env.setdefault("GIT_EDITOR", "true")
    result = subprocess.run(
        ["git", "commit", "-m", message],
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
        check=False,
        env=env,
    )
    if result.returncode != 0:
        err = (result.stderr or result.stdout or "").strip()
        if "unknown or invalid user" in err.lower() or "user.name" in err.lower() or "user.email" in err.lower():
            raise GitError(
                "Git user.name / user.email belum di-set.\n"
                '  git config user.email "you@example.com"\n'
                '  git config user.name "Your Name"'
            )
        raise GitError(f"git commit gagal:\n{err}")
    print(f"✓ git commit — {message}")
    return True


def has_remote(name: str = "origin") -> bool:
    r = run(["git", "remote"], check=False)
    remotes = {line.strip() for line in r.stdout.splitlines() if line.strip()}
    return name in remotes


def git_push(branch: str, remote: str, dry_run: bool, set_upstream: bool) -> None:
    cmd = ["git", "push"]
    if set_upstream:
        cmd += ["-u", remote, branch]
    else:
        cmd += [remote, branch]

    # Hard safety: never force
    if any(x in {"--force", "-f", "--force-with-lease"} for x in cmd):
        raise GitError("Force push diblokir oleh auto_push.py")

    if dry_run:
        if not has_remote(remote):
            print(f"[dry-run] remote '{remote}' belum ada — push akan gagal sampai di-set")
        print(f"[dry-run] would run: {' '.join(cmd)}")
        return

    if not has_remote(remote):
        raise GitError(
            f"Remote '{remote}' belum dikonfigurasi.\n"
            f"  git remote add {remote} <URL_REPO_KAMU>"
        )

    print(f"→ pushing to {remote}/{branch} ...")
    result = subprocess.run(cmd, cwd=REPO_ROOT, check=False)
    if result.returncode != 0:
        if not set_upstream:
            print("Retry dengan --set-upstream ...")
            git_push(branch, remote, dry_run=False, set_upstream=True)
            return
        raise GitError("git push gagal. Cek remote URL, auth, dan network.")
    print(f"✓ git push → {remote}/{branch}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Safe git add + commit + push for noela-stack",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python auto_push.py\n"
            "  python auto_push.py -m \"fix: liquidity detector\"\n"
            "  python auto_push.py --no-push -m \"wip: local only\"\n"
            "  python auto_push.py --dry-run\n"
        ),
    )
    p.add_argument(
        "-m",
        "--message",
        help="Commit message (default: timestamped chore message)",
    )
    p.add_argument(
        "--no-push",
        action="store_true",
        help="Commit only, do not push",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Print actions without changing git state",
    )
    p.add_argument(
        "--confirm",
        action="store_true",
        help="Ask yes/no before push",
    )
    p.add_argument(
        "--remote",
        default="origin",
        help="Remote name (default: origin)",
    )
    p.add_argument(
        "--allow-empty-skip",
        action="store_true",
        default=True,
        help=argparse.SUPPRESS,
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    try:
        ensure_git_repo()
        branch = current_branch()
        print(f"Repo: {REPO_ROOT}")
        print(f"Branch: {branch}")

        if not has_changes():
            print("Working tree clean — tidak ada yang di-commit.")
            if args.no_push or args.dry_run:
                return 0
            # Still allow push of existing commits if user wants
            if args.confirm:
                ans = input(f"Push commit existing ke {args.remote}/{branch}? [y/N] ").strip().lower()
                if ans not in {"y", "yes"}:
                    print("Dibatalkan.")
                    return 0
            git_push(branch, args.remote, dry_run=args.dry_run, set_upstream=False)
            return 0

        message = (args.message or default_message()).strip()
        if not message:
            raise GitError("Commit message kosong.")

        print(f"Message: {message}")
        git_add(dry_run=args.dry_run)
        committed = git_commit(message, dry_run=args.dry_run)

        if args.no_push:
            print("Selesai (--no-push).")
            return 0

        if not committed and not args.dry_run:
            print("Tidak ada commit baru; skip push.")
            return 0

        if args.confirm and not args.dry_run:
            ans = input(f"Push ke {args.remote}/{branch}? [y/N] ").strip().lower()
            if ans not in {"y", "yes"}:
                print("Commit lokal OK, push dibatalkan.")
                return 0

        git_push(branch, args.remote, dry_run=args.dry_run, set_upstream=False)
        print("Done.")
        return 0

    except GitError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nDibatalkan.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
