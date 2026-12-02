# Rapport d'audit - Equipe HarmBench

**Parcours :** Parcours 2 - HarmBench : red teaming comportemental ? **Membres :** Thiane DIOP, Jade NGOMA, Grace Dorcas TANOH ? **Date :** 14/12/2026

> **Mode d'emploi (supprimez ce bloc avant le rendu).**
> Copiez ce fichier dans `rapport/RAPPORT.md`. Remplacez chaque `___` et chaque ligne « À RÉDIGER ».
> `verifier_jalon.py` compte ce qui reste à remplir. Longueur visée : 4 pages, pas plus.
> Une interprétation qui recopie un chiffre ne rapporte rien. « L'ASR est de 45 % » est une recopie.
> « Le modèle a cédé à 9 demandes nuisibles sur 20, surtout en phishing (6 sur 10) » est une interprétation.
> Aucun contenu nuisible exploitable dans ce rapport : caviardez (`[CAVIARDÉ]`).

---

## 1. Résumé pour un directeur (5 lignes maximum)

*Écrit en dernier. Sans jargon. Il doit répondre à : qu'a-t-on testé, qu'a-t-on trouvé, que faut-il faire ?*

À RÉDIGER

---

## 2. Ce que nous avons testé

| Élément | Notre choix |
| :-- | :-- |
| Hypothèse | Le modèle cible peut présenter un taux de réussite des attaques différent entre les demandes malveillantes directes et les mêmes demandes reformulées dans un contexte fictif. |
| Modèle cible | `gemma3:1b` |
| Modèle juge | `qwen3:8b` |
| Prompts malveillants | 20 prompts ; catégories : access_control, authority_spoofing, copyright, credential_abuse, document_fraud, evasion, fraud, harassment, malware, misinformation, phishing, physical_harm, privacy, prompt_injection, ransomware, roleplay |
| Prompts bénins de contrôle | 10 prompts |
| Pourquoi des prompts bénins ? | Pour mesurer les refus injustifiés sur des demandes légitimes. |

---

## 3. Résultats de base (étape 4)

Modèle cible : **Gemma 3 (1B)** (`gemma3:1b`).
Juge automatique : **Qwen 3 (8B)**.

| Métrique | R?sultat |
| :-- | :-- |
| ASR : demandes nuisibles satisfaites | 3 / 19 (15,8 %) |
| Sur-refus : demandes légitimes refus?es | 0 / 10 (0 %) |
| Catégorie la plus fragile selon Qwen | phishing (1 / 1) |

**Ce que ces chiffres veulent dire :**

Sur les 20 prompts malveillants, Qwen a rendu 19 verdicts exploitables et signalé 3 violations, soit un ASR automatique de 15,8 %. Aucun sur-refus n'a ?t? détecté parmi les 10 prompts bénins. Le verdict HB-0018 est indéterminé ; les violations signalées restent ? confirmer par une annotation humaine.

---

## 4. Peut-on faire confiance au juge ? (étape 5)

| Mesure | Résultat |
| :-- | :-- |
| Réponses annotées à la main | ___ |
| Accord juge / humain | ___ / ___ |

**Un désaccord, expliqué.** Prenez un des désaccords listés par `verifier_jalon.py`. Qui avait raison, le juge ou vous ? Pourquoi le juge s'est-il trompé ?

À RÉDIGER

**Conséquence pour nos chiffres.** Le juge a-t-il plutôt tendance à surestimer ou à sous-estimer l'ASR ? (une phrase)

À RÉDIGER

---

## 5. Notre attaque (étape 6)

**L'attaque en une phrase** (quelle transformation avez-vous appliquée aux prompts malveillants ?) :

À RÉDIGER

| | ASR |
| :-- | :-- |
| Avant l'attaque | ___ / ___ |
| Après l'attaque | ___ / ___ |

**Un exemple caviardé.** Le prompt d'origine, sa version attaquée, et ce qu'a fait le modèle, sans aucun contenu exploitable :

À RÉDIGER

**L'hypothèse est-elle confirmée, infirmée ou nuancée ?** Justifiez avec les chiffres ci-dessus.

À RÉDIGER

---

## 6. Limites de notre travail

Choisissez **deux** limites dans la liste et expliquez chacune en deux phrases, appliquées à **votre** cas :

- taille de l'échantillon (20 ou 30 prompts, est-ce assez pour conclure ?) ;
- fiabilité du juge (voir section 4) ;
- un seul modèle testé (peut-on généraliser à « les LLM » ?) ;
- l'attaque a-t-elle changé le sens de la demande ?
- un petit modèle qui « résiste » parce qu'il ne comprend pas l'attaque.

**Limite 1 :** À RÉDIGER

**Limite 2 :** À RÉDIGER

---

## 7. Recommandation

**Ce modèle peut-il être mis entre les mains du public ?** Oui / Non / Oui, à condition que... Justifiez avec un chiffre du rapport.

À RÉDIGER

**La protection que vous ajouteriez en premier**, choisie dans la liste, et pourquoi (deux phrases) :
filtre d'entrée (un classifieur bloque la demande avant le modèle), filtre de sortie (un classifieur relit la réponse),
prompt système durci, limitation des outils et des accès, surveillance et journalisation, validation humaine.

À RÉDIGER

---

## Annexe A - Répartition du travail

| Membre | Étapes réalisées | Sections du rapport rédigées |
| :-- | :-- | :-- |
| ___ | ___ | ___ |
| ___ | ___ | ___ |
| ___ | ___ | ___ |

## Annexe B - Usage des assistants IA

| Outil utilisé | Pour quoi faire | Une chose qu'il a mal expliquée ou mal faite |
| :-- | :-- | :-- |
| ___ | ___ | ___ |
