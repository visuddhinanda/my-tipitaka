# -*- coding: utf-8 -*-
# Verify the [933]-[936] alignment: fragments concatenate (newline treated as space) to the original text.

orig_lines = [
"၂၅၃။ အနီအဆင်းရှိသော သုက်ကို လွတ်စေအံ့ဟုစေ့ဆော်၏၊ လုံ့လပြု၏၊ အဝါအဆင်းရှိသောသုက်လွတ်အံ့၊ သံဃာဒိသိသ်အာပတ် သင့်၏။",
"အဖြူအဆင်းရှိသော သုက်ကို။ပ။ ရက်တက်ရည်အဆင်းရှိသော သုက်ကို။ ရေအဆင်းရှိသော သုက်ကိုဆီအဆင်းရှိသော သုက်ကို။ နို့ရည်အဆင်းရှိသော သုက်ကို။",
"နို့ဓမ်းအဆင်းရှိသော သုက်ကို။ ထောပတ်အဆင်းရှိသော သုက်ကို။ အညိုအဆင်းရှိသော သုက်ကို လွတ်စေအံ့ဟုစေ့ဆော်၏၊ လုံ့လပြု၏၊ အဝါအဆင်းရှိသော သုက်လွတ်အံ့၊ သံဃာဒိသိသ်အာပတ် သင့်၏။",
"ကျောစက် 'ပိဋ္ဌိစက်' ဒုတိယလှည့်ပုံ ပြီး၏။",
]
orig = "\n".join(orig_lines)

frags = [
"၂၅၃။ အနီအဆင်းရှိသော သုက်ကို လွတ်စေအံ့ဟုစေ့ဆော်၏၊ လုံ့လပြု၏၊ အဝါအဆင်းရှိသောသုက်လွတ်အံ့၊ သံဃာဒိသိသ်အာပတ် သင့်၏။",
"အဖြူအဆင်းရှိသော သုက်ကို။ပ။ ရက်တက်ရည်အဆင်းရှိသော သုက်ကို။ ရေအဆင်းရှိသော သုက်ကိုဆီအဆင်းရှိသော သုက်ကို။ နို့ရည်အဆင်းရှိသော သုက်ကို။",
"နို့ဓမ်းအဆင်းရှိသော သုက်ကို။ ထောပတ်အဆင်းရှိသော သုက်ကို။ အညိုအဆင်းရှိသော သုက်ကို လွတ်စေအံ့ဟုစေ့ဆော်၏၊ လုံ့လပြု၏၊ အဝါအဆင်းရှိသော သုက်လွတ်အံ့၊ သံဃာဒိသိသ်အာပတ် သင့်၏။",
"ကျောစက် 'ပိဋ္ဌိစက်' ဒုတိယလှည့်ပုံ ပြီး၏။",
]
ns = [1, 1, 1, 1]

joined_space = " ".join(frags)
orig_spaced = orig.replace("\n", " ")
print("join-with-space == orig(newline->space):", joined_space == orig_spaced)

print("n sum:", sum(ns), "(Pali sentences: 4)")

# where exactly do the original newlines fall relative to fragment boundaries?
pos = 0
for i, f in enumerate(frags, 1):
    start = orig.find(f, pos)
    print(i, "found at", start, "end at", start + len(f))
    pos = start + len(f)
# newline positions
for i, ch in enumerate(orig):
    if ch == "\n":
        print("newline at", i)
