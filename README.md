<div align="center">

# OFFTEC NEMO

### Agente de programação com IA para Termux e Android

Converse, explore projetos e execute tarefas de desenvolvimento no terminal usando a API NVIDIA NIM.

**Python · Termux · NVIDIA NIM · OpenAI-compatible API**

</div>

---

## Visão geral

OFFTEC NEMO é um agente de programação em Python feito para rodar diretamente no Termux. Ele conversa com modelos hospedados pela NVIDIA, mantém histórico local e pode usar ferramentas para ler e pesquisar arquivos, propor alterações, executar comandos aprovados e consultar o Git.

O modelo padrão é `nvidia/nemotron-3.5-super-vl-120b-a12b`. A inferência é remota: o projeto não baixa nem executa modelos no Android.

## Recursos

- Interface de terminal com Rich, Markdown, syntax highlighting e respostas em streaming.
- Chat completions compatíveis com OpenAI, histórico e tratamento de erros/retries.
- Ciclo real de tool calling com validação dos argumentos e limite de iterações.
- Ferramentas para listar, ler e pesquisar arquivos; gravações mostram um diff e exigem confirmação.
- Execução de comandos com confirmação, timeout, cancelamento e captura de `stdout`, `stderr` e código de saída.
- Ferramentas de Git para status, diff, histórico e commits confirmados.
- Configuração persistente de modelo, endpoint, diretório de trabalho e chave.
- API key guardada fora do projeto em `~/.config/offtec-nemo/api_key`, com permissão `600`.
- Funciona em Termux ARM64 sem root e sem GPU.

## Requisitos

- Android com Termux atualizado.
- Python 3.10 ou superior (testado no Termux com Python 3.14).
- Conexão à internet.
- NVIDIA API key válida para o endpoint e modelo selecionados.

## Instalação

```sh
git clone https://github.com/Mcsd7/NemoAI.git
cd NemoAI
sh install.sh
```

O instalador verifica o Python, instala as dependências leves (`rich` e `httpx`), prepara a pasta de configuração e cria o comando `nemo` em `~/.local/bin`.

Se `~/.local/bin` não estiver no `PATH`, use `python nemo.py` dentro da pasta do projeto.

## Primeiro início

```sh
python nemo.py
```

Na primeira execução, cole sua NVIDIA API key no prompt oculto. O NEMO valida a chave com uma chamada ao endpoint e só então a salva localmente. A chave não é impressa nem incluída no histórico.

Para iniciar pelo comando instalado:

```sh
nemo
```

## Comandos do chat

| Comando | Ação |
| --- | --- |
| `/help` | Exibe a ajuda |
| `/clear` | Limpa a conversa e o histórico atual |
| `/model` | Mostra o modelo ativo |
| `/model <nome>` | Altera o modelo |
| `/endpoint` | Mostra o endpoint ativo |
| `/endpoint <URL HTTPS>` | Altera o endpoint |
| `/apikey` | Substitui a chave salva |
| `/apikey apagar` | Apaga a chave salva |
| `/reset` | Reinicia a conversa |
| `/history` | Exibe mensagens recentes |
| `/save` | Exporta a conversa para Markdown na pasta atual |
| `/tools` | Lista as ferramentas disponíveis |
| `/permissions` | Mostra as permissões e o diretório autorizado |
| `/cwd` | Mostra o diretório autorizado |
| `/cwd <caminho>` | Define outro diretório de trabalho |
| `/exit` | Encerra o agente |

## Segurança e permissões

- Arquivos acessados pelas ferramentas ficam limitados ao diretório autorizado, inicialmente a pasta de onde o NEMO foi iniciado.
- Escritas mostram as diferenças e precisam de confirmação explícita.
- Comandos de terminal são exibidos e precisam de confirmação. A execução usa subprocesso sem shell, impõe timeout e bloqueia padrões destrutivos conhecidos, comandos compostos e caminhos absolutos fora do workspace.
- Commits exigem confirmação. As ferramentas Git não executam operações destrutivas automaticamente.
- Comandos aprovados ainda executam com as permissões do usuário Termux. Revise o comando antes de confirmar; estas proteções não substituem um sandbox do Android.
- A API key é enviada à NVIDIA para inferência. Não inclua segredos ou dados privados em prompts sem avaliar esse compartilhamento.

## Testes

Execute a suíte local com:

```sh
python -m unittest discover -s tests -v
```

Os testes cobrem o armazenamento local, contenção de caminhos e operações aprovadas das ferramentas. Testes contra a NVIDIA (autenticação, geração, streaming e tool calling) exigem uma chave válida e conexão ativa; os resultados dependem da disponibilidade do modelo e da conta.

## Limitações conhecidas

- A disponibilidade, cota e recursos efetivos dependem do endpoint/modelo habilitado na conta NVIDIA.
- Se o endpoint rejeitar tool calling, o agente informa a limitação e não finge ter executado ferramentas.
- O histórico limita as mensagens enviadas ao contexto, mas não gera resumo automático de conversas antigas.
- O streaming depende do suporte SSE do endpoint selecionado.

## Estrutura do projeto

```text
nemo.py             Inicialização e comandos internos
nemo/api.py         Cliente NVIDIA NIM
nemo/agent.py       Conversa e ciclo de ferramentas
nemo/tools.py       Ferramentas locais e schemas
nemo/security.py    Validação de caminhos e comandos
nemo/config.py      Configuração e chave local
nemo/history.py     Persistência do histórico
nemo/ui.py          Interface Rich
install.sh          Instalador Termux
 tests/             Testes automatizados locais
```

## Licença

Consulte o arquivo `LICENSE` do repositório.
