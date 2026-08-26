# -*- coding: utf-8 -*-
# Verify segmentation of the Burmese translation (cs_para [316]-[317], 9 Pali sentences):
# 1) concatenation of entries equals the original text EXACTLY
# 2) sum of n equals the number of Pali sentences (9)
import json

original = """၁၄၃။ တစ်ရံရောအခါ ရဟန်းတစ်ပါးသည် နေ့၌ ပရိက္ခရာ 'အသုံးအဆောင်' ကိုမြင်၍ ''ညဉ့်၌ ခိုးမည်''ဟု အမှတ်အသား ပြုထား၏၊ ထိုရဟန်းသည် ထိုပရိက္ခရာဟု ထင်မှတ်၍ ထိုပရိက္ခရာကိုပင်ခိုးယူ၏။ပ။ ထိုပရိက္ခရာဟု ထင်မှတ်၍ အခြားပရိက္ခရာကို ခိုးယူ၏။ပ။ အခြားပရိက္ခရာဟု ထင်မှတ်၍့ထိုပရိက္ခရာကို ခိုးယူ၏။ပ။ အခြားပရိက္ခရာဟု ထင်မှတ်၍ အခြားပရိက္ခရာကိုပင် ခိုးယူ၏၊ ထိုရဟန်းအားတွေးတောမှု 'သံသယကုက္ကုစ္စ' ဖြစ်၏။ပ။ ရဟန်း သင်သည် ပါရာဇိက ကျပြီဟု (မိန့်တော်မူ၏)။ (၅၁-၅၄)
တစ်ရံရောအခါ ရဟန်းတစ်ပါးသည် နေ့၌ ပရိက္ခရာကိုမြင်၍ ''ညဉ့်၌ ခိုးမည်''ဟု အမှတ်အသားပြုထား၏၊ ထိုရဟန်းသည် ထိုပရိက္ခရာဟု ထင်မှတ်၍ မိမိပရိက္ခရာကို ခိုးလေ၏၊ ၊ ထိုရဟန်းအားတွေးတောမှု 'သံသယကုက္ကုစ္စ' ဖြစ်၏။ပ။ ရဟန်း ပါရာဇိကအာပတ် မသင့်၊ ဒုက္ကဋ်အာပတ် သင့်၏ဟု (မိန့်တော်မူ၏)။ (၅၅)"""

entries = [
    (2, "၁၄၃။ တစ်ရံရောအခါ ရဟန်းတစ်ပါးသည် နေ့၌ ပရိက္ခရာ 'အသုံးအဆောင်' ကိုမြင်၍ ''ညဉ့်၌ ခိုးမည်''ဟု အမှတ်အသား ပြုထား၏၊ "),
    (1, "ထိုရဟန်းသည် ထိုပရိက္ခရာဟု ထင်မှတ်၍ ထိုပရိက္ခရာကိုပင်ခိုးယူ၏။ပ။ ထိုပရိက္ခရာဟု ထင်မှတ်၍ အခြားပရိက္ခရာကို ခိုးယူ၏။ပ။ အခြားပရိက္ခရာဟု ထင်မှတ်၍့ထိုပရိက္ခရာကို ခိုးယူ၏။ပ။ အခြားပရိက္ခရာဟု ထင်မှတ်၍ အခြားပရိက္ခရာကိုပင် ခိုးယူ၏၊ "),
    (1, "ထိုရဟန်းအားတွေးတောမှု 'သံသယကုက္ကုစ္စ' ဖြစ်၏။ပ။ ရဟန်း သင်သည် ပါရာဇိက ကျပြီဟု (မိန့်တော်မူ၏)။ (၅၁-၅၄)\n"),
    (2, "တစ်ရံရောအခါ ရဟန်းတစ်ပါးသည် နေ့၌ ပရိက္ခရာကိုမြင်၍ ''ညဉ့်၌ ခိုးမည်''ဟု အမှတ်အသားပြုထား၏၊ "),
    (1, "ထိုရဟန်းသည် ထိုပရိက္ခရာဟု ထင်မှတ်၍ မိမိပရိက္ခရာကို ခိုးလေ၏၊ ၊ "),
    (1, "ထိုရဟန်းအားတွေးတောမှု 'သံသယကုက္ကုစ္စ' ဖြစ်၏။ပ။ ရဟန်း ပါရာဇိကအာပတ် မသင့်၊ "),
    (1, "ဒုက္ကဋ်အာပတ် သင့်၏ဟု (မိန့်တော်မူ၏)။ (၅၅)"),
]

# Check 1: every entry non-empty
assert all(t for _, t in entries), "empty entry found"

# Check 2: concatenation equals the original EXACTLY (including the newline)
joined = "".join(t for _, t in entries)
if joined != original:
    for i, (a, b) in enumerate(zip(joined, original)):
        if a != b:
            print("First diff at index", i)
            print("joined  :", repr(joined[max(0, i-50):i+50]))
            print("original:", repr(original[max(0, i-50):i+50]))
            break
    print("lens:", len(joined), len(original))
    raise SystemExit("MISMATCH between entries and original")
print("Concatenation matches original EXACTLY.")

# Check 3: sum of n equals 9 (number of Pali sentences)
total = sum(n for n, _ in entries)
print("Sum of n =", total)
assert total == 9, "sum of n must equal 9"

result = {"align": [{"n": n, "text": t} for n, t in entries]}
print(json.dumps(result, ensure_ascii=False))
