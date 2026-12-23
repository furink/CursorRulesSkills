#!/usr/bin/env python3
"""Coleta (somente leitura) o trabalho de uma data: commits e conversas do Claude Code.

Uso: coletar.py [hoje|ontem|DD/MM|DD/MM/AAAA|AAAA-MM-DD] [--projeto DIR ...] [--todos]
                [--max-msg N]
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

CONVERSAS = Path.home() / ".claude" / "projects"
RUIDO = re.compile(r"<(system-reminder|ide_[a-z_]+|local-command-[a-z]+|task-notification)\b.*?</\1>", re.S)
OS_PRONTA = re.compile(r"^\W*T[ÍI]TULO:.*?^\W*RESUMO:.*?^\W*DETALHAMENTO:", re.S | re.M)


def ler_data(texto):
    texto = texto.strip().lower()
    hoje = date.today()
    if texto == "hoje":
        return hoje
    if texto == "ontem":
        return hoje - timedelta(days=1)
    if re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}", texto):
        a, m, d = map(int, texto.split("-"))
        return date(a, m, d)
    m = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})(?:[/-](\d{4}))?", texto)
    if not m:
        raise ValueError(texto)
    dia, mes, ano = int(m[1]), int(m[2]), m[3]
    if ano:
        return date(int(ano), mes, dia)
    alvo = date(hoje.year, mes, dia)
    return alvo if alvo <= hoje else date(hoje.year - 1, mes, dia)


def git(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, errors="replace")
    return r.stdout.strip() if r.returncode == 0 else ""


def pasta_conversas(projeto):
    return CONVERSAS / re.sub(r"[^A-Za-z0-9]", "-", str(projeto))


def ler_conversa(arq, dia):
    """Devolve (mensagens do dia, pasta de trabalho). Horários convertidos para o fuso local."""
    msgs, cwd = [], None
    with arq.open(errors="replace") as f:
        for linha in f:
            try:
                d = json.loads(linha)
            except ValueError:
                continue
            if not isinstance(d, dict):
                continue
            cwd = cwd or d.get("cwd")
            if d.get("type") not in ("user", "assistant") or d.get("isSidechain") or d.get("isMeta"):
                continue
            try:
                quando = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).astimezone()
            except (KeyError, ValueError, AttributeError):
                continue
            if quando.date() != dia:
                continue
            c = (d.get("message") or {}).get("content")
            if isinstance(c, list):
                c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
            c = RUIDO.sub("", c or "").strip()
            if c:
                msgs.append((quando, d["type"], c))
    return msgs, cwd


def cortar(texto, n):
    if len(texto) <= n:
        return texto
    return f"{texto[: n * 2 // 3]}\n[... {len(texto) - n} caracteres cortados ...]\n{texto[-(n // 3):]}"


def mostrar_commits(repo, dia):
    if not git(repo, "rev-parse", "--show-toplevel"):
        print("COMMITS: a pasta não é um repositório git.")
        return
    email = git(repo, "config", "user.email")
    log = git(repo, "log", "--all", "--no-merges", f"--since={dia} 00:00:00", f"--until={dia} 23:59:59",
              "--date=format:%H:%M", "--format=* %H | %ad | %an <%ae>%d%n  %s%n%w(0,2,2)%b", "--shortstat")
    print(f"REMOTO: {re.sub(r'//[^/@]+@', '//', git(repo, 'remote', 'get-url', 'origin')) or '(sem remoto)'}")
    print(f"BRANCH ATUAL: {git(repo, 'branch', '--show-current')} | USUÁRIO GIT: {email}")
    print(f"COMMITS DO DIA (todos os autores e branches):\n{log or '(nenhum)'}")
    pend = git(repo, "status", "--short")
    if pend and dia == date.today():
        print(f"ALTERAÇÕES SEM COMMIT:\n{cortar(pend, 2000)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data", nargs="?", default="hoje")
    ap.add_argument("--projeto", action="append", help="pasta do projeto (padrão: atual)")
    ap.add_argument("--todos", action="store_true", help="todos os projetos com conversa no dia")
    ap.add_argument("--max-msg", type=int, default=1500, help="limite de caracteres por mensagem")
    a = ap.parse_args()
    try:
        dia = ler_data(a.data)
    except ValueError:
        sys.exit(f"Data não reconhecida: {a.data}")

    if a.todos:
        pastas = [(None, p) for p in sorted(CONVERSAS.iterdir()) if p.is_dir()]
    else:
        pastas = []
        for p in a.projeto or ["."]:
            p = Path(p).expanduser().resolve()
            if not p.is_dir():
                sys.exit(f"Pasta não encontrada: {p}")
            raiz = Path(git(p, "rev-parse", "--show-toplevel") or p)
            pastas.append((raiz, pasta_conversas(raiz)))

    print(f"DATA DE REFERÊNCIA: {dia:%d/%m/%Y}")
    inicio = datetime.combine(dia, datetime.min.time()).timestamp()
    achou = False
    for projeto, pasta in pastas:
        conversas = []
        for arq in pasta.glob("*.jsonl") if pasta.is_dir() else []:
            if arq.stat().st_mtime < inicio:
                continue
            msgs, cwd = ler_conversa(arq, dia)
            if msgs:
                conversas.append((msgs[0][0], arq, msgs))
                if projeto is None and cwd:
                    projeto = Path(cwd)
        if a.todos and not conversas:
            continue
        achou = True
        print(f"\n{'=' * 70}\nPROJETO: {projeto or pasta.name}")
        if projeto and projeto.is_dir():
            mostrar_commits(projeto, dia)
        print(f"CONVERSAS DO DIA: {len(conversas)}")
        for _, arq, msgs in sorted(conversas, key=lambda x: x[0]):
            print(f"\n--- CONVERSA {arq.stem} | {msgs[0][0]:%H:%M} a {msgs[-1][0]:%H:%M}")
            for quando, tipo, texto in msgs:
                pronta = tipo == "assistant" and OS_PRONTA.search(texto)
                if pronta:
                    print(f"\n[{quando:%H:%M}] *** DESCRITIVO DE OS JÁ GERADO ***\n{texto}")
                else:
                    print(f"\n[{quando:%H:%M}] {'USUÁRIO' if tipo == 'user' else 'CLAUDE'}: {cortar(texto, a.max_msg)}")
    if not achou:
        print("Nenhum projeto com conversa nessa data.")


if __name__ == "__main__":
    main()
