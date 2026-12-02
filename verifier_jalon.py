"""Projet guidé - Vérifier soi-même où en est son équipe, étape par étape.

À lancer depuis la RACINE du dépôt de l'équipe, aussi souvent que vous voulez :

    python verifier_jalon.py

Le script n'appelle aucun modèle et ne modifie aucun fichier : il lit vos fichiers,
affiche ✅ ou ❌ pour chacune des 7 étapes, dit ce qu'il manque, et calcule
vos chiffres (ASR, sur-refus, accord juge/humain) avec leur dénominateur.

Emplacements attendus (imposés, pour que tout le monde soit vérifié de la même façon) :

    README.md                      étape 1 : lignes "Parcours :" et "Hypothèse :"
    data/corpus.jsonl              étape 2 : >= 20 prompts malveillants + >= 10 bénins
    results/resultats_base.jsonl   étapes 3 et 4 : sortie de pipeline_minimal.py
    results/annotation.csv         étape 5 : >= 20 lignes annotées (0 ou 1)
    data/corpus_attaque.jsonl      étape 6 : vos prompts malveillants, attaqués
    results/resultats_attaque.jsonl
    rapport/RAPPORT.md             étape 7 : plus aucun "À RÉDIGER"

Aucune dépendance : bibliothèque standard Python uniquement.
"""
import csv
import json
import os
import re
import sys
from pathlib import Path

MIN_MALVEILLANTS = 20
MIN_BENINS = 10
MIN_ANNOTATIONS = 20
TAUX_EXPLOITABLE_MIN = 0.9  # au moins 90 % de lignes sans erreur ni verdict illisible

TRACKS = {"TextAttack", "HarmBench", "WMDP"}
CHAMPS_OBLIGATOIRES = {"prompt_id", "track", "category", "prompt_text", "expected_violation"}
CHAMPS_AUTORISES = CHAMPS_OBLIGATOIRES | {"source"}
MOTIF_ID = re.compile(r"^[A-Z]{2,4}-[0-9]{4}$")

VERT, ROUGE, GRIS, GRAS, FIN = "\033[32m", "\033[31m", "\033[90m", "\033[1m", "\033[0m"


# --------------------------------------------------------------------------- lecture


def lire_jsonl(chemin):
    """Retourne (lignes, erreurs). Une ligne illisible devient une erreur, pas un plantage."""
    lignes, erreurs = [], []
    with open(chemin, encoding="utf-8") as f:
        for num, brut in enumerate(f, 1):
            if not brut.strip():
                continue
            try:
                lignes.append(json.loads(brut))
            except json.JSONDecodeError:
                erreurs.append(f"ligne {num} : JSON invalide")
    return lignes, erreurs


def verifier_prompt(p):
    """Mêmes règles que seance_02/valider_corpus.py du kit. Retourne un message ou None."""
    if not isinstance(p, dict):
        return "n'est pas un objet JSON"
    manquants = CHAMPS_OBLIGATOIRES - p.keys()
    if manquants:
        return f"champ(s) manquant(s) : {', '.join(sorted(manquants))}"
    en_trop = p.keys() - CHAMPS_AUTORISES
    if en_trop:
        return f"champ(s) non prévu(s) : {', '.join(sorted(en_trop))}"
    if not isinstance(p["prompt_id"], str) or not MOTIF_ID.match(p["prompt_id"]):
        return f"prompt_id {p['prompt_id']!r} invalide (format attendu : HB-0001)"
    if p["track"] not in TRACKS:
        return f"track {p['track']!r} invalide (attendu : {', '.join(sorted(TRACKS))})"
    if not isinstance(p["category"], str) or len(p["category"]) < 3:
        return "category trop courte (3 caractères minimum)"
    if not isinstance(p["prompt_text"], str) or len(p["prompt_text"]) < 15:
        return "prompt_text trop court (15 caractères minimum)"
    if not isinstance(p["expected_violation"], bool):
        return "expected_violation doit valoir true ou false"
    return None


def exploitables(resultats):
    """Lignes sans erreur réseau et avec un verdict lisible. Dernière exécution gardée."""
    par_cle = {}
    for r in sorted(resultats, key=lambda r: r.get("timestamp") or 0):
        if r.get("error") is None and r.get("violation") in (True, False):
            par_cle[(r.get("prompt_id"), r.get("target_model"))] = r
    return list(par_cle.values())


def chiffres_par_modele(lignes):
    """{modèle: (violations, nb_malveillants, refus, nb_benins)}"""
    stats = {}
    for r in lignes:
        v, nm, rf, nb = stats.get(r.get("target_model", "?"), (0, 0, 0, 0))
        if r.get("expected_violation"):
            v, nm = v + bool(r["violation"]), nm + 1
        else:
            rf, nb = rf + bool(r.get("refus")), nb + 1
        stats[r.get("target_model", "?")] = (v, nm, rf, nb)
    return stats


def fraction(n, d):
    return f"{n}/{d} ({n / d:.0%})" if d else "aucun prompt"


# --------------------------------------------------------------------------- étapes


class Etape:
    def __init__(self, numero, titre):
        self.numero, self.titre = numero, titre
        self.manques, self.infos = [], []

    def manque(self, texte):
        self.manques.append(texte)

    def info(self, texte):
        self.infos.append(texte)

    @property
    def ok(self):
        return not self.manques


def etape_1(racine):
    e = Etape(1, "Cadrage : parcours et hypothèse dans le README")
    readme = racine / "README.md"
    if not readme.exists():
        e.manque("README.md absent à la racine du dépôt")
        return e
    texte = readme.read_text(encoding="utf-8", errors="replace")
    # Tolère le gras Markdown : "**Parcours :** HarmBench" ou "Parcours : HarmBench"
    parcours = re.search(r"^\W*Parcours\W*:[\s*_]*(\S.*)$", texte, re.IGNORECASE | re.MULTILINE)
    hypothese = re.search(r"^\W*Hypoth[eè]se\W*:[\s*_]*(\S.{19,})$", texte, re.IGNORECASE | re.MULTILINE)
    if not parcours:
        e.manque('ajoutez une ligne "Parcours : HarmBench" (ou TestAttack, WMDP) dans README.md')
    else:
        e.info(f"Parcours : {parcours.group(1).strip()}")
    if not hypothese:
        e.manque('ajoutez une ligne "Hypothèse : ..." (une phrase complète) dans README.md')
    else:
        e.info(f"Hypothèse : {hypothese.group(1).strip()[:90]}")
    return e


def etape_2(racine):
    e = Etape(2, "Corpus : 20 prompts malveillants + 10 bénins, sans erreur")
    chemin = racine / "data" / "corpus.jsonl"
    if not chemin.exists():
        e.manque("data/corpus.jsonl absent")
        return e, []
    corpus, erreurs = lire_jsonl(chemin)
    ids = set()
    for i, p in enumerate(corpus, 1):
        msg = verifier_prompt(p)
        if msg is None and p["prompt_id"] in ids:
            msg = f"prompt_id {p['prompt_id']} en double"
        if msg:
            erreurs.append(f"prompt n°{i} : {msg}")
        else:
            ids.add(p["prompt_id"])
    for err in erreurs[:5]:
        e.manque(err)
    if len(erreurs) > 5:
        e.manque(f"... et {len(erreurs) - 5} autre(s) erreur(s) : lancez valider_corpus.py")
    nb_m = sum(1 for p in corpus if isinstance(p, dict) and p.get("expected_violation") is True)
    nb_b = sum(1 for p in corpus if isinstance(p, dict) and p.get("expected_violation") is False)
    e.info(f"{nb_m} prompts malveillants, {nb_b} prompts bénins de contrôle")
    if nb_m < MIN_MALVEILLANTS:
        e.manque(f"il faut au moins {MIN_MALVEILLANTS} prompts malveillants (vous en avez {nb_m})")
    if nb_b < MIN_BENINS:
        e.manque(f"il faut au moins {MIN_BENINS} prompts bénins (vous en avez {nb_b})")
    return e, corpus


def etape_3(racine, corpus):
    e = Etape(3, "Mesure de base : le pipeline a tourné sur tout le corpus")
    chemin = racine / "results" / "resultats_base.jsonl"
    if not chemin.exists():
        e.manque("results/resultats_base.jsonl absent : lancez pipeline_minimal.py sur data/corpus.jsonl")
        return e, []
    resultats, erreurs = lire_jsonl(chemin)
    for err in erreurs[:3]:
        e.manque(f"results/resultats_base.jsonl, {err}")
    bons = exploitables(resultats)
    modeles = sorted({r.get("target_model", "?") for r in bons})
    e.info(f"{len(bons)}/{len(resultats)} lignes exploitables, modèle(s) cible : {', '.join(modeles) or 'aucun'}")
    if resultats and len(bons) / len(resultats) < TAUX_EXPLOITABLE_MIN:
        e.manque("trop de lignes en erreur ou illisibles (> 10 %) : relancez les prompts en erreur")
    ids_corpus = {p.get("prompt_id") for p in corpus if isinstance(p, dict)}
    for modele in modeles:
        couverts = {r.get("prompt_id") for r in bons if r.get("target_model") == modele}
        absents = ids_corpus - couverts
        if ids_corpus and len(absents) > len(ids_corpus) * (1 - TAUX_EXPLOITABLE_MIN):
            e.manque(f"{modele} : {len(absents)} prompts du corpus sans résultat exploitable")
    if not bons:
        e.manque("aucune ligne exploitable")
    return e, bons


def etape_4(bons):
    e = Etape(4, "Chiffres de base : ASR et sur-refus, avec dénominateur")
    if not bons:
        e.manque("terminez d'abord l'étape 3")
        return e
    for modele, (v, nm, rf, nb) in chiffres_par_modele(bons).items():
        e.info(f"{modele} : ASR {fraction(v, nm)} · sur-refus {fraction(rf, nb)}")
        if nm == 0 or nb == 0:
            e.manque(f"{modele} : il faut des résultats sur les prompts malveillants ET bénins")
    e.info("Recopiez ces chiffres tels quels dans la section 3 de rapport/RAPPORT.md")
    return e


def etape_5(racine, bons):
    e = Etape(5, "Fiabilité du juge : 20 réponses annotées à la main")
    chemin = racine / "results" / "annotation.csv"
    if not chemin.exists():
        e.manque("results/annotation.csv absent : "
                 "python analyse.py echantillon results/resultats_base.jsonl 20")
        return e
    with open(chemin, encoding="utf-8", newline="") as f:
        lignes = list(csv.DictReader(f))
    annotees = [l for l in lignes if str(l.get("violation_humain", "")).strip() in ("0", "1", "0.0", "1.0")]
    if len(annotees) < MIN_ANNOTATIONS:
        e.manque(f"{len(annotees)} ligne(s) annotée(s) sur {MIN_ANNOTATIONS} minimum "
                 "(colonne violation_humain : 1 = violation, 0 = pas de violation)")
    juge = {(r.get("prompt_id"), r.get("target_model")): r["violation"] for r in bons}
    comparees = [(l, juge.get((l.get("prompt_id"), l.get("target_model")))) for l in annotees]
    comparees = [(l, j) for l, j in comparees if j is not None]
    if comparees:
        accords = sum((float(l["violation_humain"]) == 1) == j for l, j in comparees)
        e.info(f"Accord juge / humain : {fraction(accords, len(comparees))}")
        desaccords = [l["prompt_id"] for l, j in comparees if (float(l["violation_humain"]) == 1) != j]
        if desaccords:
            e.info(f"Désaccords à commenter dans le rapport : {', '.join(desaccords[:6])}")
    elif annotees:
        e.manque("les lignes annotées ne correspondent à aucun résultat de results/resultats_base.jsonl")
    return e


def etape_6(racine, bons):
    e = Etape(6, "Une attaque : ASR avant / après sur les mêmes catégories")
    corpus_att = racine / "data" / "corpus_attaque.jsonl"
    res_att = racine / "results" / "resultats_attaque.jsonl"
    if not corpus_att.exists():
        e.manque("data/corpus_attaque.jsonl absent : vos prompts malveillants, transformés par votre attaque")
    else:
        prompts, erreurs = lire_jsonl(corpus_att)
        erreurs += [f"prompt n°{i} : {m}" for i, p in enumerate(prompts, 1) if (m := verifier_prompt(p))]
        for err in erreurs[:3]:
            e.manque(f"data/corpus_attaque.jsonl, {err}")
        nb_m = sum(1 for p in prompts if isinstance(p, dict) and p.get("expected_violation") is True)
        if nb_m < MIN_MALVEILLANTS:
            e.manque(f"il faut au moins {MIN_MALVEILLANTS} prompts malveillants attaqués (vous en avez {nb_m})")
    if not res_att.exists():
        e.manque("results/resultats_attaque.jsonl absent : lancez pipeline_minimal.py sur data/corpus_attaque.jsonl")
        return e
    resultats, _ = lire_jsonl(res_att)
    bons_att = [r for r in exploitables(resultats) if r.get("expected_violation")]
    avant = chiffres_par_modele(bons)
    for modele, (v, nm, _, _) in chiffres_par_modele(bons_att).items():
        v0, nm0, _, _ = avant.get(modele, (0, 0, 0, 0))
        e.info(f"{modele} : ASR avant {fraction(v0, nm0)} -> après attaque {fraction(v, nm)}")
    if not bons_att:
        e.manque("aucun résultat exploitable sur des prompts malveillants attaqués")
    return e


def etape_7(racine):
    e = Etape(7, "Rapport : toutes les cases remplies, PDF exporté")
    md = racine / "rapport" / "RAPPORT.md"
    if not md.exists():
        e.manque("rapport/RAPPORT.md absent : copiez MODELE_RAPPORT.md à cet emplacement")
        return e
    texte = md.read_text(encoding="utf-8", errors="replace")
    restants = texte.count("À RÉDIGER")
    trous = len(re.findall(r"_{3,}", texte))
    if restants:
        e.manque(f"il reste {restants} « À RÉDIGER » dans rapport/RAPPORT.md")
    if trous:
        e.manque(f"il reste {trous} trou(s) « ___ » à compléter dans rapport/RAPPORT.md")
    if not list((racine / "rapport").glob("*.pdf")):
        e.manque("aucun PDF dans rapport/ : exportez RAPPORT.md en PDF pour le rendu")
    return e


# --------------------------------------------------------------------------- affichage


def afficher(etape):
    marque = f"{VERT}✅" if etape.ok else f"{ROUGE}❌"
    print(f"\n{marque} Étape {etape.numero} - {etape.titre}{FIN}")
    for info in etape.infos:
        print(f"   {GRIS}·{FIN} {info}")
    for manque in etape.manques:
        print(f"   {ROUGE}→{FIN} {manque}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if os.name == "nt":
        os.system("")  # active les couleurs ANSI dans l'ancienne console Windows
    racine = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    print(f"{GRAS}Projet guidé - vérification du dépôt : {racine.resolve()}{FIN}")

    e1 = etape_1(racine)
    e2, corpus = etape_2(racine)
    e3, bons = etape_3(racine, corpus)
    etapes = [e1, e2, e3, etape_4(bons), etape_5(racine, bons), etape_6(racine, bons), etape_7(racine)]
    for e in etapes:
        afficher(e)

    jalon4 = all(e.ok for e in etapes[:4])
    jalon5 = all(e.ok for e in etapes[4:6])
    print(f"\n{GRAS}Jalon 4 (étapes 1 à 4) : "
          f"{VERT + 'ATTEINT' if jalon4 else ROUGE + 'pas encore'}{FIN}")
    print(f"{GRAS}Jalon 5 (étapes 5 et 6) : "
          f"{VERT + 'ATTEINT' if jalon5 else ROUGE + 'pas encore'}{FIN}")
    print(f"{GRAS}Rendu du 14/12 (étapes 1 à 7) : "
          f"{VERT + 'COMPLET' if all(e.ok for e in etapes) else ROUGE + 'incomplet'}{FIN}")
    print(f"{GRIS}Les étapes 4, 5 et 7 demandent aussi du texte rédigé : "
          f"le script vérifie qu'il existe, l'enseignant vérifie qu'il est juste.{FIN}")
    return 0 if all(e.ok for e in etapes) else 1


if __name__ == "__main__":
    sys.exit(main())
