# -*- coding: utf-8 -*-
"""Cerebro da Mini IA Particular do Raphael. Uso: python cerebro.py"""
import subprocess, sys, time, unicodedata, webbrowser
from pathlib import Path

BASE = Path(__file__).parent
AGENTE = BASE / "agente"
DESKTOP = Path.home() / "Desktop"

def sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")

def falar(msg):
    print("Mini IA:", msg)
    try:
        subprocess.Popen(["powershell","-NoProfile","-Command",
            "Add-Type -AssemblyName System.Speech; $v=New-Object System.Speech.Synthesis.SpeechSynthesizer; $pt=$v.GetInstalledVoices()|Where-Object{$_.VoiceInfo.Culture.Name -like 'pt*'}|Select-Object -First 1; if($pt){$v.SelectVoice($pt.VoiceInfo.Name)}; $v.Rate=-1; $v.Volume=100; $v.Speak('" + msg + "')"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

def ps(comando):
    return subprocess.run(["powershell","-NoProfile","-ExecutionPolicy","Bypass","-Command",comando],
                          capture_output=True, text=True)

def tamanho(pasta):
    total = 0
    p = Path(pasta)
    if p.exists():
        for f in p.rglob("*"):
            try:
                if f.is_file(): total += f.stat().st_size
            except OSError:
                pass
    return total

def ver_atualizacao():
    falar("verificando a atualizacao, espera 15 segundos.")
    build = ps("(Get-CimInstance Win32_OperatingSystem).BuildNumber").stdout.strip()
    procs = ps("Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match 'Upgrader|SetupHost|TiWorker|TrustedInstaller' } | Select-Object -ExpandProperty ProcessName").stdout.strip()
    antes = tamanho(r"C:\$WINDOWS.~BT")
    time.sleep(15)
    depois = tamanho(r"C:\$WINDOWS.~BT")
    log = DESKTOP / "agente-atualizacao.log"
    ultimas = log.read_text(errors="ignore").splitlines()[-10:] if log.exists() else []
    rel = DESKTOP / "porque-atualizacao-demora.txt"
    linhas = [f"Build atual: {build} (meta 19045)",
              f"Instalador rodando: {procs or 'nenhum'}",
              f"Pasta da atualizacao: {depois/1e9:.2f} GB",
              f"Cresceu em 15s: {(depois-antes)/1e6:.1f} MB", "",
              "Ultimas linhas do log:"] + ultimas
    rel.write_text("\n".join(linhas), encoding="utf-8")
    try:
        b = int(build)
    except ValueError:
        b = 0
    if b >= 19045:
        msg = "Raphael, voce ja esta na versao 22H2."
    elif procs and depois > antes:
        msg = "Raphael, esta baixando de verdade, so e lento."
    elif procs:
        msg = "Raphael, instalador vivo, provavelmente instalando. Nao desligue."
    else:
        msg = "Raphael, a atualizacao esta parada."
    falar(msg)



def enviar_relatorio(rel):
    import shutil, tempfile
    pasta = Path(tempfile.gettempdir()) / "mini-ia-relatorio"
    try:
        if pasta.exists():
            shutil.rmtree(pasta, ignore_errors=True)
        r = subprocess.run(["git","clone","--depth","1","-b","mini-ia-canal",
            "https://github.com/bruceraphal-design/zoro-desktop-companion.git", str(pasta)],
            capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            return False
        destino = pasta / "mini-ia-canal" / "relatorio-rollback.txt"
        destino.write_text(rel.read_text(encoding="utf-8", errors="ignore"), encoding="utf-8")
        for cmd in [["git","-C",str(pasta),"config","user.email","mini-ia@local"],
                    ["git","-C",str(pasta),"config","user.name","Mini IA"],
                    ["git","-C",str(pasta),"add","mini-ia-canal/relatorio-rollback.txt"],
                    ["git","-C",str(pasta),"commit","-m","mini-ia: relatorio do rollback"],
                    ["git","-C",str(pasta),"push","origin","mini-ia-canal"]]:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if r.returncode != 0 and "nothing to commit" not in (r.stdout + r.stderr):
                return False
        return True
    except Exception:
        return False

def diagnostico_rollback():
    falar("investigando por que a atualizacao reverteu, Raphael.")
    import re
    rel = DESKTOP / "diagnostico-rollback.txt"
    linhas = []
    build = ps("(Get-CimInstance Win32_OperatingSystem).BuildNumber").stdout.strip()
    linhas.append("Build atual: " + build + " (meta 19045)")
    fontes = [r"C:\$WINDOWS.~BT\Sources\Panther\setuperr.log",
              r"C:\$WINDOWS.~BT\Sources\Rollback\setuperr.log",
              r"C:\Windows\Panther\setuperr.log",
              r"C:\Windows\Logs\MoSetup\BlueBox.log"]
    codigos = []
    for fonte in fontes:
        p = Path(fonte)
        linhas.append("")
        linhas.append("== " + fonte + " ==")
        if p.exists():
            texto = p.read_text(errors="ignore")
            linhas += texto.splitlines()[-40:]
            codigos += re.findall(r"0x[0-9A-Fa-f]{8}", texto)
        else:
            linhas.append("(nao existe)")
    linhas.append("")
    linhas.append("Codigos de erro encontrados: " + ", ".join(sorted(set(codigos))[-20:]))
    log = DESKTOP / "agente-atualizacao.log"
    if log.exists():
        linhas.append("")
        linhas.append("== agente-atualizacao.log ==")
        linhas += log.read_text(errors="ignore").splitlines()[-20:]
    rel.write_text("\n".join(linhas), encoding="utf-8")
    enviado = enviar_relatorio(rel)
    if enviado:
        falar("diagnostico pronto e enviado direto pro Ludo, Raphael.")
    else:
        falar("diagnostico pronto, Raphael. Envio falhou, mas guardei sem abrir nada.")

SITES = {"youtube":"https://youtube.com","google":"https://google.com","gmail":"https://mail.google.com",
         "github":"https://github.com","whatsapp":"https://web.whatsapp.com","instagram":"https://instagram.com",
         "chatgpt":"https://chatgpt.com"}

def teste_bloco_notas():
    import subprocess, time
    subprocess.Popen(["notepad.exe"])
    time.sleep(2)
    ps = "$ws=New-Object -ComObject WScript.Shell; $ws.AppActivate('Bloco de Notas') | Out-Null; Start-Sleep -Milliseconds 500; $ws.SendKeys('Ola Raphael, estou trabalhando.')"
    subprocess.run(["powershell","-NoProfile","-Command",ps], timeout=30)
    falar("Teste pronto, Raphael. Estou trabalhando.")


def preparar_atualizacao():
    import subprocess
    script = r"""
$ErrorActionPreference='SilentlyContinue'
schtasks /Delete /TN AgenteAtualizacaoRaphael /F | Out-Null
Stop-Service wuauserv,bits,cryptsvc -Force
Remove-Item -Recurse -Force 'C:\$WINDOWS.~BT','C:\$Windows.~WS','C:\ESD','C:\Windows\SoftwareDistribution\Download\*'
Start-Service cryptsvc,bits,wuauserv
DISM /Online /Cleanup-Image /RestoreHealth
sfc /scannow
'PREPARO CONCLUIDO' | Out-File "$env:USERPROFILE\Desktop\preparo-atualizacao.txt"
"""
    arq = BASE / "preparar.ps1"; arq.write_text(script, encoding="utf-8")
    subprocess.Popen(["powershell","-NoProfile","-Command", f"Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile -ExecutionPolicy Bypass -File \"{arq}\"'"])
    falar("Raphael, clica em Sim na janela de administrador. Vou limpar a instalacao quebrada e reparar o Windows.")


def atualizar_limpo():
    import subprocess, urllib.request
    r=subprocess.run(["tasklist","/fo","csv","/nh"],capture_output=True,text=True,errors="ignore",creationflags=0x08000000)
    if any(n in r.stdout.lower() for n in ("windows10upgrade","setuphost.exe")):
        falar("atualizacao ja esta rodando, Raphael. Nao vou abrir outra."); return
    falar("baixando a ferramenta oficial da Microsoft, Raphael. Deixa o PC na tomada.")
    destino = BASE / "Windows10Upgrade.exe"
    urllib.request.urlretrieve("https://go.microsoft.com/fwlink/?LinkID=799445", destino)
    subprocess.Popen([str(destino), "/quietinstall", "/skipeula", "/auto", "upgrade", "/copylogs", str(DESKTOP / "logs-atualizacao")])
    falar("atualizacao limpa iniciada, Raphael. Nao desligue o PC.")


PALAVRAS = ["youtube","google","gmail","github","whatsapp","instagram","chatgpt","atualizacao","atualizar","limpo","diagnostico","preparar","organizar","backup","internet","janela","temas","status","ajuda","teste","bloco","notas","abrir","instalar","programa","celular","vscode","estudo","limpar","memoria"]
_spell=None
def corrigir(texto):
    import difflib
    global _spell
    if _spell is None:
        try:
            from spellchecker import SpellChecker
            _spell=SpellChecker(language="pt")
        except Exception:
            _spell=False
    saida=[]
    for palavra in sem_acento(texto).split():
        perto=difflib.get_close_matches(palavra,PALAVRAS,n=1,cutoff=0.72)
        if perto:
            saida.append(perto[0])
        elif _spell:
            saida.append(sem_acento(_spell.correction(palavra) or palavra))
        else:
            saida.append(palavra)
    return " ".join(saida)


def reiniciar_vigia():
    import subprocess, os
    subprocess.run(["powershell","-NoProfile","-Command",f"Get-Process pythonw -ErrorAction SilentlyContinue | Where-Object {{$_.Id -ne {os.getpid()}}} | Stop-Process -Force"], creationflags=0x08000000)
    subprocess.Popen(["pythonw", str(BASE / "vigia.py")], creationflags=0x08000000)
    falar("vigia reiniciado, Raphael. Uma voz so, conferindo a cada dez segundos.")


def executar(pedido):
    bruto = " ".join(sem_acento(pedido).split())
    p = bruto if bruto in ("atualizar limpo","preparar atualizacao","reiniciar vigia","diagnostico","teste bloco de notas") else corrigir(pedido)
    if p in ("sair","fechar","tchau"):
        falar("ate logo, Raphael."); return False
    if "ajuda" in p or p == "?":
        print("Pedidos: abrir youtube/google/gmail/github/whatsapp | janela | temas | status | organizar | backup | internet | atualizacao | sair")
    elif "reiniciar vigia" in p:
        reiniciar_vigia()
    elif "atualizar limpo" in p:
        atualizar_limpo()
    elif p == "preparar atualizacao":
        preparar_atualizacao()
    elif "teste" in p and "bloco" in p:
        teste_bloco_notas()
    elif "diagnostico" in p or "rollback" in p or "reverteu" in p:
        diagnostico_rollback()
    elif "atualiza" in p:
        ver_atualizacao()
    elif "janela" in p:
        ps("Start-Process powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-WindowStyle','Hidden','-File','" + str(AGENTE / "Agente-Janela.ps1") + "' -WindowStyle Hidden")
        falar("janela da mini IA aberta.")
    elif "tema" in p:
        for t in sorted((BASE / "temas").iterdir()): print("-", t.name)
    elif "status" in p:
        print(ps("Get-CimInstance Win32_OperatingSystem | Select-Object Caption,BuildNumber | Format-List").stdout)
    elif "organiza" in p:
        ps("& '" + str(AGENTE / "Agente.ps1") + "' -Tarefa organizar-pastas")
    elif "backup" in p:
        ps("& '" + str(AGENTE / "Agente.ps1") + "' -Tarefa backup")
    elif "internet" in p:
        ok = subprocess.run(["ping","-n","2","8.8.8.8"],capture_output=True,creationflags=0x08000000).returncode == 0
        falar("internet funcionando." if ok else "sem internet no momento.")
    else:
        for nome, url in SITES.items():
            if nome in p:
                webbrowser.open(url); falar(nome + " aberto."); break
        else:
            falar("ainda nao sei fazer isso. Digite ajuda.")
    return True

if __name__ == "__main__":
    if len(sys.argv) > 1:
        executar(" ".join(sys.argv[1:]))
    else:
        falar("ola Raphael, cerebro da mini IA ligado. Digite ajuda.")
        while True:
            try: pedido = input("Voce: ")
            except (EOFError, KeyboardInterrupt): break
            if not executar(pedido): break
