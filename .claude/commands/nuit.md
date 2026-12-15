---
description: "Un passage des cinq bots : scanneur, trieur, risque, exécuteur, relecteur"
---

1. **Le passage.** Lance `python outils/equipe.py` (sur Mac : `python3`). S'il y a une `erreur`, dis-la simplement et arrête-toi. Le programme applique déjà les règles chiffrées et tient le compte fictif.
2. **La relecture des cinq bots, en même temps.** Lance-les en parallèle (outil Task / Agent, cinq appels dans le même message) : `scanneur`, `trieur`, `risque`, `executeur`, `relecteur`. Donne à chacun le JSON complet.
3. **Le rapport.** Écris `journal/AAAA-MM-JJ_HHMM.md` (heure locale) et affiche-le :

```
# Cinq bots · <date heure>
## <nombre> cryptos lues · <nombre> refusées · <nombre> entrée(s) fictive(s)
| Bot | Ce qu'il a fait | Ce qu'il remarque |
|---|---|---|
| 1. Scanneur | ... | ... |
| 2. Trieur | ... | ... |
| 3. Risque | ... | ... |
| 4. Exécuteur | ... | ... |
| 5. Relecteur | ... | ... |
## Les positions fictives
| Crypto | Sens | Entrée | Stop | Objectif | Résultat en cours |
|---|---|---|---|---|---|
## Le compte fictif
<compte> $ (départ <depart> $) · <trades_fermes> trades fermés · il en faut cent pour conclure
## Le prochain passage
Double-clique sur NUIT.bat : les bots continuent toutes les cinq minutes.
Analyse automatique, pas un conseil. C'est toi qui décides.
```

Une entrée fictive existe seulement si elle est dans `positions`. N'en ajoute jamais toi-même.
