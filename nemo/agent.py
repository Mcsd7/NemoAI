from __future__ import annotations
import json
from .api import APIError

SYSTEM = """Você é OFFTEC NEMO, um assistente de programação cordial e direto. Responda no idioma usado pelo usuário. Para cumprimentos, conversa simples e perguntas que não exigem ação, responda normalmente sem chamar ferramentas. Para tarefas de programação, use ferramentas reais para inspecionar e modificar o projeto. Nunca diga que executou algo sem resultado de ferramenta. Alterações de arquivos e comandos sempre exigem confirmação do usuário pelo agente. Respeite os caminhos autorizados. Use Markdown legível, blocos de código apenas quando úteis e evite respostas truncadas ou fragmentos soltos. Se tool calling falhar, não finja execução."""

class Agent:
    def __init__(self,client,history,tools,config,ui): self.client=client; self.history=history; self.tools=tools; self.config=config; self.ui=ui; self.tool_calling=True
    def ask(self,text):
        self.history.add('user',text)
        messages=[{'role':'system','content':SYSTEM+f"\nDiretório de trabalho: {self.config['cwd']}"}]+self.history.context(int(self.config.get('max_context_messages',40)))
        for turn in range(12):
            self.ui.start_stream()
            try:
                result=self.client.complete(messages,tools=self.tools.schemas() if self.tool_calling else None,stream=self.config.get('stream',True),on_delta=self.ui.stream_delta)
            except APIError as e:
                self.ui.finish_stream(show_empty=False)
                # If endpoint/model rejects tools, clearly retry as normal completion once.
                if self.tool_calling and ('tool' in str(e).lower() or 'function' in str(e).lower()):
                    self.tool_calling=False; self.ui.warning('Este endpoint/modelo rejeitou tool calling. Continuando sem ferramentas nesta sessão; nenhuma execução foi simulada.')
                    continue
                raise
            except BaseException:
                self.ui.finish_stream(show_empty=False)
                raise
            calls=result.get('tool_calls') or []
            if not self.config.get('stream',True) and result.get('content'):
                self.ui.stream_delta(result['content'])
            self.ui.finish_stream(show_empty=not bool(calls))
            if result.get('content'):
                self.history.add('assistant',result['content'])
            if result.get('incomplete'): self.ui.warning('Resposta interrompida pelo limite de tokens. Peça para continuar.')
            if not calls:
                if not result.get('content'): self.ui.warning('A API retornou resposta vazia ou sem conteúdo final.')
                return
            if not self.tool_calling:
                self.ui.warning('O modelo solicitou ferramenta sem suporte ativo; chamada ignorada.')
                return
            assistant={'role':'assistant','content':result.get('content') or '', 'tool_calls':calls}
            messages.append(assistant); self.history.add('assistant',assistant['content'],tool_calls=calls)
            for call in calls:
                fn=call.get('function') or {}; name=fn.get('name',''); self.ui.tool_start(name)
                try: args=json.loads(fn.get('arguments') or '{}')
                except json.JSONDecodeError: args={'_invalid_json':True}
                if args.get('_invalid_json'):
                    value='Erro: argumentos da ferramenta não são JSON válido.'
                else: value=self.tools.run(name,args)
                self.ui.tool_done(name)
                msg={'role':'tool','tool_call_id':call.get('id',''),'content':value}
                messages.append(msg); self.history.add('tool',value,tool_call_id=msg['tool_call_id'])
        self.ui.warning('Limite de 12 ciclos de ferramenta atingido; solicite continuação para prosseguir.')
