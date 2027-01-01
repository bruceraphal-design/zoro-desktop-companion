"""Instalacao do avatar Live2D a partir dos ZIPs oficiais ja baixados.

Separado de avatar_live2d.py pelo limite de tamanho de modulo. Nao baixa
nada: acha os ZIPs em Downloads, descompacta com protecao contra zip-slip
numa pasta temporaria, valida o pacote completo (referencias do
.model3.json: moc3, texturas, motions, expressoes) e so depois faz
backup + troca. Se algo falhar, rollback: o modelo/SDK antigo continua
ativo, sem instalacao pela metade.
"""
import json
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


def _referencias_modelo(dados):
    """Caminhos referenciados pelo .model3.json; ValueError se malformado."""
    if not isinstance(dados, dict):
        raise ValueError("model3.json nao e um objeto JSON")
    refs = dados.get("FileReferences")
    if not isinstance(refs, dict):
        raise ValueError("model3.json sem FileReferences")
    moc = refs.get("Moc")
    texturas = refs.get("Textures")
    if not isinstance(moc, str) or not moc:
        raise ValueError("model3.json sem Moc")
    if not isinstance(texturas, list) or not texturas or \
            not all(isinstance(t, str) and t for t in texturas):
        raise ValueError("model3.json sem Textures validas")
    caminhos = [moc] + list(texturas)
    for chave in ("Physics", "Pose", "DisplayInfo", "UserData"):
        valor = refs.get(chave)
        if valor is not None:
            if not isinstance(valor, str) or not valor:
                raise ValueError("model3.json com %s invalido" % chave)
            caminhos.append(valor)
    expressoes = refs.get("Expressions") or []
    if not isinstance(expressoes, list):
        raise ValueError("model3.json com Expressions invalido")
    for item in expressoes:
        if not isinstance(item, dict) or \
                not isinstance(item.get("File"), str) or not item["File"]:
            raise ValueError("model3.json com expressao sem File")
        caminhos.append(item["File"])
    motions = refs.get("Motions") or {}
    if not isinstance(motions, dict):
        raise ValueError("model3.json com Motions invalido")
    for grupo in motions.values():
        if not isinstance(grupo, list):
            raise ValueError("model3.json com grupo de motions invalido")
        for item in grupo:
            if not isinstance(item, dict) or \
                    not isinstance(item.get("File"), str) or not item["File"]:
                raise ValueError("model3.json com motion sem File")
            caminhos.append(item["File"])
            som = item.get("Sound")
            if som is not None:
                if not isinstance(som, str) or not som:
                    raise ValueError("model3.json com Sound invalido")
                caminhos.append(som)
    return caminhos


def _validar_modelo(temporario):
    """Valida pacote completo; devolve a raiz do pacote a preservar.

    Raiz completa: se o ZIP tem uma unica pasta no topo, ela e a raiz;
    senao a raiz e o proprio temporario (nada solto se perde). Todas as
    referencias do .model3.json precisam existir, nao vazias, dentro
    do pacote.
    """
    modelos = sorted(temporario.rglob("*.model3.json"))
    if not modelos:
        raise ValueError("nenhum .model3.json no pacote")
    topo = [p for p in temporario.iterdir()]
    raiz_pacote = topo[0] if len(topo) == 1 and topo[0].is_dir() \
        else temporario
    for modelo in modelos:
        try:
            dados = json.loads(modelo.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as erro:
            raise ValueError("%s ilegivel: %s" % (modelo.name, erro))
        for referencia in _referencias_modelo(dados):
            alvo = (modelo.parent / referencia).resolve()
            if raiz_pacote.resolve() not in alvo.parents:
                raise ValueError(
                    "referencia fora do pacote: %s" % referencia)
            if not alvo.is_file() or alvo.stat().st_size == 0:
                raise ValueError(
                    "pacote incompleto: falta %s (referenciado por %s)"
                    % (referencia, modelo.name))
    return raiz_pacote


def _trocar_com_backup(novo, destino, rotulo):
    """Backup do atual + troca; em falha, rollback do antigo."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    backup = None
    if destino.exists() and any(destino.rglob("*")):
        carimbo = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        backup = destino.with_name(destino.name + "-backup-" + carimbo)
        shutil.move(str(destino), str(backup))
        print(f"Backup do {rotulo} anterior em: {backup}")
    try:
        shutil.move(str(novo), str(destino))
    except Exception:
        if destino.exists():
            shutil.rmtree(destino, ignore_errors=True)
        if backup is not None and backup.exists():
            shutil.move(str(backup), str(destino))
        raise


def _instalar_zip(zip_path, base):
    """Extrai, valida e so entao troca; True se instalou algo."""
    with zipfile.ZipFile(zip_path) as zf:
        nomes = [n.replace("\\", "/") for n in zf.namelist()]
        tem_core = any(n.endswith("live2dcubismcore.min.js") for n in nomes)
        tem_modelo = any(n.endswith(".model3.json") for n in nomes)
        if not tem_core and not tem_modelo:
            return False
        print(f"ZIP reconhecido: {zip_path.name}")
        temporario = base / ".instalando-avatar"
        if temporario.exists():
            shutil.rmtree(temporario)
        try:
            _extrair_seguro(zf, temporario)
            # Validacao completa ANTES de tocar no que esta ativo.
            raiz_pacote = _validar_modelo(temporario) if tem_modelo else None
            core = next(temporario.rglob("live2dcubismcore.min.js"), None) \
                if tem_core else None
            if tem_core and (core is None or core.stat().st_size == 0):
                raise ValueError("SDK Core vazio ou ausente no pacote")
            if core is not None:
                staging = base / ".instalando-sdk"
                if staging.exists():
                    shutil.rmtree(staging)
                staging.mkdir(parents=True)
                shutil.copy2(core, staging / "live2dcubismcore.min.js")
                _trocar_com_backup(staging, base / "sdk", "SDK")
                print("SDK Core guardado em avatar_modelo/sdk/live2dcubismcore.min.js")
            if raiz_pacote is not None:
                # Raiz completa do pacote vira avatar_modelo/modelo/.
                if raiz_pacote == temporario:
                    staging = base / ".instalando-modelo-novo"
                    if staging.exists():
                        shutil.rmtree(staging)
                    shutil.copytree(temporario, staging)
                    _trocar_com_backup(staging, base / "modelo", "modelo")
                else:
                    _trocar_com_backup(raiz_pacote, base / "modelo", "modelo")
                print("Modelo guardado em avatar_modelo/modelo/")
            return True
        finally:
            if temporario.exists():
                shutil.rmtree(temporario, ignore_errors=True)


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
            instalou = _instalar_zip(zip_path, base) or instalou
        except (zipfile.BadZipFile, ValueError, OSError) as erro:
            print(f"ZIP ignorado ({zip_path.name}): {erro}. "
                  "O que ja estava instalado continua ativo.")
    if not instalou:
        print("Nenhum ZIP de SDK/modelo Live2D reconhecido e valido.")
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
