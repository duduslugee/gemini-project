// Helpers
const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];

// Elementos principais
const form = $('#question-form');
const textarea = $('#question');
const chars = $('#chars');
const sendBtn = $('#send');
const clearBtn = $('#clear');
const responseSection = $('#response-section');
const answerPre = $('#answer');
const copyBtn = $('#copy');
const errorBox = $('#error');
const hint = $('#hint');
const modelSelect = $('#model');
const themeToggle = $('#theme-toggle');

// Elemento para mostrar o modelo usado
let modelInfoEl = null;

// ------------------------------
// Tema claro/escuro
// ------------------------------
const applyTheme = (t) => document.documentElement.setAttribute('data-theme', t);
const savedTheme = localStorage.getItem('theme') || (window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark');
applyTheme(savedTheme);

themeToggle.addEventListener('click', () => {
  const next = (document.documentElement.getAttribute('data-theme') === 'light') ? 'dark' : 'light';
  applyTheme(next);
  localStorage.setItem('theme', next);
});

// ------------------------------
// Utilidades visuais
// ------------------------------
const setLoading = (isLoading) => {
  sendBtn.classList.toggle('loading', isLoading);
  sendBtn.disabled = isLoading;
};
const showError = (msg) => {
  errorBox.textContent = msg || 'Algo deu errado.';
  errorBox.classList.remove('hidden');
};
const hideError = () => errorBox.classList.add('hidden');

const updateCounter = () => { chars.textContent = textarea.value.length.toString(); };
updateCounter();

const autoResize = () => {
  textarea.style.height = 'auto';
  const max = 300; // px máximo
  textarea.style.height = Math.min(textarea.scrollHeight, max) + 'px';
};
autoResize();

// ------------------------------
// Eventos de UI
// ------------------------------
textarea.addEventListener('input', () => { updateCounter(); autoResize(); });
textarea.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendBtn.click();
  }
});

clearBtn.addEventListener('click', () => {
  textarea.value = '';
  updateCounter();
  autoResize();
  answerPre.textContent = '';
  if (modelInfoEl) modelInfoEl.remove();
  responseSection.classList.add('hidden');
  hideError();
});

copyBtn.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(answerPre.textContent || '');
    copyBtn.classList.add('ok');
    copyBtn.title = 'Copiado!';
    setTimeout(() => { copyBtn.classList.remove('ok'); copyBtn.title = 'Copiar resposta'; }, 1200);
  } catch {
    showError('Não foi possível copiar para a área de transferência.');
  }
});

// ------------------------------
// Envio da pergunta
// ------------------------------
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  hideError();

  const question = textarea.value.trim();
  const model = modelSelect?.value || 'gemini-2.5-flash';

  if (!question) {
    showError('Escreva uma pergunta antes de enviar.');
    return;
  }
  if (question.length > 800) {
    showError('Sua pergunta ultrapassou 800 caracteres.');
    return;
  }

  setLoading(true);
  answerPre.textContent = 'Carregando...';
  if (modelInfoEl) modelInfoEl.remove();
  responseSection.classList.remove('hidden');

  try {
    const res = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, model }),
    });

    if (!res.ok) {
      const err = await safeJson(res);
      throw new Error(err?.error || `Erro HTTP ${res.status}`);
    }

    const data = await res.json();
    const output = (data?.answer || data?.text || '').trim();

    // Cria ou atualiza a linha "Modelo: ..."
    modelInfoEl = document.createElement('div');
    modelInfoEl.className = 'model-info fade-in';
    modelInfoEl.textContent = `Modelo utilizado: ${model}`;
    answerPre.before(modelInfoEl);

    answerPre.textContent = output || 'Sem conteúdo retornado.';
  } catch (err) {
    console.error(err);
    showError(err.message || 'Falha ao obter resposta.');
    answerPre.textContent = '—';
  } finally {
    setLoading(false);
  }
});

async function safeJson(r) {
  try { return await r.json(); } catch { return null; }
}
