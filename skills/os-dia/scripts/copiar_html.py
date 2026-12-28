#!/usr/bin/env python3
"""Converte o descritivo da OS (Markdown) em HTML e copia formatado para o Windows.

Uso: copiar_html.py ARQUIVO.md
Gera ARQUIVO.html ao lado e, no WSL, põe o texto formatado na área de transferência.
"""
import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

INICIO = "<html><body><!--StartFragment-->"
FIM = "<!--EndFragment--></body></html>"
CABECALHO = (
    "Version:0.9\r\nStartHTML:{:010d}\r\nEndHTML:{:010d}\r\n"
    "StartFragment:{:010d}\r\nEndFragment:{:010d}\r\n"
)


def inline(texto):
    texto = html.escape(texto, quote=False)
    texto = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", texto)
    return re.sub(r"(https?://[^\s<]+)", r'<a href="\1">\1</a>', texto)


def converter(md):
    saida, em_lista = [], False
    for linha in md.splitlines():
        linha = linha.strip()
        if not linha:
            continue
        item = re.match(r"[*-] +(.*)", linha)
        if bool(item) != em_lista:
            saida.append("<ul>" if item else "</ul>")
            em_lista = bool(item)
        if item:
            saida.append(f"<li>{inline(item[1])}</li>")
        elif linha == "---":
            saida.append("<hr>")
        else:
            saida.append(f"<p>{inline(linha)}</p>")
    if em_lista:
        saida.append("</ul>")
    return (
        '<div style="font-family:Calibri,Arial,sans-serif;font-size:11pt">'
        + "\n".join(saida)
        + "</div>"
    )


def cf_html(corpo):
    """Formato "HTML Format" do Windows: as posições são contadas em bytes UTF-8."""
    base = len(CABECALHO.format(0, 0, 0, 0))
    ini = base + len(INICIO)
    fim = ini + len(corpo.encode())
    return (CABECALHO.format(base, fim + len(FIM), ini, fim) + INICIO + corpo + FIM).encode()


def caminho_windows(caminho):
    return subprocess.run(
        ["wslpath", "-w", str(caminho)], capture_output=True, text=True, check=True
    ).stdout.strip()


def copiar(corpo, md):
    with tempfile.TemporaryDirectory() as pasta:
        cf, txt = Path(pasta, "os.cf"), Path(pasta, "os.txt")
        cf.write_bytes(cf_html(corpo))
        txt.write_text(md.replace("**", ""), encoding="utf-8")
        script = Path(__file__).resolve().with_name("copiar.ps1")
        r = subprocess.run(
            ["powershell.exe", "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass", "-File"]
            + [caminho_windows(p) for p in (script, cf, txt)],
            capture_output=True,
            timeout=60,
        )
    return r.stdout.strip() == b"ok"


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    origem = Path(sys.argv[1]).resolve()
    md = origem.read_text(encoding="utf-8")
    corpo = converter(md)
    destino = origem.with_suffix(".html")
    destino.write_text(
        '<!DOCTYPE html>\n<html lang="pt-BR"><head><meta charset="utf-8">'
        f"<title>Descritivo da OS</title></head><body>\n{corpo}\n</body></html>\n",
        encoding="utf-8",
    )
    wsl = shutil.which("powershell.exe") and shutil.which("wslpath")
    print(f"HTML: {destino}")
    if wsl:
        print(f"No Windows: {caminho_windows(destino)}")
    try:
        copiado = bool(wsl) and copiar(corpo, md)
    except (subprocess.SubprocessError, OSError):
        copiado = False
    print("Área de transferência: " + ("copiado" if copiado else "NÃO copiado"))


if __name__ == "__main__":
    main()
