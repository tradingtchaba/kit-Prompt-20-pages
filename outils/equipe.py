# -*- coding: utf-8 -*-
"""Les cinq bots du prompt, en version programme : ils travaillent toute la nuit avec de l'argent FICTIF.

  1. scanneur    : lit les cryptos les plus échangées
  2. trieur      : garde seulement les trades qui valent le coup
  3. risque      : applique des limites strictes
  4. executeur   : note l'entrée et la sortie, aux vrais prix, avec de l'argent fictif
  5. relecteur   : relit chaque perte et ajuste UNE règle à la fois

Usage : python outils/equipe.py              -> un passage, écrit nuit.html et affiche un JSON
        python outils/equipe.py nuit 480     -> travaille pendant 480 minutes (0 = sans fin)
        python outils/equipe.py lecons       -> tout ce que le relecteur a noté et changé
Prix publics d'Hyperliquid, sans clé ni compte. Aucun ordre réel n'est passé.
"""
import html, json, os, statistics, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOURNAL = os.path.join(ICI, 'journal')
API = 'https://api.hyperliquid.xyz/info'
# le relecteur ne peut toucher qu'à ces trois règles, par petits pas, et jamais hors de ces bornes
REGLABLES = {'note_min': (4, 6, 1), 'etirement_max': (1.5, 4.0, 0.5), 'stop_en_amplitudes': (2.0, 5.0, 0.5)}


def config():
    for nom in ('config.json', 'config.exemple.json'):
        p = os.path.join(ICI, nom)
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f:
                return json.load(f)
    raise SystemExit('config.exemple.json est introuvable')


def hl(**c):
    q = urllib.request.Request(API, json.dumps(c).encode(), {'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0 (kit tradingtchaba)'})
    for n in range(3):
        try:
            with urllib.request.urlopen(q, timeout=25) as r:
                return json.loads(r.read())
        except Exception:
            if n == 2:
                raise
            time.sleep(2 + 3 * n)


def bougies(coin, pas='15m', heures=96):
    fin = int(time.time() * 1000)
    return [dict(t=x['t'] / 1000, o=float(x['o']), h=float(x['h']), l=float(x['l']), c=float(x['c']), v=float(x['v'])) for x in hl(type='candleSnapshot', req=dict(coin=coin, interval=pas, startTime=int(fin - heures * 3600000), endTime=fin))]


def charger(cfg):
    try:
        with open(os.path.join(JOURNAL, 'etat.json'), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return dict(depart=cfg['capital_fictif'], argent=float(cfg['capital_fictif']), positions=[], fermes=[], decisions=[], reglages={k: cfg['regles'][k] for k in REGLABLES}, changements=[], revus=0, passages=0)


def sauver(nom, x):
    os.makedirs(JOURNAL, exist_ok=True)
    p = os.path.join(JOURNAL, nom)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(x, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def noter(E, bot, texte):
    E['decisions'].append(dict(t=round(time.time()), bot=bot, texte=texte))


def ema(v, n):
    k, e = 2 / (n + 1), v[0]
    for x in v[1:]:
        e += k * (x - e)
    return e


z = lambda x: float(f'{x:.6g}')


# ---------- bot 1 : le scanneur

def scanner(cfg):
    meta, C = hl(type='metaAndAssetCtxs')
    M = {u['name']: c for u, c in zip(meta['universe'], C) if not u.get('isDelisted') and c.get('markPx')}
    noms = sorted(M, key=lambda k: -float(M[k]['dayNtlVlm']))[:cfg['cryptos_lues']]

    def un(n):
        try:
            B = bougies(n)
            return mesurer(n, B, M[n]) if len(B) >= 250 else None
        except Exception:
            return None
    with ThreadPoolExecutor(6) as pool:
        return [x for x in pool.map(un, noms) if x], {n: float(c['markPx']) for n, c in M.items()}


def mesurer(n, B, ctx):
    C, F, px = [b['c'] for b in B], B[:-1], float(ctx['markPx'])
    atr = statistics.mean(max(b['h'] - b['l'], abs(b['h'] - a['c']), abs(b['l'] - a['c'])) for a, b in zip(F[-57:-1], F[-56:]))
    e20, e50, e200 = ema(C, 20), ema(C, 50), ema(C, 200)
    var = lambda k: (px / C[-1 - k] - 1) * 100
    S = {'prix contre moyenne 20': px - e20, 'moyenne 20 contre 50': e20 - e50, 'moyenne 50 contre 200': e50 - e200, 'mouvement 1 h': var(4), 'mouvement 4 h': var(16), 'mouvement 24 h': var(96)}
    haut = sum(x > 0 for x in S.values())
    s = 1 if haut >= 3 else -1
    vol = statistics.mean(b['v'] for b in F[-96:]) or 1
    return dict(crypto=n, prix=px, sens='ACHAT' if s == 1 else 'VENTE', note=haut if s == 1 else 6 - haut, contre=[k for k, x in S.items() if x * s <= 0], variation_24h_pct=round(var(96), 2), amplitude=atr, amplitude_pct=round(atr / px * 100, 3),
                etirement=round((px - e50) / atr * s, 2), volume_4h_sur_normal=round(statistics.mean(b['v'] for b in F[-16:]) / vol, 2), volume_24h_dollars=round(float(ctx['dayNtlVlm'])), financement_h_pct=round(float(ctx['funding']) * 100, 4))


# ---------- bot 2 : le trieur

def trier(x, R, cfg):
    G = cfg['regles']
    frais = 2 * (cfg['frais_par_cote_pct'] + cfg['glissement_pct'])
    stop = R['stop_en_amplitudes'] * x['amplitude_pct']
    return (f"{x['note']} signaux sur 6, il en faut {R['note_min']}" if x['note'] < R['note_min'] else
            f"prix étiré de {x['etirement']} amplitudes, maximum {R['etirement_max']}" if x['etirement'] > R['etirement_max'] else
            f"volume à {x['volume_4h_sur_normal']} fois la normale, minimum {G['volume_min']}" if x['volume_4h_sur_normal'] < G['volume_min'] else
            f"{x['volume_24h_dollars'] / 1e6:.0f} M$ échangés en 24 h, minimum {G['volume_24h_min'] / 1e6:.0f}" if x['volume_24h_dollars'] < G['volume_24h_min'] else
            f"{x['variation_24h_pct']:+} % en 24 h : trop agité" if abs(x['variation_24h_pct']) > G['mouvement_24h_max_pct'] else
            f"frais trop lourds ({frais:.2f} % pour un stop à {stop:.2f} %)" if frais > 0.15 * stop else None)


# ---------- bot 3 : le risque

def fortune(E, P):
    return E['argent'] + sum(p['engage'] + resultat(p, P.get(p['crypto'], p['entree'])) for p in E['positions'])


def resultat(p, prix):
    return p['engage'] * (1 if p['sens'] == 'ACHAT' else -1) * (prix / p['entree'] - 1)


def limite(E, x, P, cfg):
    L, total = cfg['limites'], fortune(E, P)
    jour = sum(f['resultat'] for f in E['fermes'] if f['t'] > time.time() - 86400)
    recents = [f for f in E['fermes'] if f['crypto'] == x['crypto'] and f['t'] > time.time() - L['repos_apres_perte_h'] * 3600 and f['resultat'] < 0]
    return (f"{jour:.2f} $ en 24 h : limite de perte atteinte, l'équipe s'arrête" if jour <= -E['depart'] * L['perte_24h_max_pct'] / 100 else
            f"déjà {len(E['positions'])} positions" if len(E['positions']) >= L['positions_max'] else
            'déjà une position dessus' if any(p['crypto'] == x['crypto'] for p in E['positions']) else
            f"déjà {L['meme_sens_max']} positions dans le même sens (les cryptos bougent ensemble)" if sum(p['sens'] == x['sens'] for p in E['positions']) >= L['meme_sens_max'] else
            f"perte récente sur {x['crypto']} : repos de {L['repos_apres_perte_h']} h" if recents else
            'plus assez d\'argent libre' if E['argent'] < total * 0.05 else None)


# ---------- bot 4 : l'exécuteur (argent fictif)

def entrer(E, x, P, cfg):
    s, R = 1 if x['sens'] == 'ACHAT' else -1, E['reglages']
    px = x['prix'] * (1 + s * cfg['glissement_pct'] / 100)      # on entre toujours un peu plus mal que le prix affiché
    risque = R['stop_en_amplitudes'] * x['amplitude']
    perte = fortune(E, P) * cfg['limites']['risque_par_trade_pct'] / 100
    engage = min(perte / (risque / px), fortune(E, P) * cfg['limites']['part_du_compte_max_pct'] / 100, E['argent'] * 0.99)
    frais = engage * cfg['frais_par_cote_pct'] / 100
    E['argent'] -= engage + frais
    t = time.time()
    p = dict(crypto=x['crypto'], sens=x['sens'], t=round(t), vu=(t // 300 + 1) * 300, entree=z(px), stop=z(px - s * risque), stop_depart=z(px - s * risque), objectif=z(px + s * risque * cfg['regles']['gain_sur_risque']), engage=round(engage, 2), perte_prevue=round(engage * risque / px, 2),
             frais=round(frais, 4), note=x['note'], contre=x['contre'], etirement=x['etirement'], volume=x['volume_4h_sur_normal'], amplitude=x['amplitude'], meilleur=z(px))
    E['positions'].append(p)
    noter(E, 'executeur', f"ENTRE (fictif) : {p['sens']} {p['crypto']} à {p['entree']}, stop {p['stop']}, objectif {p['objectif']}, {p['engage']} $ engagés, perte prévue {p['perte_prevue']} $")
    return p


def surveiller(E, cfg):
    """rejoue les vraies bougies de 5 minutes depuis le dernier passage. Stop et objectif dans la même bougie : on compte le stop"""
    for p in list(E['positions']):
        s = 1 if p['sens'] == 'ACHAT' else -1
        h = (time.time() - p['vu']) / 3600
        try:
            B = bougies(p['crypto'], '5m' if h < 72 else '1h', max(h, 0) + 0.2)
        except Exception:
            continue                                            # on relira cette position au prochain passage
        for b in B:
            if b['t'] < p['vu']:
                continue
            pire, mieux = (b['l'], b['h']) if s == 1 else (b['h'], b['l'])
            fin = 'stop' if s * (pire - p['stop']) <= 0 else 'objectif' if s * (mieux - p['objectif']) >= 0 else 'trop long' if b['t'] - p['t'] > cfg['regles']['duree_max_h'] * 3600 else None
            p['meilleur'] = z(max(p['meilleur'], mieux) if s == 1 else min(p['meilleur'], mieux))
            if fin:
                sortir(E, p, p['stop'] if fin == 'stop' else p['objectif'] if fin == 'objectif' else b['c'], fin, cfg, b['t'])
                break
        else:
            p['vu'] = max(p['vu'], time.time() - 300)


def sortir(E, p, prix, pourquoi, cfg, t):
    s = 1 if p['sens'] == 'ACHAT' else -1
    sortie = prix * (1 - s * (cfg['glissement_pct'] / 100 if pourquoi != 'objectif' else 0))
    frais = p['engage'] * cfg['frais_par_cote_pct'] / 100
    brut = resultat(p, sortie)
    E['argent'] += p['engage'] + brut - frais
    E['positions'].remove(p)
    f = dict({k: v for k, v in p.items() if k not in ('vu',)}, t=round(t), ouvert=p['t'], sortie=z(sortie), pourquoi=pourquoi, resultat=round(brut - frais - p['frais'], 2), duree_h=round((t - p['t']) / 3600, 1))
    f['en_risques'] = round(f['resultat'] / p['perte_prevue'], 2) if p['perte_prevue'] else 0
    if f['resultat'] < 0:
        f['lecon'] = relire(f)
    E['fermes'].append(f)
    noter(E, 'executeur', f"SORT (fictif) : {f['crypto']} à {f['sortie']}, {pourquoi}, {f['resultat']:+.2f} $")


# ---------- bot 5 : le relecteur

def relire(f):
    """range chaque perte dans UNE famille, avec des faits mesurés"""
    s = 1 if f['sens'] == 'ACHAT' else -1
    course = s * (f['meilleur'] - f['entree']) / abs(f['entree'] - f['stop_depart'])
    return ('jamais dans le bon sens' if course < 0.3 and f['duree_h'] < 2 else 'entrée trop tardive' if f['etirement'] > 2.5 else 'presque gagnant, puis retourné' if course >= 1 else
            'signal faible' if f['note'] <= 4 else 'resté trop longtemps sans bouger' if f['pourquoi'] == 'trop long' else 'perte normale : les règles étaient respectées')


def apprendre(E, cfg):
    """toutes les 20 fermetures, change UNE règle d'UN pas, si les chiffres le montrent. Sinon, ne touche à rien."""
    N = cfg['relecteur']['trades_par_lecon']
    if len(E['fermes']) - E['revus'] < N:
        return None
    L, R = E['fermes'][E['revus']:], E['reglages']
    E['revus'] = len(E['fermes'])
    moy = lambda X: sum(f['en_risques'] for f in X) / len(X) if X else 0
    essais = []
    for nom, garde in (('note_min', lambda f: f['note'] > R['note_min']), ('etirement_max', lambda f: f['etirement'] <= R['etirement_max'] - 0.5)):
        dedans, dehors = [f for f in L if garde(f)], [f for f in L if not garde(f)]
        if len(dedans) >= 8 and len(dehors) >= 5 and moy(dedans) - moy(dehors) >= 0.4 and moy(dehors) < 0:
            essais.append((moy(dedans) - moy(dehors), nom, 1 if nom == 'note_min' else -1, f"les {len(dehors)} trades que cette règle aurait refusés donnent {moy(dehors):+.2f} risque en moyenne, les {len(dedans)} autres {moy(dedans):+.2f}"))
    vite = [f for f in L if f['pourquoi'] == 'stop' and f.get('lecon') == 'presque gagnant, puis retourné']
    if len(vite) >= N * 0.35:
        essais.append((0.1, 'stop_en_amplitudes', 1, f'{len(vite)} pertes sur {N} étaient presque gagnantes : le stop semble trop serré'))
    if not essais or moy(L) > 0.2:
        C = dict(t=round(time.time()), regle=None, pourquoi=f"{N} trades relus, moyenne {moy(L):+.2f} risque : rien d'assez net pour changer une règle")
    else:
        _, nom, sens, pourquoi = max(essais)
        mini, maxi, pas = REGLABLES[nom]
        avant = R[nom]
        R[nom] = min(max(avant + sens * pas, mini), maxi)
        C = dict(t=round(time.time()), regle=nom if R[nom] != avant else None, avant=avant, apres=R[nom], pourquoi=pourquoi + ('' if R[nom] != avant else ' (déjà à sa limite : rien ne change)'))
    E['changements'].append(C)
    noter(E, 'relecteur', f"change {C['regle']} : {C['avant']} -> {C['apres']}. {C['pourquoi']}" if C['regle'] else C['pourquoi'])
    return C


# ---------- un passage complet

def passage(cfg):
    E = charger(cfg)
    surveiller(E, cfg)
    apprendre(E, cfg)
    X, P = scanner(cfg)
    if not X:
        raise RuntimeError('aucune donnée')
    X.sort(key=lambda x: (-x['note'], x['etirement']))
    refus_tri = refus_risque = 0
    for x in X:
        x['refus'] = trier(x, E['reglages'], cfg)
        if x['refus']:
            x['par'], refus_tri = 'trieur', refus_tri + 1
            continue
        x['refus'] = limite(E, x, P, cfg)
        if x['refus']:
            x['par'], refus_risque = 'risque', refus_risque + 1
            noter(E, 'risque', f"NON à {x['sens']} {x['crypto']} : {x['refus']}")
            continue
        entrer(E, x, P, cfg)
        x['par'] = 'executeur'
    E['passages'] += 1
    noter(E, 'scanneur', f"{len(X)} cryptos lues, {refus_tri} refusées par le trieur, {refus_risque} par le risque, {sum(x['par'] == 'executeur' for x in X)} entrée(s) fictive(s)")
    E['decisions'], E['fermes'] = E['decisions'][-2000:], E['fermes']
    sauver('etat.json', E)
    with open(os.path.join(JOURNAL, 'FICHE.md'), 'w', encoding='utf-8') as f:
        f.write(fiche(E, X, P, cfg))
    with open(os.path.join(ICI, 'nuit.html'), 'w', encoding='utf-8') as f:
        f.write(page(E, X, P, cfg))
    return E, X, P


def fiche(E, X, P, cfg):
    """les vrais prix du moment et l'état du compte, à coller à la suite du prompt dans une autre IA"""
    B, R = bilan(E, P), E['reglages']
    L = [f"# Fiche du {time.strftime('%d/%m/%Y à %H:%M')} (prix publics d'Hyperliquid)", '', '| Crypto | Prix | Sens | Note | Contre | Étirement | Amplitude | Volume 4 h | 24 h | Volume 24 h |', '|---|---|---|---|---|---|---|---|---|---|']
    L += [f"| {x['crypto']} | {x['prix']} | {x['sens']} | {x['note']} sur 6 | {', '.join(x['contre']) or 'aucun'} | {x['etirement']} | {x['amplitude_pct']} % | {x['volume_4h_sur_normal']} fois | {x['variation_24h_pct']:+} % | {x['volume_24h_dollars'] / 1e6:.0f} M$ |" for x in X]
    L += ['', '# État du compte fictif', '', f"- Compte : {B['compte']} $ (départ {B['depart']} $)", f"- Libre : {E['argent']:.2f} $", f"- Perte ou gain sur 24 h : {sum(f['resultat'] for f in E['fermes'] if f['t'] > time.time() - 86400):+.2f} $",
          '- Ouvertes : ' + ('; '.join(f"{p['sens']} {p['crypto']}, entrée {p['entree']}, stop {p['stop']}, objectif {p['objectif']}, engagé {p['engage']} $" for p in E['positions']) or 'aucune'),
          f"- Fermés : {B['trades_fermes']} ({B['gagnants']} gagnants)", f"- Règles : note {R['note_min']}, étirement {R['etirement_max']}, stop {R['stop_en_amplitudes']} amplitudes", '']
    return '\n'.join(L)


def bilan(E, P):
    F = E['fermes']
    G = [f for f in F if f['resultat'] > 0]
    lecons = {}
    for f in F:
        if f.get('lecon'):
            lecons[f['lecon']] = lecons.get(f['lecon'], 0) + 1
    return dict(depart=E['depart'], compte=round(fortune(E, P), 2), trades_fermes=len(F), gagnants=len(G), resultat=round(sum(f['resultat'] for f in F), 2), moyenne_en_risques=round(sum(f['en_risques'] for f in F) / len(F), 2) if F else None,
                frais=round(sum(f['frais'] * 2 for f in F), 2), positions_ouvertes=len(E['positions']), passages=E['passages'], pertes_par_famille=lecons, a_savoir='Sous 100 trades fermés, ces chiffres ne prouvent rien.')


def page(E, X, P, cfg):
    e, B = html.escape, bilan(E, P)
    a = lambda x, s='': (f'{x:{s},.2f}').replace(',', ' ').replace('.', ',') + ' $'
    h = lambda t: time.strftime('%d/%m %H:%M', time.localtime(t))
    v = [E['depart']]
    for f in E['fermes']:
        v.append(v[-1] + f['resultat'])
    if len(v) > 2:
        b, m = min(v), max(v)
        svg = f'<svg viewBox="0 0 600 150" preserveAspectRatio="none"><polyline fill="none" stroke="{"#2ee59d" if v[-1] >= v[0] else "#ff7a8a"}" stroke-width="2.5" vector-effect="non-scaling-stroke" points="{" ".join(f"{i / (len(v) - 1) * 600:.1f},{140 - (x - b) / ((m - b) or 1) * 130:.1f}" for i, x in enumerate(v))}"/></svg>'
    else:
        svg = '<p class="g">La courbe apparaît après deux trades fermés.</p>'
    noms = dict(scanneur='1. Scanneur', trieur='2. Trieur', risque='3. Risque', executeur='4. Exécuteur', relecteur='5. Relecteur')
    J = ''.join(f'<tr><td>{h(d["t"])}</td><td>{noms[d["bot"]]}</td><td class="large">{e(d["texte"])}</td></tr>' for d in E['decisions'][::-1][:18])
    T = ''.join(f'<tr><td>{e(x["crypto"])}</td><td>{x["sens"].lower()}</td><td>{x["note"]} / 6</td><td class="large {"h" if x["par"] == "executeur" else "g"}">{"ENTRÉE FICTIVE" if x["par"] == "executeur" else e(noms[x["par"]][3:] + " : " + x["refus"])}</td></tr>' for x in X)
    O = ''.join(f'<tr><td>{e(p["crypto"])}</td><td>{p["sens"].lower()}</td><td>{p["entree"]}</td><td>{p["stop"]}</td><td>{p["objectif"]}</td><td class="{"h" if resultat(p, P.get(p["crypto"], p["entree"])) >= 0 else "b"}">{a(resultat(p, P.get(p["crypto"], p["entree"])), "+")}</td></tr>' for p in E['positions'])
    L = ''.join(f'<tr><td class="large">{e(k)}</td><td>{n}</td></tr>' for k, n in sorted(B['pertes_par_famille'].items(), key=lambda x: -x[1]))
    R = ''.join(f'<tr><td class="large">{e(k.replace("_", " "))}</td><td>{x}</td></tr>' for k, x in E['reglages'].items())
    return f'''<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="30"><title>{e(cfg["titre"])}</title><style>
*{{box-sizing:border-box;margin:0}}body{{background:#070b18;background-image:radial-gradient(#1a2444 1px,transparent 1px);background-size:22px 22px;color:#e9eefc;font:15px/1.45 "Segoe UI",system-ui,sans-serif;padding:26px;max-width:1280px;margin:auto}}
header{{display:flex;flex-wrap:wrap;gap:14px 34px;align-items:end;margin-bottom:20px}}h1{{font-size:34px;line-height:1.1;margin-right:auto}}header div{{color:#9fb0da;font-size:13px}}header b{{display:block;font-size:30px;line-height:1.1;color:#e9eefc}}
main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(440px,1fr));gap:14px}}@media(max-width:520px){{main{{grid-template-columns:1fr}}}}section{{background:#0e1530;border:1px solid #223058;border-radius:14px;padding:16px;overflow-x:auto}}h2{{font-size:18px;margin-bottom:8px}}table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}}
td,th{{padding:6px 8px;text-align:left;border-bottom:1px solid #1b274c;vertical-align:top;white-space:nowrap}}td.large{{white-space:normal}}.h,header b.h{{color:#2ee59d}}.b,header b.b{{color:#ff7a8a}}.g{{color:#9fb0da}}svg{{width:100%;height:150px}}footer{{margin-top:18px;color:#9fb0da;font-size:13px}}</style>
<header><h1>{e(cfg["titre"])}</h1><div><b class="{"h" if B["compte"] >= B["depart"] else "b"}">{a(B["compte"])}</b>compte fictif</div><div><b>{B["trades_fermes"]}</b>trades fermés</div><div><b>{B["gagnants"]}</b>gagnants</div><div><b>{E["passages"]}</b>passages</div></header>
<main><section><h2>Le journal des cinq bots</h2><table>{J}</table></section><section><h2>Le dernier scan</h2><table>{T}</table></section>
<section><h2>Positions fictives ouvertes</h2><table>{"<tr><th>Crypto</th><th>Sens</th><th>Entrée</th><th>Stop</th><th>Objectif</th><th>Résultat</th></tr>" + O if O else "<tr><td class=g>Aucune. Attendre est normal.</td></tr>"}</table></section>
<section><h2>Le compte fictif</h2>{svg}</section><section><h2>Ce que le relecteur a trouvé</h2><table>{L or "<tr><td class=g>Aucune perte relue pour le moment</td></tr>"}</table></section><section><h2>Les règles en ce moment</h2><table>{R}</table><p class="g" style="margin-top:8px">{len([c for c in E["changements"] if c.get("regle")])} changement(s) depuis le départ</p></section></main>
<footer>Mis à jour le {time.strftime("%d/%m/%Y à %H:%M")}. Vrais prix d'Hyperliquid, argent FICTIF. Aucun ordre réel n'est passé.</footer></html>'''


def main():
    cfg, a = config(), sys.argv[1:]
    sortie = lambda x: print(json.dumps(x, ensure_ascii=False, indent=1))
    if a and a[0] == 'lecons':
        E = charger(cfg)
        return sortie(dict(bilan=bilan(E, {}), reglages=E['reglages'], changements=E['changements'], pertes=[{k: f.get(k) for k in ('crypto', 'sens', 'note', 'etirement', 'pourquoi', 'duree_h', 'resultat', 'lecon')} for f in E['fermes'] if f['resultat'] < 0][-30:]))
    if a and a[0] == 'nuit':
        duree = float(a[1]) if len(a) > 1 else 480
        fin = time.time() + duree * 60 if duree else float('inf')
        print("Les cinq bots travaillent. Ouvre nuit.html dans ton navigateur. Ferme cette fenêtre pour les arrêter.", flush=True)
        while time.time() < fin:
            try:
                E, X, P = passage(cfg)
                B = bilan(E, P)
                print(f"{time.strftime('%H:%M')} | compte fictif {B['compte']} $ | {B['positions_ouvertes']} positions, {B['trades_fermes']} trades fermés | {E['decisions'][-1]['texte']}", flush=True)
            except Exception as x:
                print(f"{time.strftime('%H:%M')} | la source ne répond pas, nouvel essai au prochain passage ({str(x)[:80]})", flush=True)
            time.sleep(min(cfg['pause_minutes'] * 60, max(fin - time.time(), 0)))
        return
    try:
        E, X, P = passage(cfg)
    except Exception as x:
        return sortie(dict(erreur='Hyperliquid ne répond pas, réessaie dans une minute', detail=str(x)[:150]))
    sortie(dict(genere_utc=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), source='Hyperliquid (données publiques)', avertissement='Argent FICTIF. Aucun ordre réel.', cryptos_lues=len(X),
                gardees=[{k: v for k, v in x.items() if k != 'amplitude'} for x in X if x['par'] != 'trieur'][:6], refusees=[f"{x['crypto']} : {x['refus']}" for x in X if x['par'] == 'trieur'][:8],
                positions=[dict({k: p[k] for k in ('crypto', 'sens', 'entree', 'stop', 'objectif', 'engage', 'perte_prevue')}, resultat=round(resultat(p, P.get(p['crypto'], p['entree'])), 2)) for p in E['positions']],
                derniers_fermes=[{k: f.get(k) for k in ('crypto', 'sens', 'pourquoi', 'resultat', 'lecon')} for f in E['fermes'][-6:]], bilan=bilan(E, P), reglages=E['reglages'], limites=cfg['limites'], derniers_changements=E['changements'][-3:], page='nuit.html'))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        main()
    except KeyboardInterrupt:
        pass
