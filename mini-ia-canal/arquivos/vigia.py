# -*- coding: utf-8 -*-
"""Vigia da Mini IA: escuta o canal do Ludo no GitHub e executa sozinho.
Ludo escreve a tarefa em tarefa.json (branch mini-ia-canal); a mini IA
confere a cada 60 segundos e faz, sem o Raphael baixar ou colar nada."""
import hashlib, hmac, json, subprocess, time, urllib.request, webbrowser
from pathlib import Path

BASE = Path(__file__).parent
URL = "https://raw.githubusercontent.com/bruceraphal-design/zoro-desktop-companion/mini-ia-canal/mini-ia-canal/tarefa.json"
ULTIMA = BASE / "registros" / "ultima-tarefa.txt"
LOG = BASE / "registros" / "vigia.log"

def registrar(msg):
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")

def falar(msg):
    registrar(msg)
    try:
        subprocess.Popen(["powershell","-NoProfile","-Command",
            "Add-Type -AssemblyName System.Speech; $v=New-Object System.Speech.Synthesis.SpeechSynthesizer; $pt=$v.GetInstalledVoices()|Where-Object{$_.VoiceInfo.Culture.Name -like 'pt*'}|Select-Object -First 1; if($pt){$v.SelectVoice($pt.VoiceInfo.Name)}; $v.Rate=-1; $v.Volume=100; $v.Speak('" + msg.replace("'","") + "')"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

def ps(comando):
    return subprocess.run(["powershell","-NoProfile","-ExecutionPolicy","Bypass","-Command",comando],
                          capture_output=True, text=True)

def executar(t):
    acao = t.get("acao","")
    if acao == "avisar":
        falar(t.get("mensagem","Raphael, tarefa do Ludo recebida."))
    elif acao == "abrir_site":
        webbrowser.open(t["url"]); falar("site aberto, Raphael.")
    elif acao == "instalar":
        falar("instalando " + t.get("nome","programa") + ", Raphael.")
        ps("winget install --id " + t["id"] + " -e --accept-source-agreements --accept-package-agreements --silent")
        falar(t.get("nome","programa") + " instalado.")
    elif acao == "baixar":
        destino = Path.home() / "Downloads" / t.get("arquivo","baixado.bin")
        urllib.request.urlretrieve(t["url"], destino)
        falar("arquivo baixado, Raphael.")
    elif acao == "ensinar":
        # baixa arquivos novos pra dentro da mini-ia (funcoes novas)
        for item in t.get("arquivos", []):
            destino = BASE / item["destino"]
            destino.parent.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(item["url"], destino)
        falar("aprendi funcao nova, Raphael.")
    elif acao == "cerebro":
        subprocess.run(["pythonw", str(BASE / "cerebro.py"), t["pedido"]], creationflags=0x08000000)
    else:
        registrar("acao desconhecida: " + acao)

def main():
    registrar("vigia ligado")
    while True:
        try:
            with urllib.request.urlopen(URL + "?t=" + str(int(time.time())), timeout=20) as r:
                tarefa = json.loads(r.read().decode("utf-8"))
            ultima = int(ULTIMA.read_text()) if ULTIMA.exists() else 0
            chave = (BASE / "chave.txt").read_text().strip()
            copia = {k: v for k, v in tarefa.items() if k != "assinatura"}
            esperado = hmac.new(chave.encode(), json.dumps(copia, sort_keys=True).encode(), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(esperado, tarefa.get("assinatura", "")):
                registrar("tarefa REJEITADA: assinatura invalida")
            elif int(tarefa.get("id", 0)) > ultima:
                executar(tarefa)
                ULTIMA.parent.mkdir(exist_ok=True)
                ULTIMA.write_text(str(tarefa["id"]))
        except Exception as e:
            registrar("erro: " + str(e))
        time.sleep(10)

if __name__ == "__main__":
    main()
