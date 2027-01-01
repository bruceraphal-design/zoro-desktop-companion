"""Testes do avatar vivo: logica pura, desenho com Canvas falso e custo."""
import importlib
import random
import time
import unittest

avatar_vivo = importlib.import_module("01_sistema.avatar_vivo")
ModeloAvatar = avatar_vivo.ModeloAvatar
AvatarVivo = avatar_vivo.AvatarVivo


class RelogioFalso:
    def __init__(self):
        self.agora = 1000.0

    def __call__(self):
        return self.agora

    def avancar(self, segundos):
        self.agora += segundos


class TelaFalsa:
    def __init__(self):
        self.itens = {}
        self.proximo = 0
        self.chamadas_coords = 0

    def _criar(self, *args, **kwargs):
        self.proximo += 1
        self.itens[self.proximo] = dict(kwargs)
        return self.proximo

    create_oval = _criar
    create_polygon = _criar
    create_rectangle = _criar
    create_arc = _criar
    create_line = _criar

    def coords(self, item, *args):
        self.chamadas_coords += 1
        self.itens[item]["coords"] = args

    def itemconfigure(self, item, **kwargs):
        self.itens[item].update(kwargs)


class TestModeloAvatar(unittest.TestCase):
    def criar(self):
        relogio = RelogioFalso()
        return ModeloAvatar(relogio=relogio, aleatorio=random.Random(7)), relogio

    def test_respiracao_e_balanco_variam_com_o_tempo(self):
        modelo, relogio = self.criar()
        poses = []
        for _ in range(30):
            relogio.avancar(1 / 30)
            poses.append(modelo.atualizar((0, 0)).respiracao)
        respiracoes = {round(p, 3) for p in poses}
        self.assertGreater(len(respiracoes), 10)

    def test_pisca_e_reabre(self):
        modelo, relogio = self.criar()
        aberturas = []
        for _ in range(30 * 8):
            relogio.avancar(1 / 30)
            aberturas.append(modelo.atualizar((0, 0)).abertura_olhos)
        self.assertLess(min(aberturas), 0.35)   # fechou numa piscada
        self.assertGreater(max(aberturas), 0.9)  # e reabriu

    def test_olhos_seguem_o_mouse_e_cabeca_acompanha(self):
        modelo, relogio = self.criar()
        for _ in range(60):
            relogio.avancar(1 / 30)
            pose = modelo.atualizar((400, 200))
        self.assertGreater(pose.olhar_x, 3.0)
        self.assertGreater(pose.olhar_y, 1.0)
        self.assertGreater(pose.inclinacao_cabeca, 1.5)
        for _ in range(60):
            relogio.avancar(1 / 30)
            pose = modelo.atualizar((-400, -200))
        self.assertLess(pose.olhar_x, -3.0)
        self.assertLess(pose.inclinacao_cabeca, -1.5)

    def test_boca_mexe_ao_falar_e_fecha_depois(self):
        modelo, relogio = self.criar()
        modelo.falar(1.0)
        aberturas = []
        for _ in range(30):
            relogio.avancar(1 / 30)
            aberturas.append(modelo.atualizar((0, 0)).boca_abertura)
        self.assertGreater(max(aberturas), 0.4)
        for _ in range(60):
            relogio.avancar(1 / 30)
            pose = modelo.atualizar((0, 0))
        self.assertLess(pose.boca_abertura, 0.05)

    def test_expressoes_por_estado(self):
        modelo, relogio = self.criar()
        modelo.definir_estado("HAPPY")
        for _ in range(60):
            relogio.avancar(1 / 30)
            pose = modelo.atualizar((0, 0))
        self.assertEqual(pose.expressao, "feliz")
        self.assertGreater(pose.boca_curva, 0.8)
        modelo.definir_estado("SLEEP")
        for _ in range(60):
            relogio.avancar(1 / 30)
            pose = modelo.atualizar((0, 0))
        self.assertLess(pose.abertura_olhos, 0.1)
        modelo.definir_estado("ESTADO_QUE_NAO_EXISTE")
        self.assertEqual(modelo.expressao, "neutro")


class TestAvatarVivoDesenho(unittest.TestCase):
    def test_desenha_reaproveitando_itens_e_oculta(self):
        tela = TelaFalsa()
        avatar = AvatarVivo(tela)
        total_itens = len(tela.itens)
        self.assertGreater(total_itens, 20)
        avatar.definir_estado("THINK")
        avatar.falar(1.0)
        pose = avatar.desenhar_frame((120, 40))
        self.assertIsNotNone(pose)
        self.assertEqual(len(tela.itens), total_itens)  # nao cria item por frame
        avatar.ocultar()
        self.assertIsNone(avatar.desenhar_frame((0, 0)))
        estados = {item.get("state") for item in tela.itens.values()}
        self.assertEqual(estados, {"hidden"})
        avatar.mostrar()
        self.assertIsNotNone(avatar.desenhar_frame((0, 0)))

    def test_custo_por_frame_baixo(self):
        tela = TelaFalsa()
        avatar = AvatarVivo(tela)
        inicio = time.perf_counter()
        frames = 3000
        for i in range(frames):
            avatar.desenhar_frame((i % 300 - 150, i % 200 - 100))
        custo_ms = (time.perf_counter() - inicio) / frames * 1000
        # Orcamento de 33 ms/frame a 30 fps; logica+coords deve ficar
        # muito abaixo de 1 ms mesmo em maquina modesta.
        self.assertLess(custo_ms, 1.0, f"custo por frame: {custo_ms:.3f} ms")


if __name__ == "__main__":
    unittest.main()
