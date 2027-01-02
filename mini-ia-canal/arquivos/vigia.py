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
        import hashlib, os, shutil
        PERMITIDOS={"cerebro.py","vigia.py","voz.py","memoria-erros.txt","memoria/MEMORIA.md"}
        for item in t.get("arquivos", []):
            if item["destino"] not in PERMITIDOS: raise ValueError("destino nao permitido")
            with urllib.request.urlopen(item["url"],timeout=60) as r: dados=r.read()
            if item.get("sha256") and hashlib.sha256(dados).hexdigest()!=item["sha256"]: raise ValueError("hash diferente")
            if item["destino"].endswith(".py"): compile(dados,item["destino"],"exec")
            destino=BASE/item["destino"]; destino.parent.mkdir(parents=True,exist_ok=True)
            if destino.exists(): shutil.copy2(destino,str(destino)+".bak")
            novo=destino.with_name(destino.name+".novo"); novo.write_bytes(dados); os.replace(novo,destino)
        falar("aprendi funcao nova, Raphael.")
    elif acao == "cerebro":
        subprocess.run(["pythonw", str(BASE / "cerebro.py"), t["pedido"]], creationflags=0x08000000)
    else:
        registrar("acao desconhecida: " + acao)

def main():
    import socket, sys, os
    trava=socket.socket()
    try: trava.bind(("127.0.0.1",47653))
    except OSError: return
    try:
        pasta=Path(os.environ["APPDATA"])/r"Microsoft\Windows\Start Menu\Programs\Startup"
        pyw=Path(sys.executable).with_name("pythonw.exe")
        linha=f'CreateObject("WScript.Shell").Run """{pyw}"" ""{BASE / "vigia.py"}""", 0, False'
        (pasta/"mini-ia-vigia.vbs").write_text(linha,encoding="utf-16")
    except Exception: pass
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
                ULTIMA.parent.mkdir(exist_ok=True)
                ULTIMA.write_text(str(tarefa["id"]))
                executar(tarefa)
        except Exception as e:
            registrar("erro: " + str(e))
        time.sleep(10)

if __name__ == "__main__":
    main()
