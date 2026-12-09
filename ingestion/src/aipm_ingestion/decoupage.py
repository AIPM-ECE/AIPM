"""Découpage d'un texte en passages qui se chevauchent.

Les mots servent d'approximation des jetons ; on passera au tokenizer
de multilingual-e5-base quand l'index sera en place.
"""


def decouper(texte: str, taille: int = 500, chevauchement: int = 50) -> list[str]:
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    pas = taille - chevauchement
    passages = []
    for debut in range(0, len(mots), pas):
        passages.append(" ".join(mots[debut : debut + taille]))
        if debut + taille >= len(mots):
            break
    return passages
