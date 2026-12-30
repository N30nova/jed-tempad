"""Translates news headlines for Jed TemPad with NLLB-200, an open translation model that runs on GitHub's own computer.
No key and no paid service. Only headlines, never articles. Each one is stored under a number made from the English
headline, so the app shows a translation only for a headline that it received itself from the news site."""
import json, os, re, sys, time, urllib.request, xml.etree.ElementTree as ET
OUT = sys.argv[1]; MODEL = sys.argv[2]
FEEDS = ['https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml',
         'https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=6936',
         'https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=10416',
         'https://www.businesstimes.com.sg/rss/companies-markets']
# Deals are news too
def deal_titles():
    o = []
    for f, g in (('deals', lambda j: j['deals']['l']), ('robots', lambda j: j['l'][:24]), ('anime', lambda j: j['ne']['l'][:24]), ('sg', lambda j: j['l'][:70])):
        try: o += [x['t'] for x in g(json.load(open('old/%s.json' % f)))]
        except Exception: pass
    return o
LANG = {'zh': 'zho_Hans', 'ms': 'zsm_Latn', 'ta': 'tam_Taml', 'id': 'ind_Latn', 'tl': 'tgl_Latn', 'hi': 'hin_Deva', 'ja': 'jpn_Jpan', 'ko': 'kor_Hang', 'es': 'spa_Latn', 'fr': 'fra_Latn'}

def key(s):
    h = 7
    b = s.encode('utf-16-le')
    for i in range(0, len(b), 2): h = (h * 31 + b[i] + b[i + 1] * 256) & 0xffffffff
    return '%x-%d' % (h, len(b) // 2)

def titles():
    o = []
    for f in FEEDS:
        try:
            with urllib.request.urlopen(urllib.request.Request(f, headers={'User-Agent': 'Mozilla/5.0 (JedTemPad hobby project; github.com)'}), timeout=30) as r: x = ET.fromstring(r.read(3_000_000))
            for i in list(x.iter('item'))[:14]:
                t = (i.findtext('title') or '').strip()[:220]
                if t and t not in o: o.append(t)
        except Exception as e: print('feed', f[-30:], repr(e)[:80])
    return o

now = int(time.time() * 1000); T = titles() + deal_titles(); T = list(dict.fromkeys(T)); print(len(T), 'headlines')
if len(T) < 5: sys.exit('too few headlines')
try: old = json.load(open('old/news.json'))['t']
except Exception: old = {}
out = {k: v for k, v in old.items() if now - v.get('at', 0) < 3 * 864e5}
new = [t for t in T if key(t) not in out]; print(len(new), 'new')
if new:
    import ctranslate2, sentencepiece
    sp = sentencepiece.SentencePieceProcessor(MODEL + '/sentencepiece.bpe.model'); m = ctranslate2.Translator(MODEL, compute_type='int8', intra_threads=os.cpu_count() or 2)
    # A headline without a full stop is often read as a fragment, so one is added for the model and taken away again
    S = [['eng_Latn'] + sp.encode(re.sub(r'([^.!?])$', r'\1.', re.sub(r"[‘’]", "'", t)), out_type=str) + ['</s>'] for t in new]
    for t in new: out[key(t)] = {'at': now}
    for l, c in LANG.items():
        a = time.time()
        for t, r in zip(new, m.translate_batch(S, target_prefix=[[c]] * len(S), beam_size=4, max_batch_size=16, max_decoding_length=160, repetition_penalty=1.1, no_repeat_ngram_size=4)):
            s = re.sub(r'\s+', ' ', sp.decode(r.hypotheses[0][1:])).strip()
            if not re.search(r'[.!?]$', t): s = re.sub(r'\s*[.。।]$', '', s)
            # Left in English when the numbers changed or the length makes no sense
            n = lambda q: set(re.findall(r'\d+', q.replace(',', '')))
            if s and n(t) <= n(s) and '⁇' not in s and not re.search(r'[,，、:："“]$', s) and s.count('"') % 2 == 0 and len(s) < len(t) * 3 + 20 and len(s) > len(t) * .12: out[key(t)][l] = s
        print(l, round(time.time() - a, 1), 's', sum(l in out[key(t)] for t in new), 'of', len(new))
os.makedirs(OUT, exist_ok=True); json.dump({'at': now, 'by': 'NLLB-200', 't': out}, open(OUT + '/news.json', 'w'), ensure_ascii=False, separators=(',', ':'))
