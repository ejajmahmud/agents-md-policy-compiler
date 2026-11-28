"""CLI for AGENTS.md Policy Compiler."""
import argparse
import os
from .core import compile_agents_hierarchy


def main():
    parser = argparse.ArgumentParser(description="Compile hierarchical AGENTS.md policy for a target path")
    parser.add_argument("--root", default=".", help="Repository root")
    parser.add_argument("--target", default="src/app.py", help="Target file path")
    args = parser.parse_args()

    docs = {}
    for dirpath, _, filenames in os.walk(args.root):
        if "AGENTS.md" in filenames:
            full = os.path.join(dirpath, "AGENTS.md")
            rel = os.path.relpath(full, args.root).replace("\\", "/")
            with open(full, "r", encoding="utf-8") as f:
                docs[rel] = f.read()
    policy = compile_agents_hierarchy(docs, args.target)
    print(policy.to_compact_prompt())


if __name__ == "__main__":
    main()
