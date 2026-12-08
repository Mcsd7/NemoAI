from __future__ import annotations
import json, time
import httpx

class APIError(Exception): pass

class NIMClient:
    def __init__(self, endpoint, model, api_key, timeout=120, retries=3):
        self.endpoint=endpoint.rstrip('/'); self.model=model; self.api_key=api_key
        self.timeout=timeout; self.retries=max(0,int(retries))
    def _request(self, payload):
        url=self.endpoint+'/chat/completions'
        for attempt in range(self.retries+1):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    r=client.post(url,headers={'Authorization':'Bearer '+self.api_key,'Content-Type':'application/json','Accept':'application/json'},json=payload)
                if r.status_code in (429,500,502,503,504) and attempt < self.retries:
                    time.sleep(min(2**attempt,8)); continue
                if r.is_error:
                    try: detail=r.json().get('detail') or r.json().get('error',{}).get('message') or r.json().get('message')
                    except Exception: detail=None
                    # Never expose echoed credentials from server messages.
                    detail=str(detail or r.reason_phrase).replace(self.api_key,'[REDACTED]')[:500]
                    raise APIError(f"HTTP {r.status_code}: {detail}")
                return r
            except httpx.TimeoutException as e:
                if attempt < self.retries: time.sleep(min(2**attempt,8)); continue
                raise APIError(f"Tempo limite excedido após {self.timeout}s.") from e
            except httpx.NetworkError as e:
                if attempt < self.retries: time.sleep(min(2**attempt,8)); continue
                raise APIError(f"Falha de rede: {type(e).__name__}.") from e
    def validate(self):
        # A successful authenticated completion may have empty visible content
        # (for example, a short reasoning-only response). Validate the HTTP and
        # OpenAI-compatible envelope instead of requiring generated text.
        payload={'model':self.model,'messages':[{'role':'user','content':'Responda apenas: OK'}],'max_tokens':64,'stream':False}
        if self.model.startswith('nvidia/nemotron-3.5'):
            payload['reasoning_effort']='none'
        r=self._request(payload)
        try:
            body=r.json()
            choices=body.get('choices')
            if isinstance(choices,list) and choices and isinstance(choices[0],dict) and isinstance(choices[0].get('message'),dict):
                return True
        except (ValueError,AttributeError,TypeError):
            pass
        raise APIError('A API respondeu com sucesso HTTP, mas em formato inesperado; confira endpoint e modelo.')
    def complete(self,messages,tools=None,max_tokens=2048,stream=False,on_delta=None):
        payload={'model':self.model,'messages':messages,'max_tokens':max_tokens,'stream':bool(stream)}
        if self.model.startswith('nvidia/nemotron-3.5'):
            payload['reasoning_effort']='none'
        if tools: payload['tools']=tools; payload['tool_choice']='auto'
        if stream: return self._stream(payload,on_delta)
        r=self._request(payload)
        try:
            body=r.json(); choice=body['choices'][0]
            msg=choice['message']
            return {'content':msg.get('content') or '', 'tool_calls':msg.get('tool_calls') or [], 'finish_reason':choice.get('finish_reason'), 'incomplete':choice.get('finish_reason')=='length', 'raw':msg}
        except (ValueError,KeyError,IndexError,TypeError) as e: raise APIError('Resposta inválida ou incompleta da API.') from e
    def _stream(self,payload,on_delta):
        payload['stream']=True
        url=self.endpoint+'/chat/completions'; text=''; calls={}; reason=None
        try:
            with httpx.Client(timeout=self.timeout) as client:
                with client.stream('POST',url,headers={'Authorization':'Bearer '+self.api_key,'Content-Type':'application/json','Accept':'text/event-stream'},json=payload) as r:
                    if r.is_error:
                        body=''.join(r.iter_text())[:500].replace(self.api_key,'[REDACTED]')
                        raise APIError(f"HTTP {r.status_code}: {body or r.reason_phrase}")
                    for line in r.iter_lines():
                        if not line.startswith('data:'): continue
                        raw=line[5:].strip()
                        if raw=='[DONE]': break
                        try: obj=json.loads(raw)
                        except ValueError: continue
                        if not obj.get('choices'): continue
                        ch=obj['choices'][0]; delta=ch.get('delta') or {}; reason=ch.get('finish_reason') or reason
                        if delta.get('content'):
                            piece=delta['content']; text+=piece
                            if on_delta: on_delta(piece)
                        for c in delta.get('tool_calls') or []:
                            i=c.get('index',0); slot=calls.setdefault(i,{'id':'','type':'function','function':{'name':'','arguments':''}})
                            slot['id']+=c.get('id',''); fn=c.get('function') or {}; slot['function']['name']+=fn.get('name',''); slot['function']['arguments']+=fn.get('arguments','')
        except httpx.TimeoutException as e: raise APIError('Tempo limite excedido durante streaming.') from e
        except httpx.NetworkError as e: raise APIError(f'Falha de rede durante streaming: {type(e).__name__}.') from e
        return {'content':text,'tool_calls':[calls[i] for i in sorted(calls)],'finish_reason':reason,'incomplete':reason=='length','raw':{}}
