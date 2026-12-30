"""Controllo aritmetico separato dalla rete, arrotondamento a metà verso l'alto."""
import re
def valuta_percentuale(testo,terminato=True):
 if not terminato:return {'esito':'risposta troncata'}
 tokens=re.fullmatch(r'(0|[1-9][0-9]{0,2}|\?)/([1-9][0-9]{0,2}|\?)=((?:[1-9][0-9]?|0|100)\.[0-9]|\?)%',testo)
 if not tokens:return {'esito':'formato non riconosciuto'}
 n,d,pr=tokens.groups()
 if '?' in (n,d,pr):return {'esito':'dati incompleti'}
 a,b,printed=int(n),int(d),int(pr.replace('.',''))
 if a>b or printed>1000:return {'esito':'valori fuori intervallo'}
 # 1000 = percento moltiplicato per 10. Mai approssimare prima dell'arrotondamento.
 v=(2*1000*a+b)//(2*b)
 return dict(esito='coerente' if v==printed else 'incongruenza',calcolato=f'{v//10}.{v%10}%',dichiarato=pr+'%',scarto_decimi=printed-v)

