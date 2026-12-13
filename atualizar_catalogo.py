#!/usr/bin/env python3
"""Atualiza o catálogo da CELSOFLIX com os episódios mais recentes
da playlist oficial da Patrulha do Consumidor (canal Cidade Alerta).

Roda no GitHub Actions todo dia. Se houver episódio novo (ou mudança
relevante de visualizações), regrava o CATALOGO dentro do index.html.
"""
import json
import re
import subprocess
import sys

PLAYLIST = "https://www.youtube.com/playlist?list=PLt_1imTZ2_1utRo8NAP188l6OuAbXo2he"


def buscar_episodios():
    cmd = [
        "yt-dlp", "--flat-playlist",
        "--extractor-args", "youtube:lang=pt",
        "--print", "%(id)s\t%(title)s\t%(view_count)s\t%(duration)s",
        PLAYLIST,
    ]
    saida = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if saida.returncode != 0:
        print("yt-dlp falhou:", saida.stderr[-2000:])
        sys.exit(1)
    videos = []
    for linha in saida.stdout.splitlines():
        partes = linha.split("\t")
        if len(partes) < 4 or len(partes[0]) != 11:
            continue
        titulo = partes[1]
        titulo = titulo.replace("Patrulha do Consumidor: ", "")
        titulo = titulo.replace("Patrulha do Consumidor - ", "")
        try:
            views = int(partes[2]) * 1000  # flat-playlist arredonda em milhares
        except ValueError:
            views = 0
        try:
            dur = int(float(partes[3]))
        except ValueError:
            dur = 0
        videos.append({"id": partes[0], "t": titulo, "v": views, "d": dur})
    return videos


def main():
    novos = buscar_episodios()
    if len(novos) < 500:
        print(f"Catálogo suspeito ({len(novos)} vídeos). Abortando sem alterar.")
        sys.exit(1)

    html = open("index.html", encoding="utf-8").read()
    m = re.search(r"const CATALOGO = (\[.*?\]);", html, re.S)
    if not m:
        print("CATALOGO não encontrado no index.html")
        sys.exit(1)
    atuais = json.loads(m.group(1))

    ids_atuais = {v["id"] for v in atuais}
    ids_novos = {v["id"] for v in novos}
    estreias = ids_novos - ids_atuais
    print(f"Atuais: {len(atuais)} | Novos na playlist: {len(novos)} | Estreias: {len(estreias)}")

    # Atualiza sempre (visualizações mudam), mas só grava se algo mudou
    if novos == atuais:
        print("Nada mudou.")
        return

    novo_html = html[:m.start(1)] + json.dumps(novos, ensure_ascii=False) + html[m.end(1):]
    open("index.html", "w", encoding="utf-8").write(novo_html)
    print("index.html atualizado.")


if __name__ == "__main__":
    main()
