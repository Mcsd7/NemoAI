from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.text import Text
from rich.prompt import Prompt
from rich.live import Live
from rich.table import Table
from rich import box

class UI:
    def __init__(self): self.console=Console(highlight=False,soft_wrap=True); self._live=None; self._stream_text=''
    def banner(self,model,cwd,status):
        art=Text(); art.append('◈ ',style='bold #e8975b'); art.append('OFFTEC ',style='bold white'); art.append('NEMO',style='bold #e8975b'); art.append('\nAGENTE DE PROGRAMAÇÃO • NIM',style='dim')
        self.console.print(Panel(art,border_style='#e8975b',box=box.ROUNDED,padding=(1,2)))
        self.console.print(f'[dim]Modelo[/] [white]{model}[/]  [dim]API[/] [green]{status}[/]  [dim]Diretório[/] [white]{cwd}[/]')
        self.console.print('[dim]Digite /help para ver comandos. Confirme ações de escrita e terminal.[/]\n')
    def user(self,text): self.console.print(Panel(text,title='Você',title_align='left',border_style='dim',box=box.ROUNDED))
    def assistant(self,text): self.console.print(Panel(Markdown(text),title='NEMO',title_align='left',border_style='#e8975b',box=box.ROUNDED))
    def start_stream(self):
        self._stream_text=''
        self._live=Live(Text('NEMO está processando…',style='dim'),console=self.console,refresh_per_second=12,transient=False,vertical_overflow='visible')
        self._live.start()
    def stream_delta(self,text):
        self._stream_text += text
        if self._live:
            self._live.update(Panel(Markdown(self._stream_text),title='NEMO',title_align='left',border_style='#e8975b',box=box.ROUNDED))
    def finish_stream(self,show_empty=False):
        live=getattr(self,'_live',None)
        if live:
            if self._stream_text:
                live.update(Panel(Markdown(self._stream_text),title='NEMO',title_align='left',border_style='#e8975b',box=box.ROUNDED))
            elif show_empty:
                live.update(Panel('[dim]A API retornou uma resposta vazia. Tente novamente ou use /model para selecionar outro modelo.[/]',title='NEMO',title_align='left',border_style='yellow',box=box.ROUNDED))
            else:
                live.update(Text(''))
            live.stop(); self._live=None
    def thinking(self): return self.console.status('[#e8975b]NEMO está pensando…[/]',spinner='dots')
    def error(self,text): self.console.print(f'[bold red]ERRO[/] {text}')
    def success(self,text): self.console.print(f'[bold green]✓[/] {text}')
    def warning(self,text): self.console.print(f'[yellow]⚠ {text}[/]')
    def tool_start(self,name): self.console.print(f'[dim]⚙ Ferramenta: {name}…[/]')
    def tool_done(self,name): self.console.print(f'[green]✓ {name} concluída[/]')
    def confirm(self,text): return Prompt.ask(f'[bold #e8975b]{text}[/] [dim](s/N)[/]',choices=['s','n'],default='n').lower()=='s'
    def input(self): return Prompt.ask('[bold #e8975b]›[/]')
    def help(self):
        t=Table(box=box.SIMPLE,show_header=False); t.add_column('Comando',style='#e8975b'); t.add_column('Ação')
        for a,b in [('/help','Ajuda'),('/clear','Limpar conversa'),('/model [nome]','Ver/alterar modelo'),('/endpoint [URL]','Ver/alterar endpoint HTTPS'),('/apikey','Alterar ou apagar chave'),('/reset','Nova conversa'),('/history','Ver últimas mensagens'),('/save','Exportar conversa'),('/tools','Ferramentas disponíveis'),('/permissions','Permissões e diretório'),('/cwd [path]','Ver/alterar diretório autorizado'),('/exit','Sair')]:t.add_row(a,b)
        self.console.print(t)
