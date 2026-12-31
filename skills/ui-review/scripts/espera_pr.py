#!/usr/bin/env python3
"""Precheck da espera de um PR: espera_pr.py <dono/repo> <n>

0 = acordar: PR entrou ou fechou, ou o HEAD tem checks verdes e nenhum parecer.
1 = nada a fazer. 2 = falha ao consultar o GitHub.
"""
import json, pathlib, subprocess, sys

repo, n = sys.argv[1], sys.argv[2]
r = subprocess.run(["gh", "pr", "view", n, "-R", repo, "--json", "state,headRefOid,statusCheckRollup"],
                   capture_output=True, text=True, timeout=45)
if r.returncode:
    print(r.stderr.strip()[:300])
    sys.exit(2)
pr = json.loads(r.stdout)
sha = pr["headRefOid"]
if pr["state"] != "OPEN":
    print(pr["state"], sha)
    sys.exit(0)
checks = [c.get("conclusion") or c.get("state") or "PENDING" for c in pr["statusCheckRollup"] or []]
if not checks or any(c not in ("SUCCESS", "SKIPPED", "NEUTRAL") for c in checks):
    print("checks pendentes ou com falha", sha)
    sys.exit(1)
b = subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("pareceres.py")), "buscar", "--repo", repo,
                    "--alvo", n, "--fase", "review", "--rev", sha], capture_output=True, text=True)
print("parecer:", {0: "concluído", 3: "em andamento", 4: "nenhum"}.get(b.returncode, "erro"), sha)
sys.exit(0 if b.returncode == 4 else 1)
