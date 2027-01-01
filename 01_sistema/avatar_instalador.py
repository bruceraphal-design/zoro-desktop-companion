"""Instalacao do avatar Live2D a partir dos ZIPs oficiais ja baixados.

Separado de avatar_live2d.py pelo limite de tamanho de modulo. Nao baixa
nada: acha os ZIPs em Downloads, descompacta com protecao contra zip-slip
e guarda SDK/modelo nas pastas certas, com backup do anterior.
"""
import shutil
import zipfile
from datetime import datetime
from pathlib import Path

try:
    from .avatar_live2d import PASTA_AVATAR, RAIZ_PADRAO, detectar, \
        formatar_diagnostico
except ImportError:
    from avatar_live2d import PASTA_AVATAR, RAIZ_PADRAO, detectar, \
        formatar_diagnostico


LINKS_OFICIAIS = """Baixe os ZIPs oficiais (gratuitos, aceitando os termos da Live2D):
1. Cubism SDK for Web: https://www.live2d.com/download/cubism-sdk/download-web/
2. Modelo de exemplo: https://www.live2d.com/en/learn/sample/momose-hiyori/
Deixe os ZIPs na pasta Downloads e rode: python organizador.py avatar instalar"""


def _membro_seguro(nome):
    partes = Path(nome.replace("\\", "/")).parts
    return not Path(nome).is_absolute() and ".." not in partes


def _extrair_seguro(zf, destino):
    destino = Path(destino).resolve()
    destino.mkdir(parents=True, exist_ok=True)
    for info in zf.infolist():
        if not _membro_seguro(info.filename):
            raise ValueError("ZIP recusado: caminho fora do destino: " + info.filename)
        alvo = (destino / info.filename).resolve()
        if destino not in alvo.parents and alvo != destino:
            raise ValueError("ZIP recusado: caminho fora do destino: " + info.filename)
    zf.extractall(destino)


def _backup(pasta, rotulo):
    if not pasta.exists() or not any(pasta.iterdir()):
        return None
    carimbo = datetime.now().strftime("%Y%m%d-%H%M%S")
    destino = pasta.with_name(pasta.name + "-backup-" + carimbo)
    shutil.move(str(pasta), str(destino))
    print(f"Backup do {rotulo} anterior em: {destino}")
    return destino


def instalar_avatar(raiz=None, pastas_busca=None, confirmar=None, abrir=True):
    """Instala SDK/modelo a partir de ZIPs ja baixados; nao baixa nada."""
    raiz = Path(raiz) if raiz else RAIZ_PADRAO
    base = raiz / PASTA_AVATAR
    if pastas_busca is None:
        pastas_busca = [Path.home() / "Downloads", raiz]
    zips = []
    for pasta in pastas_busca:
        pasta = Path(pasta)
        if pasta.is_dir():
            zips.extend(sorted(pasta.glob("*.zip")))
    if not zips:
        print("Nenhum ZIP encontrado em Downloads nem na raiz do projeto.")
        print(LINKS_OFICIAIS)
        return 1
    instalou = False
    for zip_path in zips:
        try:
            with zipfile.ZipFile(zip_path) as zf:
                nomes = zf.namelist()
                core = [n for n in nomes if n.replace("\\", "/").endswith("live2dcubismcore.min.js")]
                modelos = [n for n in nomes if n.endswith(".model3.json")]
                if not core and not modelos:
                    continue
                print(f"ZIP reconhecido: {zip_path.name}")
                if core:
                    destino_sdk = base / "sdk"
                    if (destino_sdk / "live2dcubismcore.min.js").exists():
                        _backup(destino_sdk, "SDK")
                    destino_sdk.mkdir(parents=True, exist_ok=True)
                    dados = zf.read(core[0])
                    (destino_sdk / "live2dcubismcore.min.js").write_bytes(dados)
                    print("SDK Core guardado em avatar_modelo/sdk/live2dcubismcore.min.js")
                    instalou = True
                if modelos:
                    destino_modelo = base / "modelo"
                    if destino_modelo.exists() and any(destino_modelo.rglob("*.model3.json")):
                        _backup(destino_modelo, "modelo")
                    temporario = base / ".instalando-modelo"
                    if temporario.exists():
                        shutil.rmtree(temporario)
                    _extrair_seguro(zf, temporario)
                    origem = next(temporario.rglob("*.model3.json")).parent
                    destino_modelo.mkdir(parents=True, exist_ok=True)
                    for item in origem.iterdir():
                        alvo = destino_modelo / item.name
                        if item.is_dir():
                            shutil.copytree(item, alvo, dirs_exist_ok=True)
                        else:
                            shutil.copy2(item, alvo)
                    shutil.rmtree(temporario)
                    print("Modelo guardado em avatar_modelo/modelo/")
                    instalou = True
        except (zipfile.BadZipFile, ValueError) as erro:
            print(f"ZIP ignorado ({zip_path.name}): {erro}")
    if not instalou:
        print("Nenhum ZIP de SDK/modelo Live2D reconhecido.")
        print(LINKS_OFICIAIS)
        return 1
    diag = detectar(raiz)
    print(formatar_diagnostico(diag))
    if diag.pronto and abrir:
        try:
            from .avatar_live2d import abrir_palco
        except ImportError:
            from avatar_live2d import abrir_palco
        return abrir_palco(raiz)
    return 0 if diag.pronto else 1


