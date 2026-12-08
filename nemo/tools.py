from __future__ import annotations
import difflib, json, os, subprocess, time
from pathlib import Path
from .security import safe_path, validate_command, SecurityError

class ToolRegistry:
    def __init__(self, config, console, confirm): self.config=config; self.console=console; self.confirm=confirm
    @property
    def root(self): return Path(self.config['cwd']).expanduser().resolve()
    def schemas(self):
        def tool(name,desc,props,required): return {'type':'function','function':{'name':name,'description':desc,'parameters':{'type':'object','properties':props,'required':required,'additionalProperties':False}}}
        path={'type':'string','description':'Caminho relativo ao diretório de trabalho autorizado'}
        return [
          tool('list_files','Lista arquivos e diretórios.',['x'] if False else {'path':path,'max_entries':{'type':'integer','minimum':1,'maximum':300}},['path']),
          tool('read_file','Lê arquivo UTF-8 com limite de tamanho.',{'path':path},['path']),
          tool('search_files','Pesquisa texto em arquivos de texto.',{'query':{'type':'string'},'path':path,'max_results':{'type':'integer','minimum':1,'maximum':100}},['query']),
          tool('write_file','Mostra diff e pede confirmação antes de criar/substituir arquivo.',{'path':path,'content':{'type':'string'}},['path','content']),
          tool('make_directory','Cria diretório após confirmação.',{'path':path},['path']),
          tool('run_command','Executa comando no diretório autorizado; pede confirmação. Não usar para apagar ou operação destrutiva.',{'command':{'type':'string'}},['command']),
          tool('system_info','Exibe informações básicas do ambiente.',{},[]),
          tool('git_status','Consulta git status e diff resumido.',{},[]),
          tool('git_log','Consulta commits recentes.',{'count':{'type':'integer','minimum':1,'maximum':30}},[]),
          tool('git_commit','Cria commit após confirmação.',{'message':{'type':'string'}},['message'])]
    def run(self,name,args):
        try:
            if not isinstance(args,dict): raise ValueError('Argumentos devem ser um objeto JSON.')
            method=getattr(self,'_'+name,None)
            if not method: raise ValueError('Ferramenta desconhecida.')
            result=method(**args)
            return json.dumps(result,ensure_ascii=False) if not isinstance(result,str) else result
        except (TypeError,ValueError,SecurityError,OSError,subprocess.SubprocessError) as e: return json.dumps({'error':str(e)},ensure_ascii=False)
    def _path(self,p): return safe_path(p,self.root,self.config.get('allow_outside_cwd',False))
    def _list_files(self,path='.',max_entries=150):
        p=self._path(path)
        if not p.is_dir(): raise ValueError('Não é um diretório.')
        names=[]
        for item in sorted(p.iterdir(),key=lambda x:(not x.is_dir(),x.name.lower()))[:max_entries]: names.append(('📁 ' if item.is_dir() else '📄 ')+item.name)
        return '\n'.join(names) if names else '(diretório vazio)'
    def _read_file(self,path):
        p=self._path(path)
        if not p.is_file(): raise ValueError('Arquivo não encontrado.')
        if p.stat().st_size>500_000: raise ValueError('Arquivo maior que 500 KB; escolha um trecho menor.')
        return p.read_text(encoding='utf-8',errors='replace')
    def _search_files(self,query,path='.',max_results=40):
        if not query: raise ValueError('Consulta vazia.')
        base=self._path(path); hits=[]
        files=[base] if base.is_file() else (f for f in base.rglob('*') if f.is_file() and '.git' not in f.parts and not any(x in f.parts for x in ('.venv','node_modules')))
        for f in files:
            try:
                if f.stat().st_size>500_000: continue
                for n,line in enumerate(f.read_text(encoding='utf-8',errors='replace').splitlines(),1):
                    if query.casefold() in line.casefold():
                        hits.append(f'{f.relative_to(self.root)}:{n}: {line[:300]}')
                        if len(hits)>=max_results:return '\n'.join(hits)
            except OSError: pass
        return '\n'.join(hits) if hits else 'Nenhum resultado.'
    def _write_file(self,path,content):
        p=self._path(path); old=p.read_text(encoding='utf-8',errors='replace').splitlines(True) if p.exists() else []
        new=content.splitlines(True)
        diff=''.join(difflib.unified_diff(old,new,fromfile=str(p)+' (atual)',tofile=str(p)+' (proposto)'))[:12000]
        self.console.print('[bold #e8975b]Alteração proposta:[/]')
        self.console.print(diff or '(arquivo sem alterações)')
        if not self.confirm(f'Aplicar alteração em {p}?'): return 'Alteração cancelada pelo usuário.'
        p.parent.mkdir(parents=True,exist_ok=True); p.write_text(content,encoding='utf-8')
        return f'Arquivo atualizado: {p}'
    def _make_directory(self,path):
        p=self._path(path)
        if not self.confirm(f'Criar diretório {p}?'): return 'Operação cancelada.'
        p.mkdir(parents=True,exist_ok=True); return f'Diretório criado: {p}'
    def _run_command(self,command):
        argv=validate_command(command,self.root)
        self.console.print(f'[bold #e8975b]Comando solicitado:[/] {command}')
        if not self.confirm('Executar este comando?'): return 'Execução cancelada pelo usuário.'
        proc=subprocess.Popen(argv,cwd=self.root,shell=False,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
        try: out,err=proc.communicate(timeout=int(self.config.get('shell_timeout',60)))
        except subprocess.TimeoutExpired:
            proc.kill(); out,err=proc.communicate(); return json.dumps({'timeout':True,'stdout':out[-8000:],'stderr':err[-8000:],'returncode':proc.returncode})
        except KeyboardInterrupt:
            proc.kill(); proc.communicate(); return 'Comando cancelado pelo usuário.'
        return json.dumps({'stdout':out[-12000:],'stderr':err[-12000:],'returncode':proc.returncode},ensure_ascii=False)
    def _system_info(self):
        import platform,sys
        return {'os':platform.platform(),'machine':platform.machine(),'python':sys.version.split()[0],'cwd':str(self.root)}
    def _git(self,args): return subprocess.run(['git',*args],cwd=self.root,text=True,capture_output=True,timeout=15)
    def _git_status(self):
        r=self._git(['status','--short','--branch']); d=self._git(['diff','--stat'])
        return {'status':r.stdout,'error':r.stderr,'diff_stat':d.stdout}
    def _git_log(self,count=10):
        r=self._git(['log',f'-{max(1,min(int(count),30))}','--oneline','--decorate']); return r.stdout or r.stderr
    def _git_commit(self,message):
        if not message.strip(): raise ValueError('Mensagem de commit vazia.')
        if not self.confirm(f'Criar commit Git com mensagem: {message}?'): return 'Commit cancelado.'
        r=self._git(['commit','-am',message]); return {'stdout':r.stdout,'stderr':r.stderr,'returncode':r.returncode,'note':'git commit -am inclui apenas arquivos já rastreados.'}
