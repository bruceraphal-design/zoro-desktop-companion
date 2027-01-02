# -*- coding: utf-8 -*-
"""Mini IA - Tema Programas e Internet, Lote 2 (funcoes 26-50): instalar programas.

Regras de seguranca:
- So instala programa da lista conhecida abaixo (winget, fonte oficial).
- Nunca usa comando livre nem shell; cada argumento vai separado.
- Instalar de verdade exige confirmar=True (quem chama decide com o Raphael).
- Sem confirmar, a funcao so mostra o que faria (simulacao).
"""
import re
import subprocess
import unicodedata

# nome falado -> (nome bonito, id oficial no winget)
PROGRAMAS = {
    "chrome": ("Google Chrome", "Google.Chrome"),
    "firefox": ("Mozilla Firefox", "Mozilla.Firefox"),
    "vscode": ("Visual Studio Code", "Microsoft.VisualStudioCode"),
    "python": ("Python 3.12", "Python.Python.3.12"),
    "git": ("Git", "Git.Git"),
    "7zip": ("7-Zip", "7zip.7zip"),
    "vlc": ("VLC", "VideoLAN.VLC"),
    "notepad": ("Notepad++", "Notepad++.Notepad++"),
    "leitor pdf": ("Adobe Acrobat Reader", "Adobe.Acrobat.Reader.64-bit"),
    "zoom": ("Zoom", "Zoom.Zoom"),
    "discord": ("Discord", "Discord.Discord"),
    "spotify": ("Spotify", "Spotify.Spotify"),
    "whatsapp": ("WhatsApp", "WhatsApp.WhatsApp"),
    "telegram": ("Telegram", "Telegram.TelegramDesktop"),
    "libreoffice": ("LibreOffice", "LibreOffice.LibreOffice"),
    "gimp": ("GIMP", "GIMP.GIMP"),
    "obs": ("OBS Studio", "OBSProject.OBSStudio"),
    "everything": ("Everything", "voidtools.Everything"),
    "sharex": ("ShareX", "ShareX.ShareX"),
    "powertoys": ("PowerToys", "Microsoft.PowerToys"),
}


def _sem_acento(texto):
    texto = unicodedata.normalize("NFD", str(texto).lower().strip())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def _rodar(argumentos):
    """Roda o winget sem shell e devolve (codigo, saida)."""
    try:
        r = subprocess.run(argumentos, capture_output=True, text=True, timeout=900)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except FileNotFoundError:
        return 1, "winget nao encontrado neste PC."
    except subprocess.TimeoutExpired:
        return 1, "demorou demais e parei por seguranca."


def _achar(nome):
    chave = _sem_acento(nome)
    if chave in PROGRAMAS:
        return chave, PROGRAMAS[chave]
    for apelido, dados in PROGRAMAS.items():
        if apelido in chave or chave in apelido:
            return apelido, dados
    return None, None


# 26
def verificar_winget():
    codigo, saida = _rodar(["winget", "--version"])
    return codigo == 0, saida.strip()


# 27
def atualizar_fontes():
    codigo, saida = _rodar(["winget", "source", "update"])
    return codigo == 0, saida.strip()


# 28
def buscar_programa(termo):
    termo = re.sub(r"[^a-zA-Z0-9 .+-]", "", str(termo)).strip()
    if not termo:
        return False, "diga o nome do programa."
    codigo, saida = _rodar(["winget", "search", termo])
    return codigo == 0, saida.strip()


# 29
def detalhes_programa(nome):
    _, dados = _achar(nome)
    if not dados:
        return False, "esse programa nao esta na minha lista conhecida."
    codigo, saida = _rodar(["winget", "show", "--id", dados[1], "-e"])
    return codigo == 0, saida.strip()


# 30
def verificar_instalado(nome):
    _, dados = _achar(nome)
    if not dados:
        return False, "esse programa nao esta na minha lista conhecida."
    codigo, saida = _rodar(["winget", "list", "--id", dados[1], "-e"])
    instalado = codigo == 0 and dados[1].lower() in saida.lower()
    return instalado, (dados[0] + (" ja esta instalado." if instalado else " nao esta instalado."))


# 31
def listar_instalados():
    codigo, saida = _rodar(["winget", "list"])
    return codigo == 0, saida.strip()


# 32 (base das instalacoes 33-50)
def instalar_programa(nome, confirmar=False):
    _, dados = _achar(nome)
    if not dados:
        return False, "so instalo programa da lista conhecida, por seguranca."
    bonito, pacote = dados
    ja, _ = verificar_instalado(nome) if confirmar else (False, "")
    if ja:
        return True, bonito + " ja esta instalado, nao mexi em nada."
    if not confirmar:
        return False, "posso instalar " + bonito + " pelo winget oficial. Confirme para eu fazer."
    codigo, saida = _rodar([
        "winget", "install", "--id", pacote, "-e", "--silent",
        "--accept-source-agreements", "--accept-package-agreements",
    ])
    if codigo == 0:
        return True, bonito + " instalado."
    return False, "nao consegui instalar " + bonito + ". " + saida.strip()[-300:]


# 33-50: atalhos de instalacao dos programas conhecidos
def instalar_chrome(confirmar=False):
    return instalar_programa("chrome", confirmar)


def instalar_firefox(confirmar=False):
    return instalar_programa("firefox", confirmar)


def instalar_vscode(confirmar=False):
    return instalar_programa("vscode", confirmar)


def instalar_python(confirmar=False):
    return instalar_programa("python", confirmar)


def instalar_git(confirmar=False):
    return instalar_programa("git", confirmar)


def instalar_7zip(confirmar=False):
    return instalar_programa("7zip", confirmar)


def instalar_vlc(confirmar=False):
    return instalar_programa("vlc", confirmar)


def instalar_notepad(confirmar=False):
    return instalar_programa("notepad", confirmar)


def instalar_leitor_pdf(confirmar=False):
    return instalar_programa("leitor pdf", confirmar)


def instalar_zoom(confirmar=False):
    return instalar_programa("zoom", confirmar)


def instalar_discord(confirmar=False):
    return instalar_programa("discord", confirmar)


def instalar_spotify(confirmar=False):
    return instalar_programa("spotify", confirmar)


def instalar_whatsapp(confirmar=False):
    return instalar_programa("whatsapp", confirmar)


def instalar_telegram(confirmar=False):
    return instalar_programa("telegram", confirmar)


def instalar_libreoffice(confirmar=False):
    return instalar_programa("libreoffice", confirmar)


def instalar_gimp(confirmar=False):
    return instalar_programa("gimp", confirmar)


def instalar_obs(confirmar=False):
    return instalar_programa("obs", confirmar)


def instalar_everything(confirmar=False):
    return instalar_programa("everything", confirmar)


FUNCOES = [
    verificar_winget, atualizar_fontes, buscar_programa, detalhes_programa,
    verificar_instalado, listar_instalados, instalar_programa,
    instalar_chrome, instalar_firefox, instalar_vscode, instalar_python,
    instalar_git, instalar_7zip, instalar_vlc, instalar_notepad,
    instalar_leitor_pdf, instalar_zoom, instalar_discord, instalar_spotify,
    instalar_whatsapp, instalar_telegram, instalar_libreoffice, instalar_gimp,
    instalar_obs, instalar_everything,
]


def executar(pedido, confirmar=False):
    """Entende pedidos em portugues. Devolve (deu_certo, mensagem)."""
    p = _sem_acento(pedido)
    if "winget" in p and ("verifica" in p or "tem" in p or "existe" in p):
        return verificar_winget()
    if "atualizar fonte" in p or "atualiza fonte" in p:
        return atualizar_fontes()
    if p.startswith("buscar ") or p.startswith("procurar "):
        return buscar_programa(p.split(" ", 1)[1])
    if p.startswith("detalhes ") or p.startswith("informacao "):
        return detalhes_programa(p.split(" ", 1)[1])
    if "listar" in p and "programa" in p:
        return listar_instalados()
    if "instalado" in p or "ja tem" in p:
        return verificar_instalado(p)
    if p.startswith("instalar ") or p.startswith("instala "):
        return instalar_programa(p.split(" ", 1)[1], confirmar=confirmar)
    return False, "ainda nao sei fazer isso. Posso instalar, buscar, verificar e listar programas."


if __name__ == "__main__":
    print("Lote 2 pronto:", len(FUNCOES), "funcoes (26-50), instalar programas.")
    for apelido, (bonito, _) in sorted(PROGRAMAS.items()):
        print("-", apelido, "=", bonito)
