#!/data/data/com.termux/files/usr/bin/sh
set -eu
cd "$(dirname "$0")"
printf '\n  OFFTEC NEMO — instalador Termux\n\n'
if ! command -v python >/dev/null 2>&1; then
  echo 'Python não encontrado. Execute: pkg install python'
  exit 1
fi
PYVER=$(python -c 'import sys; print("%d.%d" % sys.version_info[:2])')
case "$PYVER" in 3.*) ;; *) echo "Python 3 necessário; encontrado $PYVER"; exit 1;; esac
python -m pip install -r requirements.txt
python -c 'import rich,httpx; print("Dependências verificadas.")'
mkdir -p "$HOME/.config/offtec-nemo"
chmod 700 "$HOME/.config/offtec-nemo"
mkdir -p "$HOME/.local/bin"
PROJECT=$(pwd)
cat > "$HOME/.local/bin/nemo" <<SCRIPT
#!/data/data/com.termux/files/usr/bin/sh
exec python "$PROJECT/nemo.py" "\$@"
SCRIPT
chmod 700 "$HOME/.local/bin/nemo"
echo 'Instalação concluída.'
echo 'Inicie com: python nemo.py (nesta pasta) ou nemo (com ~/.local/bin no PATH).'
