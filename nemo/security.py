from pathlib import Path
import shlex, re

class SecurityError(Exception): pass

BLOCKED_PATTERNS = [r"\brm\s+[^\n]*-r[^\n]*f", r"\bmkfs(?:\.[\w]+)?\b", r"\bdd\s+[^\n]*\bof=/dev/", r"\bshred\b", r"\bgit\s+(?:reset\s+--hard|clean\s+-[fdx]|push\s+.*--force|checkout\s+--\s)\b", r"\b(?:wipefs|fdisk|parted)\b"]

def safe_path(raw, root, allow_outside=False):
    root = Path(root).expanduser().resolve()
    p = Path(raw).expanduser()
    if not p.is_absolute(): p = root / p
    # resolve(strict=False) follows existing symlink parents
    p = p.resolve(strict=False)
    if not allow_outside and p != root and root not in p.parents:
        raise SecurityError(f"Caminho fora do diretório autorizado: {p}")
    return p

def validate_command(command, root=None):
    if not isinstance(command, str) or not command.strip() or len(command) > 4000:
        raise SecurityError("Comando vazio ou muito longo.")
    if "\x00" in command:
        raise SecurityError("Comando inválido.")
    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, command, re.I):
            raise SecurityError("Comando bloqueado pela política de segurança.")
    # Never invoke a shell parser: no pipelines, redirections, substitutions, or chaining.
    if any(ch in command for ch in (';', '|', '&', '>', '<', '`', '$', '\n')):
        raise SecurityError("Comandos compostos e sintaxe de shell não são permitidos. Execute uma instrução por vez.")
    try: args=shlex.split(command)
    except ValueError as exc: raise SecurityError("Aspas inválidas no comando.") from exc
    if not args: raise SecurityError("Comando vazio.")
    executable=Path(args[0]).name.lower()
    if executable in ('sh','bash','zsh','dash','python','python3','python3.14') and any(a in ('-c','-e') for a in args[1:]):
        raise SecurityError("Execução inline de código está bloqueada.")
    if root is not None:
        base=Path(root).resolve()
        for token in args[1:]:
            # Reject explicit absolute path arguments outside the authorized workspace.
            if token.startswith('/'):
                try: p=Path(token).resolve(strict=False)
                except OSError: continue
                if p != base and base not in p.parents:
                    raise SecurityError("Caminho absoluto fora do diretório autorizado.")
            if token in ('-C','--work-tree','--git-dir'):
                raise SecurityError("Redirecionamento do diretório de trabalho não é permitido.")
    return args
