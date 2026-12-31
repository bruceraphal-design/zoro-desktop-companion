"""Servico de conversa com provedores externos de IA.

O modulo nao importa requests nem realiza rede durante a importacao. O cliente HTTP,
as chaves, o contexto de conversa e a leitura do historico sao injetados no servico.
"""


def chave_valida(chave):
    return bool(chave) and not str(chave).startswith("COLA_")


class AIController:
    """Coordena provedores em ordem de prioridade, sem depender da interface."""

    def __init__(
        self,
        chaves,
        conversa=None,
        obter_historico=None,
        requests_module=None,
        logger=None,
    ):
        self.chaves = dict(chaves or {})
        self.conversa = conversa
        self.obter_historico = obter_historico or (lambda: [])
        self.requests = requests_module
        self.logger = logger or print

    def _cliente_http(self):
        if self.requests is None:
            import requests

            self.requests = requests
        return self.requests

    def _mensagens(self, texto):
        try:
            historico = self.obter_historico()
        except (AttributeError, TypeError):
            historico = []

        if self.conversa is not None:
            return self.conversa.montar_mensagens(historico, texto)
        return [
            {
                "role": "system",
                "content": (
                    "Voce e Zoro, companheiro de desktop. Fale em portugues "
                    "brasileiro, com naturalidade e sem repetir perguntas."
                ),
            },
            {"role": "user", "content": str(texto)},
        ]

    def perguntar(self, texto):
        chaves = {
            nome: self.chaves.get(nome, "")
            for nome in ("GROQ", "GEMINI", "NVIDIA", "COHERE")
        }
        if not any(chave_valida(chave) for chave in chaves.values()):
            return None

        http = self._cliente_http()
        mensagens = self._mensagens(texto)
        erros_http = (
            http.RequestException,
            ValueError,
            KeyError,
            IndexError,
            AttributeError,
        )

        if chave_valida(chaves["GROQ"]):
            try:
                resposta_http = http.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {chaves['GROQ']}"},
                    json={
                        "model": "openai/gpt-oss-20b",
                        "messages": mensagens,
                        "temperature": 0.6,
                        "max_tokens": 500,
                    },
                    timeout=25,
                )
                resposta_http.raise_for_status()
                resposta = (
                    resposta_http.json()
                    .get("choices", [{}])[0]
                    .get("message", {})
                    .get("content")
                )
                if isinstance(resposta, str) and resposta.strip():
                    return resposta.strip()
            except erros_http as erro:
                self.logger("Erro Groq:", type(erro).__name__)

        if chave_valida(chaves["GEMINI"]):
            try:
                payload = (
                    self.conversa.para_gemini(mensagens)
                    if self.conversa is not None
                    else {"contents": [{"parts": [{"text": str(texto)}]}]}
                )
                resposta_http = http.post(
                    "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
                    headers={"x-goog-api-key": chaves["GEMINI"]},
                    json=payload,
                    timeout=30,
                )
                resposta_http.raise_for_status()
                candidatos = resposta_http.json().get("candidates", [])
                partes = (
                    candidatos[0].get("content", {}).get("parts", [])
                    if candidatos
                    else []
                )
                resposta = "".join(
                    parte.get("text", "")
                    for parte in partes
                    if isinstance(parte, dict)
                ).strip()
                if resposta:
                    return resposta
            except erros_http as erro:
                self.logger("Erro Gemini:", type(erro).__name__)

        if chave_valida(chaves["NVIDIA"]):
            try:
                resposta_http = http.post(
                    "https://integrate.api.nvidia.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {chaves['NVIDIA']}"},
                    json={
                        "model": "meta/llama-3.1-8b-instruct",
                        "messages": mensagens,
                        "temperature": 0.6,
                        "max_tokens": 500,
                    },
                    timeout=30,
                )
                resposta_http.raise_for_status()
                resposta = (
                    resposta_http.json()
                    .get("choices", [{}])[0]
                    .get("message", {})
                    .get("content")
                )
                if isinstance(resposta, str) and resposta.strip():
                    return resposta.strip()
            except erros_http as erro:
                self.logger("Erro NVIDIA:", type(erro).__name__)

        if chave_valida(chaves["COHERE"]):
            try:
                resposta_http = http.post(
                    "https://api.cohere.com/v2/chat",
                    headers={"Authorization": f"Bearer {chaves['COHERE']}"},
                    json={
                        "model": "command-r-08-2024",
                        "messages": mensagens,
                    },
                    timeout=30,
                )
                resposta_http.raise_for_status()
                partes = resposta_http.json().get("message", {}).get("content", [])
                resposta = "".join(
                    parte.get("text", "")
                    for parte in partes
                    if isinstance(parte, dict)
                ).strip()
                if resposta:
                    return resposta
            except erros_http as erro:
                self.logger("Erro Cohere:", type(erro).__name__)

        return None
