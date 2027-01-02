import tempfile
import unittest
from pathlib import Path

from limpador import (
    ARQUIVOS_PROTEGIDOS,
    classificar,
    caminho_protegido,
    gerar_relatorio,
    mover_para_quarentena,
    restaurar_quarentena,
)


class TestLimpador(unittest.TestCase):
    def test_protege_arquivos_essenciais_e_chaves(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            for nome in ("robo.py", "organizador.py", "chaves_locais.json", "README.md"):
                self.assertTrue(caminho_protegido(raiz / nome, raiz))
            self.assertTrue(caminho_protegido(raiz / "backup" / "antigo.py", raiz))

    def test_arquivo_referenciado_nao_e_candidato(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            imagem = raiz / "zoro_idle.png"
            imagem.write_bytes(b"imagem")
            categoria, _ = classificar(imagem, raiz, "carregar zoro_idle.png", {})
            self.assertEqual(categoria, "manter_ou_revisar")

    def test_arquivo_sem_referencia_e_apenas_candidato(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            imagem = raiz / "imagem_antiga.png"
            imagem.write_bytes(b"imagem")
            categoria, _ = classificar(imagem, raiz, "sem referencias", {})
            self.assertEqual(categoria, "imagem_sem_referencia_candidata")


    def test_modelo_avatar_do_usuario_e_protegido(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            imagem = raiz / "avatar_modelo" / "modelo" / "texturas" / "01.png"
            imagem.parent.mkdir(parents=True)
            imagem.write_bytes(b"textura do modelo")
            self.assertTrue(caminho_protegido(imagem, raiz))
            categoria, _ = classificar(imagem, raiz, "sem referencias textuais", {})
            self.assertEqual(categoria, "protegido")

    def test_relatorios_nao_entram_na_auditoria_seguinte(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            relatorios = raiz / "relatorios_limpador"
            relatorios.mkdir()
            (relatorios / "auditoria.json").write_text("{}", encoding="utf-8")
            from limpador import listar_arquivos
            self.assertFalse(any("relatorios_limpador" in p.parts for p in listar_arquivos(raiz)))

    def test_restauracao_rejeita_manifesto_e_origem_fora_da_quarentena(self):
        import json

        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            pasta_quarentena = raiz / ".limpador_quarentena"
            pasta_quarentena.mkdir()
            arquivo_externo = raiz / "arquivo_externo.txt"
            arquivo_externo.write_bytes(b"nao mover")

            manifesto_fora = raiz / "manifesto.json"
            manifesto_fora.write_text(json.dumps({"itens": []}), encoding="utf-8")
            with self.assertRaises(ValueError):
                restaurar_quarentena(manifesto_fora, raiz)

            manifesto_interno = pasta_quarentena / "manifesto.json"
            manifesto_interno.write_text(json.dumps({
                "itens": [{
                    "arquivo_quarentena": "arquivo_externo.txt",
                    "arquivo_original": "restaurado.txt",
                    "sha256": __import__("hashlib").sha256(b"nao mover").hexdigest(),
                }]
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                restaurar_quarentena(manifesto_interno, raiz)
            self.assertTrue(arquivo_externo.is_file())
            self.assertFalse((raiz / "restaurado.txt").exists())

    def test_quarentena_e_restauracao_sao_reversiveis(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "imagens_antigas").mkdir()
            alvo = raiz / "imagens_antigas" / "imagem_antiga.png"
            alvo.write_bytes(b"imagem")
            relatorio = gerar_relatorio(raiz)
            dados = __import__("json").loads(relatorio.read_text(encoding="utf-8"))
            item = next(i for i in dados["itens"] if i["arquivo"] == "imagens_antigas/imagem_antiga.png")
            manifesto = mover_para_quarentena(relatorio, {item["id"]}, raiz)
            self.assertFalse(alvo.exists())
            self.assertTrue(manifesto.is_file())
            total = restaurar_quarentena(manifesto, raiz)
            self.assertEqual(total, 1)
            self.assertEqual(alvo.read_bytes(), b"imagem")


if __name__ == "__main__":
    unittest.main()
