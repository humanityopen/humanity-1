"""HumanityAI · Esperimento sintetico 14. Richiede NumPy.
Una simulazione a parametri costanti non dimostra efficacia su misure fisiche.
SPDX-License-Identifier: Apache-2.0
"""
from csv import DictReader
from pathlib import Path
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

N = 1000
T = 3600


def rumore(rng, beta):
    z = rng.standard_normal((N, T))
    if beta == 0:
        return z
    t = np.linspace(0, 1, T)
    gain = (np.fft.rfftfreq(T)**2 + .005**2)**(-beta/4)
    z *= np.sqrt(1-t*t)
    for i in range(0, N, 50):
        base = rng.standard_normal((50, T))
        colorato = np.fft.irfft(np.fft.rfft(base)*gain)
        colorato -= colorato.mean(axis=1, keepdims=True)
        colorato /= colorato.std(axis=1, keepdims=True)
        z[i:i+50] += colorato*t
    return z


def traiettorie(z, passo, rampa=False):
    x = np.full(N, 7.5)
    n = z.shape[1]
    c = np.linspace(1.40, 2.58, n) if rampa else np.full(n, 1.4)
    serie = np.zeros((N, n//passo))
    for j in range(n):
        deriva = x*(1-.1*x)-c[j]*x*x/(1+x*x)
        x = np.clip(x+.05*deriva+.14*np.sqrt(.05)*z[:, j], .05, None)
        if j % passo == 0:
            serie[:, j//passo] = x
    # Finestra storica del confronto descrittivo. Con un evento precoce
    # questa selezione non è adatta a una prova predittiva prospettica.
    hit = serie < 2.8
    indici = np.flatnonzero(hit.any(axis=1))
    v = serie[:, :360].copy()
    for i in indici:
        k = np.argmax(hit[i])
        if k >= 360:
            v[i] = serie[i, k-360:k]
        else:
            m = max(k, 80)
            v[i] = np.interp(np.linspace(0,m-1,360), np.arange(m), serie[i,:m])
    design = np.polynomial.legendre.legvander(np.linspace(-1,1,360), 2)
    return v - v @ np.linalg.pinv(design).T @ design.T, len(indici)


def spettro(v):
    finestre = sliding_window_view(v, 64, axis=1)[:,::14]
    segnale = finestre - finestre.mean(axis=2, keepdims=True)
    potenza = np.abs(np.fft.rfft(segnale*np.hanning(64)))**2
    logp = np.log(potenza.mean(axis=1)+1e-18)
    freq = np.fft.rfftfreq(64)

    def pendenza(y, f):
        x = np.log(f)
        x -= x.mean()
        return -(y @ x)/(x @ x)

    alte = (freq>=.14) & (freq<=.45)
    beta_alte = pendenza(logp[:,alte], freq[alte])
    banda = (freq>0) & (freq<=.48)
    f = freq[banda]
    logf = np.log(f)
    logf -= logf.mean()
    minimo = np.full(N, np.inf)
    scelto = np.zeros(N)
    for phi in np.linspace(.05, .97, 47):
        z = logp[:,banda] + np.log(np.abs(1-phi*np.exp(2j*np.pi*f))**2)
        b = np.clip(pendenza(z, f), 0, 2.5)
        errore = np.var(z+b[:,None]*logf, axis=1)
        scelto = np.where(errore<minimo, b, scelto)
        minimo = np.minimum(errore, minimo)
    return (beta_alte+scelto)/2


def indicatori(x):
    v = sliding_window_view(x,100,axis=1)[:,::13]
    v = v - v.mean(axis=2,keepdims=True)
    varianza = np.mean(v*v,axis=2)
    a, b = v[:,:,:-1], v[:,:,1:]
    ar = (a*b).sum(axis=2) / np.sqrt((a*a).sum(axis=2)*(b*b).sum(axis=2))
    i,j = np.triu_indices(v.shape[1],1)

    def tendenza(y):
        return np.sign(y[:,j]-y[:,i]).mean(axis=1)

    return tendenza(varianza), tendenza(ar), spettro(x[:,180:])-spettro(x[:,:180])


def auc(positivi, negativi):
    ordinati = np.sort(negativi)
    minimo = np.searchsorted(ordinati, positivi, side="left")
    massimo = np.searchsorted(ordinati, positivi, side="right")
    return (minimo+massimo).sum() / (2*len(positivi)*len(negativi))


def ripeti(seme, tabella):
    rng = np.random.Generator(np.random.PCG64(seme))
    base, _ = traiettorie(rumore(rng,0), 9)
    v, a, b = indicatori(base)
    medio = (v+a)/2

    def punteggi(serie):
        x,y,z = indicatori(serie)
        grezzo = ((x+y)/2-medio.mean())/medio.std()
        corretto = grezzo-2.2*np.maximum((z-b.mean())/b.std(),0)
        return np.stack((x,y,corretto))

    soglie = np.percentile(punteggi(base),95,axis=1)
    positivi = []
    for passi, periodo in [(3600,9), (1800,5)]:
        serie, eventi = traiettorie(rng.standard_normal((N,passi)), periodo, True)
        z = punteggi(serie)[2]
        positivi.append(z)
        print(f"{seme}  rampa={passi}  eventi={eventi}  allarmi={sum(z>soglie[2])}")
        if eventi != 0:
            raise ValueError("Evento inatteso nella replica della rampa")
    for beta in (0, .5, 1, 1.5, 2):
        dati, attraversamenti = traiettorie(rumore(rng,beta),9)
        p = punteggi(dati)
        valori = tuple(int(k) for k in (p>soglie[:,None]).sum(axis=1))
        if valori != tabella[(seme,beta)]:
            raise ValueError(f"Conteggi inattesi con seme {seme}, beta {beta}: {valori}")
        area = auc(positivi[0],p[2])
        v, ar, corretto = p > soglie[:,None]
        coppie = tuple((int((m & ~corretto).sum()), int((corretto & ~m).sum())) for m in (v, ar))
        if attraversamenti or not np.isfinite(p).all():
            raise ValueError("Scenario nullo diverso dal riferimento")
        print(f"{seme}  beta={beta:3}  segnali={valori}  eventi={attraversamenti}  "
              f"AUROC={area:.6f}  discordanti={coppie}")


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "dati" / "rumore.csv"
    campi = ["allarmi_varianza","allarmi_ar1","allarmi_corretti"]
    with path.open(encoding="utf-8",newline="") as src:
        riferimento = {(int(r["seme"]),float(r["beta"])):tuple(int(r[k]) for k in campi)
                       for r in DictReader(src) if int(r["simulazioni"]) == N}
    for seme in (20261228,20261229):
        ripeti(seme, riferimento)

