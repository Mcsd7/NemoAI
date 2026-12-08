import json, os, tempfile, unittest
from pathlib import Path
from nemo.security import safe_path, SecurityError, validate_command
from nemo.tools import ToolRegistry
from nemo.history import History
from nemo.config import save_key, load_key, delete_key, save_config, load_config
from rich.console import Console

class LocalTests(unittest.TestCase):
    def test_path_containment(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(str(safe_path('x',d)).startswith(d))
            with self.assertRaises(SecurityError): safe_path('../escape',d)
    def test_command_denylist(self):
        with self.assertRaises(SecurityError): validate_command('rm -rf /')
        self.assertEqual(validate_command('python --version'),['python','--version'])
    def test_tool_read_write_and_confirmation(self):
        with tempfile.TemporaryDirectory() as d:
            approvals=[]
            tool=ToolRegistry({'cwd':d,'allow_outside_cwd':False,'shell_timeout':2},Console(),lambda prompt: approvals.append(prompt) or True)
            p=Path(d)/'hello.txt'; p.write_text('oi')
            self.assertEqual(tool.run('read_file',{'path':'hello.txt'}),'oi')
            self.assertIn('atualizado',tool.run('write_file',{'path':'hello.txt','content':'novo'}))
            self.assertEqual(p.read_text(),'novo'); self.assertEqual(len(approvals),1)
    def test_command_executes_without_shell(self):
        with tempfile.TemporaryDirectory() as d:
            tool=ToolRegistry({'cwd':d,'allow_outside_cwd':False,'shell_timeout':2},Console(),lambda prompt: True)
            result=json.loads(tool.run('run_command',{'command':'echo NEMO_OK'}))
            self.assertEqual(result['returncode'],0)
            self.assertIn('NEMO_OK',result['stdout'])
            self.assertIn('bloquead',tool.run('run_command',{'command':'python -c print(1)'}))

    def test_history_shape(self):
        # Use temporary module path replacement to avoid user data.
        import nemo.history as h
        old=h.HISTORY_FILE
        try:
            with tempfile.TemporaryDirectory() as d:
                h.HISTORY_FILE=Path(d)/'history.json'; x=History(); x.add('user','hello'); self.assertEqual(x.context(1)[0]['content'],'hello')
                self.assertNotIn('api_key',h.HISTORY_FILE.read_text())
        finally: h.HISTORY_FILE=old

if __name__=='__main__': unittest.main()
