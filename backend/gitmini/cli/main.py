import argparse
import json
import os
import sys
from pathlib import Path

from gitmini.core.repository import Repository
from gitmini.core.service import Gitmini
from gitmini.utils.exceptions import GitminiError


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(prog="gitmini", description="Independent local version control. No Git required.")
    cli.add_argument("-C", dest="directory", default=".", help="Run from this directory")
    cli.add_argument("--json", action="store_true", help="Emit machine-readable results")
    commands = cli.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="Initialize a repository")
    init.add_argument("path", nargs="?", default=".")
    init.add_argument("--default-branch", default="main")
    commands.add_parser("status", help="Show staged, unstaged and untracked files")
    for command in ["add", "unstage"]:
        sub = commands.add_parser(command, help=f"{command.capitalize()} files or changes")
        sub.add_argument("paths", nargs="+")
    for command in ["rm", "restore"]:
        sub = commands.add_parser(command, help="Stage a file deletion" if command == "rm" else "Restore a file from the index (discards its unstaged edits)")
        sub.add_argument("path")
    commit = commands.add_parser("commit", help="Commit the staged snapshot")
    commit.add_argument("-m", "--message", required=True)
    commit.add_argument("--author", default=os.environ.get("GITMINI_AUTHOR", "Local user"))
    commands.add_parser("log", help="Traverse commit history")
    show = commands.add_parser("show", help="Inspect a commit and its changes")
    show.add_argument("reference", nargs="?", default="HEAD")
    diff = commands.add_parser("diff", help="Compare working changes, staging, or two commits")
    diff.add_argument("references", nargs="*")
    diff.add_argument("--staged", action="store_true")
    diff.add_argument("--path")
    branch = commands.add_parser("branch", help="List, create, or delete a branch")
    branch.add_argument("name", nargs="?")
    branch.add_argument("-d", "--delete", action="store_true")
    checkout = commands.add_parser("checkout", help="Switch branch or detach HEAD at a commit")
    checkout.add_argument("reference")
    merge = commands.add_parser("merge", help="Merge a branch or abort the current merge")
    merge.add_argument("branch", nargs="?")
    merge.add_argument("--abort", action="store_true")
    commands.add_parser("graph", help="Print the real commit DAG as JSON")
    commands.add_parser("recover", help="Roll back an interrupted working-tree operation from its journal")
    serve = commands.add_parser("serve", help="Serve explicitly allowlisted repositories on localhost")
    serve.add_argument("--repo", action="append", help="Allowed repository path (repeatable)")
    serve.add_argument("--port", type=int, default=8000)
    return cli


def display(value, command: str, as_json: bool) -> None:
    if as_json or command == "graph":
        print(json.dumps(value, indent=2, ensure_ascii=False))
    elif command == "diff":
        print("\n".join(item["patch"] for item in value) or "No differences")
    elif command == "log":
        for item in value:
            print(f"{item['id'][:8]}  {item['message']}\n          {item['author']} · {item['timestamp']}")
    elif command == "status":
        print(f"On {value['branch'] or 'detached HEAD'}")
        for label in ["staged", "unstaged", "untracked", "conflicts"]:
            if value[label]:
                print(f"\n{label.capitalize()}:")
                for item in value[label]:
                    print(f"  {item['status']:9} {item['path']}" if isinstance(item, dict) else f"  {item}")
        if not any(value[k] for k in ["staged", "unstaged", "untracked", "conflicts"]):
            print("Working tree clean")
        if value["merging"]:
            print("\nMerge in progress: resolve files, gitmini add, then gitmini commit.")
    else:
        print(json.dumps(value, indent=2, ensure_ascii=False) if isinstance(value, (dict, list)) else value or "Done")


def main(argv: list[str] | None = None) -> int:
    cli = parser()
    args = cli.parse_args(argv)
    directory = Path(args.directory).resolve()
    try:
        if args.command == "init":
            repo = Repository.init(directory / args.path, args.default_branch)
            result = f"Initialized gitmini repository in {repo.meta}"
        elif args.command == "serve":
            import uvicorn
            from gitmini.api.main import create_app
            paths = [Path(p).resolve() for p in args.repo] if args.repo else [directory]
            uvicorn.run(create_app(paths), host="127.0.0.1", port=args.port)
            return 0
        else:
            engine = Gitmini(Repository.discover(directory))
            def relative(path):
                absolute = directory / path
                try:
                    return absolute.relative_to(engine.repo.root).as_posix()
                except ValueError:
                    cli.error("Path is outside the repository")
            command = args.command
            if command == "status": result = engine.status()
            elif command == "add": result = engine.add([relative(p) for p in args.paths])
            elif command == "unstage": result = engine.unstage([relative(p) for p in args.paths])
            elif command == "rm": result = engine.remove(relative(args.path))
            elif command == "restore": result = engine.restore(relative(args.path))
            elif command == "commit": result = engine.commit(args.message, args.author)
            elif command == "log": result = engine.history()
            elif command == "show": result = engine.show(args.reference)
            elif command == "checkout": result = engine.checkout(args.reference)
            elif command == "graph": result = engine.graph()
            elif command == "recover": result = engine.recover()
            elif command == "branch":
                if args.delete and not args.name: cli.error("branch -d requires a branch name")
                result = engine.delete_branch(args.name) if args.delete else engine.create_branch(args.name) if args.name else engine.branches()
            elif command == "diff":
                if len(args.references) not in {0, 2}: cli.error("diff accepts zero or two commit references")
                result = engine.diff(*args.references, staged=args.staged, path=relative(args.path) if args.path else None)
            elif command == "merge":
                if args.abort and args.branch: cli.error("Choose a branch or --abort")
                if not args.abort and not args.branch: cli.error("merge requires a branch or --abort")
                result = engine.abort_merge() if args.abort else engine.merge(args.branch)
        display(result, args.command, args.json)
        return 0
    except (GitminiError, OSError, ValueError) as exc:
        color = sys.stderr.isatty() and "NO_COLOR" not in os.environ
        prefix, suffix = ("\033[31m", "\033[0m") if color else ("", "")
        print(f"{prefix}gitmini: {exc}{suffix}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
