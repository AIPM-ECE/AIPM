import sys
from pathlib import Path

# eval/ n'est pas un paquet : on rend evaluer.py importable pour les tests.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
