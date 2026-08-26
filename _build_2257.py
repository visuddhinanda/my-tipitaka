# -*- coding: utf-8 -*-
"""Build alignment for sutta 225 (paras 750-758), 55 Pali sentences.

Ground truth text extracted from assets/Books/01_vinaya_01.html lines 1481-1513
(excluding '--' page markers, stripping tags) == user-supplied text.
Then cut into chunks aligned 1:1 with Pali sentences; n>1 only where the
Burmese order/compression forces it (para 750: kukkucca sentence rendered
after the quoted thoughts -> group Pali 5-8 as n=4).
"""
import json, re, sys

# ---------- 1. authoritative text ----------
with open("assets/Books/01_vinaya_01.html", encoding="utf-8") as f:
    html_lines = f.read().splitlines()

passage = []
for ln in html_lines[1480:1513]:  # HTML lines 1481..1513
    if ln.strip() == "--":
        continue
    m = re.match(r'<p class="indent">(.*)</p>', ln)
    if not m:
        sys.exit("unparsed html line: %r" % ln[:80])
    passage.append(re.sub(r"<[^>]+>", "", m.group(1)))
orig = "\n".join(passage)   # ground truth, newlines = paragraph blocks
norm = orig.replace("\n", " ")  # newlines treated as spaces

# ---------- 2. sanity checks on the extracted text ----------
checks = [
    ("ထိုရဟန်းကို ရဟန်းတို့သည်", 9),
    ("တစ်ရံရောအခါ", 9),
    ("သံသယကုက္ကုစ္စ", 9),
    ("အသျှင်ဘုရား၌", 1),
    ("အသျှင်ဘုရားအား", 3),
    ("အသျှင်ဘုရာအား", 1),
    ("(၁၅)", 1), ("(၁၆)", 1), ("(၁၇)", 1), ("(၁၈)", 1),
    ("(၁၉)", 1), ("(၂၀)", 1), ("(၂၁)", 1), ("(၂၂)", 1), ("(၂၃)", 1),
    ("ငါတမူကား", 1),
    ("မဟုတ်ချေ၊၁", 1),
    ("ရဟန်းအားအာပတ်", 5),   # paras 751,753,754,755,756 (752/757 have a space)
    ("ထုလ္လစ္စဉ်း", 1),
]
for s, expected in checks:
    got = norm.count(s)
    status = "OK " if got == expected else "BAD"
    print("%s %-28s count=%d expected=%d" % (status, s, got, expected))
    if got != expected:
        sys.exit("sanity check failed: %r" % s)

# ---------- 3. markers: start of each segment (in order) ----------
# segment 1 starts at 0; each subsequent marker is the leading text of the
# next segment (leading space convention, matching prior alignments).
markers = [
    " ထိုရဟန်းကို ရဟန်းတို့သည်",                 # S2  [750] Taṃ bhikkhū etadavocuṃ
    " ''အသျှင်ဘုရား၌",                            # S3  [750] atthāyasmato...
    " ငါ့သျှင်တို့ အရဟတ္တဖိုလ်ကို",               # S4  [750] Nāvuso dukkaraṃ
    " ''မြတ်စွာဘုရား၏ တပည့်သာဝကတို့သည်သာ",      # S5  [750] quote + kukkucca (P5-8)
    " မြတ်စွာဘုရားအား ဤအကြောင်းကို",             # S6  [750] ārocesi
    " ရဟန်း သင်သည် အဘယ်စိတ်ရှိသနည်း",            # S7  [750] kiṃcitto
    " မြတ်စွာဘုရား တပည့်တော်သည် ဝါကြွားလိုစိတ် မရှိပါဟု",  # S8  [750] anullapanādhippāyo
    " ရဟန်း ဝါကြွားလိုစိတ်မရှိသော ရဟန်းအား အာပတ် မသင့်ဟု။",  # S9  [750] anāpatti
    " တစ်ရံရောအခါ ရဟန်းတစ်ပါးသည် မကျန်းမမာ ဖြစ်နေ၏၊",  # S10 [751]
    " ထိုရဟန်းကို ရဟန်းတို့သည်",                 # S11 [751]
    " ''အသျှင်ဘုရားအား လူတို့၏",                 # S12 [751]
    " ငါ့သျှင်တို့ လုံ့လဝီရိယရှိသော",            # S13 [751]
    " ထိုရဟန်းအား တွေးတောမှု",                  # S14 [751]
    " တစ်ရံရောအခါ ရဟန်းတစ်ပါးသည် မကျန်းမမာ ဖြစ်နေ၏၊",  # S15 [752]
    " ထိုရဟန်းကို ရဟန်းတို့သည်-",                # S16 [752]
    " ''ငါ့သျှင် မကြောက်ပါလင့်",                # S17 [752]
    " ''ငါ့သျှင်တို့ ငါသည် သေခြင်းမှ",          # S18 [752]
    " ထိုရဟန်းအား တွေးတောမှု",                  # S19 [752]
    " တစ်ရံရောအခါ ရဟန်းတစ်ပါးသည် မကျန်းမမာ ဖြစ်နေ၏။",  # S20 [753]
    " ထိုရဟန်းကို ရဟန်းတို့သည် -",               # S21 [753]
    " ''ငါ့သျှင် မကြောက်ပါလင့်",                # S22 [753]
    " ''ငါ့သျှင်တို့ စိတ်နှလုံးမသာယာ",           # S23 [753]
    " ထိုရဟန်းအား တွေးတောမှု",                  # S24 [753]
    " တစ်ရံရောအခါ ရဟန်းတစ်ပါးသည် မကျန်းမမာ ဖြစ်နေ၏။",  # S25 [754]
    " ထိုရဟန်းကို ရဟန်းတို့သည် -",               # S26 [754]
    " ''အသျှင်ဘုရာအား",                          # S27 [754]
    " ငါ့သျှင်တို့ ကောင်းစွာ အားထုတ်သူသည်",     # S28 [754]
    " ထိုရဟန်းအား တွေးတောမှု",                  # S29 [754]
    " တစ်ရံရောအခါ ရဟန်းတစ်ပါးသည် မကျန်းမမာ ဖြစ်နေ၏၊",  # S30 [755]
    " ထိုရဟန်းကို ရဟန်းတို့သည် -",               # S31 [755]
    " ''အသျှင်ဘုရားအား လူတို့၏",                 # S32 [755]
    " ငါ့သျှင်တို့ လုံ့လဝီရိယရှိသော",            # S33 [755]
    " ထိုရဟန်းအား တွေးတောမှု",                  # S34 [755]
    " တစ်ရံရောအခါ ရဟန်းတစ်ပါးသည် မကျန်းမမာ ဖြစ်နေ၏၊",  # S35 [756]
    " ထိုရဟန်းကို ရဟန်းတို့သည် -",               # S36 [756]
    " ''အသျှင်ဘုရားအား",                          # S37 [756]
    " ငါ့သျှင်တို့ အလွန်အားထုတ်သော",             # S38 [756]
    " ထိုရဟန်းအား တွေးတောမှု",                  # S39 [756]
    " တစ်ရံရောအခါ ရဟန်းတစ်ပါးသည် မကျန်းမမာ ဖြစ်နေ၏၊",  # S40 [757]
    " ထိုရဟန်းကို ရဟန်းတို့သည် -",               # S41 [757]
    " ''ငါ့သျှင် ခံ့ကျန်းပါ၏လော",                # S42 [757]
    " ငါ့သျှင်တို့ဟူးဟူးငြားငြားသော",            # S43 [757]
    " ထိုရဟန်းအား တွေးတောမှု",                  # S44 [757]
    " တစ်ရံရောအခါ ရဟန်းတစ်ပါးသည် မကျန်းမမာ ဖြစ်နေ၏၊",  # S45 [758]
    " ထိုရဟန်းကို ရဟန်းတို့သည် -",               # S46 [758]
    " ''ငါ့သျှင် ခံ့ကျန်းပါ၏လော",                # S47 [758]
    " ငါ့သျှင်တို့ ပုထုဇဉ်ပုဂ္ဂိုလ်သည်",          # S48 [758]
    " ထိုရဟန်းအား တွေးတောမှု",                  # S49 [758] kukkucca+kiṃcitto (P52)
    " မြတ်စွာဘုရား တပည့်တော်သည် ဝါကြွားလိုစိတ် ရှိပါသည်ဟု",  # S50 [758] ullapanādhippāyo
    " ရဟန်း ပါရာဇိက အာပတ်မသင့်၊",              # S51 [758] anāpatti pārājikassa
    " ထုလ္လစ္စဉ်းအာပတ် သင့်၏ဟု",                 # S52 [758] āpatti thullaccayassa
]

# n per segment (must sum to 55)
ns = [1, 1, 1, 1, 4, 1, 1, 1, 1,        # [750] 12
      1, 1, 1, 1, 1,                     # [751] 5
      1, 1, 1, 1, 1,                     # [752] 5
      1, 1, 1, 1, 1,                     # [753] 5
      1, 1, 1, 1, 1,                     # [754] 5
      1, 1, 1, 1, 1,                     # [755] 5
      1, 1, 1, 1, 1,                     # [756] 5
      1, 1, 1, 1, 1,                     # [757] 5
      1, 1, 1, 1, 1, 1, 1, 1]            # [758] 8
assert len(markers) == 51 and len(ns) == 52, (len(markers), len(ns))
assert sum(ns) == 55, sum(ns)

# ---------- 4. cut ----------
cuts = [0]
pos = 0
for i, mk in enumerate(markers, start=2):
    idx = norm.find(mk, pos)
    if idx == -1:
        sys.exit("marker %d not found: %r" % (i, mk))
    if idx < pos:
        sys.exit("marker %d out of order: %r" % (i, mk))
    cuts.append(idx)
    pos = idx
segments = [norm[cuts[i]:cuts[i + 1]] for i in range(len(cuts) - 1)]
segments.append(norm[cuts[-1]:])

# ---------- 5. verify ----------
joined = "".join(segments)
if joined != norm:
    sys.exit("CONCATENATION MISMATCH")
for i, s in enumerate(segments, 1):
    if not s.strip():
        sys.exit("empty segment %d" % i)

print("segments:", len(segments))
print("OK: concatenation exact, sum(n) =", sum(ns))
for i, (s, n) in enumerate(zip(segments, ns), 1):
    print("S%-2d n=%d | %s" % (i, n, s[:60]))

# ---------- 6. output ----------
align = [{"n": n, "text": t} for t, n in zip(segments, ns)]
out = {"align": align}
with open("_align_2257.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("\nwrote _align_2257.json")
