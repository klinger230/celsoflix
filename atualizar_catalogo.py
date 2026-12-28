#!/usr/bin/env python3
"""Atualiza o catálogo da CELSOFLIX com os episódios da Patrulha do Consumidor
de duas fontes oficiais no YouTube:

1. Playlist "Patrulha do Consumidor" do canal Cidade Alerta.
2. Canal do próprio Celso Russomanno (@celsorussomanno), que posta episódios
   que não vão para o Cidade Alerta. Daqui entram só episódios completos:
   pelo menos 10 minutos, no máximo 1 hora, e fora entrevistas, chats,
   podcasts e vídeos políticos/institucionais.

Roda no GitHub Actions todo dia. Se houver episódio novo (ou mudança
relevante de visualizações), regrava o CATALOGO dentro do index.html.
Cada vídeo guarda a origem no campo "s": "cidade" ou "celso".
"""
import json
import re
import subprocess
import sys

PLAYLIST_CIDADE = "https://www.youtube.com/playlist?list=PLt_1imTZ2_1utRo8NAP188l6OuAbXo2he"
CANAL_CELSO = "https://www.youtube.com/@celsorussomanno/videos"

FORA_DO_CANAL = re.compile(
    r"entrevista|chat com celso|podcast|sabatina|mercosul|campanha de russomanno|"
    r"dicas para (o consumidor|turistas)|responde d[úu]vidas|"
    r"deputado celso|c[âa]mara dos deputados|plen[áa]rio|"
    r"candidato [àa] prefeitura|ticaracaticast|na rota podcast|nas ideias com celso",
    re.I,
)


def buscar(url):
    cmd = [
        "yt-dlp", "--flat-playlist",
        "--extractor-args", "youtube:lang=pt",
        "--print", "%(id)s\t%(title)s\t%(view_count)s\t%(duration)s",
        url,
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
        titulo = partes[1].strip()
        titulo = titulo.replace("Patrulha do Consumidor: ", "")
        titulo = titulo.replace("Patrulha do Consumidor - ", "")
        try:
            views = int(partes[2]) * 1000
        except ValueError:
            views = 0
        try:
            dur = int(float(partes[3]))
        except ValueError:
            dur = 0
        videos.append({"id": partes[0], "t": titulo, "v": views, "d": dur})
    return videos


def episodios_cidade():
    videos = buscar(PLAYLIST_CIDADE)
    for v in videos:
        v["s"] = "cidade"
    return videos


def episodios_celso():
    videos = []
    for v in buscar(CANAL_CELSO):
        if not 600 <= v["d"] <= 3600:
            continue
        if FORA_DO_CANAL.search(v["t"]):
            continue
        v["s"] = "celso"
        videos.append(v)
    return videos


def main():
    cidade = episodios_cidade()
    celso = episodios_celso()
    if len(cidade) < 500 or len(celso) < 500:
        print(f"Catálogo suspeito (cidade={len(cidade)}, celso={len(celso)}). Abortando sem alterar.")
        sys.exit(1)
    vistos = set()
    novos = []
    for v in cidade + celso:
        if v["id"] in vistos:
            continue
        vistos.add(v["id"])
        novos.append(v)
    html = open("index.html", encoding="utf-8").read()
    m = re.search(r"const CATALOGO = (\[.*?\]);", html, re.S)
    if not m:
        print("CATALOGO não encontrado no index.html")
        sys.exit(1)
    atuais = json.loads(m.group(1))
    ids_atuais = {v["id"] for v in atuais}
    ids_novos = {v["id"] for v in novos}
    estreias = ids_novos - ids_atuais
    print(f"Atuais: {len(atuais)} | Cidade Alerta: {len(cidade)} | Canal do Celso: {len(celso)} | Total mesclado: {len(novos)} | Estreias: {len(estreias)}")
    if novos == atuais:
        print("Nada mudou.")
        return
    novo_html = html[:m.start(1)] + json.dumps(novos, ensure_ascii=False) + html[m.end(1):]
    open("index.html", "w", encoding="utf-8").write(novo_html)
    print("index.html atualizado.")


if __name__ == "__main__":
    main()
