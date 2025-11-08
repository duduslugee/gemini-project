# -*- coding: utf-8 -*-
"""
Aplicação Flask para integrar o frontend com a API Gemini.

Principais rotas:
- GET  "/"          -> Renderiza a interface web (templates/index.html).
- POST "/api/ask"   -> Recebe { question, model } e retorna a resposta do Gemini.
- GET  "/healthz"   -> Verificação simples de saúde da aplicação.

Notas:
- A chave da API deve estar na variável de ambiente GEMINI_API_KEY.
- Caso a biblioteca oficial do Gemini (google-genai) não esteja instalada
  ou a chave não esteja definida, o backend responde com um texto SIMULADO
"""

import os
from pathlib import Path
from flask import Flask, jsonify, render_template, request

# Carrega .env se existir (opcional, ajuda no dev local)
try:
    from dotenv import load_dotenv  # noqa: F401
    load_dotenv()
except Exception:
    pass

# Tenta importar o SDK oficial da Google para Gemini
try:
    # Conforme documentação atual: from google import genai
    # O cliente busca GEMINI_API_KEY automaticamente no ambiente.
    from google import genai  # type: ignore
    GENAI_DISPONIVEL = True
except Exception:
    GENAI_DISPONIVEL = False

# Descobre os caminhos para static e templates (pastas do frontend)
BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"
TEMPLATES_DIR = FRONTEND_DIR / "templates"
STATIC_DIR = FRONTEND_DIR / "static"

# Cria a app Flask apontando para as pastas do frontend
app = Flask(
    __name__,
    template_folder=str(TEMPLATES_DIR),
    static_folder=str(STATIC_DIR),
)

# ---------------------------
# Rotas
# ---------------------------

@app.get("/")
def index():
    """Renderiza a página inicial com o formulário."""
    return render_template("index.html")


@app.get("/healthz")
def healthz():
    """Rota de verificação de saúde."""
    return jsonify(status="ok"), 200


@app.post("/api/ask")
def api_ask():
    """
    Recebe JSON com:
      - question (str): pergunta do usuário
      - model (str, opcional): nome do modelo Gemini; padrão 'gemini-2.5-flash'

    Exemplo de corpo:
    {
      "question": "Explique IA em poucas palavras",
      "model": "gemini-2.5-flash"
    }
    """
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    model = (data.get("model") or "gemini-2.5-flash").strip()

    # ---------------------------
    # Validações básicas
    # ---------------------------
    if not question:
        return jsonify(error="Campo 'question' é obrigatório."), 400

    # Limite de tamanho para evitar abusos (ajuste conforme sua regra de negócio)
    if len(question) > 800:
        return jsonify(error="A pergunta ultrapassa o limite de 800 caracteres."), 400

    # Palavras/frases que você não quer aceitar (exemplo de regra de negócio)
    proibidos = {"script malicioso", "sql injection", "senha de alguém"}
    if any(p in question.lower() for p in proibidos):
        return jsonify(error="Conteúdo da pergunta não permitido."), 400

    # ---------------------------
    # Integração com a API do Gemini
    # ---------------------------
    api_key = os.getenv("GEMINI_API_KEY")

    # Se não houver biblioteca ou chave, retornamos uma resposta simulada
    if not GENAI_DISPONIVEL or not api_key:
        resposta_simulada = (
            "⚠️ Modo simulado: a integração com a API real não está ativa.\n\n"
            f"Modelo solicitado: {model or 'padrão'}\n"
            "Resposta de exemplo: A Inteligência Artificial (IA) é um conjunto de "
            "técnicas que permitem a computadores realizar tarefas que, normalmente, "
            "exigiriam inteligência humana, como reconhecer padrões e gerar textos."
        )
        return jsonify(answer=resposta_simulada), 200

    # Chamada real à API Gemini usando o SDK oficial
    try:
        # Cria o cliente; por padrão, ele lê GEMINI_API_KEY do ambiente
        client = genai.Client()  # type: ignore

        # Gera conteúdo textual a partir da pergunta
        # Documentação de referência mostra generate_content com (model, contents)
        response = client.models.generate_content(
            model=model or "gemini-2.5-flash",
            contents=question,
        )

        # A resposta costuma ter a propriedade .text com o texto consolidado
        texto = getattr(response, "text", None)
        if not texto:
            # Fallback simples: tenta extrair algo dos candidatos/parts, se existir
            # (defensivo para variações de payload)
            try:
                # Em algumas respostas, pode haver 'candidates[0].content.parts[0].text'
                cand = response.candidates[0]
                parts = getattr(cand, "content", {}).get("parts", [])
                texto = " ".join(p.get("text", "") for p in parts if isinstance(p, dict)) or ""
            except Exception:
                texto = ""

        texto = (texto or "").strip() or "Não foi possível extrair texto da resposta do modelo."
        return jsonify(answer=texto), 200

    except Exception as e:
        # Tratamento genérico de erro da API
        return jsonify(error=f"Falha ao consultar o Gemini: {e}"), 500


# ---------------------------
# Execução local
# ---------------------------
if __name__ == "__main__":
    # Em produção, use um servidor WSGI (gunicorn/uwsgi). Aqui é apenas dev local.
    # host="0.0.0.0" permite acessar por outros dispositivos da rede local.
    app.run(host="0.0.0.0", port=5000, debug=True)
