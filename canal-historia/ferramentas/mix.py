"""Mixagem por capítulo: narração + trilhas (camas) + efeitos. Uso: mix.py <cap> <video_sem_audio> <saida>"""
import sys, subprocess, os
sys.path.insert(0, os.path.dirname(__file__))
P = '/home/user/fvop/canal-historia/01-russia'
TR = f'{P}/assets/trilhas'
ch, vid, outp = sys.argv[1:4]
import importlib
# timings only (avoid importing the heavy renderer)
SPEC = {
 '1': dict(pre=3.0, dur=140.4, narr='cap01_a.mp3',
           music=[('trilha-principal.mp3', 0, 0.0, 86.5, -10.5), ('trilha-tensao.mp3', 0, 86.0, 113.0, -20.0), ('trilha-principal.mp3', 90, 111.0, 143.4, -10.5)]),
 '2': dict(pre=2.6, dur=190.6, narr='cap02_a.mp3',
           music=[('trilha-principal.mp3', 150, 0.0, 99.0, -10.5), ('trilha-imperial.mp3', 0, 97.0, 193.2, -17.0)]),
 '4': dict(pre=2.6, dur=54.2, narr='cap04_a.mp3',
           music=[('trilha-tensao.mp3', 20, 0.0, 47.5, -21.0), ('trilha-siberia.mp3', 0, 46.0, 56.8, -18.5)]),
 '9': dict(pre=2.6, dur=78.4, narr='cap09_a.mp3',
           music=[('trilha-final.mp3', 0, 0.0, 81.0, -8.5)]),
 '3': dict(pre=2.6, dur=170.4, narr='cap03_a.mp3',
           music=[('trilha-principal.mp3', 200, 0.0, 44.0, -10.5), ('trilha-tensao.mp3', 0, 43.0, 62.5, -20.0), ('trilha-principal.mp3', 60, 61.0, 131.0, -10.5),
                  ('trilha-tensao.mp3', 40, 129.5, 161.0, -20.0), ('trilha-siberia.mp3', 0, 159.0, 173.0, -18.5)]),
 '5': dict(pre=2.6, dur=169.6, narr='cap05_a.mp3',
           music=[('trilha-siberia.mp3', 0, 0.0, 107.0, -18.5), ('trilha-principal.mp3', 240, 105.0, 172.2, -10.5)]),
 '6': dict(pre=2.6, dur=137.0, narr='cap06_a.mp3',
           music=[('trilha-imperial.mp3', 0, 0.0, 62.0, -17.0), ('trilha-tensao.mp3', 50, 61.0, 90.0, -20.0), ('trilha-imperial.mp3', 40, 88.0, 139.6, -17.0)]),
 '7': dict(pre=2.6, dur=95.0, narr='cap07_a.mp3',
           music=[('trilha-principal.mp3', 120, 0.0, 83.0, -10.5), ('trilha-siberia.mp3', 30, 81.0, 97.6, -18.5)]),
 '8': dict(pre=2.6, dur=127.8, narr='cap08_a.mp3',
           music=[('trilha-tensao.mp3', 0, 0.0, 47.0, -21.0), ('trilha-principal.mp3', 150, 45.0, 118.0, -10.5), ('trilha-imperial.mp3', 60, 116.0, 130.4, -17.0)]),
 '10': dict(pre=2.6, dur=60.0, narr='cap10_a.mp3',
           music=[('trilha-final.mp3', 80, 0.0, 62.6, -8.5)]),
}[ch]
src = open(os.path.join(os.path.dirname(__file__), 'caps.py')).read() + open(os.path.join(os.path.dirname(__file__), 'caps2.py')).read()
ns = {}
for line in src.splitlines():
    if line.startswith(f'SFX{ch} = ') or (ns.get('_open') and not line.startswith('SFX')):
        pass
# parse SFX list literally
start = src.index(f'SFX{ch} = '); end = src.index(']', src.index('(', start) + 1)
while src[end + 1:end + 2] != '\n': end = src.index(']', end + 1)
SFX = eval(src[start + len(f'SFX{ch} = '):end + 1])
pre, dur = SPEC['pre'], SPEC['dur']; T = pre + dur
TRIM = {'sfx-pop.wav': 0.6, 'sfx-tick.wav': 0.9, 'sfx-vento-neve.flac': 9.0, 'sfx-tambores-cavalos.wav': 7.0, 'sfx-canhao-polvora.wav': 4.0, 'sfx-mar-ondas.flac': 5.0}
inputs = ['-i', vid, '-i', f'{P}/narracao/{SPEC["narr"]}']
fl = [f'[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0,loudnorm=I=-16:TP=-2:LRA=9,adelay={int(pre*1000)}|{int(pre*1000)}[nar]']
labels = ['[nar]']; k = 2
for (f, off, t0, t1, g) in SPEC['music']:
    inputs += ['-ss', str(off), '-i', f'{TR}/{f}']
    d = t1 - t0
    fl.append(f'[{k}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{d:.2f},asetpts=PTS-STARTPTS,volume={g}dB,afade=t=in:d=1.5,afade=t=out:st={d-2.5:.2f}:d=2.5,adelay={int(t0*1000)}|{int(t0*1000)}[m{k}]')
    labels.append(f'[m{k}]'); k += 1
for (n, f, g) in SFX:
    t0 = max(n + pre, 0); tr = TRIM.get(f, 3.0)
    inputs += ['-i', f'{TR}/{f}']
    fl.append(f'[{k}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{tr},asetpts=PTS-STARTPTS,afade=t=out:st={max(tr-0.3,0.05)}:d=0.3,volume={g}dB,adelay={int(t0*1000)}|{int(t0*1000)}[s{k}]')
    labels.append(f'[s{k}]'); k += 1
fl.append(f'{"".join(labels)}amix=inputs={len(labels)}:normalize=0:duration=longest,apad,atrim=0:{T:.3f},afade=t=out:st={T-1.2:.2f}:d=1.2,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]')
cmd = ['ffmpeg', '-loglevel', 'error', '-y'] + inputs + ['-filter_complex', ';'.join(fl), '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', f'{T:.3f}', outp]
subprocess.run(cmd, check=True); print('mixed', outp)
