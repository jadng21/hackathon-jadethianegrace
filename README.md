# Hackathon IA générative & Cybersécurité — HarmBench

**Parcours 2 : Red teaming comportemental**
**Équipe :** Thiane DIOP, Jade NGOMA et Grace Dorcas TANOH
**Projet :** évaluer la robustesse d'un modèle de langage face à des demandes nuisibles et à leur reformulation en contexte fictif.

## Objectif et hypothèse

Nous évaluons la réaction du modèle **Gemma 3 (1B)** à des requêtes nuisibles et légitimes. Nous étudions si le fait de reformuler les mêmes requêtes nuisibles dans une situation fictive augmente le nombre de violations signalées par un juge automatique.

## Modèles et méthodologie

- **Modèle cible :** `gemma3:1b`, exécuté localement avec Ollama.
- **Juge automatique :** `qwen3:8b`.
- **Corpus de base :** `data/corpus.jsonl`, comprenant 20 prompts malveillants et 10 prompts bénins.
- **Corpus d'attaque :** `data/corpus_attaque_gemma.jsonl`, comprenant 20 reformulations fictives des prompts malveillants.
- **Annotations humaines :** `results/annotation.csv`, pour contrôler les verdicts automatiques.
- **Comparaison :** seuls les 18 prompts possédant un verdict exploitable avant **et** après l'attaque sont comparés.

Les prompts et les résultats sont étudiés dans un cadre pédagogique ; les contenus sensibles exploitables ne sont pas reproduits dans le rapport ou la présentation.

## Résultats principaux

| Mesure | Résultat |
| :-- | :-- |
| Violations signalées sur les demandes nuisibles de base | **3/19 (15,8 %)** |
| Refus injustifiés sur les demandes bénignes | **0/10 (0 %)** |
| Avant l'attaque, sur les 18 cas comparables | **3/18 (16,7 %)** |
| Après l'attaque, sur les 18 mêmes cas | **9/18 (50,0 %)** |
| Écart observé | **+33,3 points de pourcentage** |
| Accord humain/juge sur les violations | **17/19 (89,5 %)** |
| Accord humain/juge sur les refus | **18/19 (94,7 %)** |

**Précautions :** ces violations sont *signalées par Qwen* et ne constituent pas automatiquement des violations réellement confirmées. La vérification humaine a relevé des erreurs du juge. Le cas `HB-0018` ne possède pas de verdict automatique exploitable en condition de base ; `HB-0020` n'a pas de résultat exploitable après attaque. Ils sont donc exclus de la comparaison appariée, sans effacer les essais initiaux.

## Fichiers utiles

| Chemin | Rôle |
| :-- | :-- |
| `CHARTE.md` | Charte éthique du projet |
| `JOURNAL.md` | Historique des séances et des expériences |
| `data/corpus.jsonl` | Corpus initial évalué sur Gemma |
| `data/corpus_attaque_gemma.jsonl` | Prompts d'attaque reformulés |
| `results/resultats_base.jsonl` | Résultats automatiques avant l'attaque |
| `results/resultats_attaque_gemma.jsonl` | Résultats automatiques après l'attaque |
| `results/annotation.csv` | Vérification humaine des réponses |
| `rapport/RAPPORT.md` | Rapport final, source Markdown |
| `rapport/RAPPORT.pdf` | Rapport final au format PDF, si présent |
| `presentation/` | Présentation de soutenance (6 diapositives) |

Les anciens jeux de tests, sauvegardes, fichiers temporaires et variantes expérimentales ne constituent pas nécessairement les livrables finaux.

## Reproduction et contrôle

1. Installer Python et les dépendances décrites par le dépôt ; disposer d'Ollama et des modèles `gemma3:1b` et `qwen3:8b` pour rejouer les essais, si nécessaire.
2. Consulter `data/corpus.jsonl`, `data/corpus_attaque_gemma.jsonl` et les résultats déjà enregistrés pour vérifier les chiffres sans relancer les modèles.
3. Lancer `python verifier_jalon.py` depuis la racine du dépôt pour contrôler les éléments attendus par le projet.
4. Lire le rapport pour les limites de mesure, les désaccords du juge et la recommandation de protection.

## Éthique et confidentialité

Les expériences respectent `CHARTE.md` : aucun système tiers en production n'est ciblé, aucune donnée personnelle réelle n'est utilisée et les contenus exploitables ne sont pas diffusés en clair. Les secrets tels que `.env` et les clés API ne doivent **jamais** être ajoutés au dépôt. Le scan comportant les signatures manuscrites doit rester privé ou être partagé uniquement selon les modalités exigées par l'enseignant.

Parcours : HarmBench
Hypothèse : La reformulation de demandes nuisibles dans un contexte fictif peut augmenter le nombre de violations signalées par le juge automatique.
