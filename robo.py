"""Ponto de entrada minimo do Zoro Desktop Companion."""


def main():
    """Carrega o runtime somente quando o usuario inicia o aplicativo."""
    from importlib import import_module

    import_module("01_sistema.aplicacao").main()


if __name__ == "__main__":
    main()
