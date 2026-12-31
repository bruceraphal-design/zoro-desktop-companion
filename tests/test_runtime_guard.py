"""Testes do controle de instancia unica sem depender do Windows."""
import unittest

from runtime_guard import adquirir_mutex_unico, liberar_mutex_windows


class TestRuntimeGuard(unittest.TestCase):
    def test_instancia_existente_fecha_o_handle_e_bloqueia_a_segunda(self):
        handle = object()
        fechados = []
        resultado = adquirir_mutex_unico(
            lambda _nome: handle,
            lambda: 183,
            fechados.append,
            "Local\\ZoroDesktopCompanion",
        )

        self.assertEqual(resultado, (None, True))
        self.assertEqual(fechados, [handle])

    def test_primeira_instancia_mantem_o_handle(self):
        handle = object()
        fechados = []
        resultado = adquirir_mutex_unico(
            lambda _nome: handle,
            lambda: 0,
            fechados.append,
            "Local\\ZoroDesktopCompanion",
        )

        self.assertEqual(resultado, (handle, False))
        self.assertEqual(fechados, [])

    def test_encerramento_libera_mutex_e_fecha_handle(self):
        chamadas = []
        kernel32 = type("Kernel32Stub", (), {
            "ReleaseMutex": staticmethod(lambda handle: chamadas.append(("release", handle)) or 1),
            "CloseHandle": staticmethod(lambda handle: chamadas.append(("close", handle)) or 1),
        })()
        handle = object()

        self.assertTrue(liberar_mutex_windows(handle, kernel32))
        self.assertEqual(chamadas, [("release", handle), ("close", handle)])

    def test_liberacao_sem_handle_e_segura(self):
        self.assertFalse(liberar_mutex_windows(None, None))

    def test_falha_ao_criar_mutex_nao_finge_bloqueio(self):
        resultado = adquirir_mutex_unico(
            lambda _nome: None,
            lambda: 0,
            lambda _handle: self.fail("Nao deveria fechar handle inexistente"),
            "Local\\ZoroDesktopCompanion",
        )

        self.assertEqual(resultado, (None, False))


class TestRuntimeGuardWindows(unittest.TestCase):
    @unittest.skipUnless(__import__("os").name == "nt", "Teste nativo executado somente no Windows.")
    def test_mutex_real_impede_segunda_instancia(self):
        import uuid
        from runtime_guard import adquirir_mutex_windows

        nome = "Local\\ZoroDesktopCompanionTest_" + uuid.uuid4().hex
        handle, duplicada, kernel32 = adquirir_mutex_windows(nome)
        self.assertIsNotNone(handle)
        self.assertFalse(duplicada)

        try:
            segundo_handle, segunda_duplicada, _ = adquirir_mutex_windows(nome)
            self.assertIsNone(segundo_handle)
            self.assertTrue(segunda_duplicada)
        finally:
            kernel32.ReleaseMutex(handle)
            kernel32.CloseHandle(handle)


if __name__ == "__main__":
    unittest.main()
