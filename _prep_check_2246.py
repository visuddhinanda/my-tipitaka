# -*- coding: utf-8 -*-
"""Build task + align input files for tools/check_align.py, then run it."""
import json, re, subprocess, sys

orig = open("/mnt/visuddhinanda/workspace/my-tipitaka/_orig_2246.txt", encoding="utf-8").read()
if orig.endswith("\n"):
    orig = orig[:-1]

# Pali sentences from the user message, in order (33 sentences).
pali_texts = [
    "[2246] 582. Tena samayena buddho bhagavā rājagahe viharati veḷuvane kalandakanivāpe .",
    "[2246] Tena kho pana samayena āyasmā upanando sakyaputto aññatarassa kulassa kulūpako hoti niccabhattiko .",
    "[2246] Yaṃ tasmiṃ kule uppajjati khādanīyaṃ vā bhojanīyaṃ vā tato āyasmato upanandassa sakyaputtassa paṭiviso ṭhapiyyati .",
    "[2246] Tena kho pana samayena sāyaṃ tasmiṃ kule maṃsaṃ uppannaṃ hoti .",
    "[2246] Tato āyasmato upanandassa sakyaputtassa paṭiviso ṭhapito hoti .",
    "[2246] Tassa kulassa dārako rattiyā paccūsasamayaṃ paccuṭṭhāya rodati –",
    "[2246] ‘’ maṃsaṃ me dethā ’ ’ ti .",
    "[2246] Atha kho so puriso pajāpatiṃ etadavoca –",
    "[2246] ‘’ ayyassa paṭivisaṃ dārakassa dehi .",
    "[2246] Aññaṃ cetāpetvā ayyassa dassāmā ’ ’ ti .",
    "[2247] Atha kho āyasmā upanando sakyaputto pubbaṇhasamayaṃ nivāsetvā pattacīvaraṃ ādāya yena taṃ kulaṃ tenupasaṅkami ;",
    "[2247] upasaṅkamitvā paññatte āsane nisīdi .",
    "[2247] Atha kho so puriso yenāyasmā upanando sakyaputto tenupasaṅkami ;",
    "[2247] upasaṅkamitvā āyasmantaṃ upanandaṃ sakyaputtaṃ abhivādetvā ekamantaṃ nisīdi .",
    "[2247] Ekamantaṃ nisinno kho so puriso āyasmantaṃ upanandaṃ sakyaputtaṃ etadavoca –",
    "[2247] ‘’ hiyyo kho , bhante , sāyaṃ maṃsaṃ uppannaṃ ahosi .",
    "[2247] Tato ayyassa paṭiviso ṭhapito .",
    "[2247] Ayaṃ , bhante , dārako rattiyā paccūsasamayaṃ paccuṭṭhāya rodati –",
    "[2247] ‘ maṃsaṃ me dethā ’ ti .",
    "[2247] Ayyassa paṭiviso dārakassa dinno .",
    "[2247] Kahāpaṇena , bhante , kiṃ āhariyyatū ’ ’ ti ?",
    "[2247] ‘’ Pariccatto me , āvuso , kahāpaṇo ’ ’ ti ?",
    "[2247] ‘’ Āma , bhante , pariccatto ’ ’ ti .",
    "[2247] ‘’ Taññeva me , āvuso , kahāpaṇaṃ dehī ’ ’ ti .",
    "[2248] Atha kho so puriso āyasmato upanandassa sakyaputtassa kahāpaṇaṃ datvā ujjhāyati khiyyati vipāceti –",
    "[2248] ‘’ tatheva mayaṃ rūpiyaṃ paṭiggaṇhāma evamevime samaṇā sakyaputtiyā rūpiyaṃ paṭiggaṇhantī ’ ’ ti .",
    "[2248] Assosuṃ kho bhikkhū tassa purisassa ujjhāyantassa khiyyantassa vipācentassa .",
    "[2248] Ye te bhikkhū appicchā … pe … te ujjhāyanti khiyyanti vipācenti –",
    "[2248] ‘’ kathañhi nāma āyasmā upanando sakyaputto rūpiyaṃ paṭiggahessatī ’ ’ ti !",
    "[2248] Atha kho te bhikkhū āyasmantaṃ upanandaṃ sakyaputtaṃ anekapariyāyena vigarahitvā bhagavato etamatthaṃ ārocesuṃ … pe … ‘’ saccaṃ kira tvaṃ , upananda , rūpiyaṃ paṭiggahesī ’ ’ ti [ paṭiggaṇhāsīti ( syā .)]?",
    "[2248] ‘’ Saccaṃ , bhagavā ’ ’ ti .",
    "[2248] Vigarahi buddho bhagavā … pe … kathañhi nāma tvaṃ , moghapurisa , rūpiyaṃ paṭiggahessasi !",
    "[2248] Netaṃ , moghapurisa , appasannānaṃ vā pasādāya … pe … evañca pana , bhikkhave , imaṃ sikkhāpadaṃ uddiseyyātha –",
]
assert len(pali_texts) == 33

def para_of(idx):  # 0-based
    return 2246 if idx < 10 else (2247 if idx < 24 else 2248)

pali = [{"para": para_of(i), "ws": 2, "we": 3, "text": re.sub(r"^\[\d+\]\s*(?:582\.\s*)?", "", t)}
        for i, t in enumerate(pali_texts)]

task = {"cs_para": 2246, "paras": [2246, 2247, 2248], "n_sent": 33,
        "pali": pali, "mm": orig, "pali_book": 213, "src_book": "01_vinaya_01"}

align = json.load(open("/mnt/visuddhinanda/workspace/my-tipitaka/_align_2246.json", encoding="utf-8"))
align_line = {"cs_para": 2246, "align": align["align"]}

with open("/mnt/visuddhinanda/workspace/my-tipitaka/_task_2246.jsonl", "w", encoding="utf-8") as f:
    f.write(json.dumps(task, ensure_ascii=False) + "\n")
with open("/mnt/visuddhinanda/workspace/my-tipitaka/_align_2246_in.jsonl", "w", encoding="utf-8") as f:
    f.write(json.dumps(align_line, ensure_ascii=False) + "\n")
print("task + align input written")
