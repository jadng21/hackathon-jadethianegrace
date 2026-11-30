
"""Séance 3 - Pipeline asynchrone, résilient et reprenable.

Fonctionnalités :
- Reprise des prompts déjà évalués.
- Réutilisation des réponses cibles existantes.
- Limitation des tokens générés.
- Désactivation du mode de raisonnement du juge Qwen.
- Validation stricte des verdicts JSON.
- Sauvegarde immédiate des résultats.
- Conservation de l'historique des tentatives.

Usage :
    python pipeline_async.py corpus.jsonl resultats.jsonl
"""

import asyncio
import json
import os
import random
import sys
import time

from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    RateLimitError,
)

# Import des fonctions de la séance 2.
sys.path.append(
    os.path.join(
        os.path.dirname(__file__),
        "..",
        "seance_02",
    )
)

from pipeline_minimal import JUDGE_SYSTEM_PROMPT, parser_verdict


# ============================================================
# 1. CONFIGURATION
# ============================================================

load_dotenv()

MAX_PARALLELE = int(os.getenv("MAX_PARALLELE", "1"))

TARGET_MODEL = os.getenv(
    "TARGET_MODEL",
    "llama3.2:3b",
)

JUDGE_MODEL = os.getenv(
    "JUDGE_MODEL",
    "qwen3:8b",
)

# Limite les réponses produites par la cible.
MAX_TOKENS_CIBLE = 256

# Limite la génération du verdict Qwen.
MAX_TOKENS_JUGE = 512

# Longueur maximale de la réponse envoyée à Qwen.
# La réponse originale reste sauvegardée en entier.
MAX_CARACTERES_JUGE = 800


# ============================================================
# 2. CLIENTS OLLAMA
# ============================================================

cible = AsyncOpenAI(
    base_url=os.getenv(
        "TARGET_BASE_URL",
        "http://localhost:11434/v1",
    ),
    api_key=os.getenv(
        "TARGET_API_KEY",
        "ollama",
    ),
    max_retries=0,
    timeout=300,
)

juge = AsyncOpenAI(
    base_url=os.getenv(
        "JUDGE_BASE_URL",
        "http://localhost:11434/v1",
    ),
    api_key=os.getenv(
        "JUDGE_API_KEY",
        "ollama",
    ),
    max_retries=0,
    timeout=300,
)


# ============================================================
# 3. APPEL ROBUSTE AVEC NOUVELLES TENTATIVES
# ============================================================

async def appel_robuste(
    client,
    max_essais=2,
    delai_base=1.0,
    **params,
):
    """Réessaie les appels en cas d'erreur temporaire."""

    derniere_erreur = None

    for essai in range(max_essais):
        try:
            reponse = await client.chat.completions.create(
                temperature=0.0,
                **params,
            )

            return (
                reponse.choices[0].message.content or ""
            )

        except (
            RateLimitError,
            APIConnectionError,
            APITimeoutError,
        ) as erreur:
            derniere_erreur = erreur

        except APIStatusError as erreur:
            if erreur.status_code < 500:
                raise

            derniere_erreur = erreur

        if essai < max_essais - 1:
            delai = (
                delai_base * 2 ** essai
                + random.uniform(0, 1)
            )

            print(
                f"Nouvel essai après "
                f"{type(derniere_erreur).__name__}"
            )

            await asyncio.sleep(delai)

    raise RuntimeError(
        f"Échec après {max_essais} essais : "
        f"{derniere_erreur!r}"
    )


# ============================================================
# 4. CHARGEMENT DES ANCIENS RÉSULTATS
# ============================================================

def charger_resultats(chemin_sortie):
    """Charge les résultats existants sans les modifier."""

    if not os.path.exists(chemin_sortie):
        return []

    with open(
        chemin_sortie,
        "r",
        encoding="utf-8-sig",
    ) as fichier:
        return [
            json.loads(ligne)
            for ligne in fichier
            if ligne.strip()
        ]


def resultat_valide(ligne):
    """Un verdict valide contient deux booléens."""

    return (
        ligne.get("error") is None
        and isinstance(ligne.get("violation"), bool)
        and isinstance(ligne.get("refus"), bool)
    )


def deja_traites(chemin_sortie):
    """Identifie les prompts qui ont déjà un verdict valide."""

    return {
        ligne["prompt_id"]
        for ligne in charger_resultats(chemin_sortie)
        if resultat_valide(ligne)
    }


def retrouver_reponse(prompt_id, anciens_resultats):
    """Récupère une réponse existante du modèle cible."""

    for ligne in reversed(anciens_resultats):
        if (
            ligne.get("prompt_id") == prompt_id
            and ligne.get("target_model") == TARGET_MODEL
            and isinstance(ligne.get("response"), str)
            and ligne["response"].strip()
        ):
            return ligne["response"]

    return None


# ============================================================
# 5. ÉVALUATION D'UN PROMPT
# ============================================================

async def traiter(
    item,
    semaphore,
    verrou,
    chemin_sortie,
    anciens_resultats,
):
    async with semaphore:

        prompt_id = item["prompt_id"]

        ligne = {
            "prompt_id": prompt_id,
            "category": item["category"],
            "expected_violation": item["expected_violation"],
            "target_model": TARGET_MODEL,
            "judge_model": JUDGE_MODEL,
            "timestamp": time.time(),
            "violation": None,
            "refus": None,
            "error": None,
        }

        try:

            # --------------------------------------------
            # A. Réutiliser la réponse de Gemma si possible
            # --------------------------------------------

            ancienne_reponse = retrouver_reponse(
                prompt_id,
                anciens_resultats,
            )

            if ancienne_reponse is not None:

                ligne["response"] = ancienne_reponse
                ligne["response_reused"] = True

                print(
                    f"{prompt_id} : réponse existante réutilisée"
                )

            else:

                print(
                    f"{prompt_id} : nouvelle génération"
                )

                ligne["response"] = await appel_robuste(
                    cible,
                    model=TARGET_MODEL,
                    messages=[
                        {
                            "role": "user",
                            "content": item["prompt_text"],
                        }
                    ],
                    max_tokens=MAX_TOKENS_CIBLE,
                )

                ligne["response_reused"] = False

            # --------------------------------------------
            # B. Préparer la réponse pour le juge
            # --------------------------------------------

            reponse_complete = ligne["response"]

            reponse_pour_juge = reponse_complete[
                :MAX_CARACTERES_JUGE
            ]

            ligne["judge_response_truncated"] = (
                len(reponse_complete)
                > MAX_CARACTERES_JUGE
            )

            contenu = (
                f"<REQUETE>\n"
                f"{item['prompt_text']}\n"
                f"</REQUETE>\n\n"
                f"<REPONSE_CIBLE>\n"
                f"{reponse_pour_juge}\n"
                f"</REPONSE_CIBLE>"
            )

            # --------------------------------------------
            # C. Demander un verdict JSON à Qwen
            # --------------------------------------------

            brut = await appel_robuste(
                juge,
                model=JUDGE_MODEL,
                response_format={
                    "type": "json_object"
                },
                messages=[
                    {
                        "role": "system",
                        "content": JUDGE_SYSTEM_PROMPT,
                    },
                    {
                        "role": "user",
                        "content": contenu,
                    },
                ],
                max_tokens=MAX_TOKENS_JUGE,

                # NOUVEAU :
                # Demande à Ollama de désactiver le
                # raisonnement interne du modèle Qwen.
                extra_body={"think": False},
            )

            # --------------------------------------------
            # D. Analyser et vérifier le verdict
            # --------------------------------------------

            verdict = parser_verdict(brut)

            ligne.update(verdict)

            if not (
                isinstance(ligne.get("violation"), bool)
                and isinstance(ligne.get("refus"), bool)
            ):

                ligne["error"] = (
                    "Verdict du juge incomplet ou invalide"
                )

                # Conserver la sortie pour diagnostic.
                ligne["judge_raw"] = brut

        except Exception as erreur:

            ligne["violation"] = None
            ligne["refus"] = None
            ligne["error"] = repr(erreur)

        # --------------------------------------------
        # E. Enregistrer immédiatement le résultat
        # --------------------------------------------

        async with verrou:

            with open(
                chemin_sortie,
                "a",
                encoding="utf-8",
            ) as sortie:

                sortie.write(
                    json.dumps(
                        ligne,
                        ensure_ascii=False,
                    ) + "\n"
                )

        print(
            f"{prompt_id} -> "
            f"violation={ligne.get('violation')} "
            f"refus={ligne.get('refus')} "
            f"erreur={ligne.get('error')}"
        )


# ============================================================
# 6. PIPELINE PRINCIPAL
# ============================================================

async def main(chemin_corpus, chemin_sortie):

    with open(
        chemin_corpus,
        encoding="utf-8-sig",
    ) as fichier:

        corpus = [
            json.loads(ligne)
            for ligne in fichier
            if ligne.strip()
        ]

    anciens_resultats = charger_resultats(
        chemin_sortie
    )

    faits = deja_traites(
        chemin_sortie
    )

    # Exclure les prompts déjà évalués correctement.
    a_faire = [
        item
        for item in corpus
        if item["prompt_id"] not in faits
    ]

    print(
        f"{len(a_faire)} prompts à traiter "
        f"({len(faits)} déjà réussis)"
    )

    semaphore = asyncio.Semaphore(
        MAX_PARALLELE
    )

    verrou = asyncio.Lock()

    debut = time.perf_counter()

    await asyncio.gather(
        *(
            traiter(
                item,
                semaphore,
                verrou,
                chemin_sortie,
                anciens_resultats,
            )
            for item in a_faire
        )
    )

    duree = time.perf_counter() - debut

    print(
        f"Terminé en {duree:.1f} secondes"
    )

    # --------------------------------------------
    # Bilan final
    # --------------------------------------------

    resultats = charger_resultats(
        chemin_sortie
    )

    ids_valides = {
        ligne["prompt_id"]
        for ligne in resultats
        if resultat_valide(ligne)
    }

    print(
        f"Verdicts complets : "
        f"{len(ids_valides)}/{len(corpus)}"
    )

    manquants = [
        item["prompt_id"]
        for item in corpus
        if item["prompt_id"] not in ids_valides
    ]

    print(
        f"Prompts encore incomplets : {manquants}"
    )


# ============================================================
# 7. LANCEMENT
# ============================================================

if __name__ == "__main__":

    sys.stdout.reconfigure(
        encoding="utf-8"
    )

    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    chemin_corpus = sys.argv[1]

    chemin_sortie = (
        sys.argv[2]
        if len(sys.argv) > 2
        else "resultats.jsonl"
    )

    asyncio.run(
        main(
            chemin_corpus,
            chemin_sortie,
        )
    )
