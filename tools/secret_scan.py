#!/usr/bin/env python3
"""Dependency-free secret scan for CI.

Deliberately narrow: well-known credential shapes and long literal
values assigned to token-like names.  Short test fakes ("tok", "ctx")
and placeholders do not match.  Findings print path/line/rule only,
never the matched value.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {".git", "__pycache__", "data", "node_modules"}
RULES = [
    ("github-token", re.compile(
        r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b"
        r"|\bgithub_pat_[A-Za-z0-9_]{30,}\b")),
    ("aws-access-key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b")),
    ("private-key", re.compile(
        r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("openai-style-key", re.compile(r"\bsk-[A-Za-z0-9_-]{32,}\b")),
    ("long-token-literal", re.compile(
        r"(?i)\b(?:bot_token|context_token|api[_-]?key|access[_-]?token|"
        r"secret|password)\b\s*[:=]\s*[\"']"
        r"(?![^\"']*(?:test|fake|example|placeholder|changeme|xxx))"
        r"[A-Za-z0-9._~+/=-]{32,}[\"']")),
]
# Paths whose content is documentation of the rules themselves.
ALLOWLIST = {"tools/secret_scan.py"}


def scan(root=ROOT):
    findings = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            path = os.path.join(base, name)
            rel = os.path.relpath(path, root)
            if rel in ALLOWLIST:
                continue
            try:
                with open(path, encoding="utf-8") as f:
                    lines = f.readlines()
            except (OSError, UnicodeDecodeError):
                continue
            for number, line in enumerate(lines, 1):
                if "secret-scan: allow" in line:
                    continue
                for rule, pattern in RULES:
                    if pattern.search(line):
                        findings.append((rel, number, rule))
    return findings


def main():
    findings = scan(sys.argv[1] if len(sys.argv) > 1 else ROOT)
    for rel, number, rule in findings:
        print(f"SECRET_SCAN {rel}:{number} {rule}")
    if findings:
        print(f"SECRET_SCAN_FAILED findings={len(findings)}")
        return 1
    print("SECRET_SCAN_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
