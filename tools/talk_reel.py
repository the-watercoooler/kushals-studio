"""A talking clip (you speaking to the camera, a podcast, a tutorial) into a finished 9:16 reel:

    python tools/talk_reel.py "<clip.mp4>" --out "<reel.mp4>" [--no-cut] [--clean] [--no-captions] [--cx 0.5]
                              [--margin 0.2] [--words 3] [--color a99bff]

1. Cuts the silences and dead air (auto-editor), keeping --margin seconds around speech.
2. --clean: separates the voice from background noise and music (Demucs) and keeps only the voice.
3. Writes word-by-word captions from the speech (faster-whisper): 2-3 words per card, the key word in colour, inside
   the safe area (clear of Instagram's buttons and the face). Saves .srt and .ass next to the reel.
4. Crops to 9:16 (--cx moves the crop left/right), 1080 x 1920, loudness -14 LUFS (Instagram's level), H.264.
Prints progress lines "STEP <n>/<total> <what>" so Kushal's Studio can show them.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
except Exception:
    pass


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', **kw)
    if r.returncode != 0:
        raise SystemExit(f'{os.path.basename(cmd[0])} failed: ' + (r.stderr or r.stdout or '').strip()[-400:])
    return r


def probe(p):
    j = json.loads(run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height:format=duration', '-of', 'json', p]).stdout)
    v = next((s for s in j['streams'] if s.get('codec_type') == 'video'), {})
    return v.get('width', 0), v.get('height', 0), float(j['format'].get('duration', 0)), any(s.get('codec_type') == 'audio' for s in j['streams'])


def tool(name):
    """A command installed in this app's own Python (.venv), else on PATH."""
    here = os.path.dirname(sys.executable)
    for c in (os.path.join(here, name + '.exe'), os.path.join(here, name)):
        if os.path.isfile(c):
            return c
    return shutil.which(name)


def pcm16k(fp):
    """Audio as 16 kHz mono float samples (FFmpeg), for faster-whisper."""
    import numpy as _np
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', fp, '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', '-'],
                         capture_output=True).stdout
    return _np.frombuffer(raw, _np.int16).astype(_np.float32) / 32768.0


def ts(t):
    h, m = int(t // 3600), int(t % 3600 // 60)
    return f'{h}:{m:02d}:{t % 60:05.2f}'


def srt_ts(t):
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f'{h:02d}:{m:02d}:{int(s):02d},{int(round((s % 1) * 1000)):03d}'


def cards(words, per):
    """Group words into caption cards: up to `per` words, a new card after a pause or the end of a sentence."""
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= per or w['t0'] - cur[-1]['t1'] > 0.35 or re.search(r'[.?!,]$', cur[-1]['w'])):
            out.append(cur); cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return out


STOP = set('a an the and or but so to of in on at for with is are was were be it its i you we they he she this that my your our '
           'me us them do does did not no yes just very really'.split())


def key_word(card):
    cand = [w for w in card if re.sub(r'\W', '', w['w']).lower() not in STOP]
    return max(cand or card, key=lambda w: len(re.sub(r'\W', '', w['w'])))


def write_captions(words, per, color, ass_fp, srt_fp, font):
    C = cards(words, per)
    bgr = color[4:6] + color[2:4] + color[0:2]
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},88,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,2,2,90,90,560,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev, srt = [], []
    for i, c in enumerate(C):
        t0, t1 = c[0]['t0'], max(c[-1]['t1'], c[0]['t0'] + 0.3)
        if i + 1 < len(C):
            t1 = min(t1 + 0.15, C[i + 1][0]['t0'])
        k = key_word(c)
        txt = ' '.join((r'{\c&H' + bgr + r'&}' + w['w'].upper() + r'{\c&HFFFFFF&}') if w is k else w['w'].upper() for w in c)
        ev.append(f'Dialogue: 0,{ts(t0)},{ts(t1)},Cap,,0,0,0,,{{\\fad(40,0)\\t(0,90,\\fscx108\\fscy108)\\t(90,180,\\fscx100\\fscy100)}}{txt}')
        srt.append(f"{i + 1}\n{srt_ts(t0)} --> {srt_ts(t1)}\n{' '.join(w['w'] for w in c)}\n")
    open(ass_fp, 'w', encoding='utf-8').write(head + '\n'.join(ev) + '\n')
    open(srt_fp, 'w', encoding='utf-8').write('\n'.join(srt))
    return len(C)


def main():
    a = argparse.ArgumentParser(); a.add_argument('video'); a.add_argument('--out', required=True)
    a.add_argument('--no-cut', action='store_true'); a.add_argument('--clean', action='store_true'); a.add_argument('--no-captions', action='store_true')
    a.add_argument('--cx', type=float, default=0.5); a.add_argument('--margin', type=float, default=0.2); a.add_argument('--words', type=int, default=3)
    a.add_argument('--color', default='a99bff'); a.add_argument('--font', default='Segoe UI Black' if os.name == 'nt' else 'Arial Black')
    o = a.parse_args()
    if not os.path.isfile(o.video):
        raise SystemExit('Video not found: ' + o.video)
    steps = 2 + (not o.no_cut) + o.clean + (not o.no_captions)
    n = 0
    os.makedirs(os.path.join(APP, 'cache'), exist_ok=True)
    work = tempfile.mkdtemp(prefix='talk-', dir=os.path.join(APP, 'cache'))
    src = o.video
    w, h, d, has_audio = probe(src)
    if not has_audio:
        raise SystemExit('This video has no sound, so there is nothing to cut or caption.')
    if not o.no_cut:
        n += 1; print(f'STEP {n}/{steps} Cutting the silences', flush=True)
        ae = tool('auto-editor')
        if not ae:
            raise SystemExit('auto-editor is not installed.')
        cut = os.path.join(work, 'cut.mp4')
        run([ae, src, '--margin', f'{o.margin}s', '--no-open', '-o', cut])
        src = cut
    voice = None
    if o.clean:
        n += 1; print(f'STEP {n}/{steps} Cleaning the voice (this one is slow)', flush=True)
        wav = os.path.join(work, 'a.wav')
        run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vn', '-ac', '2', '-ar', '44100', wav])
        run([sys.executable, '-m', 'demucs', '--two-stems', 'vocals', '-n', 'htdemucs', '-o', work, wav])
        voice = os.path.join(work, 'htdemucs', 'a', 'vocals.wav')
        if not os.path.exists(voice):
            raise SystemExit('Demucs did not make a voice track.')
    os.makedirs(os.path.dirname(os.path.abspath(o.out)), exist_ok=True)
    base = os.path.splitext(o.out)[0]
    ass = None
    if not o.no_captions:
        n += 1; print(f'STEP {n}/{steps} Writing the captions from your words', flush=True)
        from faster_whisper import WhisperModel
        m = WhisperModel('small', device='cpu', compute_type='int8')
        segs, _ = m.transcribe(pcm16k(voice or src), word_timestamps=True, vad_filter=True)
        words = [{'w': x.word.strip(), 't0': x.start, 't1': x.end} for sg in segs for x in (sg.words or []) if x.word.strip()]
        if words:
            ass = base + '.ass'
            k = write_captions(words, max(1, min(4, o.words)), o.color.lstrip('#'), ass, base + '.srt', o.font)
            print(f'  {len(words)} words in {k} caption cards', flush=True)
            json.dump(words, open(base + '.words.json', 'w', encoding='utf-8'), ensure_ascii=False)
    n += 1; print(f'STEP {n}/{steps} Making the 9:16 reel', flush=True)
    w, h, d, _ = probe(src)
    if w / h > 9 / 16:
        cw = int(h * 9 / 16) // 2 * 2
        crop = f"crop={cw}:{h // 2 * 2}:{int(max(0, min(w - cw, o.cx * w - cw / 2)))}:0,"
    else:
        ch = int(w * 16 / 9) // 2 * 2
        crop = f"crop={w // 2 * 2}:{ch}:0:{int(max(0, (h - ch) / 2))}," if ch < h else ''
    vf = f"{crop}scale=1080:1920:flags=lanczos,setsar=1"
    if ass:
        rel = os.path.relpath(ass, os.path.dirname(ass)).replace('\\', '/')
        vf += f",subtitles='{rel}'"
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', src]
    if voice:
        cmd += ['-i', voice]
    cmd += ['-vf', vf, '-map', '0:v', '-map', '1:a' if voice else '0:a', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11',
            '-c:v', 'libx264', '-crf', '18', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac', '-b:a', '192k',
            '-ar', '48000', '-movflags', '+faststart', o.out]
    os.makedirs(os.path.dirname(os.path.abspath(o.out)), exist_ok=True)
    run(cmd, cwd=os.path.dirname(ass) if ass else None)
    n += 1; print(f'STEP {n}/{steps} Done', flush=True)
    shutil.rmtree(work, ignore_errors=True)
    print('OUT ' + o.out, flush=True)


if __name__ == '__main__':
    try:
        main()
    finally:                                      # never leave temporary files behind, even after an error
        for d in os.listdir(os.path.join(APP, 'cache')) if os.path.isdir(os.path.join(APP, 'cache')) else []:
            if d.startswith('talk-'):
                shutil.rmtree(os.path.join(APP, 'cache', d), ignore_errors=True)
