# Sentence-level alignment by silence detection + DP (no ASR needed)
import json,re,subprocess,sys,os
def silences(mp3,db=-34,d=0.22):
    r=subprocess.run(['ffmpeg','-i',mp3,'-af',f'silencedetect=n={db}dB:d={d}','-f','null','-'],capture_output=True,text=True).stderr
    st=[float(x) for x in re.findall(r'silence_start: ([\d.]+)',r)]
    en=[float(x) for x in re.findall(r'silence_end: ([\d.]+)',r)]
    dur=float(re.findall(r'Duration: (\d+):(\d+):([\d.]+)',r)[0][2])+60*float(re.findall(r'Duration: (\d+):(\d+):([\d.]+)',r)[0][1])
    return list(zip(st,en)),dur
def sentences(text):
    s=re.split(r'(?<=[.!?…:])\s+',text.replace('\n',' '))
    return [x.strip() for x in s if x.strip()]
def align(mp3,text):
    sil,dur=silences(mp3)
    sil=[(a,b) for a,b in sil if a>0.3 and b<dur-0.3]
    sents=sentences(text)
    L=[len(s)+12 for s in sents]  # +pause weight
    tot=sum(L); cum=0; exp=[]
    for l in L[:-1]:
        cum+=l; exp.append(cum/tot*dur)
    # DP: assign each boundary i to a distinct silence index, increasing
    n,m=len(exp),len(sil)
    INF=1e18
    mid=[(a+b)/2 for a,b in sil]; w=[b-a for a,b in sil]
    D=[[INF]*(m+1) for _ in range(n+1)]; P=[[None]*(m+1) for _ in range(n+1)]
    for j in range(m+1): D[0][j]=0
    for i in range(1,n+1):
        best=INF;bj=None
        for j in range(1,m+1):
            if D[i-1][j-1]<best: best=D[i-1][j-1]; bj=j-1
            c=(mid[j-1]-exp[i-1])**2/4 - 1.5*w[j-1]
            D[i][j]=best+c; P[i][j]=bj
    j=min(range(1,m+1),key=lambda j:D[n][j]); bnd=[]
    for i in range(n,0,-1):
        bnd.append(sil[j-1]); j=P[i][j]
    bnd=bnd[::-1]
    out=[];t=0.0
    for k,s in enumerate(sents):
        e=bnd[k][0] if k<n else dur
        out.append({'text':s,'start':round(t,2),'end':round(e,2)})
        if k<n: t=bnd[k][1]
    return out
if __name__=='__main__':
    mp3,key,dst=sys.argv[1:4]
    txt=json.load(open('os.path.join(os.path.dirname(mp3), 'textos.json')'))[key]
    r=align(mp3,txt); json.dump(r,open(dst,'w'),ensure_ascii=False,indent=0)
    for x in r: print(f"{x['start']:7.2f} {x['end']:7.2f}  {x['text'][:70]}")
