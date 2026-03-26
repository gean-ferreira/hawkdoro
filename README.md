# Hawkdoro 🦅

Um timer de produtividade no estilo Pomodoro. Ele monitora sua atividade de teclado e mouse, inicia automaticamente uma sessão de foco na primeira interação e bloqueia toda a entrada quando a sessão termina — forçando você a fazer uma pausa de verdade.

---

## Como funciona

1. **Abra o app** — ele se esconde na bandeja do sistema, aguardando silenciosamente.
2. **Comece a trabalhar** — no momento em que você pressionar uma tecla ou mover o mouse, uma contagem regressiva de 25 minutos começa.
3. **Sessão termina** — a tela é coberta por um overlay de pausa em tela cheia e toda a entrada é bloqueada.
4. **Descanse** — após 5 minutos, a entrada é restaurada automaticamente e o próximo ciclo começa.
5. **Desbloqueio de emergência** — se precisar voltar imediatamente, pressione `Ctrl+Shift+E` a qualquer momento.

---

## Requisitos

- **Python 3.10+**
- **Windows 10/11** (suporte principal; macOS e Linux também são suportados com pequenas ressalvas)

---

## Instalação

### 1. Clone o repositório

```bash
git clone https://github.com/your-username/Hawkdoro.git
cd Hawkdoro
```

### 2. Crie um ambiente virtual (recomendado)

```bash
python -m venv .venv
```

Ative-o:

- **Windows:** `.venv\Scripts\activate`
- **macOS/Linux:** `source .venv/bin/activate`

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Execute o app

```bash
python -m src.main
```

Um ícone de falcão aparecerá na bandeja do sistema. É isso — o Hawkdoro está rodando.

---

## Uso

### Iniciando uma sessão

O Hawkdoro inicia automaticamente na sua primeira interação com teclado ou mouse. Você não precisa pressionar nenhum botão — apenas comece a trabalhar.

O tooltip da bandeja é atualizado em tempo real:

| Tooltip                                              | Significado                          |
| ---------------------------------------------------- | ------------------------------------ |
| `Hawkdoro — Ocioso — aguardando primeira interação`  | Pronto, monitorando atividade        |
| `Hawkdoro — Trabalhando — 24:32`                     | Sessão de foco em andamento          |
| `Hawkdoro — Pausa — 04:58`                           | Fase de pausa, entrada está bloqueada |

### Menu da bandeja do sistema

Clique com o botão direito no ícone da bandeja para acessar:

| Opção                 | Ação                                                    |
| --------------------- | ------------------------------------------------------- |
| **Mostrar Config**    | Abrir a janela de configurações                         |
| **Iniciar / Parar**   | Iniciar ou cancelar manualmente a sessão atual          |
| **Pular Pausa**       | Encerrar a pausa imediatamente e restaurar a entrada    |
| **Sair**              | Fechar o app (a entrada é sempre restaurada ao sair)    |

### Desbloqueio de emergência

Pressione **`Ctrl+Shift+E`** a qualquer momento — mesmo enquanto a entrada estiver bloqueada — para encerrar imediatamente a pausa e restaurar o controle total. Esse atalho é configurável nas configurações.

---

## Configuração

Abra as configurações pelo ícone da bandeja → **Mostrar Config**.

| Configuração              | Padrão         | Descrição                                        |
| ------------------------- | -------------- | ------------------------------------------------ |
| Duração do trabalho       | 25 min         | Duração de cada sessão de foco                   |
| Duração da pausa          | 5 min          | Duração de cada pausa forçada                    |
| Atalho de emergência      | `Ctrl+Shift+E` | Atalho global para desbloquear imediatamente     |
| Mostrar overlay tela cheia| Ativado        | Exibir a tela de pausa quando bloqueado          |
| Ativar estatísticas       | Ativado        | Registrar e salvar o histórico de sessões        |

Para alterar o atalho de emergência: clique no campo do atalho e pressione a combinação de teclas desejada.

As configurações são salvas automaticamente em:

- **Windows:** `%APPDATA%\Hawkdoro\config.json`
- **macOS:** `~/Library/Application Support/Hawkdoro/config.json`
- **Linux:** `~/.config/Hawkdoro/config.json`

### Exportando estatísticas

Na janela de configurações, clique em **Exportar Stats…** para salvar seu histórico de sessões como um arquivo CSV. Cada linha contém:

- Data e hora
- Minutos de trabalho concluídos
- Minutos de pausa concluídos
- Se a sessão foi concluída naturalmente
- Se o atalho de emergência foi usado

---

## Notas de plataforma

### Windows

Suporte completo. O bloqueio de entrada usa a API nativa `BlockInput` — sem necessidade de direitos de administrador.

### macOS

O bloqueio de entrada requer **permissão de Acessibilidade**. Na primeira execução, acesse:

> System Settings → Privacy & Security → Accessibility → habilitar Hawkdoro

### Linux (X11)

O bloqueio de entrada usa `xinput`. Certifique-se de que está instalado:

```bash
sudo apt install xinput   # Debian/Ubuntu
sudo pacman -S xorg-xinput  # Arch
```

Wayland não é suportado na v1.

---

## Gerando executável standalone

Para gerar um único `.exe` (Windows) que roda sem o Python instalado:

```bash
pip install pyinstaller
pyinstaller Hawkdoro.spec --clean
```

O executável estará em `dist/Hawkdoro.exe`.

> **Nota:** Alguns antivírus podem sinalizar executáveis do PyInstaller. Isso é um falso positivo conhecido. O flag `--noupx` no arquivo spec reduz essa probabilidade.

---

## Executando testes

```bash
python -m pytest tests/ -v
```

---

## Estrutura do projeto

```
Hawkdoro/
├── Hawkdoro/
│   ├── main.py           — Ponto de entrada
│   ├── config.py         — Carregamento/salvamento/validação de config
│   ├── timer.py          — State machine do Pomodoro
│   ├── monitor.py        — Detector de interação teclado/mouse
│   ├── hotkey.py         — Atalho global de emergência
│   ├── blocker.py        — Bloqueio de entrada do sistema
│   ├── stats.py          — Estatísticas de sessão
│   └── gui/
│       ├── app.py        — Orquestração principal do app
│       ├── overlay.py    — Overlay de pausa em tela cheia
│       ├── tray.py       — Ícone da bandeja do sistema
│       └── config_screen.py — Janela de configurações
├── tests/
├── assets/
├── requirements.txt
└── Hawkdoro.spec         — Config de empacotamento PyInstaller
```

---

## Licença

MIT
