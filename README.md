# Le prompt de vingt pages : cinq bots, une nuit

**Un prompt de vingt pages, et cinq bots qui travaillent ensemble pendant que tu dors : un qui scanne, un qui trie, un qui gère le risque, un qui passe les ordres (fictifs), un qui relit chaque perte.** Vrais prix, argent fictif, et un journal complet le matin.
Outil gratuit de [@tradingtchaba](https://www.instagram.com/tradingtchaba/).

| Bot | Son métier |
|---|---|
| 1. Le scanneur | mesure les vingt cryptos les plus échangées |
| 2. Le trieur | garde seulement les trades qui valent le coup |
| 3. Le risque | des limites strictes, et le droit de tout refuser |
| 4. L'exécuteur | note l'entrée et la sortie, avec de l'argent fictif |
| 5. Le relecteur | relit chaque perte et ajuste une règle à la fois |

## 1. Avant de commencer (une seule fois)

**Claude Code**, l'outil d'Anthropic qui fait tourner tout ça. Il demande un abonnement Claude payant (Pro ou plus).

- **Windows** : ouvre PowerShell (menu Démarrer, tape « PowerShell ») et colle cette ligne :
  ```
  irm https://claude.ai/install.ps1 | iex
  ```
- **Mac** : ouvre Terminal et colle cette ligne :
  ```
  curl -fsSL https://claude.ai/install.sh | bash
  ```

**Python 3** : installe-le depuis [python.org/downloads](https://www.python.org/downloads/). Sur Windows, coche **« Add python.exe to PATH »** au début de l'installation.

## 2. Démarrer

1. **Télécharge l'outil** : bouton vert **Code** en haut de cette page, puis **Download ZIP**. Dézippe le dossier où tu veux.
2. **Lance-le** :
   - **Windows** : double-clique sur **DEMARRER** (le fichier `DEMARRER.bat`), dans le dossier.
   - **Mac** : ouvre Terminal, tape `cd ` (avec l'espace), glisse le dossier dans la fenêtre, Entrée. Puis tape `claude "démarre"` et Entrée.
3. **La première fois**, Claude demande si tu fais confiance à ce dossier : réponds oui.

C'est tout. Les cinq bots font leur premier passage et te montrent ce qu'ils ont gardé, refusé et noté. Compte deux minutes.

## 3. Ce que tu peux taper

| Tu tapes | Tu obtiens |
|---|---|
| `/nuit` | un passage des cinq bots, tout de suite |
| `le bilan de la nuit` | ce qui s'est passé pendant que tu dormais |
| `qu'est-ce que le relecteur a changé ?` | les leçons et les règles modifiées |

**Toute la nuit** : double-clique sur `NUIT.bat` (sur Mac : `python3 outils/equipe.py nuit 480`), puis ouvre `nuit.html`. Les bots passent toutes les cinq minutes, sans utiliser ton forfait Claude. Le PC doit rester allumé.

## Le prompt, dans Grok ou ChatGPT

Tu n'as pas Claude Code ? Ouvre [PROMPT_20_PAGES.md](PROMPT_20_PAGES.md), copie-le en entier et colle-le dans l'IA de ton choix. C'est la même équipe et les mêmes règles.
Si tu as lancé l'outil une fois, ajoute `journal/FICHE.md` à la suite : il contient les vrais prix du moment.

## Ce que tu reçois

1. **Le journal des cinq bots** (`nuit.html`) : chaque décision, avec sa raison, même les refus.
2. **Un compte fictif** de 1 000 $, avec les frais et un petit glissement du prix.
3. **Les leçons** : chaque perte rangée dans une famille (entrée trop tardive, signal faible, perte normale...).

## Les limites strictes

- 0,5 % du compte risqué par trade, 30 % du compte engagé au maximum.
- Quatre positions au plus, deux dans le même sens.
- 2 % de perte en 24 heures : plus aucune nouvelle entrée.
- Le relecteur ne peut changer que trois règles, d'un petit pas, après vingt trades, et seulement si les chiffres le montrent.

## Un souci ?

- **« claude n'est pas reconnu »** : Claude Code n'est pas installé, ou la fenêtre était déjà ouverte pendant l'installation. Refais la partie 1, ferme tout, relance.
- **« Python est introuvable »** : installe Python (partie 1) en cochant « Add python.exe to PATH », puis relance.
- **Windows affiche un avertissement sur `DEMARRER.bat`** : c'est un simple fichier texte, tu peux l'ouvrir avec le Bloc-notes pour le lire. Tu peux aussi t'en passer : dans le dossier, clique dans la barre d'adresse, tape `cmd`, Entrée, puis tape `claude`.
- **Claude demande une autorisation** : il veut lancer `outils/equipe.py`, chercher en ligne ou enregistrer un fichier dans ce dossier. Réponds oui.
- **« La source ne répond pas »** : les sources gratuites limitent le nombre de demandes. Attends une minute et relance.
- **Autre chose** : écris ton problème à Claude, tel quel. Il connaît ce dossier.

## À savoir

- **Ce n'est pas une machine à billets.** Les signaux sont simples et connus de tous. Rien ne garantit qu'ils gagnent de l'argent. L'outil sert à le vérifier sans rien risquer.
- Ajuster ses règles sur vingt trades peut aussi apprendre de mauvaises leçons. C'est expliqué à la page 14 du prompt.
- Il faut au moins cent trades fermés et plusieurs semaines avant de croire un résultat.
- La nuit, ce sont les cinq bots en version programme qui travaillent. Claude relit tout quand tu le lui demandes.
- Ce prompt est écrit par nous d'après le principe raconté dans la vidéo. Ce n'est pas le document d'origine du créateur.
- Les prix viennent d'Hyperliquid. Ils sont publics et gratuits : aucune clé, aucun compte.
- L'outil **ne passe aucun ordre** et ne se connecte à aucun portefeuille. Il analyse, tu décides.
- **Ce n'est pas un conseil en investissement, et aucun gain n'est promis.** Tu peux perdre tout l'argent engagé.

## Ce qu'il y a dedans

| Fichier ou dossier | À quoi il sert | Tu y touches ? |
|---|---|---|
| `DEMARRER.bat` | lance l'outil sur Windows, en double-cliquant | oui, pour démarrer |
| `README.md` | cette page | à lire |
| `CLAUDE.md` | les règles que Claude suit dans ce dossier | non |
| `.claude/` | les agents, la commande et les autorisations ([détail](.claude/README.md)) | non |
| `outils/` | lit les données publiques et fait les calculs ([détail](outils/README.md)) | non |
| `journal/` | ce que l'outil enregistre ([détail](journal/README.md)) | à lire |
| `config.exemple.json` | modèle de réglages. Claude crée ton `config.json` au premier démarrage | non |
| `PROMPT_20_PAGES.md` | le prompt complet, à lire ou à coller dans une autre IA | à lire |
| `NUIT.bat` | les cinq bots travaillent toute la nuit, sans Claude | oui, si tu veux |
| `LICENSE` | licence MIT : tu peux modifier et partager | non |

Licence MIT.
