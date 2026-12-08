import json, os
from .config import HISTORY_FILE, ensure_dirs

class History:
    def __init__(self):
        ensure_dirs(); self.messages=[]; self.load()
    def load(self):
        try:
            data=json.loads(HISTORY_FILE.read_text())
            self.messages=[m for m in data if isinstance(m,dict) and m.get('role') in ('user','assistant','tool')]
        except (OSError,ValueError): self.messages=[]
    def add(self, role, content=None, **extra):
        item={'role':role}
        if content is not None: item['content']=content
        item.update(extra); self.messages.append(item); self.save()
    def save(self):
        ensure_dirs(); tmp=HISTORY_FILE.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.messages,ensure_ascii=False,indent=2)+'\n'); os.chmod(tmp,0o600); tmp.replace(HISTORY_FILE)
    def clear(self): self.messages=[]; self.save()
    def context(self, limit): return self.messages[-limit:]
