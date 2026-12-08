#!/usr/bin/env python3
from __future__ import annotations
import getpass, json, os, sys
from pathlib import Path
from rich import box
from rich.panel import Panel
from nemo.config import load_config,save_config,load_key,save_key,delete_key
from nemo.api import NIMClient,APIError
from nemo.history import History
from nemo.tools import ToolRegistry
from nemo.agent import Agent
from nemo.ui import UI

def client_for(cfg,key): return NIMClient(cfg['endpoint'],cfg['model'],key,cfg['timeout'],cfg['retries'])
def obtain_key(ui,cfg):
    key=load_key()
    while not key:
        ui.console.print('[dim]Sua chave será salva localmente com permissão 600; ela não será exibida.[/]')
        key=getpass.getpass('Cole sua NVIDIA API key: ').strip()
        if not key: ui.warning('Chave vazia. Tente novamente.'); continue
        try:
            if client_for(cfg,key).validate(): save_key(key); ui.success('Chave validada e salva.'); return key
            ui.error('A API não confirmou a chave. Tente novamente.')
        except APIError as e: ui.error(str(e)); ui.warning('A chave não foi salva. Tente novamente.')
        key=None
    return key

def main():
    ui=UI(); cfg=load_config(); ui.banner(cfg['model'],cfg['cwd'],'configurando'); had_saved_key=bool(load_key()); key=obtain_key(ui,cfg); client=client_for(cfg,key)
    if had_saved_key:
        try: client.validate()
        except APIError as e:
            ui.error(f'Falha ao validar chave salva: {e}'); delete_key(); key=obtain_key(ui,cfg); client=client_for(cfg,key)
    api_status='conectada'
    ui.banner(cfg['model'],cfg['cwd'],api_status)
    history=History(); tools=ToolRegistry(cfg,ui.console,ui.confirm); agent=Agent(client,history,tools,cfg,ui)
    while True:
        try: line=ui.input().strip()
        except (EOFError,KeyboardInterrupt): ui.console.print(); break
        if not line: continue
        if not line.startswith('/'):
            ui.user(line)
            try:
                agent.ask(line)
            except APIError as e: ui.error(str(e))
            except KeyboardInterrupt: ui.console.print(); ui.warning('Solicitação interrompida.'); continue
            continue
        cmd,*rest=line.split(maxsplit=1); arg=rest[0] if rest else ''
        if cmd=='/help': ui.help()
        elif cmd=='/clear': history.clear(); ui.console.clear(); ui.banner(cfg['model'],cfg['cwd'],api_status); ui.success('Conversa limpa.')
        elif cmd=='/endpoint':
            if arg:
                from urllib.parse import urlparse
                u=urlparse(arg)
                if u.scheme!='https' or not u.netloc: ui.error('Endpoint deve ser uma URL HTTPS válida.'); continue
                cfg['endpoint']=arg.rstrip('/'); save_config(cfg); client=client_for(cfg,key); agent.client=client; ui.success(f'Endpoint atualizado: {cfg["endpoint"]}')
            else: ui.console.print(cfg['endpoint'])
        elif cmd=='/model':
            if arg:
                cfg['model']=arg; save_config(cfg); client=client_for(cfg,key); agent.client=client; ui.success(f'Modelo alterado: {arg}')
            else: ui.console.print(cfg['model'])
        elif cmd=='/apikey':
            action=arg or 'alterar'
            if action in ('apagar','delete','clear'):
                if ui.confirm('Apagar a chave NVIDIA salva?'): delete_key(); ui.success('Chave apagada. Reinicie e cadastre outra chave.')
            else:
                candidate=getpass.getpass('Nova NVIDIA API key: ').strip()
                try:
                    if candidate and client_for(cfg,candidate).validate(): save_key(candidate); key=candidate; client=client_for(cfg,key); agent.client=client; ui.success('Chave validada e atualizada.')
                    else: ui.error('Chave inválida; configuração anterior preservada.')
                except APIError as e: ui.error(str(e))
        elif cmd in ('/reset','/clearhistory'):
            history.clear(); ui.success('Conversa reiniciada.')
        elif cmd=='/history':
            for m in history.messages[-20:]:
                if m.get('role') in ('user','assistant'): ui.console.print(Panel(str(m.get('content',''))[:2000],title=m['role'],border_style='dim'))
        elif cmd=='/save':
            p=Path.cwd()/f'nemo-chat-{__import__("datetime").datetime.now():%Y%m%d-%H%M%S}.md'
            p.write_text('\n\n'.join(f"## {m['role'].title()}\n\n{m.get('content','')}" for m in history.messages),encoding='utf-8'); ui.success(f'Conversa salva em {p}')
        elif cmd=='/tools': ui.console.print(', '.join(x['function']['name'] for x in tools.schemas()))
        elif cmd=='/permissions': ui.console.print(f"Diretório: {cfg['cwd']}\nFora do diretório: {'permitido' if cfg.get('allow_outside_cwd') else 'bloqueado'}\nEscritas/terminal: confirmação por ação\nAltere o diretório com /cwd <caminho>.")
        elif cmd=='/cwd':
            if arg:
                p=Path(arg).expanduser().resolve()
                if not p.is_dir(): ui.error('Diretório inexistente.'); continue
                cfg['cwd']=str(p); save_config(cfg); tools.config=cfg; agent.config=cfg; ui.success(f'Diretório autorizado: {p}')
            else: ui.console.print(cfg['cwd'])
        elif cmd=='/exit': break
        else: ui.warning('Comando desconhecido. Use /help.')
    ui.console.print('[dim]OFFTEC NEMO encerrado.[/]')
if __name__=='__main__': main()
