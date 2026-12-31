"""Depuis le dépôt : python charte_rh/generer.py . Aucun accès AWS."""
import json, re, zipfile
from pathlib import Path
BASE = Path(__file__).resolve().parent
OUT = BASE/'exports'


def write(name,obj):
    (OUT/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')


def rgb(h):
    return [int(h[i:i+2],16) for i in (1,3,5)]


def luminance(h):
    values = [x/255 for x in rgb(h)]
    return sum(k*(x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4)
               for k,x in zip([.2126,.7152,.0722],values))


def build():
    meta=json.loads((BASE/'palette.json').read_text(encoding='utf-8-sig'))
    c=meta['colors']
    font=meta['font']
    if any(not re.fullmatch('[A-Z][A-Za-z0-9]*',k) or not re.fullmatch('#[A-F0-9]{6}',v) for k,v in c.items()):
        raise ValueError('Noms alphanumériques, HEX en majuscules')
    series=[c[k] for k in meta['series']]
    if len(set(series))!=len(series):
        raise ValueError('Séries dupliquées')
    s=meta['seuils_labo']
    if not 0<=s['alerte']<s['cible']<=1:
        raise ValueError('Seuils invalides')
    pairs=[('Surface',v) for v in ['Ink','Text','Muted','Blue','Teal','Amber','Red','Purple']]
    pairs+=[('Canvas','Muted'),('Ink','Mint'),('SoftRed','Red'),('SoftAmber','Amber'),('SoftTeal','Teal'),('Soft','Blue')]
    results={}
    for x,y in pairs:
        a,b=sorted(luminance(c[z]) for z in [x,y])
        ratio=(b+.05)/(a+.05)
        results[x+' / '+y]=round(ratio,2)
        if ratio<4.5:
            raise ValueError(f'Contraste insuffisant pour {x} et {y} ({ratio:.2f})')
    OUT.mkdir(exist_ok=True)
    write('contrastes.json',results)
    lines=['// Généré à partir de palette.json. Recharger après inclusion.']
    for name,color in c.items():
        lines.append('SET vRH'+name+' = RGB('+','.join(map(str,rgb(color)))+');')
        lines.append('SET vRH'+name+'Hex = '+color+';')
    for k in ('cible','alerte'):
        lines.append(f"SET vRH{k.title()}Bp = {round(s[k]*10000)};")
    (OUT/'couleurs.qvs').write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')
    write('powerbi.json',dict(name='Paie RH',dataColors=series,background=c['Surface'],foreground=c['Text'],
          tableAccent=c['Blue'],good=c['Teal'],neutral=c['Amber'],bad=c['Red']))
    ui=dict(PrimaryBackground=c['Surface'],PrimaryForeground=c['Text'],SecondaryBackground=c['Canvas'],
            SecondaryForeground=c['Ink'])
    for k,v in dict(Accent='Blue',Danger='Red',Warning='Amber',Success='Teal',Dimension='Blue',Measure='Teal').items():
        ui[k]=c[v]
        ui[k+'Foreground']=c['Surface']
    # Contraintes du service Quick Sight, sans modifier les autres exports.
    qs_colors = list(dict.fromkeys(series))
    for extra in meta.get("quick_extra", ["#087A98", "#89503E"]):
        if len(qs_colors) >= 8:
            break
        if not re.fullmatch("#[A-F0-9]{6}", extra):
            raise ValueError("Couleur Quick Sight invalide : " + extra)
        if extra not in qs_colors:
            qs_colors.append(extra)
    if not 8 <= len(qs_colors) <= 20:
        raise ValueError("Quick Sight exige 8 à 20 couleurs. Vérifier series et quick_extra.")
    fonts = [dict(FontFamily=f) for f in dict.fromkeys([font, "sans-serif"])]
    config=dict(UIColorPalette=ui,DataColorPalette=dict(Colors=qs_colors,EmptyFillColor=c['Line'],
          MinMaxGradient=[c['Soft'],c['Blue']]),Typography=dict(FontFamilies=fonts),
          Sheet=dict(Tile=dict(Border=dict(Show=False)),TileLayout=dict(Margin=dict(Show=True),Gutter=dict(Show=True))))
    write('quicksight.json',config)
    print("Quick Sight :", len(qs_colors), "couleurs |", ", ".join(f["FontFamily"] for f in fonts))
    qtheme={'_inherit':True,'_variables':{},'fontFamily':font,'color':c['Text'],'backgroundColor':c['Surface'],
            'dataColors':{'primaryColor':c['Blue'],'othersColor':c['Muted'],'errorColor':c['Red'],'nullColor':c['Line']},
            'palettes':{'data':[{'name':'Paie RH','propertyValue':'rh6','type':'row','scale':series}],
                        'ui':[{'name':'Gouvernance RH','colors':list(c.values())}]}}
    with zipfile.ZipFile(OUT/'PaieRH.zip','w',zipfile.ZIP_DEFLATED) as z:
        for name,obj in [('PaieRH.qext',dict(name='Paie RH',type='theme',version='1.0.0',description='Palette RH')),
                         ('theme.json',qtheme)]:
            info=zipfile.ZipInfo(name)
            z.writestr(info,json.dumps(obj,ensure_ascii=False,indent=2))
    (OUT/'palette.css').write_text(':root{'+''.join('--'+k+':'+v+';' for k,v in c.items())+'}',encoding='utf8')
    print(len(results),'contrastes conformes. Exports dans',OUT)


if __name__=='__main__':
    build()
